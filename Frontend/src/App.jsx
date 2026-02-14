import React, { useState, useEffect, useRef, useCallback } from 'react';

const SIGNALR_URL = '/voiceHub';

function App() {
  const [connected, setConnected] = useState(false);
  const [recording, setRecording] = useState(false);
  const [transcriptions, setTranscriptions] = useState([]);
  const [nluResults, setNluResults] = useState(null);
  const [error, setError] = useState(null);
  const connectionRef = useRef(null);
  const mediaRecorderRef = useRef(null);
  const sessionIdRef = useRef(null);

  const connect = useCallback(async () => {
    try {
      const signalR = await import('@microsoft/signalr');
      const connection = new signalR.HubConnectionBuilder()
        .withUrl(SIGNALR_URL)
        .withAutomaticReconnect()
        .build();

      connection.on('PartialResult', (sessionId, text) => {
        setTranscriptions(prev => {
          const updated = [...prev];
          const lastIdx = updated.length - 1;
          if (lastIdx >= 0 && updated[lastIdx].type === 'partial') {
            updated[lastIdx] = { type: 'partial', text, timestamp: Date.now() };
          } else {
            updated.push({ type: 'partial', text, timestamp: Date.now() });
          }
          return updated;
        });
      });

      connection.on('FinalResult', (sessionId, text) => {
        setTranscriptions(prev => {
          const updated = prev.filter(t => t.type !== 'partial');
          updated.push({ type: 'final', text, timestamp: Date.now() });
          return updated;
        });
      });

      connection.on('NLUResult', (sessionId, result) => {
        setNluResults(result);
      });

      connection.onclose(() => setConnected(false));
      connection.onreconnecting(() => setConnected(false));
      connection.onreconnected(() => setConnected(true));

      await connection.start();
      connectionRef.current = connection;
      setConnected(true);
      setError(null);
    } catch (err) {
      setError(`Connection failed: ${err.message}`);
      setConnected(false);
    }
  }, []);

  const startRecording = useCallback(async () => {
    if (!connectionRef.current || !connected) return;

    try {
      const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
      const sessionId = `session-${Date.now()}`;
      sessionIdRef.current = sessionId;

      await connectionRef.current.invoke('StartSession', sessionId);

      const mediaRecorder = new MediaRecorder(stream, { mimeType: 'audio/webm' });
      mediaRecorderRef.current = mediaRecorder;

      mediaRecorder.ondataavailable = async (event) => {
        if (event.data.size > 0 && connectionRef.current) {
          const reader = new FileReader();
          reader.onloadend = () => {
            const base64 = reader.result.split(',')[1];
            connectionRef.current.invoke('SendAudio', sessionId, base64).catch(() => {});
          };
          reader.readAsDataURL(event.data);
        }
      };

      mediaRecorder.start(100); // Send chunks every 100ms
      setRecording(true);
      setTranscriptions([]);
      setNluResults(null);
    } catch (err) {
      setError(`Recording failed: ${err.message}`);
    }
  }, [connected]);

  const stopRecording = useCallback(async () => {
    if (mediaRecorderRef.current) {
      mediaRecorderRef.current.stop();
      mediaRecorderRef.current.stream.getTracks().forEach(t => t.stop());
      mediaRecorderRef.current = null;
    }

    if (connectionRef.current && sessionIdRef.current) {
      try {
        await connectionRef.current.invoke('StopSession', sessionIdRef.current);
      } catch (err) {
        console.warn('Stop session error:', err);
      }
    }

    setRecording(false);
  }, []);

  useEffect(() => {
    return () => {
      if (connectionRef.current) {
        connectionRef.current.stop();
      }
    };
  }, []);

  return (
    <div className="app">
      <h1>SIRE Voice AI</h1>

      <div className={`status ${connected ? 'connected' : 'disconnected'} ${recording ? 'recording' : ''}`}>
        {recording ? 'Recording...' : connected ? 'Connected' : 'Disconnected'}
      </div>

      {error && <div className="status disconnected">{error}</div>}

      <div className="controls">
        {!connected ? (
          <button className="primary" onClick={connect}>Connect</button>
        ) : !recording ? (
          <button className="primary" onClick={startRecording}>Start Recording</button>
        ) : (
          <button className="danger" onClick={stopRecording}>Stop Recording</button>
        )}
      </div>

      <div className="transcription">
        <h2>Transcription</h2>
        {transcriptions.length === 0 ? (
          <p style={{ color: '#999' }}>Start recording to see transcriptions...</p>
        ) : (
          transcriptions.map((t, i) => (
            <div key={i} className={`result ${t.type}`}>
              {t.type === 'partial' ? `...${t.text}` : t.text}
            </div>
          ))
        )}
      </div>

      {nluResults && (
        <div className="entities">
          <h2>NLU Results</h2>
          {nluResults.intent && (
            <span className="entity-tag intent">Intent: {nluResults.intent}</span>
          )}
          {nluResults.entities && Object.entries(nluResults.entities).map(([type, values]) => (
            values.map((v, i) => (
              <span key={`${type}-${i}`} className={`entity-tag ${type}`}>
                {type}: {typeof v === 'object' ? JSON.stringify(v) : v}
              </span>
            ))
          ))}
          {nluResults.similarity_score != null && (
            <div style={{ marginTop: '0.5rem', fontSize: '0.85rem', color: '#666' }}>
              Confidence: {(nluResults.similarity_score * 100).toFixed(1)}%
            </div>
          )}
        </div>
      )}
    </div>
  );
}

export default App;
