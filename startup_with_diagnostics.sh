#!/bin/bash
# Startup wrapper script with diagnostics

echo "=========================================================================="
echo "AZURE SPEECH SERVICE - STARTUP DIAGNOSTICS"
echo "=========================================================================="
echo ""

# Run system diagnostics
python3 /app/diagnose_system.py

echo ""
echo "=========================================================================="
echo "STARTING PYTHON SPEECH SERVICE"
echo "=========================================================================="
echo ""

# Start the actual service
exec python3 start.py --mode websocket
