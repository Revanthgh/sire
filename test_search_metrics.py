"""
Test Search Metrics and Precision/Recall Evaluation

This script demonstrates how to use the search metrics module to evaluate
the performance of the intent extraction system.
"""

import asyncio
import sys
from pathlib import Path

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent.parent.parent))

from my_package.intent_ner_poc2.intent_extractor import get_intent_extractor
from my_package.intent_ner_poc2.search_metrics import get_search_evaluator
from my_package.intent_ner_poc2.config import IntentNERConfig


async def test_metrics():
    """Test the search metrics functionality"""
    
    print("\n" + "="*70)
    print("TESTING SEARCH METRICS AND PRECISION/RECALL EVALUATION")
    print("="*70 + "\n")
    
    # Enable metrics evaluation
    IntentNERConfig.ENABLE_METRICS_EVALUATION = True
    IntentNERConfig.GROUND_TRUTH_FILE = str(
        Path(__file__).parent / "ground_truth_sample.json"
    )
    IntentNERConfig.METRICS_OUTPUT_FILE = "search_evaluation_results.json"
    
    try:
        # Initialize intent extractor (will load ground truth)
        print("Initializing intent extractor with metrics evaluation...\n")
        intent_extractor = get_intent_extractor()
        
        # Test queries matching ground truth
        test_queries = [
            "show me john's schedule",
            "what's the status in building A",
            "alert the security team",
            "unlock the door",
            "who is on duty today"
        ]
        
        print("\nRunning test queries...\n")
        print("-" * 70)
        
        for i, query in enumerate(test_queries, 1):
            print(f"\n[Query {i}/{len(test_queries)}] Testing: '{query}'")
            print("-" * 70)
            
            result = await intent_extractor.extract_intent(query, session_id=f"test-{i}")
            
            if result:
                print(f"  Intent: {result.intent_name}")
                print(f"  Condensed: {result.condensed_intent_name}")
                print(f"  Similarity Score: {result.similarity_score:.4f}" if result.similarity_score else "  Similarity Score: N/A")
                
                if result.is_correct is not None:
                    print(f"  ✅ Correct: {result.is_correct}")
                    if result.precision is not None:
                        print(f"  📊 Precision: {result.precision:.4f}")
                        print(f"  📊 Recall: {result.recall:.4f}")
                        print(f"  📊 F1-Score: {result.f1_score:.4f}")
                
                if result.combined_score is not None:
                    print(f"  🎯 Combined Score: {result.combined_score:.4f}")
                    print(f"  ⭐ Quality Grade: {result.quality_grade}")
            else:
                print("  ❌ No result returned")
        
        # Get evaluator and print summary
        evaluator = get_search_evaluator()
        evaluator.print_metrics_summary()
        
        # Export metrics to file
        output_file = Path(__file__).parent / IntentNERConfig.METRICS_OUTPUT_FILE
        evaluator.export_metrics(str(output_file))
        
        print(f"\n✅ Metrics exported to: {output_file}\n")
        
    except Exception as e:
        print(f"\n❌ Error during testing: {str(e)}")
        import traceback
        traceback.print_exc()


async def test_manual_metrics():
    """Test metrics calculation manually without intent extraction"""
    
    print("\n" + "="*70)
    print("MANUAL METRICS CALCULATION TEST")
    print("="*70 + "\n")
    
    evaluator = get_search_evaluator()
    
    # Add some ground truth entries manually
    evaluator.add_ground_truth("show schedule", "ViewSchedule", "view_schedule")
    evaluator.add_ground_truth("check status", "CheckStatus", "check_status")
    evaluator.add_ground_truth("send alert", "SendAlert", "send_alert")
    
    # Simulate some evaluations
    evaluator.evaluate_single_result(
        query="show schedule",
        predicted_intent="ViewSchedule",
        predicted_condensed="view_schedule",
        similarity_score=0.95,
        session_id="manual-1"
    )
    
    evaluator.evaluate_single_result(
        query="check status",
        predicted_intent="CheckStatus",
        predicted_condensed="check_status",
        similarity_score=0.88,
        session_id="manual-2"
    )
    
    evaluator.evaluate_single_result(
        query="send alert",
        predicted_intent="WrongIntent",  # Intentionally wrong
        predicted_condensed="wrong_intent",
        similarity_score=0.62,
        session_id="manual-3"
    )
    
    # Calculate and display metrics
    metrics = evaluator.calculate_aggregate_metrics()
    
    print("Manual Evaluation Results:")
    print("-" * 70)
    print(f"Total Queries: {metrics.total_queries}")
    print(f"Correct Predictions: {metrics.correct_predictions}")
    print(f"Accuracy: {metrics.accuracy:.2%}")
    print(f"Precision: {metrics.precision:.2%}")
    print(f"Recall: {metrics.recall:.2%}")
    print(f"F1-Score: {metrics.f1_score:.4f}")
    print(f"Average Similarity: {metrics.avg_similarity_score:.4f}")
    print("-" * 70)
    
    # Test precision/recall calculation
    print("\nTesting precision/recall calculation:")
    retrieved = ["IntentA", "IntentB", "IntentC", "IntentD"]
    relevant = {"IntentA", "IntentC", "IntentE"}
    
    precision, recall, f1 = evaluator.calculate_precision_recall(retrieved, relevant)
    print(f"  Retrieved: {retrieved}")
    print(f"  Relevant: {relevant}")
    print(f"  Precision: {precision:.4f} (2 correct out of 4 retrieved)")
    print(f"  Recall: {recall:.4f} (2 correct out of 3 relevant)")
    print(f"  F1-Score: {f1:.4f}")
    
    print("\n" + "="*70 + "\n")


async def main():
    """Main test function"""
    
    # Check if Azure credentials are available
    import os
    if not os.getenv("AZURE_APP_CONFIG_CONNECTION_STRING"):
        print("\n⚠️  WARNING: AZURE_APP_CONFIG_CONNECTION_STRING not set")
        print("Running manual metrics test only...\n")
        await test_manual_metrics()
    else:
        print("\n✅ Azure credentials detected")
        print("Running full integration test...\n")
        await test_metrics()
        
        # Also run manual test for demonstration
        await test_manual_metrics()


if __name__ == "__main__":
    asyncio.run(main())
