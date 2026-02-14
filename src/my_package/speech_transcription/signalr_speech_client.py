"""
WebSocket/SignalR Speech Client
Connects to VoiceHub via SignalR for real-time speech recognition.
"""

import os
import time
import base64
import logging
import threading

logger = logging.getLogger(__name__)


class SpeechRecognitionSession:
    """Manages a single speech recognition session via SignalR."""

    def __init__(self, session_id, speech_key, speech_region):
        self.session_id = session_id
        self.speech_key = speech_key
        self.speech_region = speech_region
        self.is_active = False
        self.recognizer = None
        self.push_stream = None
        self._lock = threading.Lock()

    def start(self):
        """Start Azure Speech recognition."""
        try:
            import azure.cognitiveservices.speech as speechsdk

            self.push_stream = speechsdk.audio.PushAudioInputStream()
            audio_config = speechsdk.audio.AudioConfig(stream=self.push_stream)

            speech_config = speechsdk.SpeechConfig(
                subscription=self.speech_key,
                region=self.speech_region,
            )
            speech_config.speech_recognition_language = "en-US"

            self.recognizer = speechsdk.SpeechRecognizer(
                speech_config=speech_config,
                audio_config=audio_config,
            )

            self.is_active = True
            logger.info("Session %s: Speech recognizer created", self.session_id)
            return True

        except ImportError:
            logger.error("Azure Speech SDK not installed")
            return False
        except Exception as e:
            logger.error("Session %s: Start failed: %s", self.session_id, e)
            return False

    def send_audio(self, audio_data_base64):
        """Send audio chunk to recognizer."""
        if not self.is_active or not self.push_stream:
            return
        try:
            audio_bytes = base64.b64decode(audio_data_base64)
            self.push_stream.write(audio_bytes)
        except Exception as e:
            logger.error("Session %s: Audio error: %s", self.session_id, e)

    def stop(self):
        """Stop the session."""
        self.is_active = False
        if self.push_stream:
            try:
                self.push_stream.close()
            except Exception:
                pass
        if self.recognizer:
            try:
                self.recognizer.stop_continuous_recognition()
            except Exception:
                pass
        logger.info("Session %s: Stopped", self.session_id)


