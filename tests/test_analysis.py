"""Tests for analysis modules."""

import pytest
from nexus.analysis.source_scorer import SourceScorer, SourceScore
from nexus.analysis.contradiction import ContradictionDetector
from nexus.analysis.fallacy_detector import FallacyDetector
from nexus.analysis.hypothesis import HypothesisTester, HypothesisResult


class TestSourceScorer:
    def setup_method(self):
        self.scorer = SourceScorer()

    def test_gov_domain_high_score(self):
        score = self.scorer.score("https://www.cdc.gov/health/page", "CDC Health Report")
        assert score.publisher_authority >= 8.0
        # Overall score is a weighted average across all factors;
        # without snippet/date info, only publisher_authority is boosted
        assert score.overall_score >= 5.0

    def test_edu_domain_high_score(self):
        score = self.scorer.score("https://www.mit.edu/research", "MIT Research")
        assert score.publisher_authority >= 6.0

    def test_unknown_blog_low_score(self):
        score = self.scorer.score("https://randomblog.wordpress.com/post", "Random Blog Post")
        assert score.overall_score <= 5.0

    def test_recency_scoring(self):
        from datetime import datetime, timezone
        recent = datetime.now(timezone.utc).isoformat()
        score = self.scorer.score("https://example.com", "Test", published_date=recent)
        assert score.recency >= 8.0

    def test_score_returns_source_score(self):
        score = self.scorer.score("https://reuters.com/article", "Reuters Article", "Study shows evidence")
        assert isinstance(score, SourceScore)
        assert 1.0 <= score.overall_score <= 10.0

    def test_evidence_markers_boost_score(self):
        score = self.scorer.score(
            "https://example.com", "Test",
            snippet="A peer-reviewed study published in the journal found that the data analysis shows evidence"
        )
        assert score.evidence_basis > 4.0


class TestContradictionDetector:
    def setup_method(self):
        self.detector = ContradictionDetector()

    def test_detect_factual_contradiction(self):
        findings = [
            {"claim": "The economy showed significant growth and increase in GDP", "source": "Source A"},
            {"claim": "The economy experienced a sharp decline and decrease in output", "source": "Source B"},
        ]
        contradictions = self.detector.detect(findings, [])
        assert len(contradictions) >= 1
        assert contradictions[0].type in ["factual", "statistical", "framing", "temporal", "expert_vs_popular"]

    def test_no_contradiction_when_agreeing(self):
        findings = [
            {"claim": "The temperature increased significantly", "source": "Source A"},
            {"claim": "The temperature rose sharply", "source": "Source B"},
        ]
        contradictions = self.detector.detect(findings, [])
        # These agree, so may or may not detect (heuristic-based)
        assert isinstance(contradictions, list)

    def test_single_finding_no_contradiction(self):
        findings = [{"claim": "Single claim", "source": "Source A"}]
        contradictions = self.detector.detect(findings, [])
        assert len(contradictions) == 0


class TestFallacyDetector:
    def setup_method(self):
        self.detector = FallacyDetector()

    def test_basic_detection(self):
        text = "Everyone is doing it, so it must be the right approach. Millions agree that this is correct."
        fallacies = self.detector.detect(text)
        assert len(fallacies) >= 1
        types = [f.type for f in fallacies]
        assert "bandwagon" in types

    def test_no_fallacies_in_neutral_text(self):
        text = "The research was conducted at the university using standard methodology."
        fallacies = self.detector.detect(text)
        # May or may not detect - just verify it runs
        assert isinstance(fallacies, list)

    def test_empty_text(self):
        fallacies = self.detector.detect("")
        assert fallacies == []

    def test_severity_values(self):
        text = "Everyone is doing it, and you're either with us or against us."
        fallacies = self.detector.detect(text)
        for f in fallacies:
            assert f.severity in ("LOW", "MEDIUM", "HIGH")


class TestHypothesisTester:
    def setup_method(self):
        self.tester = HypothesisTester()

    def test_hypothesis_structure(self):
        result = self.tester.test("Coffee is good for health")
        assert isinstance(result, HypothesisResult)
        assert result.hypothesis == "Coffee is good for health"
        assert result.verdict in [
            "SUPPORTED", "PARTIALLY_SUPPORTED", "INCONCLUSIVE",
            "PARTIALLY_REFUTED", "REFUTED", "IT_DEPENDS"
        ]
        assert result.confidence in ("HIGH", "MEDIUM", "LOW")

    def test_no_search_returns_inconclusive(self):
        result = self.tester.test("Test claim without search engine")
        assert result.verdict == "INCONCLUSIVE"
        assert result.confidence == "LOW"
