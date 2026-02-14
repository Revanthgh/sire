"""
Intent NER Processor (POC2)
Uses Azure AI Search for intent detection with vector similarity.
"""

import os
import time
import logging
import json

logger = logging.getLogger(__name__)


class EntityDetails:
    """Details of extracted entities."""

    def __init__(self):
        self.user = []
        self.group = []
        self.location = []
        self.site_or_facility = []

    def to_dict(self):
        return {
            "user": self.user,
            "group": self.group,
            "location": self.location,
            "site_or_facility": self.site_or_facility,
        }


class IntentNERResult:
    """Result from intent and NER processing."""

    def __init__(self):
        self.status = "SUCCESS"
        self.intent = None
        self.entity = None
        self.modifiers = None
        self.slots = None
        self.entity_details = None
        self.response_time_ms = 0.0
        self.similarity_score = None
        self.error_code = None
        self.error_desc = None

    def to_dict(self):
        return {
            "status": self.status,
            "intent": self.intent,
            "entity": self.entity,
            "modifiers": self.modifiers,
            "slots": self.slots,
            "entity_details": self.entity_details.to_dict() if self.entity_details else None,
            "response_time_ms": self.response_time_ms,
            "similarity_score": self.similarity_score,
            "error_code": self.error_code,
            "error_desc": self.error_desc,
        }


