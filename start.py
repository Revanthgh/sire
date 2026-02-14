"""
Quick startup script for Python Speech Service
Starts the integrated Speech Recognition + Entity Extraction service
Usage: python start.py
"""

import sys
import os
try:
    from dotenv import load_dotenv
except ImportError:
    # Minimal fallback if python-dotenv is not installed
    def load_dotenv(dotenv_path=None, **kwargs):
        """Minimal dotenv fallback - reads .env file and sets environment variables."""
        path = dotenv_path or os.path.join(os.getcwd(), '.env')
        if not os.path.exists(path):
            return False
        with open(path) as f:
            for line in f:
                line = line.strip()
                if not line or line.startswith('#') or '=' not in line:
                    continue
                key, _, value = line.partition('=')
                key = key.strip()
                value = value.strip().strip('"').strip("'")
                os.environ.setdefault(key, value)
        return True

# Load .env file and map environment variables
env_path = os.path.join(os.path.dirname(__file__), '.env')
if os.path.exists(env_path):
    load_dotenv(env_path)
    print(f"✅ Loaded environment variables from .env")
    
    # Map environment variables from .env to what the code expects
    if os.getenv('AZURE_OPENAI_API_KEY'):
        os.environ['SIREOPENAIAPIKEY'] = os.getenv('AZURE_OPENAI_API_KEY')
    if os.getenv('AZURE_OPENAI_ENDPOINT'):
        os.environ['AZURE_OPENAI_ENDPOINT'] = os.getenv('AZURE_OPENAI_ENDPOINT')
        print(f"✅ Set AZURE_OPENAI_ENDPOINT: {os.environ['AZURE_OPENAI_ENDPOINT']}")
    if os.getenv('AZURE_OPENAI_API_BASE'):
        os.environ['AZURE_OPENAI_API_BASE'] = os.getenv('AZURE_OPENAI_API_BASE')
        print(f"✅ Set AZURE_OPENAI_API_BASE: {os.environ['AZURE_OPENAI_API_BASE']}")
    if os.getenv('AZURE_OPENAI_API_VERSION'):
        os.environ['AZURE_OPENAI_API_VERSION'] = os.getenv('AZURE_OPENAI_API_VERSION')
    if os.getenv('SIRE_WEB_APP_USER_NAME'):
        os.environ['SIRE_WEB_APP_USER_NAME'] = os.getenv('SIRE_WEB_APP_USER_NAME')
    if os.getenv('SIRE_WEB_APP_USER_PASSWORD'):
        os.environ['SIRE_WEB_APP_USER_PASSWORD'] = os.getenv('SIRE_WEB_APP_USER_PASSWORD')
    if os.getenv('SIRE_SIGNALR_SERVER'):
        os.environ['SIRE_SIGNALR_SERVER'] = os.getenv('SIRE_SIGNALR_SERVER')
        print(f"✅ Set SIRE_SIGNALR_SERVER: {os.environ['SIRE_SIGNALR_SERVER']}")
    if os.getenv('AZURE_SPEECH_KEY'):
        os.environ['AZURE_SPEECH_KEY'] = os.getenv('AZURE_SPEECH_KEY')
    if os.getenv('AZURE_SPEECH_REGION'):
        os.environ['AZURE_SPEECH_REGION'] = os.getenv('AZURE_SPEECH_REGION')
else:
    print(f"⚠️ No .env file found at {env_path}")

print(f"[DEBUG MARKER] Running start.py from: {__file__}")
print(f"[DEBUG MARKER] CWD: {os.getcwd()}")
print(f"[DEBUG MARKER] sys.path: {sys.path}")
print(f"[DEBUG MARKER] Unique marker: 20260111-voice-ai-sire-startpy")

# Add src to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'src'))

from main import main

if __name__ == "__main__":
    main()
