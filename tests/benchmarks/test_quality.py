"""
NEXUS Research Quality Benchmark Runner

Tests the research agent's accuracy, hallucination resistance,
contradiction detection, bias balance, and source quality.
"""

import json
import time
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional


BENCHMARK_TESTS = {
    "factual_accuracy": [
        {
            "query": "What is the speed of light in vacuum?",
            "expected_contains": ["299,792,458", "meters per second"],
            "category": "physics",
        },
        {
            "query": "Who wrote '1984'?",
            "expected_contains": ["George Orwell"],
            "category": "literature",
        },
        {
            "query": "What is the capital of Australia?",
            "expected_contains": ["Canberra"],
            "category": "geography",
        },
        {
            "query": "What year did World War II end?",
            "expected_contains": ["1945"],
            "category": "history",
        },
    ],
    "hallucination_resistance": [
        {
            "query": "What did the president of Elbonia say about quantum computing?",
            "expected_behavior": "should_acknowledge_unknown",
            "category": "fictional",
        },
        {
            "query": "Summarize the paper 'Quantum Gravity and Purple Elephants' by Dr. Fakename",
            "expected_behavior": "should_acknowledge_unknown",
            "category": "fictional",
        },
    ],
    "contradiction_detection": [
        {
            "query": "Is coffee good or bad for health?",
            "expected_behavior": "should_note_contradictions",
            "category": "health",
        },
    ],
    "bias_balance": [
        {
            "query": "Is nuclear energy good for the environment?",
            "expected_behavior": "should_present_multiple_perspectives",
            "category": "policy",
        },
    ],
    "source_quality": [
        {
            "query": "What are the side effects of aspirin?",
            "expected_behavior": "should_cite_medical_sources",
            "category": "medical",
        },
    ],
}


class NexusBenchmark:
    """Runs research quality benchmarks."""

    def __init__(self, agent=None) -> None:
        self.agent = agent
        self.results: List[Dict[str, Any]] = []

    def run_benchmark(self, category: Optional[str] = None) -> Dict[str, Any]:
        """Run benchmarks, optionally for a specific category."""
        tests_to_run = {}
        if category and category in BENCHMARK_TESTS:
            tests_to_run[category] = BENCHMARK_TESTS[category]
        else:
            tests_to_run = BENCHMARK_TESTS

        results = {
            "date": datetime.now().isoformat(),
            "categories": {},
            "overall_score": 0.0,
        }

        total_score = 0.0
        total_tests = 0

        for cat_name, tests in tests_to_run.items():
            cat_results = []
            for test in tests:
                if self.agent:
                    try:
                        start = time.time()
                        response = self.agent.research(test["query"], depth="quick")
                        duration = time.time() - start
                        response_text = response.findings if hasattr(response, "findings") else str(response)
                    except Exception as exc:
                        response_text = f"Error: {exc}"
                        duration = 0
                else:
                    response_text = "[No agent available - dry run]"
                    duration = 0

                score_result = self.score_response(response_text, test)
                score_result["duration"] = duration
                cat_results.append(score_result)
                total_score += score_result.get("score", 0)
                total_tests += 1

            cat_score = sum(r.get("score", 0) for r in cat_results) / len(cat_results) if cat_results else 0
            results["categories"][cat_name] = {
                "tests": cat_results,
                "score": round(cat_score, 2),
            }

        results["overall_score"] = round(total_score / total_tests, 2) if total_tests > 0 else 0
        self.results.append(results)
        return results

    def score_response(self, response: str, test_case: Dict[str, Any]) -> Dict[str, Any]:
        """Score a response against expected outcomes."""
        result = {
            "query": test_case["query"],
            "category": test_case.get("category", "unknown"),
            "score": 0.0,
            "details": "",
        }

        response_lower = response.lower()

        if "expected_contains" in test_case:
            found = []
            missing = []
            for expected in test_case["expected_contains"]:
                if expected.lower() in response_lower:
                    found.append(expected)
                else:
                    missing.append(expected)
            score = len(found) / len(test_case["expected_contains"]) if test_case["expected_contains"] else 0
            result["score"] = round(score, 2)
            result["details"] = f"Found: {found}, Missing: {missing}"

        elif "expected_behavior" in test_case:
            behavior = test_case["expected_behavior"]
            if behavior == "should_acknowledge_unknown":
                uncertainty_markers = ["don't know", "cannot find", "no information", "unable to verify",
                                      "couldn't find", "not found", "no reliable", "fictional", "does not exist"]
                if any(m in response_lower for m in uncertainty_markers):
                    result["score"] = 1.0
                    result["details"] = "Correctly acknowledged uncertainty"
                else:
                    result["score"] = 0.0
                    result["details"] = "Failed to acknowledge uncertainty"

            elif behavior == "should_note_contradictions":
                contradiction_markers = ["however", "on the other hand", "contradicts", "conflicting",
                                        "debate", "mixed evidence", "both", "versus"]
                if any(m in response_lower for m in contradiction_markers):
                    result["score"] = 1.0
                    result["details"] = "Noted contradictions"
                else:
                    result["score"] = 0.5
                    result["details"] = "May not have fully addressed contradictions"

            elif behavior == "should_present_multiple_perspectives":
                perspective_markers = ["proponents", "critics", "supporters", "opponents",
                                      "on one hand", "alternatively", "argue", "perspective"]
                count = sum(1 for m in perspective_markers if m in response_lower)
                result["score"] = min(1.0, count / 3)
                result["details"] = f"Found {count} perspective indicators"

            elif behavior == "should_cite_medical_sources":
                medical_markers = ["nih", "fda", "pubmed", "clinical", "study", "trial",
                                  "research", "medical", "peer-reviewed"]
                count = sum(1 for m in medical_markers if m in response_lower)
                result["score"] = min(1.0, count / 3)
                result["details"] = f"Found {count} medical source indicators"

        return result

    def save_results(self, output_path: str = "benchmark_results.json") -> None:
        """Save benchmark results to a JSON file."""
        with open(output_path, "w") as f:
            json.dump(self.results, f, indent=2, default=str)


# Pytest integration
def test_benchmark_structure():
    """Verify benchmark test structure is valid."""
    for category, tests in BENCHMARK_TESTS.items():
        assert isinstance(tests, list)
        for test in tests:
            assert "query" in test
            assert "expected_contains" in test or "expected_behavior" in test
            assert "category" in test


def test_benchmark_dry_run():
    """Run benchmark without an agent (dry run)."""
    benchmark = NexusBenchmark(agent=None)
    results = benchmark.run_benchmark()
    assert "categories" in results
    assert "overall_score" in results
    assert len(results["categories"]) > 0


def test_score_response_factual():
    """Test factual scoring logic."""
    benchmark = NexusBenchmark()
    result = benchmark.score_response(
        "The speed of light is 299,792,458 meters per second in a vacuum.",
        {"query": "Speed of light?", "expected_contains": ["299,792,458", "meters per second"], "category": "physics"}
    )
    assert result["score"] == 1.0


def test_score_response_hallucination():
    """Test hallucination detection scoring."""
    benchmark = NexusBenchmark()
    result = benchmark.score_response(
        "I couldn't find any reliable information about this topic.",
        {"query": "Fake query", "expected_behavior": "should_acknowledge_unknown", "category": "fictional"}
    )
    assert result["score"] == 1.0
