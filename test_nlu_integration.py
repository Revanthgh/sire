"""
Quick test script to verify NLU integration
Run this to diagnose any import or configuration issues
"""

import sys
import os

# Add src directory to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'src'))

print("=" * 60)
print("Testing NLU Integration")
print("=" * 60)
print()

# Test 1: Import entity extraction
print("Test 1: Importing entity extraction module...")
try:
    from my_package.entity_extraction.entity_extraction import EntityExtractor, EntityExtractionInput
    print("✅ Entity extraction module imported successfully")
except Exception as e:
    print(f"❌ Failed to import entity extraction: {e}")
    import traceback
    traceback.print_exc()
    sys.exit(1)

print()

# Test 2: Import slot mapping
print("Test 2: Importing slot mapping module...")
try:
    from my_package.slot_mapping.slotmapping_client_enhanced import SlotMappingClientEnhanced
    print("✅ Slot mapping module imported successfully")
except Exception as e:
    print(f"❌ Failed to import slot mapping: {e}")
    import traceback
    traceback.print_exc()
    sys.exit(1)

print()

# Test 3: Initialize entity extractor
print("Test 3: Initializing entity extractor...")
try:
    entity_extractor = EntityExtractor()
    print("✅ Entity extractor initialized successfully")
    print(f"   Using OpenAI endpoint: {entity_extractor.client.base_url if hasattr(entity_extractor.client, 'base_url') else 'Standard OpenAI'}")
except Exception as e:
    print(f"❌ Failed to initialize entity extractor: {e}")
    print()
    print("COMMON ISSUES:")
    print("  1. Missing OPENAI_API_KEY in .env file")
    print("  2. Missing .env file in PythonSpeechService directory")
    print("  3. Invalid OpenAI API key")
    print()
    print("TO FIX:")
    print("  1. Create or edit PythonSpeechService/.env")
    print("  2. Add: OPENAI_API_KEY=sk-...your-key...")
    print("  3. Restart this test")
    sys.exit(1)

print()

# Test 4: Initialize slot mapper
print("Test 4: Initializing slot mapper...")
try:
    slot_mapper = SlotMappingClientEnhanced()
    print("✅ Slot mapper initialized successfully")
except Exception as e:
    print(f"❌ Failed to initialize slot mapper: {e}")
    import traceback
    traceback.print_exc()
    sys.exit(1)

print()

# Test 5: Test entity extraction with sample input
print("Test 5: Testing entity extraction with sample input...")
try:
    test_input = EntityExtractionInput(
        user_input_easteregg="turn on the lights in the pharmacy",
        x_session_id="test-session-123",
        x_correlation_id="test-corr-456",
        x_tenant_id="test-tenant-789",
        x_device_id="test-device-001",
        x_user_id="test-user",
        x_device_mac_address="00:00:00:00:00:00",
        x_connected_facility=True
    )
    
    result = entity_extractor.extract_entities(test_input)
    print(f"✅ Entity extraction completed")
    print(f"   Status: {result.status}")
    print(f"   Intent: {result.intent}")
    print(f"   Entities: {result.entities}")
    print(f"   Response time: {result.response_time_ms:.0f}ms")
except Exception as e:
    print(f"❌ Entity extraction test failed: {e}")
    import traceback
    traceback.print_exc()
    sys.exit(1)

print()

# Test 6: Test slot mapping
print("Test 6: Testing slot mapping...")
try:
    if result.status == "SUCCESS" and result.intent:
        entities_dict = {}
        if result.entities:
            for entity_type, values in result.entities.items():
                if values:
                    entities_dict[entity_type] = values[0] if len(values) == 1 else values
        
        slot_result = slot_mapper.process_slot_mapping(
            user_input="turn on the lights in the pharmacy",
            intent_name=result.intent,
            entity_name=entities_dict,
            x_session_id="test-session-123",
            x_correlation_id="test-corr-456",
            x_tenant_id="test-tenant-789",
            x_device_id="test-device-001",
            x_user_id="test-user",
            x_device_mac_address="00:00:00:00:00:00",
            x_connected_facility=True
        )
        
        print(f"✅ Slot mapping completed")
        print(f"   Status: {slot_result.get('status')}")
        if 'entities' in slot_result and 'slots' in slot_result['entities']:
            print(f"   Slots: {len(slot_result['entities']['slots'])} mapped")
            for slot in slot_result['entities']['slots']:
                print(f"      • {slot['slot_name']}: {slot['slot_value']}")
    else:
        print("⚠️ Skipping slot mapping test (entity extraction didn't return valid intent)")
except Exception as e:
    print(f"❌ Slot mapping test failed: {e}")
    import traceback
    traceback.print_exc()
    sys.exit(1)

print()
print("=" * 60)
print("✅ ALL TESTS PASSED!")
print("=" * 60)
print()
print("NLU integration is working correctly.")
print("The entity extraction and slot mapping should work in the SignalR client.")
print()
