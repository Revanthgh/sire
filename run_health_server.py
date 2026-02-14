#!/usr/bin/env python3
"""
Standalone health server runner
Runs only the health check and authentication server without the full speech service
"""

import sys
import os
from dotenv import load_dotenv

# Load .env file
env_path = os.path.join(os.path.dirname(__file__), '.env')
if os.path.exists(env_path):
    load_dotenv(env_path)
    print(f"✅ Loaded environment variables from .env")
    
    # Set required environment variables
    if os.getenv('SIRE_WEB_APP_USER_NAME'):
        os.environ['SIRE_WEB_APP_USER_NAME'] = os.getenv('SIRE_WEB_APP_USER_NAME')
        print(f"✅ Set SIRE_WEB_APP_USER_NAME")
    if os.getenv('SIRE_WEB_APP_USER_PASSWORD'):
        os.environ['SIRE_WEB_APP_USER_PASSWORD'] = os.getenv('SIRE_WEB_APP_USER_PASSWORD')
        print(f"✅ Set SIRE_WEB_APP_USER_PASSWORD")
    if os.getenv('SIRE_SIGNALR_SERVER'):
        os.environ['SIRE_SIGNALR_SERVER'] = os.getenv('SIRE_SIGNALR_SERVER')
        print(f"✅ Set SIRE_SIGNALR_SERVER: {os.environ['SIRE_SIGNALR_SERVER']}")

# Add src to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'src'))

print("🏥 Starting standalone health check server...")

from health_server import app
import uvicorn

if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=5000, log_level="info")
