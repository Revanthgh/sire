# Python Speech Recognition Service

This service provides speech recognition using Azure Speech SDK with two operational modes.

## Quick Start

### WebSocket Mode (Recommended - Lower Latency)
```powershell
cd PythonSpeechService
python start.py --mode websocket
```

### HTTP Mode (Legacy - Fallback)
```powershell
cd PythonSpeechService
python start.py --mode http
```

## Setup

1. **Install Python dependencies:**
```bash
cd PythonSpeechService
pip install -r requirements.txt
```

2. **Run the service:**

**WebSocket Mode (default):**
```bash
python start.py
```

**HTTP Mode:**
```bash
python start.py --mode http
```

## Command Line Options

```
--mode {http|websocket|ws}
    Service mode (default: websocket)
    - http: Flask/Waitress HTTP server on port 5000
    - websocket/ws: SignalR WebSocket client

--hub-url URL
    SignalR hub URL for WebSocket mode
    Default: http://localhost:5152/voiceHub

--port PORT
    HTTP server port for HTTP mode
    Default: 5000
```

## Module Structure

```
PythonSpeechService/
├── start.py                              # Quick launcher
├── requirements.txt
└── src/
    └── my_package/
        └── speech_transcription/
            ├── main.py                   # Main entry point
            ├── transcription_client.py   # HTTP/Flask module
            └── signalr_speech_client.py  # WebSocket/SignalR module
```

## API Endpoints (HTTP Mode Only)

### Start Session
```http
POST /api/speech/start
Content-Type: application/json

{
  "session_id": "unique-session-id",
  "speech_key": "your-azure-speech-key",
  "speech_endpoint": "wss://region.stt.speech.microsoft.com/..."
}
```

### Send Audio Chunk
```http
POST /api/speech/audio
Content-Type: application/json

{
  "session_id": "unique-session-id",
  "audio_data": "base64-encoded-pcm-audio"
}
```

### Get Results
```http
GET /api/speech/results/{session_id}?clear=true
```

### Stop Session
```http
POST /api/speech/stop
Content-Type: application/json

{
  "session_id": "unique-session-id"
}
```

### Health Check
```http
GET /health
```

## Features

- ✅ Real-time speech recognition using Azure Speech SDK
- ✅ Multiple concurrent sessions
- ✅ Partial and final results
- ✅ Offset and duration tracking
- ✅ Performance metrics logging
