"""
HTTP/Flask Speech Transcription Client
Provides REST API endpoints for speech recognition using Azure Speech SDK.
"""

import os
import time
import base64
import logging
import threading
import json

logger = logging.getLogger(__name__)

# Session storage
active_sessions = {}


class SpeechRecognitionSession:
    """Manages a single speech recognition session."""

    def __init__(self, session_id, speech_key, speech_endpoint):
        self.session_id = session_id
        self.speech_key = speech_key
        self.speech_endpoint = speech_endpoint
        self.results = []
        self.is_active = False
        self.recognizer = None
        self.push_stream = None
        self.audio_config = None
        self._lock = threading.Lock()

    def start(self):
        """Start the speech recognition session."""
        try:
            import azure.cognitiveservices.speech as speechsdk

            # Create push stream for audio input
            self.push_stream = speechsdk.audio.PushAudioInputStream()
            self.audio_config = speechsdk.audio.AudioConfig(stream=self.push_stream)

            # Configure speech recognition
            speech_config = speechsdk.SpeechConfig(
                subscription=self.speech_key,
                endpoint=self.speech_endpoint,
            )
            speech_config.speech_recognition_language = "en-US"

            # Create recognizer
            self.recognizer = speechsdk.SpeechRecognizer(
                speech_config=speech_config,
                audio_config=self.audio_config,
            )

            # Register callbacks
            self.recognizer.recognizing.connect(self._on_recognizing)
            self.recognizer.recognized.connect(self._on_recognized)
            self.recognizer.canceled.connect(self._on_canceled)
            self.recognizer.session_stopped.connect(self._on_session_stopped)

            # Start continuous recognition
            self.recognizer.start_continuous_recognition()
            self.is_active = True
            logger.info("Session %s: Speech recognition started", self.session_id)

        except ImportError:
            logger.error("azure-cognitiveservices-speech not installed")
            raise RuntimeError("Azure Speech SDK not available")
        except Exception as e:
            logger.error("Session %s: Failed to start: %s", self.session_id, e)
            raise

    def send_audio(self, audio_data_base64):
        """Send audio chunk to the recognizer."""
        if not self.is_active or not self.push_stream:
            return

        try:
            audio_bytes = base64.b64decode(audio_data_base64)
            self.push_stream.write(audio_bytes)
        except Exception as e:
            logger.error("Session %s: Audio send error: %s", self.session_id, e)

    def get_results(self, clear=False):
        """Get accumulated results."""
        with self._lock:
            results = list(self.results)
            if clear:
                self.results.clear()
        return results

    def stop(self):
        """Stop the speech recognition session."""
        self.is_active = False
        try:
            if self.push_stream:
                self.push_stream.close()
            if self.recognizer:
                self.recognizer.stop_continuous_recognition()
        except Exception as e:
            logger.warning("Session %s: Stop error: %s", self.session_id, e)
        logger.info("Session %s: Session stopped", self.session_id)

    def _on_recognizing(self, evt):
        """Handle partial recognition results."""
        with self._lock:
            self.results.append({
                "type": "partial",
                "text": evt.result.text,
                "offset": evt.result.offset,
                "duration": evt.result.duration,
                "timestamp": time.time(),
            })

    def _on_recognized(self, evt):
        """Handle final recognition results."""
        with self._lock:
            self.results.append({
                "type": "final",
                "text": evt.result.text,
                "offset": evt.result.offset,
                "duration": evt.result.duration,
                "timestamp": time.time(),
            })
        logger.info("Session %s: Recognized: %s", self.session_id, evt.result.text)

    def _on_canceled(self, evt):
        """Handle recognition cancellation."""
        logger.warning("Session %s: Canceled: %s", self.session_id, evt.cancellation_details)

    def _on_session_stopped(self, evt):
        """Handle session stopped event."""
        self.is_active = False
        logger.info("Session %s: Session stopped event", self.session_id)


def create_flask_app():
    """Create and configure the Flask application."""
    try:
        from flask import Flask, request, jsonify
        from flask_cors import CORS
    except ImportError:
        logger.error("Flask not installed. Run: pip install flask flask-cors")
        raise

    app = Flask(__name__)
    CORS(app)

    @app.route("/health", methods=["GET"])
    def health_check():
        return jsonify({
            "status": "healthy",
            "service": "PythonSpeechService",
            "mode": "http",
            "active_sessions": len(active_sessions),
        })

    @app.route("/api/speech/start", methods=["POST"])
    def start_session():
        data = request.get_json()
        session_id = data.get("session_id")
        speech_key = data.get("speech_key")
        speech_endpoint = data.get("speech_endpoint")

        if not all([session_id, speech_key, speech_endpoint]):
            return jsonify({"error": "Missing required fields"}), 400

        if session_id in active_sessions:
            return jsonify({"error": "Session already exists"}), 409

        try:
            session = SpeechRecognitionSession(session_id, speech_key, speech_endpoint)
            session.start()
            active_sessions[session_id] = session
            return jsonify({"status": "started", "session_id": session_id})
        except Exception as e:
            return jsonify({"error": str(e)}), 500

    @app.route("/api/speech/audio", methods=["POST"])
    def send_audio():
        data = request.get_json()
        session_id = data.get("session_id")
        audio_data = data.get("audio_data")

        if not session_id or not audio_data:
            return jsonify({"error": "Missing session_id or audio_data"}), 400

        session = active_sessions.get(session_id)
        if not session:
            return jsonify({"error": "Session not found"}), 404

        session.send_audio(audio_data)
        return jsonify({"status": "received"})

    @app.route("/api/speech/results/<session_id>", methods=["GET"])
    def get_results(session_id):
        session = active_sessions.get(session_id)
        if not session:
            return jsonify({"error": "Session not found"}), 404

        clear = request.args.get("clear", "false").lower() == "true"
        results = session.get_results(clear=clear)
        return jsonify({"session_id": session_id, "results": results})

    @app.route("/api/speech/stop", methods=["POST"])
    def stop_session():
        data = request.get_json()
        session_id = data.get("session_id")

        session = active_sessions.pop(session_id, None)
        if not session:
            return jsonify({"error": "Session not found"}), 404

        session.stop()
        return jsonify({"status": "stopped", "session_id": session_id})

    return app
