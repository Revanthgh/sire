"""
Main entry point for Python Speech Service.
Supports HTTP mode (Flask/Waitress) and WebSocket mode (SignalR).
"""

import os
import sys
import json
import argparse
import logging

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    handlers=[logging.StreamHandler(sys.stdout)],
)
logger = logging.getLogger(__name__)


def load_config():
    """Load Azure Speech credentials from config file or environment variables."""
    config = {
        "speech_key": None,
        "speech_region": None,
        "speech_endpoint": None,
    }

    # Try loading from Azure App Configuration
    try:
        from my_package.entity_extraction.config_manager import get_config_manager
        cfg = get_config_manager()

        config["speech_key"] = cfg.get_config("SIREAZURESPEECHKEY") or cfg.get_config("AZURE_SPEECH_KEY")
        config["speech_region"] = cfg.get_config("AZURE_SPEECH_REGION")
        config["speech_endpoint"] = cfg.get_config("AZURE_SPEECH_ENDPOINT")

        if config["speech_key"]:
            logger.info("Loaded speech config from Azure App Configuration")
    except Exception as e:
        logger.warning("Could not load from Azure App Config: %s", e)

    # Try Backend config file as fallback
    if not config["speech_key"]:
        backend_config_path = os.path.join(os.path.dirname(__file__), "..", "..", "..", "Backend", "appsettings.json")
        if os.path.exists(backend_config_path):
            try:
                with open(backend_config_path) as f:
                    backend_config = json.load(f)
                azure_speech = backend_config.get("AzureSpeech", {})
                config["speech_key"] = azure_speech.get("Key", config["speech_key"])
                config["speech_endpoint"] = azure_speech.get("Endpoint", config["speech_endpoint"])
                config["speech_region"] = azure_speech.get("Region", config["speech_region"])
                if config["speech_key"]:
                    logger.info("Loaded speech config from Backend/appsettings.json")
            except Exception as e:
                logger.warning("Failed to load Backend config: %s", e)

    # Environment variable fallback
    if not config["speech_key"]:
        config["speech_key"] = os.environ.get("SIREAZURESPEECHKEY") or os.environ.get("AZURE_SPEECH_KEY")
        config["speech_region"] = os.environ.get("AZURE_SPEECH_REGION")
        config["speech_endpoint"] = os.environ.get("AZURE_SPEECH_ENDPOINT")
        if config["speech_key"]:
            logger.info("Loaded speech config from environment variables")

    return config


def run_http_mode(port=5000):
    """Start Flask/Waitress HTTP server."""
    logger.info("Starting HTTP mode on port %d", port)

    from my_package.speech_transcription.transcription_client import create_flask_app
    app = create_flask_app()

    try:
        from waitress import serve
        logger.info("Using Waitress production server")
        serve(app, host="0.0.0.0", port=port)
    except ImportError:
        logger.warning("Waitress not installed, using Flask development server")
        app.run(host="0.0.0.0", port=port, debug=False)


def run_websocket_mode(hub_url, config):
    """Start SignalR WebSocket client."""
    logger.info("Starting WebSocket mode, connecting to: %s", hub_url)

    from my_package.speech_transcription.signalr_speech_client import SignalRSpeechClient

    speech_key = config.get("speech_key")
    speech_region = config.get("speech_region")

    if not speech_key:
        logger.error("Speech key not configured. Set AZURE_SPEECH_KEY or SIREAZURESPEECHKEY.")
        sys.exit(1)

    client = SignalRSpeechClient(
        hub_url=hub_url,
        speech_key=speech_key,
        speech_region=speech_region or "eastus",
    )
    client.start()


def main():
    """Main entry point with command line argument parsing."""
    parser = argparse.ArgumentParser(description="Python Speech Service")
    parser.add_argument(
        "--mode",
        choices=["http", "websocket", "ws"],
        default="websocket",
        help="Service mode: http or websocket (default: websocket)",
    )
    parser.add_argument(
        "--hub-url",
        default=os.environ.get("SIRE_SIGNALR_SERVER", "http://localhost:5152/voiceHub"),
        help="SignalR hub URL for WebSocket mode",
    )
    parser.add_argument(
        "--port",
        type=int,
        default=int(os.environ.get("PORT", "5000")),
        help="HTTP server port (default: 5000)",
    )

    args = parser.parse_args()

    logger.info("=" * 60)
    logger.info("Python Speech Service Starting")
    logger.info("Mode: %s", args.mode)
    logger.info("=" * 60)

    # Load configuration
    config = load_config()

    if config["speech_key"]:
        logger.info("Speech key: %s...%s", config["speech_key"][:4], config["speech_key"][-4:])
    else:
        logger.warning("No speech key configured")

    if config["speech_region"]:
        logger.info("Speech region: %s", config["speech_region"])

    # Start appropriate mode
    if args.mode == "http":
        run_http_mode(port=args.port)
    elif args.mode in ("websocket", "ws"):
        run_websocket_mode(hub_url=args.hub_url, config=config)
