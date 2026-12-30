"""Deterministic confidence scoring from the documented heuristic."""

from ..schemas import ConfidenceAssessment, ConfidenceBand, ConfidenceComponents


def calculate_confidence(
    *,
    evidence: float,
    playbook_match: float,
    reviewer_agreement: float,
    extraction_quality: float,
    missing_evidence: bool = False,
    agent_disagreement: bool = False,
    critical_deviation: bool = False,
    unsupported_redline: bool = False,
) -> ConfidenceAssessment:
    """Score a finding on a 0–100 heuristic scale and preserve review overrides."""
    components = ConfidenceComponents(
        evidence=evidence,
        playbook_match=playbook_match,
        reviewer_agreement=reviewer_agreement,
        extraction_quality=extraction_quality,
    )
    score = round(
        0.35 * components.evidence
        + 0.25 * components.playbook_match
        + 0.25 * components.reviewer_agreement
        + 0.15 * components.extraction_quality,
        2,
    )

    if score >= 85:
        band = ConfidenceBand.HIGH
    elif score >= 65:
        band = ConfidenceBand.REVIEW_REQUIRED
    else:
        band = ConfidenceBand.MANUAL_ESCALATION

    reasons: list[str] = []
    if missing_evidence:
        reasons.append("Supporting clause evidence is missing.")
    if agent_disagreement:
        reasons.append("Agent assessments disagree.")
    if critical_deviation:
        reasons.append("Critical deviations always require human review.")
    if unsupported_redline:
        reasons.append("The proposed redline failed evidence validation and must not be used.")

    # Every result remains subject to human approval, including high-confidence suggestions.
    return ConfidenceAssessment(
        score=score,
        band=band,
        components=components,
        human_review_required=True,
        reasons=reasons,
    )
