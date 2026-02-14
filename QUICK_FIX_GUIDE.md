# 🔧 Quick Reference: Speech SDK Error Fix

## 🚨 Error You're Seeing
```
Speech Recognition canceled: Error details: Runtime error: Failed to initialize platform (azure-c-shared)
```

## ✅ Quick Fix (Recommended)

### Deploy with Debian 11 Dockerfile

This has **native libssl1.1 support** - no workarounds needed!

```bash
# Option A: Using Azure Container Registry
az acr build \
  --registry <your-acr-name> \
  --image pythonspeechservice:latest \
  --file Dockerfile.debian11 \
  PythonSpeechService/

# Option B: Build locally and push
cd PythonSpeechService
docker build -f Dockerfile.debian11 -t <your-acr>.azurecr.io/pythonspeechservice:latest .
docker push <your-acr>.azurecr.io/pythonspeechservice:latest
```

## 📊 View Enhanced Logs

```bash
# Stream logs with new diagnostics
az containerapp logs show \
  --name pythonprocessor-sire \
  --resource-group rsg-aicore-scr-eastus2-001 \
  --follow

# Look for these sections:
# ✅ SYSTEM DIAGNOSTICS
# ✅ SSL libraries found
# ✅ Azure Speech SDK imported successfully
# ✅ Speech recognition started successfully!
```

## 🔍 Debug in Running Container

```bash
# Get shell access
az containerapp exec \
  --name pythonprocessor-sire \
  --resource-group rsg-aicore-scr-eastus2-001 \
  --command "/bin/bash"

# Inside container, run diagnostics
python /app/diagnose_system.py

# Check libraries manually
ldconfig -p | grep libssl
ldconfig -p | grep libasound
```

## 📁 What Was Changed

### Files Modified
- ✅ `src/main.py` - Added extensive logging
- ✅ `Dockerfile` - Enhanced library installation

### Files Created
- ✅ `diagnose_system.py` - System diagnostics script
- ✅ `startup_with_diagnostics.sh` - Startup wrapper
- ✅ `Dockerfile.debian11` - **Recommended production Dockerfile**
- ✅ `SPEECH_SDK_TROUBLESHOOTING.md` - Full guide
- ✅ `LOGGING_ENHANCEMENT_SUMMARY.md` - Complete details

## 🎯 Expected Results

### Before (Current Error)
```
Speech Recognition canceled: Runtime error: Failed to initialize platform
```

### After (With Fix)
```
======================================================================
SYSTEM DIAGNOSTICS
======================================================================
✅ Found SSL libraries:
   libssl.so.1.1 => /usr/lib/x86_64-linux-gnu/libssl.so.1.1
✅ Found ALSA libraries:
   libasound.so.2 => /lib/x86_64-linux-gnu/libasound.so.2

✅ Azure Speech SDK imported successfully

[session-123] ✅✅✅ Speech recognition started successfully! ✅✅✅
```

## 📞 If Still Failing

1. Check logs for specific missing library:
   ```bash
   az containerapp logs show --name pythonprocessor-sire -g rsg-aicore-scr-eastus2-001 | grep "❌"
   ```

2. Verify OS version:
   ```bash
   az containerapp exec --name pythonprocessor-sire -g rsg-aicore-scr-eastus2-001 --command "cat /etc/os-release"
   ```

3. Review: `SPEECH_SDK_TROUBLESHOOTING.md` for advanced solutions

## ⚡ Test Locally First

```bash
cd PythonSpeechService

# Build
docker build -f Dockerfile.debian11 -t pythonspeech:test .

# Run
docker run -p 5000:5000 \
  -e AZURE_APP_CONFIG_CONNECTION_STRING="your-connection-string" \
  pythonspeech:test

# Should see diagnostics and successful startup
```

## 🎓 Why Debian 11?

| Aspect | Debian 13 (slim) | Debian 11 (bullseye) |
|--------|------------------|----------------------|
| libssl1.1 | ❌ Manual download | ✅ Native package |
| Compatibility | ⚠️ Workarounds | ✅ Official support |
| Maintenance | ⚠️ Can break | ✅ Stable |
| **Recommendation** | Development | **Production** ✅ |

---

**Need more details?** See [SPEECH_SDK_TROUBLESHOOTING.md](SPEECH_SDK_TROUBLESHOOTING.md)
