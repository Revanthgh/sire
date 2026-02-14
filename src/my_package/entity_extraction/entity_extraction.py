"""
Entity Extraction Service
Extracts entities from user input using OpenAI, SpaCy, and Duckling.
"""

import os
import time
import logging
import json

logger = logging.getLogger(__name__)


class EntityExtractionInput:
    """Input model for entity extraction."""

    def __init__(
        self,
        user_input="",
        x_session_id="",
        x_correlation_id="",
        x_tenant_id="",
        x_device_id="",
        x_user_id="",
        x_device_mac_address="",
        x_connected_facility=False,
    ):
        self.user_input = user_input
        self.x_session_id = x_session_id
        self.x_correlation_id = x_correlation_id
        self.x_tenant_id = x_tenant_id
        self.x_device_id = x_device_id
        self.x_user_id = x_user_id
        self.x_device_mac_address = x_device_mac_address
        self.x_connected_facility = x_connected_facility


class EntityExtractionResult:
    """Result model for entity extraction."""

    def __init__(self):
        self.status = "SUCCESS"
        self.intent = None
        self.entities = {}
        self.response_time_ms = 0.0
        self.spacy_processing_time_ms = 0.0
        self.spacy_attempt_count = 0
        self.cache_processing_time_ms = 0.0
        self.cache_hit = False
        self.attempt_count = 0
        self.openai_processing_time_ms = 0.0

    def to_dict(self):
        return {
            "status": self.status,
            "intent": self.intent,
            "entities": self.entities,
            "response_time_ms": self.response_time_ms,
            "spacy_processing_time_ms": self.spacy_processing_time_ms,
            "spacy_attempt_count": self.spacy_attempt_count,
            "cache_processing_time_ms": self.cache_processing_time_ms,
            "cache_hit": self.cache_hit,
            "attempt_count": self.attempt_count,
            "openai_processing_time_ms": self.openai_processing_time_ms,
        }


