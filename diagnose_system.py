#!/usr/bin/env python3
"""
System Diagnostics for Azure Speech SDK
Checks all required dependencies before starting the service
"""

import sys
import os
import subprocess
import platform

print("="*70)
print("AZURE SPEECH SDK SYSTEM DIAGNOSTICS")
print("="*70)
print()

# System Information
print("📊 SYSTEM INFORMATION")
print("-" * 70)
print(f"Python Version: {sys.version}")
print(f"Python Executable: {sys.executable}")
print(f"Platform: {platform.platform()}")
print(f"Architecture: {platform.machine()}")
print(f"OS: {platform.system()} {platform.release()}")
print()

# Check OS Release
print("🐧 OPERATING SYSTEM DETAILS")
print("-" * 70)
try:
    with open('/etc/os-release', 'r') as f:
        print(f.read())
except FileNotFoundError:
    print("⚠️ /etc/os-release not found")
print()

# Check SSL Libraries
print("🔐 SSL/TLS LIBRARIES")
print("-" * 70)
try:
    result = subprocess.run(["ldconfig", "-p"], capture_output=True, text=True)
    ssl_libs = [line for line in result.stdout.split('\n') if 'libssl' in line.lower()]
    if ssl_libs:
        print("✅ Found SSL libraries:")
        for lib in ssl_libs:
            print(f"   {lib.strip()}")
    else:
        print("❌ NO SSL LIBRARIES FOUND - This will cause Speech SDK to fail!")
except Exception as e:
    print(f"⚠️ Could not run ldconfig: {e}")
print()

# Check ALSA Libraries
print("🔊 ALSA (Audio) LIBRARIES")
print("-" * 70)
try:
    result = subprocess.run(["ldconfig", "-p"], capture_output=True, text=True)
    alsa_libs = [line for line in result.stdout.split('\n') if 'libasound' in line.lower()]
    if alsa_libs:
        print("✅ Found ALSA libraries:")
        for lib in alsa_libs:
            print(f"   {lib.strip()}")
    else:
        print("⚠️ No ALSA libraries found - Audio processing may fail")
except Exception as e:
    print(f"⚠️ Could not check ALSA: {e}")
print()

# Check specific library files
print("📁 CHECKING SPECIFIC LIBRARY FILES")
print("-" * 70)
lib_paths = [
    "/usr/lib/x86_64-linux-gnu/libssl.so.1.1",
    "/lib/x86_64-linux-gnu/libssl.so.1.1",
    "/usr/lib/libssl.so.1.1",
    "/usr/lib/x86_64-linux-gnu/libasound.so.2",
    "/lib/x86_64-linux-gnu/libasound.so.2",
]

for lib_path in lib_paths:
    if os.path.exists(lib_path):
        print(f"✅ {lib_path}")
    else:
        print(f"❌ {lib_path} NOT FOUND")
print()

# Check LD_LIBRARY_PATH
print("📚 LIBRARY PATH CONFIGURATION")
print("-" * 70)
ld_path = os.environ.get('LD_LIBRARY_PATH', '')
if ld_path:
    print(f"LD_LIBRARY_PATH is set:")
    for path in ld_path.split(':'):
        print(f"   {path}")
else:
    print("⚠️ LD_LIBRARY_PATH is not set (may use defaults)")
print()

# Check Python SSL module
print("🐍 PYTHON SSL MODULE")
print("-" * 70)
try:
    import ssl
    print("✅ Python SSL module loaded successfully")
    print(f"   OpenSSL version: {ssl.OPENSSL_VERSION}")
    print(f"   OpenSSL version info: {ssl.OPENSSL_VERSION_INFO}")
except Exception as e:
    print(f"❌ Python SSL module error: {e}")
print()

# Check Azure Speech SDK Installation
print("🎤 AZURE SPEECH SDK")
print("-" * 70)
try:
    import azure.cognitiveservices.speech as speechsdk
    print("✅ Azure Speech SDK imported successfully")
    if hasattr(speechsdk, '__version__'):
        print(f"   SDK version: {speechsdk.__version__}")
    else:
        print("   SDK version: Unknown (no __version__ attribute)")
    
    # Try to get SDK build info
    try:
        print(f"   SDK module path: {speechsdk.__file__}")
    except:
        pass
        
except Exception as e:
    print(f"❌ CRITICAL: Failed to import Azure Speech SDK")
    print(f"   Error type: {type(e).__name__}")
    print(f"   Error message: {str(e)}")
    import traceback
    traceback.print_exc()
    print()
    print("⚠️ The service will likely fail to start!")
print()

# Environment Variables Check
print("🔑 ENVIRONMENT VARIABLES")
print("-" * 70)
important_vars = [
    "AZURE_APP_CONFIG_CONNECTION_STRING",
    "PYTHONUNBUFFERED",
    "FLASK_ENV",
]

for var in important_vars:
    value = os.environ.get(var, "NOT SET")
    if "CONNECTION" in var or "KEY" in var or "SECRET" in var:
        # Mask sensitive values
        if value != "NOT SET":
            print(f"✅ {var}: {'*' * 10}{value[-4:] if len(value) > 4 else '****'}")
        else:
            print(f"⚠️ {var}: {value}")
    else:
        print(f"   {var}: {value}")
print()

# Summary
print("="*70)
print("DIAGNOSTICS SUMMARY")
print("="*70)

issues = []
if not ssl_libs:
    issues.append("❌ SSL libraries not found")
if not alsa_libs:
    issues.append("⚠️ ALSA libraries not found")

if issues:
    print("⚠️ POTENTIAL ISSUES DETECTED:")
    for issue in issues:
        print(f"   {issue}")
    print()
    print("Recommended Actions:")
    print("   1. Ensure libssl1.1 is installed (apt-get install libssl1.1)")
    print("   2. Ensure libasound2 is installed (apt-get install libasound2)")
    print("   3. Run 'ldconfig' after installing libraries")
else:
    print("✅ All critical dependencies appear to be available")

print()
print("="*70)
print()