class IntentNERProcessor:
    """Processes user input for intent detection and entity extraction."""

    def __init__(self):
        self.search_client = None
        self.embedding_client = None
        self.entity_extractor = None
        self.slot_mapper = None
        self.duckling_client = None
        self._initialize()

    def _initialize(self):
        """Initialize all processing components."""
        from .config import IntentNERConfig

        # Initialize Azure Search client
        try:
            from azure.search.documents import SearchClient
            from azure.core.credentials import AzureKeyCredential

            if IntentNERConfig.SEARCH_ENDPOINT and IntentNERConfig.SEARCH_API_KEY:
                self.search_client = SearchClient(
                    endpoint=IntentNERConfig.SEARCH_ENDPOINT,
                    index_name=IntentNERConfig.SEARCH_INDEX_NAME,
                    credential=AzureKeyCredential(IntentNERConfig.SEARCH_API_KEY),
                )
                logger.info("Azure Search client initialized")
        except ImportError:
            logger.warning("azure-search-documents not installed")
        except Exception as e:
            logger.warning("Failed to initialize search client: %s", e)

        # Initialize embedding client
        try:
            from openai import AzureOpenAI

            if IntentNERConfig.EMBEDDING_ENDPOINT and IntentNERConfig.EMBEDDING_KEY:
                self.embedding_client = AzureOpenAI(
                    api_key=IntentNERConfig.EMBEDDING_KEY,
                    api_version=IntentNERConfig.EMBEDDING_VERSION,
                    azure_endpoint=IntentNERConfig.EMBEDDING_ENDPOINT,
                )
                logger.info("Embedding client initialized")
        except ImportError:
            logger.warning("openai package not installed for embeddings")
        except Exception as e:
            logger.warning("Failed to initialize embedding client: %s", e)

        # Initialize entity extractor
        try:
            from my_package.entity_extraction.entity_extraction import EntityExtractor
            self.entity_extractor = EntityExtractor(enable_caching=True)
        except Exception as e:
            logger.warning("Entity extractor not available: %s", e)

        # Initialize slot mapper
        try:
            from my_package.slot_mapping.slotmapping_client_enhanced import SlotMappingClientEnhanced
            self.slot_mapper = SlotMappingClientEnhanced()
        except Exception as e:
            logger.warning("Slot mapper not available: %s", e)

        # Initialize Duckling client
        try:
            from my_package.duckling_service.duckling_client import get_duckling_client
            self.duckling_client = get_duckling_client()
        except Exception as e:
            logger.warning("Duckling client not available: %s", e)

    def _get_embedding(self, text):
        """Get embedding vector for text."""
        from .config import IntentNERConfig

        if not self.embedding_client:
            return None
        try:
            response = self.embedding_client.embeddings.create(
                input=text,
                model=IntentNERConfig.EMBEDDING_DEPLOYMENT,
            )
            return response.data[0].embedding
        except Exception as e:
            logger.warning("Embedding generation failed: %s", e)
            return None

    def _search_intent(self, query, embedding=None):
        """Search for matching intent using vector similarity."""
        if not self.search_client:
            return None, None

        try:
            search_params = {"search_text": query, "top": 1}

            if embedding:
                from azure.search.documents.models import VectorizedQuery
                search_params["vector_queries"] = [
                    VectorizedQuery(
                        vector=embedding,
                        k_nearest_neighbors=5,
                        fields="embedding",
                    )
                ]

            results = self.search_client.search(**search_params)
            for result in results:
                intent = result.get("intent_name", result.get("condensed_intent_name"))
                score = result.get("@search.score", 0.0)
                return intent, score

        except Exception as e:
            logger.warning("Intent search failed: %s", e)

        return None, None

    def process(self, **kwargs):
        """Synchronous wrapper for process_async."""
        import asyncio
        try:
            loop = asyncio.get_event_loop()
            if loop.is_running():
                return self._process_sync(**kwargs)
            return loop.run_until_complete(self.process_async(**kwargs))
        except RuntimeError:
            return self._process_sync(**kwargs)

    def _process_sync(self, **kwargs):
        """Synchronous processing."""
        start_time = time.time()
        result = IntentNERResult()

        user_input = kwargs.get("user_input", "")
        session_id = kwargs.get("x_session_id", "")

        if not user_input:
            result.status = "ERROR"
            result.error_code = "EMPTY_INPUT"
            result.error_desc = "User input is empty"
            result.response_time_ms = (time.time() - start_time) * 1000
            return result

        try:
            # Step 1: Get intent via search
            embedding = self._get_embedding(user_input)
            intent, score = self._search_intent(user_input, embedding)
            result.intent = intent
            result.similarity_score = score

            # Step 2: Extract entities
            if self.entity_extractor:
                from my_package.entity_extraction.entity_extraction import EntityExtractionInput
                input_data = EntityExtractionInput(
                    user_input=user_input,
                    x_session_id=session_id,
                    **{k: v for k, v in kwargs.items() if k.startswith("x_") and k != "x_session_id"},
                )

                # Get Duckling entities first
                duckling_output = None
                if self.duckling_client:
                    duckling_result = self.duckling_client.extract_entities(user_input)
                    if duckling_result.success:
                        duckling_output = duckling_result.to_dict()

                entity_result = self.entity_extractor.extract_entities(input_data, duckling_output)
                result.entity = entity_result.entities

                # Build entity details
                details = EntityDetails()
                details.user = entity_result.entities.get("user", [])
                details.group = entity_result.entities.get("group", [])
                details.location = entity_result.entities.get("location", [])
                details.site_or_facility = entity_result.entities.get("facility", []) or entity_result.entities.get("site_or_facility", [])
                result.entity_details = details

            # Step 3: Map slots
            if self.slot_mapper and result.intent and result.entity:
                slot_result = self.slot_mapper.process_slot_mapping(
                    user_input=user_input,
                    intent_name=result.intent,
                    entity_name=result.entity or {},
                    x_session_id=session_id,
                )
                if slot_result.get("status") == "SUCCESS":
                    result.slots = slot_result.get("entities", {}).get("slots", [])

        except Exception as e:
            result.status = "ERROR"
            result.error_code = "PROCESSING_ERROR"
            result.error_desc = str(e)
            logger.error("IntentNER processing error: %s", e)

        result.response_time_ms = (time.time() - start_time) * 1000
        return result

    async def process_async(self, **kwargs):
        """Async processing of user input."""
        return self._process_sync(**kwargs)