class EntityExtractor:
    """Extracts entities using OpenAI, SpaCy, and Duckling."""

    def __init__(self, enable_caching=False):
        self.enable_caching = enable_caching
        self.spacy_extractor = None
        self.cache_service = None
        self.client = None
        self._initialize()

    def _initialize(self):
        """Initialize extraction backends."""
        # Initialize OpenAI client
        try:
            from openai import AzureOpenAI
            from .config_manager import get_config_manager

            config = get_config_manager()
            api_key = config.get_config("SIREOPENAIAPIKEY") or os.environ.get("SIREOPENAIAPIKEY")
            endpoint = config.get_config("AZURE_OPENAI_ENDPOINT") or os.environ.get("AZURE_OPENAI_ENDPOINT")
            api_version = config.get_config("AZURE_OPENAI_API_VERSION") or os.environ.get("AZURE_OPENAI_API_VERSION", "2024-02-15-preview")

            if api_key and endpoint:
                self.client = AzureOpenAI(
                    api_key=api_key,
                    api_version=api_version,
                    azure_endpoint=endpoint,
                )
                logger.info("OpenAI client initialized successfully")
            else:
                logger.warning("OpenAI credentials not configured (SIREOPENAIAPIKEY / AZURE_OPENAI_ENDPOINT)")
        except ImportError:
            logger.warning("openai package not installed. OpenAI entity extraction unavailable.")
        except Exception as e:
            logger.warning("Failed to initialize OpenAI client: %s", e)

        # Initialize SpaCy extractor
        try:
            from my_package.spacy_service.spacy_core import SpacyExtractor
            self.spacy_extractor = SpacyExtractor()
            logger.info("SpaCy extractor initialized")
        except Exception as e:
            logger.warning("SpaCy extractor not available: %s", e)

        # Initialize cache service
        if self.enable_caching:
            try:
                from .cache_service import CacheService
                self.cache_service = CacheService()
                logger.info("Cache service initialized")
            except Exception as e:
                logger.warning("Cache service not available: %s", e)

    def extract_entities(self, input_data, duckling_output=None):
        """
        Extract entities from user input.

        Args:
            input_data: EntityExtractionInput with user text and metadata
            duckling_output: Optional dict from Duckling service

        Returns:
            EntityExtractionResult with extracted entities and metrics
        """
        start_time = time.time()
        result = EntityExtractionResult()
        text = input_data.user_input if isinstance(input_data, EntityExtractionInput) else str(input_data)

        if not text or not text.strip():
            result.status = "ERROR"
            result.response_time_ms = (time.time() - start_time) * 1000
            return result

        # Step 1: Try SpaCy extraction
        spacy_entities = {}
        if self.spacy_extractor:
            spacy_start = time.time()
            try:
                spacy_result = self.spacy_extractor.extract(text)
                result.spacy_attempt_count = 1
                if spacy_result and spacy_result.status == "SUCCESS":
                    for label, entities in spacy_result.entities.items():
                        spacy_entities[label] = [e.text for e in entities]
            except Exception as e:
                logger.warning("SpaCy extraction failed: %s", e)
            result.spacy_processing_time_ms = (time.time() - spacy_start) * 1000

        # Step 2: Check cache if enabled
        if self.cache_service and self.enable_caching:
            cache_start = time.time()
            try:
                cached = self.cache_service.get(text)
                if cached:
                    result.entities = cached.get("entities", {})
                    result.intent = cached.get("intent")
                    result.cache_hit = True
                    result.cache_processing_time_ms = (time.time() - cache_start) * 1000
                    result.response_time_ms = (time.time() - start_time) * 1000
                    return result
            except Exception as e:
                logger.warning("Cache lookup failed: %s", e)
            result.cache_processing_time_ms = (time.time() - cache_start) * 1000

        # Step 3: OpenAI extraction
        openai_entities = {}
        if self.client:
            openai_start = time.time()
            try:
                result.attempt_count += 1
                response = self.client.chat.completions.create(
                    model=os.environ.get("AZURE_OPENAI_DEPLOYMENT", "gpt-4"),
                    messages=[
                        {
                            "role": "system",
                            "content": (
                                "You are an entity extraction assistant. Extract entities from the user input. "
                                "Return a JSON object with keys: intent (string), entities (object with keys: "
                                "user, group, location, site_or_facility - each an array of strings). "
                                "Only return the JSON, no other text."
                            ),
                        },
                        {"role": "user", "content": text},
                    ],
                    temperature=0.0,
                    max_tokens=500,
                )
                content = response.choices[0].message.content.strip()
                # Parse JSON response
                if content.startswith("```"):
                    content = content.split("```")[1]
                    if content.startswith("json"):
                        content = content[4:]
                parsed = json.loads(content)
                openai_entities = parsed.get("entities", {})
                result.intent = parsed.get("intent")
            except Exception as e:
                logger.warning("OpenAI extraction failed: %s", e)
            result.openai_processing_time_ms = (time.time() - openai_start) * 1000

        # Step 4: Merge results (SpaCy + OpenAI + Duckling)
        merged = {}
        for key in set(list(spacy_entities.keys()) + list(openai_entities.keys())):
            spacy_vals = spacy_entities.get(key, [])
            openai_vals = openai_entities.get(key, [])
            merged[key] = list(set(spacy_vals + openai_vals))

        # Merge Duckling entities
        if duckling_output and duckling_output.get("status") == "success":
            extracted = duckling_output.get("extracted_values", {})
            for key, values in extracted.items():
                if values:
                    merged[key] = [v.get("value", str(v)) if isinstance(v, dict) else str(v) for v in values]

        result.entities = merged
        result.response_time_ms = (time.time() - start_time) * 1000

        # Cache the result
        if self.cache_service and self.enable_caching and not result.cache_hit:
            try:
                self.cache_service.set(text, {"entities": result.entities, "intent": result.intent})
            except Exception:
                pass

        return result
