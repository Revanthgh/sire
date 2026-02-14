"""
Configuration Manager for Azure App Configuration
Loads configuration from Azure App Configuration service and environment variables.
"""

import os
import logging
import time

logger = logging.getLogger(__name__)

_config_manager_instance = None


class ConfigManager:
    """Manages configuration from Azure App Configuration and environment variables."""

    def __init__(self):
        self.azure_client = None
        self.azure_app_config_enabled = False
        self.app_config_label = os.environ.get("AZURE_APP_CONFIG_LABEL", "local")
        self._config_cache = {}
        self._initialize()

    def _initialize(self):
        """Initialize Azure App Configuration client."""
        connection_string = os.environ.get("AZURE_APP_CONFIG_CONNECTION_STRING")
        if connection_string:
            try:
                from azure.appconfiguration import AzureAppConfigurationClient
                self.azure_client = AzureAppConfigurationClient.from_connection_string(
                    connection_string
                )
                self.azure_app_config_enabled = True
                self._load_all_configs()
                logger.info("Azure App Configuration initialized successfully (label=%s)", self.app_config_label)
            except ImportError:
                logger.warning("azure-appconfiguration package not installed. Using environment variables only.")
            except Exception as e:
                logger.warning("Failed to initialize Azure App Configuration: %s", e)
        else:
            logger.info("AZURE_APP_CONFIG_CONNECTION_STRING not set. Using environment variables only.")

    def _load_all_configs(self):
        """Pre-load all configuration settings from Azure App Configuration."""
        if not self.azure_client:
            return
        try:
            label_filter = self.app_config_label if self.app_config_label else None
            for setting in self.azure_client.list_configuration_settings(label_filter=label_filter):
                self._config_cache[setting.key] = setting.value
            logger.info("Loaded %d config settings from Azure App Configuration", len(self._config_cache))
        except Exception as e:
            logger.warning("Failed to load configs from Azure App Configuration: %s", e)

    def get_config(self, key):
        """Get configuration value. Checks Azure App Config cache first, then environment variables."""
        # Check Azure App Config cache
        if key in self._config_cache:
            return self._config_cache[key]

        # Check environment variables (case-insensitive for secret names)
        value = os.environ.get(key)
        if value:
            return value

        # Try lowercase version (for Azure Container App secrets)
        value = os.environ.get(key.lower())
        if value:
            return value

        return None

    def get_all_config_sources(self):
        """Return status of all configuration sources."""
        return {
            "azure_app_config": self.azure_app_config_enabled,
            "environment_variables": True,
            "config_label": self.app_config_label,
            "cached_keys_count": len(self._config_cache),
        }


def get_config_manager():
    """Get singleton ConfigManager instance."""
    global _config_manager_instance
    if _config_manager_instance is None:
        _config_manager_instance = ConfigManager()
    return _config_manager_instance
