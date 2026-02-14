"""
Example: Integrate Duckling with Entity Extraction

This shows how to call Duckling before OpenAI/SpaCy to extract
temporal and numeric entities
"""

from my_package.duckling_service.duckling_client import get_duckling_client
from my_package.entity_extraction.entity_extraction import EntityExtractor, EntityExtractionInput


def extract_with_duckling(user_input: str):
    """
    Complete entity extraction pipeline with Duckling
    
    Flow:
    1. Call Duckling for dates/times/numbers/durations
    2. Call EntityExtractor (OpenAI/SpaCy) for user/group/location
    3. Merge results
    """
    
    # Step 1: Extract temporal/numeric entities with Duckling
    duckling = get_duckling_client()
    duckling_result = duckling.extract_entities(
        text=user_input,
        dimensions=["time", "duration", "number", "phone-number"]
    )
    
    print(f"Duckling extracted: {duckling_result['extracted_values']}")
    
    # Step 2: Extract named entities with OpenAI/SpaCy
    entity_extractor = EntityExtractor()
    
    input_data = EntityExtractionInput(
        user_input=user_input,
        x_session_id="test-session",
        x_correlation_id="test-correlation",
        x_tenant_id="test-tenant",
        x_device_id="test-device",
        x_user_id="test-user",
        x_device_mac_address="00:00:00:00:00:00",
        x_connected_facility=True
    )
    
    # Pass duckling_output to entity extractor for cache logic
    entity_result = entity_extractor.extract_entities(
        input_data=input_data,
        duckling_output=duckling_result
    )
    
    # Step 3: Merge results
    combined_entities = {
        **entity_result.entities,  # user, group, location from OpenAI/SpaCy
        **duckling_result['extracted_values']  # time, duration, number from Duckling
    }
    
    return {
        "entities": combined_entities,
        "intent": entity_result.intent,
        "duckling_time_ms": duckling_result.get("processing_time_ms", 0),
        "openai_time_ms": entity_result.openai_processing_time_ms,
        "spacy_time_ms": entity_result.spacy_processing_time_ms
    }


# Example usage
if __name__ == "__main__":
    test_cases = [
        "Schedule a meeting with John tomorrow at 3pm",
        "Add me to the nursing team for 2 hours",
        "Call 555-1234 in 30 minutes",
        "Assign 5 nurses to Building A"
    ]
    
    for text in test_cases:
        print(f"\n{'='*70}")
        print(f"Input: {text}")
        print("="*70)
        
        result = extract_with_duckling(text)
        
        print("\n📋 Entities:")
        for entity_type, values in result['entities'].items():
            if values:
                print(f"  {entity_type}: {values}")
        
        print(f"\n⏱️  Performance:")
        print(f"  Duckling: {result['duckling_time_ms']:.2f}ms")
        print(f"  OpenAI: {result['openai_time_ms']:.2f}ms")
        print(f"  SpaCy: {result['spacy_time_ms']:.2f}ms")
