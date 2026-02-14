"""
Duckling HTTP Client
Communicates with Facebook Duckling server for temporal/numeric entity extraction.
"""

import time
import logging
import os

logger = logging.getLogger(__name__)

_duckling_client_instance = None

SUPPORTED_DIMENSIONS = [
    "time", "duration", "number", "phone-number",
    "temperature", "volume", "distance",
    "amount-of-money", "email", "url", "ordinal",
]


class DucklingResult:
    """Result from Duckling entity extraction."""

    def __init__(self):
        self.success = False
        self.response_time_ms = 0.0
        self.error_message = None
        self.entities = {}
        self.data = []
        self.extracted_values = {}

    def to_dict(self):
        return {
            "status": "success" if self.success else "error",
            "data": self.data,
            "extracted_values": self.extracted_values,
            "processing_time_ms": self.response_time_ms,
            "error_message": self.error_message,
        }


class DucklingClient:
    """HTTP client for Duckling entity extraction server."""

    def __init__(self, server_url=None):
        self.server_url = server_url or os.environ.get("DUCKLING_URL", "http://localhost:8000")
        logger.info("DucklingClient initialized with server: %s", self.server_url)

    def health_check(self):
        """Check if Duckling server is reachable."""
        try:
            import requests
            response = requests.get(self.server_url, timeout=5)
            return response.status_code == 200
        except Exception as e:
            logger.warning("Duckling health check failed: %s", e)
            return False

    def parse(self, text, dimensions=None, locale="en_US", reference_time=None):
        """
        Parse text with Duckling.

        Args:
            text: Input text to parse
            dimensions: List of entity types to extract
            locale: Language/region code
            reference_time: Reference timestamp for relative dates

        Returns:
            DucklingResult with parsed entities
        """
        return self.extract_entities(text, dimensions, locale, reference_time)

    def extract_entities(self, text, dimensions=None, locale="en_US", reference_time=None):
        """
        Extract entities from text using Duckling server.

        Args:
            text: Input text to parse
            dimensions: List of entity types to extract (default: all supported)
            locale: Language/region code
            reference_time: Reference timestamp for relative dates

        Returns:
            DucklingResult with extracted entities
        """
        result = DucklingResult()
        start_time = time.time()

        if not text or not text.strip():
            result.error_message = "Empty input text"
            result.response_time_ms = (time.time() - start_time) * 1000
            return result

        try:
            import requests

            data = {
                "text": text,
                "locale": locale,
            }
            if dimensions:
                data["dims"] = json.dumps(dimensions)
            if reference_time:
                data["reftime"] = reference_time

            response = requests.post(
                f"{self.server_url}/parse",
                data=data,
                timeout=10,
            )

            if response.status_code == 200:
                raw_data = response.json()
                result.data = raw_data
                result.success = True

                # Organize extracted values by dimension
                extracted = {}
                for entity in raw_data:
                    dim = entity.get("dim", "unknown")
                    value_obj = entity.get("value", {})
                    body = entity.get("body", "")

                    if dim not in extracted:
                        extracted[dim] = []

                    extracted_value = {
                        "value": value_obj.get("value", str(value_obj)),
                        "text": body,
                    }
                    if "grain" in value_obj:
                        extracted_value["grain"] = value_obj["grain"]
                    if "unit" in value_obj:
                        extracted_value["unit"] = value_obj["unit"]

                    extracted[dim].append(extracted_value)

                result.extracted_values = extracted
            else:
                result.error_message = f"Duckling returned status {response.status_code}"

        except ImportError:
            result.error_message = "requests package not installed"
            logger.warning("requests package not available for Duckling client")
        except Exception as e:
            result.error_message = str(e)
            logger.warning("Duckling extraction failed: %s", e)

        result.response_time_ms = (time.time() - start_time) * 1000
        return result


def get_duckling_client(server_url=None):
    """Get singleton DucklingClient instance."""
    global _duckling_client_instance
    if _duckling_client_instance is None:
        _duckling_client_instance = DucklingClient(server_url)
    return _duckling_client_instance


# Need json for dims serialization
import json
