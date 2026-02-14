"""
Test Example for Intent + Entity Extraction (POC-2)

This script demonstrates how to use the intent_ner_poc2 module.
"""

import asyncio
import os
from my_package.intent_ner_poc2 import IntentNERProcessor


async def test_intent_ner_async():
    """Test async processing"""
    print("=" * 80)
    print("Testing Intent + Entity Extraction (POC-2) - Async Mode")
    print("=" * 80)
    
    # Initialize processor
    processor = IntentNERProcessor()
    
    # Test cases
    test_cases = [
        {
            "user_text": "Show me John's schedule in Building A",
            "x_session_id": "session-001",
            "x_correlation_id": "corr-001",
            "x_tenant_id": "tenant-1",
            "x_device_id": "device-1",
            "x_user_id": "user-1",
            "x_device_mac_address": "AA:BB:CC:DD:EE:FF",
            "x_connected_facility": True
        },
        {
            "user_text": "Alert the security team at headquarters",
            "x_session_id": "session-002",
            "x_correlation_id": "corr-002",
            "x_tenant_id": "tenant-1",
            "x_device_id": "device-1",
            "x_device_mac_address": "AA:BB:CC:DD:EE:FF",
            "x_connected_facility": True
        },
        {
            "user_text": "What's the temperature in room 101?",
            "x_session_id": "session-003",
            "x_correlation_id": "corr-003",
            "x_tenant_id": "tenant-1",
            "x_device_id": "device-1",
            "x_device_mac_address": "AA:BB:CC:DD:EE:FF",
            "x_connected_facility": False
        }
    ]
    
    # Process each test case
    for i, test_case in enumerate(test_cases, 1):
        print(f"\n{'─' * 80}")
        print(f"Test Case {i}: {test_case['user_text']}")
        print(f"{'─' * 80}")
        
        try:
            result = await processor.process_async(**test_case)
            
            print(f"\n✅ Status: {result.status}")
            print(f"📌 Intent: {result.intent}")
            print(f"🏷️  Entities: {result.entity}")
            print(f"🔧 Modifiers: {result.modifiers}")
            print(f"📦 Slots: {result.slots}")
            
            if result.entity_details:
                print(f"\n📊 Entity Details:")
                print(f"   Users: {result.entity_details.user}")
                print(f"   Groups: {result.entity_details.group}")
                print(f"   Locations: {result.entity_details.location}")
                print(f"   Facilities: {result.entity_details.site_or_facility}")
            
            print(f"\n⏱️  Response Time: {result.response_time_ms:.2f}ms")
            
            if result.similarity_score:
                print(f"📈 Similarity Score: {result.similarity_score:.4f}")
            
            if result.error_code:
                print(f"\n❌ Error: {result.error_code}")
                print(f"   Description: {result.error_desc}")
        
        except Exception as e:
            print(f"\n❌ Test case failed with exception: {str(e)}")
            import traceback
            traceback.print_exc()
    
    print(f"\n{'=' * 80}")
    print("All tests completed!")
    print(f"{'=' * 80}\n")


def test_intent_ner_sync():
    """Test synchronous processing"""
    print("=" * 80)
    print("Testing Intent + Entity Extraction (POC-2) - Sync Mode")
    print("=" * 80)
    
    processor = IntentNERProcessor()
    
    result = processor.process(
        user_text="Show me the emergency exits",
        x_session_id="sync-session-001",
        x_correlation_id="sync-corr-001",
        x_tenant_id="tenant-1",
        x_device_id="device-1",
        x_device_mac_address="AA:BB:CC:DD:EE:FF",
        x_connected_facility=True
    )
    
    print(f"\n✅ Status: {result.status}")
    print(f"📌 Intent: {result.intent}")
    print(f"🏷️  Entities: {result.entity}")
    print(f"⏱️  Response Time: {result.response_time_ms:.2f}ms\n")


def check_environment():
    """Check if required environment variables are set"""
    print("\n" + "=" * 80)
    print("Environment Configuration Check")
    print("=" * 80)
    
    required_vars = [
        "AZURE_SEARCH_ENDPOINT",
        "AZURE_SEARCH_API_KEY",
        "AZURE_OPENAI_ENDPOINT",
        "AZURE_OPENAI_API_KEY"
    ]
    
    missing_vars = []
    
    for var in required_vars:
        value = os.getenv(var)
        if value:
            # Mask sensitive values
            if "KEY" in var:
                display_value = f"{value[:10]}...{value[-4:]}" if len(value) > 14 else "***"
            else:
                display_value = value[:50] + "..." if len(value) > 50 else value
            print(f"✅ {var}: {display_value}")
        else:
            print(f"❌ {var}: NOT SET")
            missing_vars.append(var)
    
    print("=" * 80 + "\n")
    
    if missing_vars:
        print("⚠️  Warning: Some required environment variables are missing:")
        for var in missing_vars:
            print(f"   - {var}")
        print("\nThe module may not work correctly without these configurations.")
        return False
    else:
        print("✅ All required environment variables are set!\n")
        return True


if __name__ == "__main__":
    # Check environment first
    env_ok = check_environment()
    
    if not env_ok:
        print("⚠️  Proceeding with tests despite missing configuration...")
        print("   (Tests may fail if configuration is incorrect)\n")
    
    # Run async tests
    asyncio.run(test_intent_ner_async())
    
    # Run sync test
    # test_intent_ner_sync()
