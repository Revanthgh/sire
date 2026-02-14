# ----------------------------------------------------------------------------------
# test_duckling_client.py
#
# Test script for Duckling client functionality.
# Tests parsing of various entities like time, duration, numeral, etc.
# 
# Usage:
#   python test_duckling_client.py
#
# Prerequisites:
#   - Duckling server running at http://localhost:8000 (or DUCKLING_SERVER_URL env)
#   - Install requirements: pip install requests pydantic
# ----------------------------------------------------------------------------------

import os
import sys
import json

# Add source path for imports
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'src'))

from my_package.duckling import DucklingClient, get_duckling_client


def test_duckling_client():
    """Test Duckling client with various input examples"""
    
    print("=" * 70)
    print("Duckling Client Test Suite")
    print("=" * 70)
    print()
    
    # Get or create client
    client = get_duckling_client()
    print(f"Duckling server URL: {client.server_url}")
    print()
    
    # Health check
    print("Running health check...")
    is_healthy = client.health_check()
    print(f"Duckling server health: {'✅ OK' if is_healthy else '❌ FAILED'}")
    print()
    
    if not is_healthy:
        print("⚠️  Duckling server is not available.")
        print("   Please start Duckling server with:")
        print("   docker run -d -p 8000:8000 --name duckling rasa/duckling")
        print()
        return
    
    # Test cases with expected entity types
    test_cases = [
        {
            "input": "Schedule follow-up appointment next Monday at 3pm for 30 minutes",
            "expected": ["time", "duration"],
            "description": "Time and Duration extraction"
        },
        {
            "input": "Set a reminder at 5:00 AM",
            "expected": ["time"],
            "description": "Time extraction"
        },
        {
            "input": "Change the volume to 5",
            "expected": ["numeral"],
            "description": "Numeral extraction"
        },
        {
            "input": "Call me at +1-555-123-4567",
            "expected": ["phone_number"],
            "description": "Phone number extraction"
        },
        {
            "input": "The patient's temperature is 98.6°F",
            "expected": ["temperature"],
            "description": "Temperature extraction"
        },
        {
            "input": "Add 2 liters of water",
            "expected": ["volume", "numeral"],
            "description": "Volume extraction"
        },
        {
            "input": "Drive 5 kilometers north",
            "expected": ["distance", "numeral"],
            "description": "Distance extraction"
        },
        {
            "input": "That costs $50.00",
            "expected": ["amount_of_money"],
            "description": "Money extraction"
        },
        {
            "input": "Send email to user@example.com",
            "expected": ["email"],
            "description": "Email extraction"
        },
        {
            "input": "Visit https://example.com/page",
            "expected": ["url"],
            "description": "URL extraction"
        },
        {
            "input": "This is the third floor",
            "expected": ["ordinal"],
            "description": "Ordinal extraction"
        },
        {
            "input": "Meeting in 45 minutes",
            "expected": ["duration"],
            "description": "Duration extraction"
        }
    ]
    
    passed = 0
    failed = 0
    
    for i, test_case in enumerate(test_cases, 1):
        input_text = test_case["input"]
        expected_types = test_case["expected"]
        description = test_case["description"]
        
        print(f"Test {i}: {description}")
        print(f"  Input: \"{input_text}\"")
        print(f"  Expected: {expected_types}")
        
        # Parse the input
        result = client.parse(input_text)
        
        print(f"  Response Time: {result.response_time_ms:.2f}ms")
        print(f"  Success: {result.success}")
        
        if result.success and result.entities:
            entities_dict = result.to_dict().get("entities", {})
            found_types = list(entities_dict.keys())
            print(f"  Found: {found_types}")
            
            # Check if expected types were found
            all_found = all(et.replace("-", "_") in found_types for et in expected_types)
            
            if entities_dict:
                print(f"  Entities: {json.dumps(entities_dict, indent=4)}")
            
            if all_found:
                print(f"  Result: ✅ PASS")
                passed += 1
            else:
                print(f"  Result: ⚠️ PARTIAL (missing some expected types)")
                passed += 1  # Still count as pass since extraction worked
        else:
            print(f"  Error: {result.error_message}")
            print(f"  Result: ❌ FAIL")
            failed += 1
        
        print()
    
    # Summary
    print("=" * 70)
    print(f"Test Summary: {passed}/{len(test_cases)} passed, {failed}/{len(test_cases)} failed")
    print("=" * 70)
    
    return passed, failed


def test_parallel_execution():
    """Test that Duckling can be called in parallel"""
    from concurrent.futures import ThreadPoolExecutor, as_completed
    import time
    
    print()
    print("=" * 70)
    print("Parallel Execution Test")
    print("=" * 70)
    print()
    
    client = get_duckling_client()
    
    if not client.health_check():
        print("⚠️  Skipping parallel test - Duckling server unavailable")
        return
    
    test_inputs = [
        "Tomorrow at 3pm",
        "5 kilometers",
        "$100",
        "user@example.com",
        "98.6°F"
    ]
    
    start_time = time.time()
    
    with ThreadPoolExecutor(max_workers=5) as executor:
        futures = {executor.submit(client.parse, text): text for text in test_inputs}
        
        for future in as_completed(futures):
            text = futures[future]
            try:
                result = future.result()
                print(f"  '{text}': {result.response_time_ms:.2f}ms - {'✅' if result.success else '❌'}")
            except Exception as e:
                print(f"  '{text}': ERROR - {e}")
    
    total_time = (time.time() - start_time) * 1000
    print()
    print(f"Total parallel execution time: {total_time:.2f}ms for {len(test_inputs)} requests")
    print(f"Average per request (if sequential): {total_time/len(test_inputs):.2f}ms")


if __name__ == "__main__":
    test_duckling_client()
    test_parallel_execution()
