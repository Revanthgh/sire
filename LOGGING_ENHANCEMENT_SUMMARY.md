# Speech Recognition Logging Enhancement - Summary

## Changes Made

### 1. Enhanced Logging in main.py

Added comprehensive logging throughout the speech recognition initialization process:

#### Module-level Diagnostics (on import)
- System information (Python version, platform, architecture)
- SSL/TLS library detection using `ldconfig`
- ALSA library detection
- LD_LIBRARY_PATH verification
- Python SSL module verification
- Azure Speech SDK import verification with detailed error handling

#### Speech Recognition Session Logging
Added detailed logging in `SpeechRecognitionSession.start()`:
- Session configuration display
- Step-by-step logging for:
  - Audio stream format creation
  - Push audio stream creation
  - SpeechConfig creation
  - Language configuration
  - Timeout settings
  - Audio config creation
  - **SpeechRecognizer creation** (main failure point)
  - Event handler connections
  - Recognition start

#### Error Event Logging
Enhanced `_on_canceled()` method with:
- Cancellation reason logging
- Error code and details display
- Result reason tracking
- Error forwarding to SignalR hub

### 2. New Diagnostic Script - diagnose_system.py

Created standalone diagnostic script that checks:
- Python and system information
- OS details from `/etc/os-release`
- SSL library availability via `ldconfig -p`
- ALSA library availability
- Specific library file existence
- LD_LIBRARY_PATH configuration
- Python SSL module status
- Azure Speech SDK import test
- Environment variables
- Summary of potential issues

### 3. Startup Wrapper Script - startup_with_diagnostics.sh

Bash script that:
1. Runs system diagnostics before service starts
2. Displays clear section headers
3. Starts the Python service with `exec` for proper signal handling

### 4. Enhanced Dockerfile

Main Dockerfile improvements:
- Detailed echo statements during library installation
- Added `libasound2-dev` for development headers
- Better error handling with `|| true` and `apt-get install -f`
- Post-installation verification with `ldconfig -p`
- Library search fallback if not found in expected locations
- Symbolic link creation if needed
- Diagnostic output during build
- Changed CMD to use startup wrapper script

### 5. Alternative Dockerfile - Dockerfile.debian11

Created alternative Dockerfile using Debian 11 (bullseye):
- Uses `python:3.11-bullseye` base image
- Native `libssl1.1` support (no manual download needed)
- Same diagnostic features as main Dockerfile
- **Recommended for production use** due to better library compatibility

### 6. Troubleshooting Guide - SPEECH_SDK_TROUBLESHOOTING.md

Comprehensive guide including:
- Root cause explanation
- Multiple solution approaches
- Step-by-step deployment instructions
- Log analysis guidance
- Common issues table
- Verification procedures
- Local testing instructions
- Azure CLI commands for debugging

## Files Modified

1. **PythonSpeechService/src/main.py**
   - Added system diagnostics at module level
   - Enhanced logging in `SpeechRecognitionSession.start()`
   - Improved error logging in `_on_canceled()`

2. **PythonSpeechService/Dockerfile**
   - Enhanced library installation with verification
   - Added diagnostic output
   - Changed CMD to run diagnostics on startup

## Files Created

1. **PythonSpeechService/diagnose_system.py**
   - Standalone system diagnostic script

2. **PythonSpeechService/startup_with_diagnostics.sh**
   - Wrapper script that runs diagnostics before starting service

3. **PythonSpeechService/Dockerfile.debian11**
   - Alternative Dockerfile with better SSL library support

4. **PythonSpeechService/SPEECH_SDK_TROUBLESHOOTING.md**
   - Comprehensive troubleshooting guide

## How to Use

### Option 1: Deploy with Current Dockerfile (Enhanced Logging)

```bash
# Build and deploy
az acr build --registry <your-acr> --image pythonspeechservice:latest .

# View logs with diagnostics
az containerapp logs show \
  --name pythonprocessor-sire \
  --resource-group rsg-aicore-scr-eastus2-001 \
  --follow
```

### Option 2: Deploy with Debian 11 (Recommended)

```bash
# Build with alternative Dockerfile
az acr build \
  --registry <your-acr> \
  --image pythonspeechservice:latest \
  --file Dockerfile.debian11 \
  .

# Container will restart and pull new image
```

### Option 3: Run Diagnostics Manually

```bash
# Connect to running container
az containerapp exec \
  --name pythonprocessor-sire \
  --resource-group rsg-aicore-scr-eastus2-001 \
  --command "python /app/diagnose_system.py"
```

## Expected Log Output

### On Successful Startup

```
SYSTEM DIAGNOSTICS - Checking Dependencies
======================================================================
Python Version: 3.11.x
Platform: Linux-x.x.x

🔍 Checking SSL/TLS libraries...
✅ SSL libraries found:
   libssl.so.1.1 => /usr/lib/x86_64-linux-gnu/libssl.so.1.1

======================================================================
IMPORTING AZURE SPEECH SDK
======================================================================
✅ Azure Speech SDK imported successfully
   Speech SDK version: 1.x.x
======================================================================

[session-id] 🚀 Starting Speech Recognition Session...
[session-id] ✅ Audio format created: 16kHz, 16-bit, Mono
[session-id] ✅ Push stream created successfully
[session-id] ✅ SpeechConfig created successfully
[session-id] ✅ SpeechRecognizer created successfully!
[session-id] ✅✅✅ Speech recognition started successfully! ✅✅✅
```

### On Error (Better Diagnostics)

```
❌ NO SSL LIBRARIES FOUND - This will cause Speech SDK to fail!

[session-id] ❌ FAILED to create SpeechRecognizer
[session-id]    Error type: RuntimeError
[session-id]    Error message: Failed to initialize platform (azure-c-shared)
[session-id]    This usually indicates missing system libraries (libssl, libasound)
[session-id]    Full traceback:
    [detailed stack trace]
```

## Next Steps

1. **Deploy the fix:**
   - Use Dockerfile.debian11 for most reliable solution
   - Or rebuild current Dockerfile with enhanced logging

2. **Monitor logs:**
   - Check for diagnostic output at startup
   - Verify library detection messages
   - Confirm Speech SDK initialization

3. **If issues persist:**
   - Review SPEECH_SDK_TROUBLESHOOTING.md
   - Collect full diagnostic output
   - Check specific library paths in container

## Benefits

1. ✅ **Pinpoint exact failure location** - Know exactly where Speech SDK initialization fails
2. ✅ **System-level diagnostics** - Verify all dependencies before service starts
3. ✅ **Better error messages** - Clear, actionable error information
4. ✅ **Easier troubleshooting** - Comprehensive guide for support teams
5. ✅ **Alternative solution** - Debian 11 Dockerfile for better compatibility
6. ✅ **No code changes required** - Just rebuild and redeploy
