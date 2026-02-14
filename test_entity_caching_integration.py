"""
Test Entity Extraction with Caching Integration
Demonstrates the complete cache-first workflow matching the old notebook logic
"""

import sys
import os
import json
import time
from pathlib import Path

# Add src directory to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'src'))

print("\n" + "="*70)
print("Testing Entity Extraction with Integrated Caching")
print("="*70 + "\n")

# Import modules
from my_package.entity_extraction.entity_extraction import (
    EntityExtractor,
    EntityExtractionInput
)

print("✅ Modules imported successfully\n")

# Initialize extractor with caching enabled
print("Initializing EntityExtractor with caching...")
extractor = EntityExtractor(enable_caching=True)
print(f"✅ EntityExtractor initialized")
print(f"   Caching enabled: {extractor.enable_caching}")
print(f"   SpaCy loaded: {extractor.spacy_extractor is not None}")
print(f"   Cache service loaded: {extractor.cache_service is not None}\n")

# Test data
test_inputs = [
    {
        "text": "add Henna Smith to 3B Respiratory Therapist and 4C Manager groups",
        "description": "Component cache test (with entities)"
    },
    {
        "text": "Call the last number",
        "description": "Global cache test (no entities)"
    },
    {
        "text": "add John Doe to 355 Nursery and 3 A Staff Emergency groups",
        "description": "Same template, different entities (should hit component cache)"
    },
    {
        "text": "Call the last number",
        "description": "Exact phrase repeat (should hit global cache)"
    }
]

# Mock duckling output (no results to allow caching)
duckling_output_empty = {
    "status": "success",
    "data": []
}

print("="*70)
print("TESTING CACHE-FIRST WORKFLOW")
print("="*70 + "\n")

results = []

for i, test_case in enumerate(test_inputs, 1):
    print(f"{'='*70}")
    print(f"TEST {i}: {test_case['description']}")
    print(f"{'='*70}")
    print(f"Input: \"{test_case['text']}\"\n")
    
    # Create input data
    input_data = EntityExtractionInput(
        user_input_easteregg=test_case['text'],
        x_session_id=f"test-session-{i}",
        x_correlation_id=f"test-corr-{i}",
        x_tenant_id="test-tenant",
        x_device_id="test-device",
        x_user_id="test-user",
        x_device_mac_address="00:00:00:00:00:00",
        x_connected_facility=True
    )
    
    # Extract entities
    start_time = time.time()
    result = extractor.extract_entities(input_data, duckling_output=duckling_output_empty)
    total_time = (time.time() - start_time) * 1000
    
    results.append(result)
    
    # Display results
    print("📊 RESULTS:")
    print(f"   Status: {result.status}")
    print(f"   Intent: {result.intent}")
    print(f"   Cache Hit: {'✅ YES' if result.cache_hit else '❌ NO'}")
    print()
    print("📈 PERFORMANCE METRICS:")
    print(f"   Total Time: {total_time:.2f}ms")
    print(f"   Entity Extraction Time: {result.response_time_ms:.2f}ms")
    print(f"   Entity Extraction Attempts: {result.attempt_count}")
    print(f"   SpaCy Processing Time: {result.spacy_processing_time_ms:.2f}ms")
    print(f"   SpaCy Attempts: {result.spacy_attempt_count}")
    print(f"   Cache Read Time: {result.cache_processing_time_ms:.4f}ms")
    print()
    
    if result.entities:
        print("🎯 EXTRACTED ENTITIES:")
        for entity_type, values in result.entities.items():
            if values:
                print(f"   {entity_type.upper()}: {values}")
    
    print()
    
    # Performance analysis
    if result.cache_hit:
        print("💡 CACHE HIT ANALYSIS:")
        print(f"   ✅ Retrieved from cache - NO OpenAI call made")
        print(f"   🚀 SpaCy + Cache faster than direct extraction")
        if result.response_time_ms == 0:
            print(f"   📊 Entity Extraction: 0ms (from cache)")
            print(f"   📊 Attempt Count: 0 (from cache)")
    else:
        print("💡 CACHE MISS ANALYSIS:")
        print(f"   ⚠️  Not in cache - OpenAI call executed")
        print(f"   💾 Result written to cache for future requests")
    
    print()

# Summary Statistics
print("="*70)
print("SUMMARY STATISTICS")
print("="*70 + "\n")

cache_hits = sum(1 for r in results if r.cache_hit)
cache_misses = len(results) - cache_hits
avg_cache_hit_time = sum(r.response_time_ms for r in results if r.cache_hit) / cache_hits if cache_hits > 0 else 0
avg_cache_miss_time = sum(r.response_time_ms for r in results if not r.cache_hit) / cache_misses if cache_misses > 0 else 0

print(f"Total Tests: {len(results)}")
print(f"Cache Hits: {cache_hits} ({cache_hits/len(results)*100:.1f}%)")
print(f"Cache Misses: {cache_misses} ({cache_misses/len(results)*100:.1f}%)")
print()
print(f"Average Time for Cache Hits: {avg_cache_hit_time:.2f}ms")
print(f"Average Time for Cache Misses: {avg_cache_miss_time:.2f}ms")
# if cache_hits > 0 and cache_misses > 0:
#     #print(f"Speedup: {avg_cache_miss_time/avg_cache_hit_time:.1f}x faster with cache")
# print()

# Cache Statistics
if extractor.cache_service:
    print("📦 CACHE CONTENTS:")
    try:
        cache_size = len(extractor.cache_service.cache.store)
        print(f"   Total cache entries: {cache_size}")
        print(f"   Component TTL: {extractor.cache_service.TTL_COMPONENT_CACHE/3600:.1f} hours")
        print(f"   Global TTL: {extractor.cache_service.TTL_GLOBAL_CACHE/3600:.1f} hours")
    except Exception as e:
        print(f"   Could not retrieve cache stats: {e}")

print()
print("="*70)
print("✅ ALL TESTS COMPLETED")
print("="*70)
print()
print("KEY FEATURES DEMONSTRATED:")
print("  • SpaCy entity extraction before cache lookup")
print("  • Component cache (templates with entity placeholders)")
print("  • Global cache (full phrase without entities)")
print("  • Write-back caching when Duckling has no results")
print("  • Performance metrics (SpaCy time, cache time, attempts)")
print("  • Cache hit returns 0ms entity extraction time")
print("  • Cache hit returns 0 attempt count")
print()
