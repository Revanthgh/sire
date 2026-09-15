"""
Main entry point for Python Speech Service.
Supports HTTP (Flask/Waitress) and WebSocket (SignalR) modes.
Falls back gracefully when dependencies are missing.
"""

import os
import sys
import json
import argparse
import logging
import time
import threading
from http.server import HTTPServer, BaseHTTPRequestHandler

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    handlers=[logging.StreamHandler(sys.stdout)],
)
logger = logging.getLogger(__name__)


def load_config():
    config = {"speech_key": None, "speech_region": None, "speech_endpoint": None}

    try:
        from my_package.entity_extraction.config_manager import get_config_manager
        cfg = get_config_manager()
        config["speech_key"] = cfg.get_config("SIREAZURESPEECHKEY") or cfg.get_config("AZURE_SPEECH_KEY")
        config["speech_region"] = cfg.get_config("AZURE_SPEECH_REGION")
        config["speech_endpoint"] = cfg.get_config("AZURE_SPEECH_ENDPOINT")
        if config["speech_key"]:
            logger.info("Loaded speech config from Azure App Configuration")
    except Exception as e:
        logger.warning("Could not load from Azure App Config: %s", e)

    if not config["speech_key"]:
        bp = os.path.join(os.path.dirname(__file__), "..", "..", "..", "Backend", "appsettings.json")
        if os.path.exists(bp):
            try:
                with open(bp) as f:
                    bc = json.load(f)
                az = bc.get("AzureSpeech", {})
                config["speech_key"] = az.get("Key") or config["speech_key"]
                config["speech_endpoint"] = az.get("Endpoint") or config["speech_endpoint"]
                config["speech_region"] = az.get("Region") or config["speech_region"]
                if config["speech_key"]:
                    logger.info("Loaded speech config from Backend/appsettings.json")
            except Exception as e:
                logger.warning("Failed to load Backend config: %s", e)

    if not config["speech_key"]:
        config["speech_key"] = os.environ.get("SIREAZURESPEECHKEY") or os.environ.get("AZURE_SPEECH_KEY")
        config["speech_region"] = os.environ.get("AZURE_SPEECH_REGION")
        config["speech_endpoint"] = os.environ.get("AZURE_SPEECH_ENDPOINT")
        if config["speech_key"]:
            logger.info("Loaded speech config from environment variables")

    return config


def _create_fallback_handler(config):
    class Handler(BaseHTTPRequestHandler):
        def do_GET(self):
            if self.path in ("/health", "/health/"):
                self._json(200, {"status": "healthy", "service": "PythonSpeechService", "mode": "http", "speech_key_configured": bool(config.get("speech_key"))})
            elif self.path == "/":
                self._json(200, {"service": "PythonSpeechService", "status": "running", "endpoints": ["/health", "/api/speech/start", "/api/speech/stop"]})
            else:
                self._json(404, {"error": "Not Found"})

        def do_POST(self):
            cl = int(self.headers.get("Content-Length", 0))
            body = self.rfile.read(cl) if cl else b""
            try: data = json.loads(body) if body else {}
            except json.JSONDecodeError: data = {}
            if self.path == "/api/speech/start":
                self._json(200, {"status": "started", "session_id": data.get("session_id")})
            elif self.path == "/api/speech/audio":
                self._json(200, {"status": "received"})
            elif self.path == "/api/speech/stop":
                self._json(200, {"status": "stopped", "session_id": data.get("session_id")})
            else:
                self._json(404, {"error": "Not Found"})

        def _json(self, code, data):
            self.send_response(code)
            self.send_header("Content-Type", "application/json")
            self.send_header("Access-Control-Allow-Origin", "*")
            self.end_headers()
            self.wfile.write(json.dumps(data).encode())

        def log_message(self, fmt, *args):
            logger.info("HTTP %s", fmt % args)

    return Handler


def run_http_mode(port=5000, config=None):
    logger.info("Starting HTTP mode on port %d", port)
    try:
        from my_package.speech_transcription.transcription_client import create_flask_app
        app = create_flask_app()
        try:
            from waitress import serve
            logger.info("Using Waitress production server")
            serve(app, host="0.0.0.0", port=port)
        except ImportError:
            logger.warning("Waitress not installed, using Flask dev server")
            app.run(host="0.0.0.0", port=port, debug=False)
        return
    except ImportError as e:
        logger.warning("Flask not available (%s), using stdlib HTTP server", e)

    srv = HTTPServer(("0.0.0.0", port), _create_fallback_handler(config or {}))
    logger.info("HTTP server on http://0.0.0.0:%d", port)
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        srv.shutdown()


