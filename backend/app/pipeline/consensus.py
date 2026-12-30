"""Compare Groq and Gemini findings and attach the non-voting HF semantic signal."""

import re
from statistics import mean
from typing import Sequence

from ..schemas import AgentFinding, ConsensusMetrics
from .rule_validation import RuleValidationResult, validation_score


def _normalize(text: str) -> str:
    return re.sub(r"\s+", " ", text).strip().casefold()


def _evidence_supported(candidate: AgentFinding, source_clause: str) -> bool:
    evidence = _normalize(candidate.evidence or candidate.original_text or "")
    return bool(evidence) and evidence in _normalize(source_clause)


def _span_overlap(left: str, right: str) -> float:
    a, b = _normalize(left), _normalize(right)
    if not a or not b:
        return 0.0
    if a in b or b in a:
        return 1.0
    a_words, b_words = set(re.findall(r"\w+", a)), set(re.findall(r"\w+", b))
    if not a_words or not b_words:
        return 0.0
    return len(a_words & b_words) / len(a_words | b_words)


def compare_findings(
    llm_findings: Sequence[AgentFinding],
    *,
    source_clause: str,
    available_llm_agents: int,
    semantic_matches: Sequence[AgentFinding] = (),
    rule_validation: RuleValidationResult,
) -> ConsensusMetrics:
    """Calculate consensus measures without treating embeddings as a legal vote."""
    detections = len(llm_findings)
    detection_agreement = min(100.0, (detections / 2) * 100)
    support_values = [100.0 if _evidence_supported(item, source_clause) else 0.0 for item in llm_findings]
    if not support_values:
        evidence_agreement = 0.0
    elif len(support_values) == 1:
        evidence_agreement = support_values[0] * 0.5
    else:
        overlap = _span_overlap(
            llm_findings[0].evidence or llm_findings[0].original_text or "",
            llm_findings[1].evidence or llm_findings[1].original_text or "",
        )
        evidence_agreement = mean(support_values) * (0.5 + 0.5 * overlap)

    risk_levels = [item.risk_level for item in llm_findings if item.risk_level is not None]
    severity_agreement = 100.0 if len(set(risk_levels)) <= 1 else 0.0
    redlines = [item.suggested_redline for item in llm_findings if item.suggested_redline]
    if len(redlines) < 2:
        redline_agreement = 50.0 if redlines else 0.0
    else:
        redline_agreement = 100.0 if _normalize(redlines[0]) == _normalize(redlines[1]) else 0.0

    rule_score = validation_score(rule_validation, deviation_detected=True)
    semantic_score = max((item.semantic_similarity or 0 for item in semantic_matches), default=None)
    if semantic_score == 0:
        semantic_score = None
    detected_by = list(dict.fromkeys(item.agent for item in llm_findings))
    if available_llm_agents < 2:
        label = "single_provider" if detections else "provider_unavailable"
    elif detections == 2:
        label = "unanimous"
    else:
        label = "partial_agreement"

    return ConsensusMetrics(
        detection_agreement=detection_agreement,
        evidence_agreement=round(evidence_agreement, 2),
        rule_validation=rule_score,
        rule_validation_status=rule_validation.status,
        semantic_match=semantic_score,
        severity_agreement=severity_agreement,
        redline_agreement=redline_agreement,
        detections=detections,
        available_llm_agents=available_llm_agents,
        expected_llm_agents=2,
        detected_by=detected_by,
        consensus_label=label,
    )
