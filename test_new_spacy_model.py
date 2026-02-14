"""
Test script for new 4-label SpaCy model (GROUP, PERSON, LOC, FAC)
"""

import sys
from pathlib import Path

# Add src to path
sys.path.insert(0, str(Path(__file__).parent / "src"))

from my_package.spacy_service.spacy_core import SpacyExtractor

def test_spacy_model():
    """Test SpaCy extractor with new 4-label model"""
    
    print("=" * 80)
    print("Testing New SpaCy Model (GROUP, PERSON, LOC, FAC)")
    print("=" * 80)
    print()
    
    # Initialize extractor
    try:
        extractor = SpacyExtractor()
        print("✅ SpaCy extractor initialized successfully")
        print()
    except Exception as e:
        print(f"❌ Failed to initialize SpaCy extractor: {e}")
        return
    
    # Test cases using real entities from the system
    test_cases = [
        # Single GROUP entities
        "Call Cardiology",
        "Page Neurology team",
        "Add Orthopedics to the call",
        "Contact Pharmacy staff",
        "Call 4C Room Nurse",
        "Page 4C Supervisor",
        
        # Single LOC entities
        "Go to Radiology Center",
        "Meet at Pharmacy Store",
        "Check Laboratory results",
        "Wait in Cafeteria",
        "Go to Nurses Station",
        "Meet at Supply Room",
        
        # Single FAC entities
        "Go to San Jose Hospital",
        "Meet at Medical Center",
        "Check Main Campus",
        "Visit Urgent Care Center",
        "Go to Cardiology Clinic",
        
        # GROUP + LOC combinations
        "Call Cardiology at Radiology Center",
        "Page Neurology in Doctors Lounge",
        "Add Pharmacy to Supply Room meeting",
        "Contact 4C Room Nurse at Nurses Station",
        
        # GROUP + FAC combinations
        "Call Oncology at Cancer Pavilion",
        "Page Pediatrics at Main Campus",
        "Add Radiology to Medical Center conference",
        
        # LOC + FAC combinations
        "Go to Laboratory in San Jose Hospital",
        "Meet at Cafeteria in Main Campus",
        "Check Pharmacy Store at East Campus",
        
        # Complex mixed entities
        "Call Cardiology at Radiology Center in Medical Center",
        "Page 4C Supervisor at Nurses Station in San Jose Hospital",
    ]
    
    for i, test_input in enumerate(test_cases, 1):
        print(f"Test {i}: '{test_input}'")
        print("-" * 80)
        
        try:
            result = extractor.extract(test_input)
            
            print(f"  Status: {result.status}")
            print(f"  Processing Time: {result.processing_time_ms:.2f}ms" if result.processing_time_ms else "  Processing Time: N/A")
            
            # Display extracted entities
            entities = result.entities
            
            users = entities.get("user", [])
            groups = entities.get("group", [])
            locations = entities.get("location", [])
            facilities = entities.get("facility", [])
            
            if users:
                print(f"  👤 Users: {[f'{e.text} ({e.label}, conf={e.confidence:.2f})' for e in users]}")
            if groups:
                print(f"  👥 Groups: {[f'{e.text} ({e.label}, conf={e.confidence:.2f})' for e in groups]}")
            if locations:
                print(f"  📍 Locations: {[f'{e.text} ({e.label}, conf={e.confidence:.2f})' for e in locations]}")
            if facilities:
                print(f"  🏢 Facilities: {[f'{e.text} ({e.label}, conf={e.confidence:.2f})' for e in facilities]}")
            
            if not (users or groups or locations or facilities):
                print("  ⚠️  No entities extracted")
            
            if result.error_message:
                print(f"  ❌ Error: {result.error_message}")
            
        except Exception as e:
            print(f"  ❌ Exception: {e}")
            import traceback
            traceback.print_exc()
        
        print()
    
    print("=" * 80)
    print("Test completed!")
    print("=" * 80)

if __name__ == "__main__":
    test_spacy_model()