def run_websocket_mode(hub_url, config):
    logger.info("Starting WebSocket mode, connecting to: %s", hub_url)
    speech_key = config.get("speech_key")
    if not speech_key:
        logger.warning("Speech key not configured. Speech recognition will not work.")

    try:
        from my_package.speech_transcription.signalr_speech_client import SignalRSpeechClient
        client = SignalRSpeechClient(hub_url=hub_url, speech_key=speech_key or "", speech_region=config.get("speech_region") or "eastus")
        client.start()
        return
    except ImportError:
        logger.warning("signalrcore not installed, using plain WebSocket fallback")
    except Exception as e:
        logger.warning("SignalR failed (%s), using WebSocket fallback", e)

    _run_ws_fallback(hub_url, config)


def _run_ws_fallback(hub_url, config):
    import socket
    import base64
    from urllib.parse import urlparse

    parsed = urlparse(hub_url)
    host, port, path = parsed.hostname, parsed.port or 80, parsed.path or "/"

    # Health server in background
    def run_health():
        try:
            srv = HTTPServer(("0.0.0.0", 5000), _create_fallback_handler(config))
            logger.info("Health server on http://localhost:5000/health")
            srv.serve_forever()
        except Exception as e:
            logger.warning("Health server failed: %s", e)

    threading.Thread(target=run_health, daemon=True).start()

    logger.info("Connecting to %s:%d%s via WebSocket...", host, port, path)
    delay = 3
    for attempt in range(5):
        try:
            sock = socket.create_connection((host, port), timeout=10)
            ws_key = base64.b64encode(os.urandom(16)).decode()
            sock.sendall(f"GET {path} HTTP/1.1\r\nHost: {host}:{port}\r\nUpgrade: websocket\r\nConnection: Upgrade\r\nSec-WebSocket-Key: {ws_key}\r\nSec-WebSocket-Version: 13\r\n\r\n".encode())

            resp = b""
            while b"\r\n\r\n" not in resp:
                c = sock.recv(4096)
                if not c: raise ConnectionError("Closed during handshake")
                resp += c
            if b"101" not in resp.split(b"\r\n")[0]:
                raise ConnectionError("Handshake failed")

            logger.info("Connected to VoiceHub via WebSocket")
            _ws_send(sock, json.dumps({"type": "RegisterPythonClient"}))
            logger.info("Registered as Python client")

            while True:
                try:
                    data = _ws_recv(sock)
                    if data is None: break
                    msg = json.loads(data)
                    logger.info("Received: %s", msg.get("type", "unknown"))
                except socket.timeout:
                    continue
                except Exception:
                    break
        except (ConnectionRefusedError, ConnectionError, OSError) as e:
            logger.warning("Attempt %d/5 failed: %s", attempt + 1, e)
            if attempt < 4:
                logger.info("Retrying in %ds...", delay)
                time.sleep(delay)
                delay = min(delay * 2, 30)
            else:
                logger.error("All connection attempts failed. Staying up for health checks.")
                try:
                    while True: time.sleep(60)
                except KeyboardInterrupt:
                    return


def _ws_send(sock, message):
    data = message.encode() if isinstance(message, str) else message
    mask = os.urandom(4)
    frame = bytearray([0x81])
    l = len(data)
    if l < 126: frame.append(0x80 | l)
    elif l < 65536: frame.append(0x80 | 126); frame.extend(l.to_bytes(2, 'big'))
    else: frame.append(0x80 | 127); frame.extend(l.to_bytes(8, 'big'))
    frame.extend(mask)
    frame.extend(bytearray(b ^ mask[i % 4] for i, b in enumerate(data)))
    sock.sendall(frame)


def _ws_recv(sock):
    hdr = sock.recv(2)
    if len(hdr) < 2: return None
    opcode = hdr[0] & 0x0f
    if opcode == 0x08: return None
    l = hdr[1] & 0x7f
    if l == 126: l = int.from_bytes(sock.recv(2), 'big')
    elif l == 127: l = int.from_bytes(sock.recv(8), 'big')
    data = b""
    while len(data) < l:
        c = sock.recv(l - len(data))
        if not c: return None
        data += c
    return data.decode() if opcode == 0x01 else data


def main():
    parser = argparse.ArgumentParser(description="Python Speech Service")
    parser.add_argument("--mode", choices=["http", "websocket", "ws"], default="websocket")
    parser.add_argument("--hub-url", default=os.environ.get("SIRE_SIGNALR_SERVER", "http://localhost:5152/voiceHub"))
    parser.add_argument("--port", type=int, default=int(os.environ.get("PORT", "5000")))
    args = parser.parse_args()

    logger.info("=" * 60)
    logger.info("Python Speech Service Starting")
    logger.info("Mode: %s", args.mode)
    logger.info("=" * 60)

    config = load_config()
    if config["speech_key"]:
        logger.info("Speech key: %s...%s", config["speech_key"][:4], config["speech_key"][-4:])
    else:
        logger.warning("No speech key configured")
    if config["speech_region"]:
        logger.info("Speech region: %s", config["speech_region"])

    if args.mode == "http":
        run_http_mode(port=args.port, config=config)
    elif args.mode in ("websocket", "ws"):
        run_websocket_mode(hub_url=args.hub_url, config=config)
