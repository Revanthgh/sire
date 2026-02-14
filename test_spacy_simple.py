"""
Simple SpaCy Service Test
Tests the custom trained model with sample inputs
"""

import sys
import os
from pathlib import Path

# Add src directory to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'src'))

print("=" * 60)
print("Testing SpaCy Service with Custom Trained Model")
print("=" * 60)
print()

# Test 1: Import module
print("Test 1: Importing SpaCy service module...")
try:
    from my_package.spacy_service.spacy_core import SpacyExtractor
    print("✅ Module imported successfully")
except Exception as e:
    print(f"❌ Failed to import: {e}")
    import traceback
    traceback.print_exc()
    sys.exit(1)

print()

# Test 2: Initialize extractor
print("Test 2: Initializing SpaCy extractor...")
try:
    extractor = SpacyExtractor()
    print("✅ SpaCy extractor initialized successfully")
    print(f"   Model path: {extractor.model_path}")
    print(f"   Pipeline components: {extractor.nlp.pipe_names}")
    
    # Get NER labels
    if 'ner' in extractor.nlp.pipe_names:
        ner = extractor.nlp.get_pipe('ner')
        print(f"   NER labels: {list(ner.labels)}")
except Exception as e:
    print(f"❌ Failed to initialize: {e}")
    import traceback
    traceback.print_exc()
    sys.exit(1)

print()

# Test 3: Extract entities from sample input
print("Test 3: Testing entity extraction...")
test_cases = [
    "add me to 5A Phlebotomist and 4C Supervisor",
    "remove John from the Nursing group",
    "assign Sarah to Emergency Room",
    "add me to IT Support and Security Team"
]

for i, test_input in enumerate(test_cases, 1):
    print(f"\n  Case {i}: '{test_input}'")
    try:
        result = extractor.extract(test_input)
        
        print(f"    Status: {result.status}")
        print(f"    Processing time: {result.processing_time_ms:.2f}ms")
        
        # Show extracted entities
        if result.entities['user']:
            print(f"    ✓ Users found: {len(result.entities['user'])}")
            for entity in result.entities['user']:
                print(f"      - {entity.text} (confidence: {entity.confidence:.4f})")
        
        if result.entities['group']:
            print(f"    ✓ Groups found: {len(result.entities['group'])}")
            for entity in result.entities['group']:
                print(f"      - {entity.text} (confidence: {entity.confidence:.4f})")
        
        if result.entities['location']:
            print(f"    ✓ Locations found: {len(result.entities['location'])}")
            for entity in result.entities['location']:
                print(f"      - {entity.text} (confidence: {entity.confidence:.4f})")
        
        if not any(result.entities.values()):
            print(f"    ⚠️ No entities found")
            
    except Exception as e:
        print(f"    ❌ Extraction failed: {e}")
        import traceback
        traceback.print_exc()

print()
print("=" * 60)
print("✅ SpaCy Service Test Complete")
print("=" * 60)
print()
print("If you see entities extracted above, the service is working correctly!")
print()
