from app.pipeline.confidence import calculate_confidence
from app.schemas import ConfidenceBand


def test_confidence_thresholds_and_weighting():
    high = calculate_confidence(evidence=100, playbook_match=100, reviewer_agreement=100, extraction_quality=100)
    assert high.score == 100
    assert high.band == ConfidenceBand.HIGH
    assert high.human_review_required is True

    review = calculate_confidence(evidence=65, playbook_match=65, reviewer_agreement=65, extraction_quality=65)
    assert review.band == ConfidenceBand.REVIEW_REQUIRED

    manual = calculate_confidence(evidence=64, playbook_match=64, reviewer_agreement=64, extraction_quality=64)
    assert manual.band == ConfidenceBand.MANUAL_ESCALATION


def test_confidence_overrides_are_recorded_even_for_high_score():
    result = calculate_confidence(
        evidence=100,
        playbook_match=100,
        reviewer_agreement=100,
        extraction_quality=100,
        missing_evidence=True,
        agent_disagreement=True,
        critical_deviation=True,
        unsupported_redline=True,
    )
    assert result.score == 100
    assert result.human_review_required is True
    assert len(result.reasons) == 4

