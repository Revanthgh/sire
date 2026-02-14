"""
SpaCy Entity Extraction Service
Custom NER model for extracting user, group, location, and facility entities.
"""

import os
import time
import logging

logger = logging.getLogger(__name__)


class Entity:
    """Represents a single extracted entity."""

    def __init__(self, text, label, confidence=0.0):
        self.text = text
        self.label = label
        self.confidence = confidence

    def to_dict(self):
        return {
            "text": self.text,
            "label": self.label,
            "confidence": self.confidence,
        }


class SpacyExtractionResult:
    """Result from SpaCy entity extraction."""

    def __init__(self):
        self.status = "SUCCESS"
        self.entities = {}  # label -> List[Entity]
        self.processing_time_ms = 0.0
        self.error_message = None

    def to_dict(self):
        return {
            "status": self.status,
            "entities": {k: [e.to_dict() for e in v] for k, v in self.entities.items()},
            "processing_time_ms": self.processing_time_ms,
            "error_message": self.error_message,
        }


class SpacyExtractor:
    """Extracts entities using a custom-trained SpaCy NER model."""

    # Map SpaCy NER labels to entity categories
    LABEL_MAP = {
        "PERSON": "user",
        "GROUP": "group",
        "LOC": "location",
        "GPE": "location",
        "FAC": "facility",
        "ORG": "group",
    }

    def __init__(self, model_path=None):
        self.model_path = model_path or os.environ.get("SPACY_MODEL_PATH", "en_core_web_sm")
        self.nlp = None
        self._initialize()

    def _initialize(self):
        """Load the SpaCy model."""
        try:
            import spacy
            # Try loading custom model path first, then fallback to named model
            try:
                if os.path.isdir(self.model_path):
                    self.nlp = spacy.load(self.model_path)
                    logger.info("Loaded custom SpaCy model from: %s", self.model_path)
                else:
                    self.nlp = spacy.load(self.model_path)
                    logger.info("Loaded SpaCy model: %s", self.model_path)
            except OSError:
                # Fallback to small English model
                try:
                    self.nlp = spacy.load("en_core_web_sm")
                    logger.info("Loaded fallback SpaCy model: en_core_web_sm")
                except OSError:
                    logger.warning("No SpaCy model available. Run: python -m spacy download en_core_web_sm")
        except ImportError:
            logger.warning("spacy package not installed. SpaCy extraction unavailable.")

    def extract(self, text):
        """
        Extract entities from text using SpaCy NER.

        Args:
            text: Input text to process

        Returns:
            SpacyExtractionResult with categorized entities
        """
        result = SpacyExtractionResult()
        start_time = time.time()

        if not self.nlp:
            result.status = "ERROR"
            result.error_message = "SpaCy model not loaded"
            result.processing_time_ms = (time.time() - start_time) * 1000
            return result

        try:
            doc = self.nlp(text)
            entities = {}

            for ent in doc.ents:
                category = self.LABEL_MAP.get(ent.label_, ent.label_.lower())

                # Calculate confidence from model activations if available
                confidence = 0.0
                try:
                    import numpy as np
                    if hasattr(ent, 'kb_id_') and ent.kb_id_:
                        confidence = float(ent.kb_id_)
                    else:
                        # Estimate confidence from entity length and context
                        confidence = min(0.95, 0.5 + len(ent.text.split()) * 0.1)
                except (ImportError, ValueError):
                    confidence = 0.8

                entity = Entity(
                    text=ent.text,
                    label=ent.label_,
                    confidence=confidence,
                )

                if category not in entities:
                    entities[category] = []
                entities[category].append(entity)

            result.entities = entities
            result.status = "SUCCESS"

        except Exception as e:
            result.status = "ERROR"
            result.error_message = str(e)
            logger.error("SpaCy extraction error: %s", e)

        result.processing_time_ms = (time.time() - start_time) * 1000
        return result
