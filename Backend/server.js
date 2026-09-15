#!/usr/bin/env node
/**
 * SIRE Backend - VoiceHub WebSocket Server
 * Node.js fallback when dotnet SDK is unavailable.
 * Implements the same VoiceHub protocol over plain WebSockets.
 */

const http = require('http');
const crypto = require('crypto');

const PORT = process.env.PORT || 5152;

const clients = new Map();

function parseWebSocketFrame(buffer) {
  if (buffer.length < 2) return null;
  const opcode = buffer[0] & 0x0f;
  const isMasked = (buffer[1] & 0x80) !== 0;
  let payloadLength = buffer[1] & 0x7f;
  let offset = 2;

  if (payloadLength === 126) {
    if (buffer.length < 4) return null;
    payloadLength = buffer.readUInt16BE(2);
    offset = 4;
  } else if (payloadLength === 127) {
    if (buffer.length < 10) return null;
    payloadLength = Number(buffer.readBigUInt64BE(2));
    offset = 10;
  }

  let mask = null;
  if (isMasked) {
    if (buffer.length < offset + 4) return null;
    mask = buffer.slice(offset, offset + 4);
    offset += 4;
  }

  if (buffer.length < offset + payloadLength) return null;
  let payload = Buffer.from(buffer.slice(offset, offset + payloadLength));
  if (mask) {
    for (let i = 0; i < payload.length; i++) {
      payload[i] ^= mask[i & 3];
    }
  }

  return { opcode, payload, totalLength: offset + payloadLength };
}

function createWebSocketFrame(data, opcode = 0x01) {
  const payload = typeof data === 'string' ? Buffer.from(data) : data;
  const len = payload.length;
  let header;
  if (len < 126) {
    header = Buffer.alloc(2);
    header[0] = 0x80 | opcode;
    header[1] = len;
  } else if (len < 65536) {
    header = Buffer.alloc(4);
    header[0] = 0x80 | opcode;
    header[1] = 126;
    header.writeUInt16BE(len, 2);
  } else {
    header = Buffer.alloc(10);
    header[0] = 0x80 | opcode;
    header[1] = 127;
    header.writeBigUInt64BE(BigInt(len), 2);
  }
  return Buffer.concat([header, payload]);
}

function broadcast(message, excludeId, targetType) {
  const data = typeof message === 'string' ? message : JSON.stringify(message);
  for (const [id, client] of clients) {
    if (id === excludeId) continue;
    if (targetType && client.type !== targetType) continue;
    try { client.ws.write(createWebSocketFrame(data)); } catch (e) { /* ignore */ }
  }
}

function handleMessage(clientId, msg) {
  const client = clients.get(clientId);
  if (!client) return;

  switch (msg.type) {
    case 'RegisterPythonClient':
      client.type = 'python';
      console.log(`[VoiceHub] Python client registered: ${clientId}`);
      break;
    case 'RegisterClient':
      client.type = 'frontend';
      console.log(`[VoiceHub] Frontend client registered: ${clientId}`);
      break;
    case 'StartSession':
      console.log(`[VoiceHub] Starting session: ${msg.sessionId}`);
      broadcast({ type: 'PythonStartSession', sessionId: msg.sessionId }, clientId, 'python');
      break;
    case 'SendAudio':
      broadcast({ type: 'PythonSendAudio', sessionId: msg.sessionId, audioData: msg.audioData }, clientId, 'python');
      break;
    case 'StopSession':
      console.log(`[VoiceHub] Stopping session: ${msg.sessionId}`);
      broadcast({ type: 'PythonStopSession', sessionId: msg.sessionId }, clientId, 'python');
      break;
    case 'PythonPartialResult':
      broadcast({ type: 'PartialResult', sessionId: msg.sessionId, text: msg.text }, clientId, 'frontend');
      break;
    case 'PythonFinalResult':
      broadcast({ type: 'FinalResult', sessionId: msg.sessionId, text: msg.text }, clientId, 'frontend');
      break;
    case 'PythonNLUResult':
      broadcast({ type: 'NLUResult', sessionId: msg.sessionId, result: msg.result }, clientId, 'frontend');
      break;
    default:
      console.log(`[VoiceHub] Unknown message type: ${msg.type}`);
  }
}

const server = http.createServer((req, res) => {
  res.setHeader('Access-Control-Allow-Origin', '*');
  res.setHeader('Access-Control-Allow-Methods', 'GET, POST, OPTIONS');
  res.setHeader('Access-Control-Allow-Headers', 'Content-Type');

  if (req.method === 'OPTIONS') { res.writeHead(204); res.end(); return; }

  if (req.url === '/health' || req.url === '/health/') {
    res.writeHead(200, { 'Content-Type': 'application/json' });
    res.end(JSON.stringify({ status: 'healthy', service: 'SIRE Backend', mode: 'WebSocket', clients: clients.size }));
    return;
  }

  if (req.url === '/' || req.url === '') {
    res.writeHead(200, { 'Content-Type': 'text/plain' });
    res.end('SIRE Backend - Voice AI Service');
    return;
  }

  res.writeHead(404); res.end('Not Found');
});

server.on('upgrade', (req, socket, head) => {
  if (!req.url.startsWith('/voiceHub')) { socket.destroy(); return; }

  const key = req.headers['sec-websocket-key'];
  if (!key) { socket.destroy(); return; }

  const acceptKey = crypto.createHash('sha1')
    .update(key + '258EAFA5-E914-47DA-95CA-5AB5DC85B7E4').digest('base64');

  socket.write(
    'HTTP/1.1 101 Switching Protocols\r\nUpgrade: websocket\r\nConnection: Upgrade\r\n' +
    `Sec-WebSocket-Accept: ${acceptKey}\r\n\r\n`
  );

  const clientId = crypto.randomUUID();
  clients.set(clientId, { ws: socket, type: 'frontend' });
  console.log(`[VoiceHub] Client connected: ${clientId} (total: ${clients.size})`);

  let buffer = Buffer.alloc(0);

  socket.on('data', (chunk) => {
    buffer = Buffer.concat([buffer, chunk]);
    while (buffer.length > 0) {
      const frame = parseWebSocketFrame(buffer);
      if (!frame) break;
      buffer = buffer.slice(frame.totalLength);
      if (frame.opcode === 0x08) { socket.end(createWebSocketFrame(Buffer.alloc(0), 0x08)); return; }
      if (frame.opcode === 0x09) { socket.write(createWebSocketFrame(frame.payload, 0x0a)); continue; }
      if (frame.opcode === 0x0a) continue;
      if (frame.opcode === 0x01) {
        try { handleMessage(clientId, JSON.parse(frame.payload.toString())); }
        catch (e) { /* invalid JSON */ }
      }
    }
  });

  socket.on('close', () => { clients.delete(clientId); console.log(`[VoiceHub] Client disconnected: ${clientId}`); });
  socket.on('error', () => { clients.delete(clientId); });
});

server.listen(PORT, '0.0.0.0', () => {
  console.log(`\n  SIRE Backend (Node.js)\n  VoiceHub: ws://localhost:${PORT}/voiceHub\n  Health:   http://localhost:${PORT}/health\n`);
});