class SignalRSpeechClient:
    """SignalR client for VoiceHub real-time speech recognition."""

    def __init__(self, hub_url, speech_key, speech_region):
        self.hub_url = hub_url
        self.speech_key = speech_key
        self.speech_region = speech_region
        self.connection = None
        self.active_sessions = {}
        self._entity_extractor = None
        self._duckling_client = None
        self._intent_processor = None

    def _initialize_nlu(self):
        """Initialize NLU components."""
        try:
            from my_package.entity_extraction.entity_extraction import EntityExtractor
            self._entity_extractor = EntityExtractor(enable_caching=True)
            logger.info("Entity extractor initialized")
        except Exception as e:
            logger.warning("Entity extractor not available: %s", e)

        try:
            from my_package.duckling_service.duckling_client import get_duckling_client
            self._duckling_client = get_duckling_client()
            logger.info("Duckling client initialized")
        except Exception as e:
            logger.warning("Duckling client not available: %s", e)

        try:
            from my_package.intent_ner_poc2 import IntentNERProcessor
            self._intent_processor = IntentNERProcessor()
            logger.info("Intent NER processor initialized")
        except Exception as e:
            logger.warning("Intent NER processor not available: %s", e)

    def start(self):
        """Connect to SignalR hub and start listening."""
        try:
            from signalrcore.hub_connection_builder import HubConnectionBuilder

            self._initialize_nlu()

            self.connection = (
                HubConnectionBuilder()
                .with_url(self.hub_url)
                .with_automatic_reconnect({
                    "type": "raw",
                    "keep_alive_interval": 10,
                    "reconnect_interval": 5,
                    "max_attempts": 5,
                })
                .build()
            )

            # Register event handlers
            self.connection.on("PythonStartSession", self._handle_start_session)
            self.connection.on("PythonSendAudio", self._handle_send_audio)
            self.connection.on("PythonStopSession", self._handle_stop_session)
            self.connection.on_open(self._on_connected)
            self.connection.on_close(self._on_disconnected)

            logger.info("Connecting to SignalR hub: %s", self.hub_url)
            self.connection.start()

            # Register as Python client
            self.connection.send("RegisterPythonClient", [])
            logger.info("Registered as Python client")

            # Keep alive
            import signal
            signal.signal(signal.SIGINT, self._shutdown)
            signal.signal(signal.SIGTERM, self._shutdown)

            # Block main thread
            try:
                while True:
                    time.sleep(1)
            except KeyboardInterrupt:
                self._shutdown()

        except ImportError:
            logger.error("signalrcore not installed. Run: pip install signalrcore")
            raise
        except Exception as e:
            logger.error("SignalR connection failed: %s", e)
            raise

    def _on_connected(self):
        """Handle connection opened."""
        logger.info("Connected to SignalR hub")

    def _on_disconnected(self):
        """Handle connection closed."""
        logger.warning("Disconnected from SignalR hub")

    def _handle_start_session(self, args):
        """Handle PythonStartSession event."""
        try:
            session_id = args[0] if args else None
            if not session_id:
                logger.error("No session_id in PythonStartSession")
                return

            session = SpeechRecognitionSession(
                session_id=session_id,
                speech_key=self.speech_key,
                speech_region=self.speech_region,
            )

            if session.start():
                # Set up recognition callbacks
                self._setup_callbacks(session)
                session.recognizer.start_continuous_recognition()
                self.active_sessions[session_id] = session
                logger.info("Started session: %s", session_id)
            else:
                logger.error("Failed to start session: %s", session_id)

        except Exception as e:
            logger.error("Start session error: %s", e)

    def _setup_callbacks(self, session):
        """Set up speech recognition callbacks for a session."""

        def on_recognizing(evt):
            self._send_partial_result(session.session_id, evt.result.text)

        def on_recognized(evt):
            if evt.result.text:
                self._send_final_result(session.session_id, evt.result.text)

        session.recognizer.recognizing.connect(on_recognizing)
        session.recognizer.recognized.connect(on_recognized)

    def _send_partial_result(self, session_id, text):
        """Send partial transcription result back to hub."""
        try:
            self.connection.send("PythonPartialResult", [session_id, text])
        except Exception as e:
            logger.error("Send partial result error: %s", e)

    def _send_final_result(self, session_id, text):
        """Send final transcription result back to hub with NLU processing."""
        try:
            # Send raw transcription first
            self.connection.send("PythonFinalResult", [session_id, text])

            # Process NLU asynchronously
            if self._intent_processor:
                try:
                    nlu_result = self._intent_processor.process(
                        user_input=text,
                        x_session_id=session_id,
                    )
                    if nlu_result.status == "SUCCESS":
                        self.connection.send("PythonNLUResult", [
                            session_id,
                            {
                                "intent": nlu_result.intent,
                                "entities": nlu_result.entity,
                                "slots": nlu_result.slots,
                                "similarity_score": nlu_result.similarity_score,
                            },
                        ])
                except Exception as e:
                    logger.warning("NLU processing error: %s", e)

        except Exception as e:
            logger.error("Send final result error: %s", e)

    def _handle_send_audio(self, args):
        """Handle PythonSendAudio event."""
        try:
            session_id = args[0] if len(args) > 0 else None
            audio_data = args[1] if len(args) > 1 else None

            if session_id and audio_data:
                session = self.active_sessions.get(session_id)
                if session:
                    session.send_audio(audio_data)
        except Exception as e:
            logger.error("Send audio error: %s", e)

    def _handle_stop_session(self, args):
        """Handle PythonStopSession event."""
        try:
            session_id = args[0] if args else None
            session = self.active_sessions.pop(session_id, None)
            if session:
                session.stop()
                logger.info("Stopped session: %s", session_id)
        except Exception as e:
            logger.error("Stop session error: %s", e)

    def _shutdown(self, *args):
        """Clean shutdown of all sessions and connection."""
        logger.info("Shutting down...")
        for sid, session in list(self.active_sessions.items()):
            session.stop()
        self.active_sessions.clear()
        if self.connection:
            try:
                self.connection.stop()
            except Exception:
                pass
        logger.info("Shutdown complete")
        raise SystemExit(0)
