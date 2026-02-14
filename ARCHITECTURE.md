# Python Speech Service - Architecture Overview

## New Module Structure

```
PythonSpeechService/
│
├── start.py                    # Quick Python launcher
├── start.ps1                   # PowerShell launcher with venv support
├── requirements.txt            # Dependencies
├── README.md                   # Quick start guide
│
└── src/
    └── my_package/
        └── speech_transcription/
            │
            ├── main.py                      # 🎯 Main entry point
            │   ├── load_config()            # Load Azure credentials
            │   ├── run_http_mode()          # Start Flask/Waitress
            │   ├── run_websocket_mode()     # Start SignalR client
            │   └── main()                   # Command line parser
            │
            ├── transcription_client.py      # 📡 HTTP/Flask module
            │   ├── Flask app and routes
            │   ├── SpeechRecognitionSession class
            │   ├── /api/speech/start
            │   ├── /api/speech/audio
            │   ├── /api/speech/results/<session_id>
            │   └── /api/speech/stop
            │
            ├── signalr_speech_client.py     # 🔌 WebSocket/SignalR module
            │   ├── SignalRSpeechClient class
            │   ├── SpeechRecognitionSession class
            │   ├── Event handlers (PythonStartSession, etc.)
            │   └── SignalR connection management
            │
            └── run_signalr_client.py        # 🔧 Legacy WebSocket launcher
                └── (kept for backward compatibility)
```

## How to Run

### Option 1: Quick Launcher (Recommended)
```powershell
cd PythonSpeechService

# WebSocket mode (default)
python start.py

# HTTP mode
python start.py --mode http

# Custom hub URL
python start.py --mode websocket --hub-url http://server:5152/voiceHub
```

### Option 2: PowerShell Script
```powershell
cd PythonSpeechService

# WebSocket mode
.\start.ps1

# HTTP mode
.\start.ps1 http

# Custom configuration
.\start.ps1 websocket -HubUrl "http://server:5152/voiceHub"
.\start.ps1 http -Port 8080
```

### Option 3: Direct Module Execution
```powershell
cd PythonSpeechService\src\my_package\speech_transcription

python main.py --mode websocket
python main.py --mode http
```

## Module Responsibilities

### main.py
- **Purpose**: Single entry point for both modes
- **Responsibilities**:
  - Parse command line arguments
  - Load Azure Speech credentials from config or environment
  - Route to appropriate mode (HTTP or WebSocket)
  - Handle startup/shutdown logic

### transcription_client.py
- **Purpose**: HTTP/Flask implementation
- **Mode**: HTTP
- **Responsibilities**:
  - Flask REST API endpoints
  - HTTP request/response handling
  - Session management via active_sessions dict
  - Audio processing with Azure Speech SDK
  - Results polling via GET endpoint

### signalr_speech_client.py
- **Purpose**: WebSocket/SignalR client implementation
- **Mode**: WebSocket
- **Responsibilities**:
  - SignalR client connection to VoiceHub
  - Event-based communication (no polling)
  - Session management via active_sessions dict
  - Audio processing with Azure Speech SDK
  - Real-time results via SignalR events

## Call Flow Examples

### WebSocket Mode
```
1. User runs: python start.py --mode websocket
   ├─ main.py imports signalr_speech_client
   ├─ Calls run_websocket_mode()
   └─ Creates SignalRSpeechClient instance

2. SignalRSpeechClient.start()
   ├─ Connects to hub via WebSocket
   ├─ Registers event handlers
   └─ Calls RegisterPythonClient()

3. Hub sends: PythonStartSession
   ├─ signalr_speech_client._handle_start_session()
   ├─ Creates SpeechRecognitionSession
   └─ Starts Azure Speech SDK

4. Hub sends: PythonSendAudio (50/second)
   ├─ signalr_speech_client._handle_send_audio()
   ├─ Decodes base64 audio
   └─ Pushes to Azure Speech SDK

5. Azure SDK callbacks
   ├─ _on_recognizing → _send_partial_result()
   └─ _on_recognized → _send_final_result()
```

### HTTP Mode
```
1. User runs: python start.py --mode http
   ├─ main.py imports transcription_client (Flask app)
   ├─ Calls run_http_mode()
   └─ Starts Waitress server on port 5000

2. Hub POSTs: /api/speech/start
   ├─ transcription_client Flask route
   ├─ Creates SpeechRecognitionSession
   └─ Starts Azure Speech SDK

3. Hub POSTs: /api/speech/audio (50/second)
   ├─ transcription_client Flask route
   ├─ Decodes base64 audio
   └─ Pushes to Azure Speech SDK

4. Hub GETs: /api/speech/results/<session_id> (every 50ms)
   ├─ transcription_client Flask route
   ├─ Returns accumulated results
   └─ Clears results if ?clear=true

5. Azure SDK callbacks
   ├─ _on_recognizing → Appends to results list
   └─ _on_recognized → Appends to results list
```

## Configuration Priority

Both modes follow this priority for Azure credentials:

1. **Backend config file** (Recommended)
   - File: `Backend/appsettings.json`
   - Keys: `AzureSpeech.Key`, `AzureSpeech.Endpoint`

2. **Environment variables** (Fallback)
   - `AZURE_SPEECH_KEY`
   - `AZURE_SPEECH_ENDPOINT`

3. **Command line arguments** (SignalR hub URL only)
   - `--hub-url` for WebSocket mode
   - `--port` for HTTP mode

## Benefits of New Structure

### Modularity
- ✅ Clear separation between HTTP and WebSocket logic
- ✅ Each module has single responsibility
- ✅ Easy to maintain and test independently

### Flexibility
- ✅ Single entry point (`main.py`) for both modes
- ✅ Easy to switch modes via command line
- ✅ Multiple launcher options (Python, PowerShell)

### Maintainability
- ✅ Configuration loading centralized in `main.py`
- ✅ Common Azure Speech SDK usage in both modules
- ✅ Consistent error handling and logging

### Deployment
- ✅ Simple Docker containerization
- ✅ Environment variable support
- ✅ Production-ready with Waitress (HTTP) or SignalR (WebSocket)

## Migration Notes

### Old Way
```powershell
# HTTP mode only
python transcription_client.py
```

### New Way
```powershell
# HTTP mode
python start.py --mode http

# WebSocket mode (new feature!)
python start.py --mode websocket
```

### Backward Compatibility
- ✅ `transcription_client.py` still works standalone
- ✅ `run_signalr_client.py` still works for WebSocket
- ✅ All existing code preserved, just reorganized

## Future Enhancements

### Potential Additions
- [ ] Configuration file for service settings
- [ ] Multiple Python client support (load balancing)
- [ ] Health check endpoints
- [ ] Metrics/monitoring integration
- [ ] Docker Compose setup
- [ ] Kubernetes deployment manifests

### Easy to Add
Thanks to modular structure, new features can be added:
- New modes (gRPC, message queue, etc.)
- Alternative speech providers
- Audio preprocessing pipelines
- Result post-processing
