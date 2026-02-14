"""
Search Metrics Evaluator
Evaluates intent detection accuracy with precision/recall/F1 metrics.
"""

import os
import json
import time
import logging

logger = logging.getLogger(__name__)


class Metrics:
    """Aggregate evaluation metrics."""

    def __init__(self):
        self.total_queries = 0
        self.correct_predictions = 0
        self.accuracy = 0.0
        self.precision = 0.0
        self.recall = 0.0
        self.f1_score = 0.0
        self.avg_similarity_score = 0.0

    def to_dict(self):
        return {
            "total_queries": self.total_queries,
            "correct_predictions": self.correct_predictions,
            "accuracy": self.accuracy,
            "precision": self.precision,
            "recall": self.recall,
            "f1_score": self.f1_score,
            "avg_similarity_score": self.avg_similarity_score,
        }


class SearchEvaluator:
    """Evaluates search/intent detection quality."""

    def __init__(self):
        self.ground_truth = {}
        self.results = []
        self.similarity_scores = []

    def add_ground_truth(self, query, intent, condensed_intent=None):
        """Add a ground truth entry."""
        self.ground_truth[query.lower().strip()] = {
            "intent": intent,
            "condensed_intent": condensed_intent or intent,
        }

    def evaluate_single_result(self, query, predicted_intent, predicted_condensed, similarity_score, session_id=""):
        """Evaluate a single prediction against ground truth."""
        key = query.lower().strip()
        truth = self.ground_truth.get(key)

        is_correct = False
        if truth:
            is_correct = (
                predicted_intent == truth["intent"]
                or predicted_condensed == truth.get("condensed_intent")
            )

        self.results.append({
            "query": query,
            "predicted_intent": predicted_intent,
            "predicted_condensed": predicted_condensed,
            "similarity_score": similarity_score,
            "is_correct": is_correct,
            "session_id": session_id,
        })

        if similarity_score is not None:
            self.similarity_scores.append(similarity_score)

        return is_correct

    def calculate_precision_recall(self, retrieved, relevant):
        """
        Calculate precision, recall, and F1 score.

        Args:
            retrieved: List of retrieved items
            relevant: Set of relevant items

        Returns:
            Tuple of (precision, recall, f1)
        """
        if not retrieved:
            return 0.0, 0.0, 0.0

        retrieved_set = set(retrieved)
        relevant_set = set(relevant)

        true_positives = len(retrieved_set & relevant_set)
        precision = true_positives / len(retrieved_set) if retrieved_set else 0.0
        recall = true_positives / len(relevant_set) if relevant_set else 0.0

        if precision + recall > 0:
            f1 = 2 * (precision * recall) / (precision + recall)
        else:
            f1 = 0.0

        return precision, recall, f1

    def calculate_aggregate_metrics(self):
        """Calculate aggregate metrics across all evaluated results."""
        metrics = Metrics()
        metrics.total_queries = len(self.results)

        if not self.results:
            return metrics

        metrics.correct_predictions = sum(1 for r in self.results if r["is_correct"])
        metrics.accuracy = metrics.correct_predictions / metrics.total_queries

        # Calculate precision/recall over all results
        predicted_intents = [r["predicted_intent"] for r in self.results if r["predicted_intent"]]
        correct_intents = {r["query"] for r in self.results if r["is_correct"]}
        all_queries = {r["query"] for r in self.results}

        metrics.precision, metrics.recall, metrics.f1_score = self.calculate_precision_recall(
            predicted_intents, correct_intents if correct_intents else all_queries
        )

        if self.similarity_scores:
            metrics.avg_similarity_score = sum(self.similarity_scores) / len(self.similarity_scores)

        return metrics

    def print_metrics_summary(self):
        """Print a formatted summary of metrics."""
        metrics = self.calculate_aggregate_metrics()
        print("\n" + "=" * 60)
        print("SEARCH METRICS SUMMARY")
        print("=" * 60)
        print(f"Total Queries:        {metrics.total_queries}")
        print(f"Correct Predictions:  {metrics.correct_predictions}")
        print(f"Accuracy:             {metrics.accuracy:.2%}")
        print(f"Precision:            {metrics.precision:.4f}")
        print(f"Recall:               {metrics.recall:.4f}")
        print(f"F1 Score:             {metrics.f1_score:.4f}")
        print(f"Avg Similarity Score: {metrics.avg_similarity_score:.4f}")
        print("=" * 60)

    def export_metrics(self, output_file):
        """Export metrics and results to JSON file."""
        metrics = self.calculate_aggregate_metrics()
        output = {
            "metrics": metrics.to_dict(),
            "results": self.results,
        }
        with open(output_file, "w") as f:
            json.dump(output, f, indent=2)
        logger.info("Metrics exported to %s", output_file)


_evaluator_instance = None


def get_search_evaluator():
    """Get singleton SearchEvaluator instance."""
    global _evaluator_instance
    if _evaluator_instance is None:
        _evaluator_instance = SearchEvaluator()
    return _evaluator_instance
