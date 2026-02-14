"""
Configuration for Intent NER POC2 module.
"""

import os


class IntentNERConfig:
    """Configuration for intent and NER processing."""

    ENABLE_METRICS_EVALUATION = os.environ.get("ENABLE_METRICS_EVALUATION", "false").lower() == "true"
    GROUND_TRUTH_FILE = os.environ.get("GROUND_TRUTH_FILE", "ground_truth.json")
    METRICS_OUTPUT_FILE = os.environ.get("METRICS_OUTPUT_FILE", "metrics_output.json")

    # Azure Search settings
    SEARCH_ENDPOINT = os.environ.get("SIRE_SEARCH_ENDPOINT") or os.environ.get("AZURE_SEARCH_ENDPOINT", "")
    SEARCH_API_KEY = os.environ.get("SIRESEARCHAPIKEY") or os.environ.get("AZURE_SEARCH_API_KEY", "")
    SEARCH_INDEX_NAME = os.environ.get("SIRE_SEARCH_INDEX", "sire-intent-index")

    # Embedding settings
    EMBEDDING_ENDPOINT = os.environ.get("SIRE_EMBEDDING_ENDPOINT", "")
    EMBEDDING_KEY = os.environ.get("SIREEMBEDDINGKEY", "")
    EMBEDDING_VERSION = os.environ.get("SIRE_EMBEDDING_VERSION", "2024-02-15-preview")
    EMBEDDING_DEPLOYMENT = os.environ.get("SIRE_EMBEDDING_DEPLOYMENT", "text-embedding-ada-002")
