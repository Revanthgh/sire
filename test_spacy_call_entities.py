"""
Quick test to check if SpaCy extracts entities from "Call X" patterns
"""

import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'src'))

from my_package.spacy_service.spacy_core import SpacyExtractor

# Initialize SpaCy
print("Initializing SpaCy extractor...")
extractor = SpacyExtractor()
print("OK SpaCy initialized\n")

# Test utterances
test_utterances = [
    "Call Henna Smith",
    "Call Peter John",
    "add Henna Smith to 3B Respiratory Therapist and 4C Manager groups",
    "add John Doe to 355 Nursery and 3 A Staff Emergency groups"
]

print("="*70)
print("Testing SpaCy Entity Extraction")
print("="*70 + "\n")

for utterance in test_utterances:
    print(f"Text: '{utterance}'")
    result = extractor.extract(utterance)
    
    print(f"  Users: {[{'text': e.text, 'conf': f'{e.confidence:.2f}'} for e in result.entities.get('user', [])]}")
    print(f"  Groups: {[{'text': e.text, 'conf': f'{e.confidence:.2f}'} for e in result.entities.get('group', [])]}")
    print(f"  Locations: {[{'text': e.text, 'conf': f'{e.confidence:.2f}'} for e in result.entities.get('location', [])]}")
    print(f"  Time: {result.processing_time_ms:.2f}ms\n")

print("="*70)
