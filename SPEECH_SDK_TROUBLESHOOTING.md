# Azure Speech SDK Troubleshooting Guide

## Error: "Runtime error: Failed to initialize platform (azure-c-shared)"

This error occurs when the Azure Speech SDK cannot find or load required system libraries.

### Root Cause

The Azure Speech SDK requires specific versions of system libraries:
- **libssl.so.1.1** - OpenSSL 1.1.x (NOT 3.x)
- **libasound.so.2** - ALSA audio library

Debian 13 (trixie) ships with OpenSSL 3.x by default, but the Azure Speech SDK still requires the older 1.1.x version.

### Solutions

#### Solution 1: Use Enhanced Dockerfile (Current)

The current `Dockerfile` has been updated with:
1. Detailed logging during library installation
2. Download and installation of `libssl1.1` from Ubuntu repos
3. Verification steps to confirm libraries are available
4. Startup diagnostics script

**Build and deploy:**
```bash
docker build -t pythonspeechservice .
```

#### Solution 2: Use Debian 11 Base Image (Recommended)

Debian 11 (bullseye) has native support for libssl1.1 in its repositories.

**Use the alternative Dockerfile:**
```bash
docker build -f Dockerfile.debian11 -t pythonspeechservice .
```

This approach is more reliable because:
- libssl1.1 is in the official Debian 11 repos
- No need to download from Ubuntu repos
- Better compatibility guarantee

#### Solution 3: Manual Library Check (Debugging)

If issues persist, check the running container:

```bash
# Get shell in running container
az containerapp exec --name pythonprocessor-sire \
  --resource-group rsg-aicore-scr-eastus2-001 \
  --command "/bin/bash"

# Inside the container:
ldconfig -p | grep libssl
ldconfig -p | grep libasound

# Expected output should include:
# libssl.so.1.1 (libc6,x86-64) => /usr/lib/x86_64-linux-gnu/libssl.so.1.1
# libasound.so.2 (libc6,x86-64) => /lib/x86_64-linux-gnu/libasound.so.2

# If libraries are missing:
apt-get update
apt-get install -y libssl1.1 libasound2
ldconfig
```

### Diagnostic Logging

The service now includes extensive logging to identify the exact failure point:

1. **System diagnostics on startup** (`diagnose_system.py`):
   - Checks OS version
   - Verifies SSL libraries are available
   - Verifies ALSA libraries are available
   - Tests Python SSL module
   - Attempts to import Azure Speech SDK

2. **Detailed Speech SDK initialization logging** (`main.py`):
   - Logs each step of Speech recognizer creation
   - Identifies exact failure point (config, stream, recognizer)
   - Captures and displays full error stack traces

### Checking Logs

**View container logs:**
```bash
az containerapp logs show \
  --name pythonprocessor-sire \
  --resource-group rsg-aicore-scr-eastus2-001 \
  --follow
```

**Look for these sections in the logs:**

1. **System Diagnostics** (at startup):
   ```
   AZURE SPEECH SDK SYSTEM DIAGNOSTICS
   ```

2. **Speech SDK Import** (at module load):
   ```
   IMPORTING AZURE SPEECH SDK
   ✅ Azure Speech SDK imported successfully
   ```

3. **Session Start** (when processing audio):
   ```
   [session-id] 🚀 Starting Speech Recognition Session...
   [session-id] 🔧 Creating SpeechRecognizer instance...
   [session-id] ✅ SpeechRecognizer created successfully!
   ```

4. **Error Details** (if failure occurs):
   ```
   ❌ FAILED to create SpeechRecognizer
   Error type: RuntimeError
   Error message: Failed to initialize platform (azure-c-shared)
   ```

### Quick Fixes

#### Option A: Redeploy with Debian 11 Dockerfile

**Update your deployment to use the Debian 11 Dockerfile:**

```bash
# Build with Debian 11 base
az acr build \
  --registry <your-registry> \
  --image pythonspeechservice:latest \
  --file Dockerfile.debian11 \
  .

# Container will automatically pull the new image on restart
```

#### Option B: Add LD_LIBRARY_PATH

If libraries are installed but not found, set the library path:

```bash
# In Azure Container App → Environment Variables, add:
LD_LIBRARY_PATH=/usr/lib/x86_64-linux-gnu:/lib/x86_64-linux-gnu
```

### Verification Steps

After deploying the fix:

1. **Check startup logs for diagnostics:**
   ```bash
   az containerapp logs show --name pythonprocessor-sire -g rsg-aicore-scr-eastus2-001 --follow
   ```

2. **Look for successful library detection:**
   ```
   ✅ Found SSL libraries:
      libssl.so.1.1 => /usr/lib/x86_64-linux-gnu/libssl.so.1.1
   ✅ Found ALSA libraries:
      libasound.so.2 => /lib/x86_64-linux-gnu/libasound.so.2
   ```

3. **Verify Speech SDK import:**
   ```
   ✅ Azure Speech SDK imported successfully
   ```

4. **Test speech recognition:**
   - Connect to the service
   - Start a session
   - Check for: `✅✅✅ Speech recognition started successfully! ✅✅✅`

### Common Issues and Solutions

| Error | Cause | Solution |
|-------|-------|----------|
| `libssl.so.1.1: cannot open shared object file` | libssl1.1 not installed | Use Debian 11 Dockerfile or install manually |
| `libasound.so.2: cannot open shared object file` | ALSA not installed | Install libasound2 |
| `Failed to initialize platform` | Libraries not in LD_LIBRARY_PATH | Add LD_LIBRARY_PATH env var |
| Speech SDK import fails | Wrong Python version or missing dependencies | Verify Python 3.11+ |

### Testing Locally

Test the fix locally before deploying:

```bash
# Build
docker build -f Dockerfile.debian11 -t pythonspeechservice:test .

# Run with environment variables
docker run -p 5000:5000 \
  -e AZURE_APP_CONFIG_CONNECTION_STRING="<your-connection-string>" \
  pythonspeechservice:test

# Check logs for diagnostics output
```

### Additional Resources

- [Azure Speech SDK Documentation](https://learn.microsoft.com/en-us/azure/cognitive-services/speech-service/speech-sdk)
- [Azure Speech SDK System Requirements](https://learn.microsoft.com/en-us/azure/cognitive-services/speech-service/speech-sdk?tabs=linux)
- [OpenSSL Compatibility Issues](https://github.com/Azure-Samples/cognitive-services-speech-sdk/issues)

### Contact Support

If issues persist after trying these solutions:
1. Collect full startup logs (with diagnostics)
2. Run `diagnose_system.py` output
3. Include container OS version from `/etc/os-release`
4. Share Azure Speech SDK version
