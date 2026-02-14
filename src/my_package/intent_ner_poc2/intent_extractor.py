"""
Intent Extractor using Azure AI Search with vector similarity.
"""

import os
import time
import logging

logger = logging.getLogger(__name__)


class IntentExtractionResult:
    """Result from intent extraction."""

    def __init__(self):
        self.intent_name = None
        self.condensed_intent_name = None
        self.similarity_score = None
        self.is_correct = None
        self.precision = None
        self.recall = None
        self.f1_score = None
        self.combined_score = None
        self.quality_grade = "unknown"

    def to_dict(self):
        return {
            "intent_name": self.intent_name,
            "condensed_intent_name": self.condensed_intent_name,
            "similarity_score": self.similarity_score,
            "is_correct": self.is_correct,
            "precision": self.precision,
            "recall": self.recall,
            "f1_score": self.f1_score,
            "combined_score": self.combined_score,
            "quality_grade": self.quality_grade,
        }


class IntentExtractor:
    """Extracts intents using Azure AI Search with embeddings."""

    def __init__(self):
        self.search_client = None
        self.embedding_client = None
        self._initialize()

    def _initialize(self):
        from .config import IntentNERConfig

        try:
            from azure.search.documents import SearchClient
            from azure.core.credentials import AzureKeyCredential

            if IntentNERConfig.SEARCH_ENDPOINT and IntentNERConfig.SEARCH_API_KEY:
                self.search_client = SearchClient(
                    endpoint=IntentNERConfig.SEARCH_ENDPOINT,
                    index_name=IntentNERConfig.SEARCH_INDEX_NAME,
                    credential=AzureKeyCredential(IntentNERConfig.SEARCH_API_KEY),
                )
        except ImportError:
            logger.warning("azure-search-documents not installed")
        except Exception as e:
            logger.warning("Failed to init search client: %s", e)

        try:
            from openai import AzureOpenAI

            if IntentNERConfig.EMBEDDING_ENDPOINT and IntentNERConfig.EMBEDDING_KEY:
                self.embedding_client = AzureOpenAI(
                    api_key=IntentNERConfig.EMBEDDING_KEY,
                    api_version=IntentNERConfig.EMBEDDING_VERSION,
                    azure_endpoint=IntentNERConfig.EMBEDDING_ENDPOINT,
                )
        except ImportError:
            pass
        except Exception as e:
            logger.warning("Failed to init embedding client: %s", e)

    async def extract_intent(self, query, session_id=""):
        """Extract intent from query text."""
        result = IntentExtractionResult()

        if not query:
            return result

        try:
            # Get embedding
            embedding = None
            if self.embedding_client:
                from .config import IntentNERConfig
                response = self.embedding_client.embeddings.create(
                    input=query,
                    model=IntentNERConfig.EMBEDDING_DEPLOYMENT,
                )
                embedding = response.data[0].embedding

            # Search for intent
            if self.search_client:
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
                for r in results:
                    result.intent_name = r.get("intent_name")
                    result.condensed_intent_name = r.get("condensed_intent_name")
                    result.similarity_score = r.get("@search.score")
                    break

            # Assign quality grade
            if result.similarity_score is not None:
                if result.similarity_score >= 0.9:
                    result.quality_grade = "excellent"
                elif result.similarity_score >= 0.7:
                    result.quality_grade = "good"
                elif result.similarity_score >= 0.5:
                    result.quality_grade = "fair"
                else:
                    result.quality_grade = "poor"

        except Exception as e:
            logger.error("Intent extraction error: %s", e)

        return result


_extractor_instance = None


def get_intent_extractor():
    """Get singleton IntentExtractor instance."""
    global _extractor_instance
    if _extractor_instance is None:
        _extractor_instance = IntentExtractor()
    return _extractor_instance
