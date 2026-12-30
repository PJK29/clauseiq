from uuid import uuid4

from app.pipeline.validator import validate_finding
from app.schemas import (
    ClauseEvidence,
    ConfidenceAssessment,
    ConfidenceBand,
    ConfidenceComponents,
    Finding,
    Redline,
    Severity,
)


def _confidence():
    return ConfidenceAssessment(
        score=90,
        band=ConfidenceBand.HIGH,
        components=ConfidenceComponents(evidence=100, playbook_match=90, reviewer_agreement=90, extraction_quality=80),
        human_review_required=True,
    )


def test_validator_accepts_redline_when_original_is_in_cited_evidence():
    finding = Finding(
        rule_id="liability_cap",
        title="Liability cap",
        severity=Severity.HIGH,
        deviation="The cap is three months.",
        evidence=[ClauseEvidence(text="Fees paid by Customer in the three months preceding the claim.")],
        redline=Redline(
            original_text="Fees paid by Customer in the three months preceding the claim",
            proposed_text="Fees paid by Customer in the preceding 12 months",
            explanation="Align the cap with the playbook.",
        ),
        confidence=_confidence(),
    )
    result = validate_finding(finding)
    assert result.valid is True
    assert result.redline_accepted is True


def test_validator_rejects_unanchored_redline_and_requires_review():
    finding = Finding(
        rule_id="liability_cap",
        title="Liability cap",
        severity=Severity.HIGH,
        deviation="The clause has no cited matching original text.",
        evidence=[ClauseEvidence(text="The contract says something else entirely.")],
        redline=Redline(
            original_text="Unrelated source text",
            proposed_text="Replacement text",
            explanation="Test.",
        ),
        confidence=_confidence(),
    )
    result = validate_finding(finding)
    assert result.valid is False
    assert result.redline_accepted is False
    assert "unsupported_redline" in result.flags
    assert result.human_review_required is True

