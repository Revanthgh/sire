"""
Configuration Manager for Azure App Configuration
Loads config via SDK if available, otherwise falls back to raw HTTP REST API.
"""

import os
import logging
import json
import hmac
import hashlib
import base64
from datetime import datetime, timezone
from urllib.request import Request, urlopen
from urllib.parse import quote, urlparse

logger = logging.getLogger(__name__)

_config_manager_instance = None


def _parse_connection_string(connection_string):
    parts = {}
    for segment in connection_string.split(";"):
        if "=" in segment:
            key, _, _ = segment.partition("=")
            parts[key.strip()] = segment[len(key) + 1:]
    return parts


def _fetch_configs_raw(connection_string, label=None):
    """Fetch configs from Azure App Config REST API without the SDK."""
    parts = _parse_connection_string(connection_string)
    endpoint = parts.get("Endpoint", "").rstrip("/")
    cred_id = parts.get("Id", "")
    secret = parts.get("Secret", "")
    if not all([endpoint, cred_id, secret]):
        raise ValueError("Invalid connection string")

    path = "/kv"
    query = "?api-version=1.0"
    if label:
        query += f"&label={quote(label)}"
    full_path = path + query
    url = endpoint + full_path

    utc_now = datetime.now(timezone.utc).strftime("%a, %d %b %Y %H:%M:%S GMT")
    content_hash = base64.b64encode(hashlib.sha256(b"").digest()).decode()
    host = urlparse(endpoint).netloc

    string_to_sign = f"GET\n{full_path}\n{utc_now};{host};{content_hash}"
    sig = base64.b64encode(
        hmac.new(base64.b64decode(secret), string_to_sign.encode(), hashlib.sha256).digest()
    ).decode()

    headers = {
        "x-ms-date": utc_now,
        "x-ms-content-sha256": content_hash,
        "Authorization": f"HMAC-SHA256 Credential={cred_id}&SignedHeaders=x-ms-date;host;x-ms-content-sha256&Signature={sig}",
        "Host": host,
        "Accept": "application/vnd.microsoft.appconfig.kvset+json",
    }

    req = Request(url, method="GET", headers=headers)
    resp = urlopen(req, timeout=15)
    data = json.loads(resp.read().decode())
    return {item["key"]: item.get("value", "") for item in data.get("items", []) if item.get("key")}


class ConfigManager:
    def __init__(self):
        self.azure_client = None
        self.azure_app_config_enabled = False
        self.app_config_label = os.environ.get("AZURE_APP_CONFIG_LABEL", "local")
        self._config_cache = {}
        self._initialize()

    def _initialize(self):
        conn = os.environ.get("AZURE_APP_CONFIG_CONNECTION_STRING")
        if not conn:
            logger.info("AZURE_APP_CONFIG_CONNECTION_STRING not set. Using environment variables only.")
            return

        # Try SDK
        try:
            from azure.appconfiguration import AzureAppConfigurationClient
            self.azure_client = AzureAppConfigurationClient.from_connection_string(conn)
            self.azure_app_config_enabled = True
            self._load_all_configs()
            logger.info("Azure App Configuration initialized via SDK (label=%s)", self.app_config_label)
            return
        except ImportError:
            logger.info("azure-appconfiguration SDK not installed, trying raw HTTP...")
        except Exception as e:
            logger.warning("SDK init failed (%s), trying raw HTTP...", e)

        # Fallback: raw HTTP
        try:
            self._config_cache = _fetch_configs_raw(conn, self.app_config_label)
            self.azure_app_config_enabled = True
            logger.info("Azure App Config loaded via REST API (label=%s, %d keys)", self.app_config_label, len(self._config_cache))
        except Exception as e:
            logger.warning("Raw HTTP fallback also failed: %s", e)

    def _load_all_configs(self):
        if not self.azure_client:
            return
        try:
            lbl = self.app_config_label if self.app_config_label else None
            for s in self.azure_client.list_configuration_settings(label_filter=lbl):
                self._config_cache[s.key] = s.value
            logger.info("Loaded %d config settings from Azure App Configuration", len(self._config_cache))
        except Exception as e:
            logger.warning("Failed to load configs: %s", e)

    def get_config(self, key):
        if key in self._config_cache:
            return self._config_cache[key]
        val = os.environ.get(key)
        if val:
            return val
        val = os.environ.get(key.lower())
        return val

    def get_all_config_sources(self):
        return {
            "azure_app_config": self.azure_app_config_enabled,
            "environment_variables": True,
            "config_label": self.app_config_label,
            "cached_keys_count": len(self._config_cache),
        }


def get_config_manager():
    global _config_manager_instance
    if _config_manager_instance is None:
        _config_manager_instance = ConfigManager()
    return _config_manager_instance
