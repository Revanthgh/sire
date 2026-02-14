"""
Health Check Server
Provides /health endpoint for container health probes.
"""

import os
import logging

logger = logging.getLogger(__name__)

try:
    from fastapi import FastAPI
    from fastapi.responses import JSONResponse

    app = FastAPI(title="Python Speech Service Health")

    @app.get("/health")
    async def health_check():
        return JSONResponse({
            "status": "healthy",
            "service": "PythonSpeechService",
            "version": "1.0.0",
        })

except ImportError:
    # Fallback if FastAPI not available
    logger.warning("FastAPI not installed. Health server not available.")
    app = None

if __name__ == "__main__":
    if app:
        import uvicorn
        port = int(os.environ.get("HEALTH_PORT", "5000"))
        uvicorn.run(app, host="0.0.0.0", port=port)
    else:
        print("FastAPI not installed. Run: pip install fastapi uvicorn")
