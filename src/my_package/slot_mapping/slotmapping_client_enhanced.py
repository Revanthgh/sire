"""
Enhanced Slot Mapping Client
Maps extracted entities and intents to structured slot-value pairs.
"""

import os
import time
import json
import logging

logger = logging.getLogger(__name__)


class SlotMappingClientEnhanced:
    """Maps entities and intents to slot-value structures."""

    def __init__(self):
        self.slot_mapping_config = None
        self._load_slot_mapping()

    def _load_slot_mapping(self):
        """Load slot mapping configuration from Azure App Config or environment."""
        try:
            from my_package.entity_extraction.config_manager import get_config_manager
            config = get_config_manager()
            mapping_json = config.get_config("SIRE_INTENT_SLOT_MAPPING")
            if mapping_json:
                self.slot_mapping_config = json.loads(mapping_json)
                logger.info("Loaded slot mapping configuration (%d intents)", len(self.slot_mapping_config))
        except Exception as e:
            logger.warning("Failed to load slot mapping config: %s", e)

        if not self.slot_mapping_config:
            self.slot_mapping_config = {}

    def process_slot_mapping(
        self,
        user_input,
        intent_name,
        entity_name,
        x_session_id="",
        x_correlation_id="",
        x_tenant_id="",
        x_device_id="",
        x_user_id="",
        x_device_mac_address="",
        x_connected_facility=False,
    ):
        """
        Map entities to slots based on intent configuration.

        Args:
            user_input: Original user input text
            intent_name: Detected intent name
            entity_name: Dict of extracted entities {type: [values]}
            x_session_id: Session identifier
            x_correlation_id: Correlation identifier
            x_tenant_id: Tenant identifier
            x_device_id: Device identifier
            x_user_id: User identifier
            x_device_mac_address: Device MAC address
            x_connected_facility: Whether device is at a connected facility

        Returns:
            Dict with status and mapped slots
        """
        start_time = time.time()

        try:
            slots = []

            # Get slot definitions for this intent
            intent_slots = self.slot_mapping_config.get(intent_name, {})

            if intent_slots:
                # Map entities to defined slots
                for slot_name, slot_config in intent_slots.items():
                    entity_type = slot_config.get("entity_type", slot_name)
                    required = slot_config.get("required", False)

                    values = entity_name.get(entity_type, [])
                    if values:
                        slots.append({
                            "slot_name": slot_name,
                            "slot_value": values[0] if len(values) == 1 else values,
                        })
                    elif required:
                        slots.append({
                            "slot_name": slot_name,
                            "slot_value": None,
                        })
            else:
                # No mapping config - pass through entities as slots
                for entity_type, values in entity_name.items():
                    if values:
                        slots.append({
                            "slot_name": entity_type,
                            "slot_value": values[0] if len(values) == 1 else values,
                        })

            # Add context slots
            if x_connected_facility:
                slots.append({"slot_name": "connected_facility", "slot_value": True})

            processing_time = (time.time() - start_time) * 1000
            logger.info(
                "Slot mapping completed for intent '%s': %d slots in %.1fms",
                intent_name, len(slots), processing_time,
            )

            return {
                "status": "SUCCESS",
                "entities": {"slots": slots},
                "processing_time_ms": processing_time,
            }

        except Exception as e:
            logger.error("Slot mapping error: %s", e)
            return {
                "status": "ERROR",
                "entities": {"slots": []},
                "error": str(e),
                "processing_time_ms": (time.time() - start_time) * 1000,
            }
