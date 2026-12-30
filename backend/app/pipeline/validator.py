"""Deterministic provenance and review checks for proposed findings."""

from dataclasses import dataclass
import re

from ..schemas import Finding, Severity


@dataclass(frozen=True)
class FindingValidation:
    valid: bool
    human_review_required: bool
    redline_accepted: bool
    flags: tuple[str, ...]
    reasons: tuple[str, ...]


def _normalize(text: str) -> str:
    return re.sub(r"\s+", " ", text).strip().casefold()


def validate_finding(finding: Finding, *, agent_disagreement: bool = False) -> FindingValidation:
    """Check evidence presence and whether redline source text is cited.

    This validates traceability, not the legal quality of replacement language.
    Semantic support remains the independent reviewer's responsibility.
    """
    flags: list[str] = []
    reasons: list[str] = []
    has_evidence = any(evidence.text.strip() for evidence in finding.evidence)

    if not has_evidence:
        flags.append("missing_evidence")
        reasons.append("No supporting contract text was attached to this finding.")

    redline_accepted = finding.redline is not None
    if finding.redline is not None:
        original = _normalize(finding.redline.original_text)
        cited_text = " ".join(_normalize(item.text) for item in finding.evidence)
        if not has_evidence or not original or original not in cited_text:
            flags.append("unsupported_redline")
            reasons.append("The redline's original text could not be located in the cited contract evidence.")
            redline_accepted = False

    if agent_disagreement:
        flags.append("agent_disagreement")
        reasons.append("Agent assessments disagree on this finding.")

    if finding.severity == Severity.CRITICAL or finding.severity == Severity.CRITICAL.value:
        reasons.append("Critical deviations always require human review.")

    return FindingValidation(
        valid=not flags,
        human_review_required=True,
        redline_accepted=redline_accepted,
        flags=tuple(flags),
        reasons=tuple(reasons),
    )
