"""Coordinate three provider perspectives, consensus, validation, and persistence."""

from datetime import datetime, timezone
import logging
from pathlib import Path
from statistics import mean
from typing import Callable, Sequence
from uuid import UUID

from ..agents.analyst import analyze_playbook
from ..agents.extractor import extract_contract
from ..agents.groq_analyst import analyze_with_groq
from ..agents.huggingface_matcher import MODEL_NAME, find_semantic_rule_matches
from ..agents.redline import build_redline
from ..agents.types import AnalystOutput, FindingProposal
from ..config import LLMConfigurationError, get_groq_settings, get_llm_settings
from ..schemas import (
    AgentAssessment,
    AgentFinding,
    AnalysisResult,
    ClauseRuleMatch,
    ConfidenceAssessment,
    ExtractedClause,
    Finding,
    ReviewStatus,
    Severity,
)
from ..services.playbook_matcher import load_playbook, match_clause_to_rules
from ..services.storage import LocalStore
from .confidence import calculate_confidence
from .consensus import compare_findings
from .rule_validation import validate_rule_clause
from .validator import validate_finding


logger = logging.getLogger(__name__)


def _proposal_findings(
    output: AnalystOutput,
    provider: str,
    agent_name: str,
    clauses: Sequence[ExtractedClause],
) -> list[AgentFinding]:
    findings: list[AgentFinding] = []
    for proposal in output.findings:
        if proposal.clause_index >= len(clauses):
            continue
        clause = clauses[proposal.clause_index]
        findings.append(AgentFinding(
            agent=agent_name,
            provider=provider,
            clause_id=clause.id,
            rule_id=proposal.rule_id,
            deviation_detected=True,
            original_text=proposal.redline_original_text,
            reason=proposal.rationale or proposal.deviation,
            risk_level=Severity(proposal.severity),
            suggested_redline=proposal.proposed_text,
            self_assessed_confidence=proposal.confidence,
            evidence=proposal.redline_original_text,
        ))
    return findings


def _analysis_confidence(findings: list[Finding]) -> ConfidenceAssessment | None:
    if not findings:
        return None
    components = {
        name: mean(getattr(item.confidence.components, name) for item in findings)
        for name in ("detection_agreement", "evidence_agreement", "rule_validation")
    }
    return calculate_confidence(**components, agent_disagreement=any("agent_disagreement" in item.flags for item in findings))


def _run_provider(
    label: str,
    analyzer: Callable,
    clauses: Sequence[ExtractedClause],
    rule_matches: Sequence[ClauseRuleMatch],
    playbook: dict,
    model,
) -> tuple[bool, str, str, AnalystOutput | None]:
    model_name = ""
    try:
        if label == "Groq":
            model_name, _ = get_groq_settings()
        else:
            model_name, _ = get_llm_settings()
        output = analyzer(clauses, rule_matches, playbook, model=model)
        return True, model_name, "", output
    except LLMConfigurationError as exc:
        return False, "", str(exc), None
    except Exception as exc:
        logger.exception("%s analysis provider failed", label)
        issue = f"{label} analysis failed with {type(exc).__name__}. Check the backend terminal for details."
        return False, model_name, issue, None


def run_analysis(
    contract_id: UUID,
    contract_path: str | Path,
    *,
    playbook_id: str = "zycus_standard",
    contract_name: str | None = None,
    store: LocalStore | None = None,
    gemini_model=None,
    groq_model=None,
    semantic_encoder=None,
    gemini_analyzer: Callable = analyze_playbook,
    groq_analyzer: Callable = analyze_with_groq,
    semantic_analyzer: Callable = find_semantic_rule_matches,
) -> AnalysisResult:
    """Run local extraction, Groq/Gemini analysis, HF semantic matching, and consensus."""
    created_at = datetime.now(timezone.utc)
    parsed, clauses = extract_contract(contract_path)
    playbook = load_playbook()
    deterministic_matches = match_clause_to_rules(clauses)
    warnings: list[str] = []

    semantic_available = False
    semantic_findings: list[AgentFinding] = []
    try:
        semantic_findings = semantic_analyzer(clauses, playbook, encoder=semantic_encoder)
        semantic_available = True
    except Exception:
        logger.exception("Hugging Face semantic matching provider failed")
        warnings.append("Hugging Face semantic matching is unavailable; it is not counted as a negative vote.")

    combined_pairs = {(str(item.clause_id), item.rule_id) for item in deterministic_matches}
    combined_pairs.update((str(item.clause_id), item.rule_id) for item in semantic_findings)
    clauses_by_id = {str(clause.id): clause for clause in clauses}
    rule_matches = list(deterministic_matches)
    known_pairs = {(str(item.clause_id), item.rule_id) for item in rule_matches}
    for clause_id, rule_id in combined_pairs - known_pairs:
        clause = clauses_by_id[clause_id]
        rule_matches.append(ClauseRuleMatch(clause_id=clause.id, rule_id=rule_id, matched_terms=["huggingface_semantic_match"]))

    gemini_available, gemini_model_name, gemini_issue, gemini_output = _run_provider(
        "Gemini", gemini_analyzer, clauses, rule_matches, playbook, gemini_model
    )
    groq_available, groq_model_name, groq_issue, groq_output = _run_provider(
        "Groq", groq_analyzer, clauses, rule_matches, playbook, groq_model
    )
    if not gemini_available:
        warnings.append(gemini_issue)
    if not groq_available:
        warnings.append(groq_issue)

    gemini_findings = _proposal_findings(gemini_output, "Google Gemini", "gemini_analyst", clauses) if gemini_output else []
    groq_findings = _proposal_findings(groq_output, "Groq", "groq_analyst", clauses) if groq_output else []
    llm_findings = gemini_findings + groq_findings
    by_pair: dict[tuple[str, str], list[AgentFinding]] = {}
    provider_seen: set[tuple[str, str, str]] = set()
    for item in llm_findings:
        pair = (str(item.clause_id), item.rule_id)
        unique_key = (pair[0], pair[1], item.agent)
        if pair in combined_pairs and unique_key not in provider_seen:
            by_pair.setdefault(pair, []).append(item)
            provider_seen.add(unique_key)

    available_count = int(gemini_available) + int(groq_available)
    findings: list[Finding] = []
    for (clause_id, rule_id), votes in by_pair.items():
        clause = clauses_by_id[clause_id]
        semantic_votes = [item for item in semantic_findings if str(item.clause_id) == clause_id and item.rule_id == rule_id]
        rule_result = validate_rule_clause(rule_id, clause.text)
        metrics = compare_findings(
            votes,
            source_clause=clause.text,
            available_llm_agents=available_count,
            semantic_matches=semantic_votes,
            rule_validation=rule_result,
        )
        preferred = next((item for item in votes if item.agent == "gemini_analyst"), votes[0])
        preferred_output = gemini_output if preferred.agent == "gemini_analyst" else groq_output
        proposal = next(
            proposal for proposal in preferred_output.findings
            if proposal.rule_id == rule_id and clauses[proposal.clause_index].id == clause.id
        )
        redline = build_redline(proposal)
        confidence = calculate_confidence(
            detection_agreement=metrics.detection_agreement,
            evidence_agreement=metrics.evidence_agreement,
            rule_validation=metrics.rule_validation,
            missing_evidence=metrics.evidence_agreement == 0,
            critical_deviation=preferred.risk_level == Severity.CRITICAL,
        )
        finding = Finding(
            rule_id=rule_id,
            title=proposal.title,
            severity=preferred.risk_level or Severity.MEDIUM,
            deviation=proposal.deviation,
            evidence=clause.evidence,
            redline=redline,
            confidence=confidence,
            consensus=metrics,
            review_status=ReviewStatus.REQUIRED,
        )
        actual_disagreement = available_count == 2 and (
            metrics.detection_agreement < 100 or metrics.evidence_agreement < 100
        )
        traceability = validate_finding(finding, agent_disagreement=actual_disagreement)
        confidence = calculate_confidence(
            detection_agreement=metrics.detection_agreement,
            evidence_agreement=metrics.evidence_agreement,
            rule_validation=metrics.rule_validation,
            missing_evidence=metrics.evidence_agreement == 0,
            agent_disagreement=actual_disagreement,
            critical_deviation=preferred.risk_level == Severity.CRITICAL,
            unsupported_redline=not traceability.redline_accepted,
        )
        flags = list(traceability.flags)
        if metrics.detection_agreement < 100:
            flags.append("agent_disagreement" if available_count == 2 else "limited_provider_consensus")
        if metrics.evidence_agreement < 100:
            flags.append("evidence_disagreement")
        if metrics.redline_agreement == 0 and len(votes) > 1:
            flags.append("redline_disagreement")
        if metrics.severity_agreement == 0:
            flags.append("severity_disagreement")
        if metrics.rule_validation_status == "uncertain":
            flags.append("rule_validation_uncertain")
        elif metrics.rule_validation == 0:
            flags.append("rule_validation_disagrees")
        if not semantic_available:
            flags.append("semantic_agent_unavailable")
        if not traceability.redline_accepted:
            flags.append("unsupported_redline")
        findings.append(finding.model_copy(update={
            "redline": redline if traceability.redline_accepted else None,
            "confidence": confidence,
            "flags": list(dict.fromkeys(flags)),
        }))

    if available_count < 2:
        warnings.append("Full Groq/Gemini consensus is unavailable; scores reflect the missing provider as reduced corroboration, not a negative vote.")
    if available_count == 0:
        warnings.append("No LLM analysis provider is available. No contract findings were generated.")

    agents = [
        AgentAssessment(
            agent="clause_extractor",
            outcome="completed" if clauses else "no_clauses",
            provider="local deterministic parser",
            summary=f"Parsed {len(clauses)} clause segments with exact source evidence.",
            confidence=100 if clauses else 0,
        ),
        AgentAssessment(
            agent="gemini_analyst",
            outcome="completed" if gemini_available else "unavailable",
            provider="Google Gemini",
            model=gemini_model_name or None,
            available=gemini_available,
            summary=gemini_output.summary if gemini_output else gemini_issue,
            confidence=mean([item.self_assessed_confidence for item in gemini_findings]) if gemini_findings else None,
            findings=gemini_findings,
        ),
        AgentAssessment(
            agent="groq_analyst",
            outcome="completed" if groq_available else "unavailable",
            provider="Groq",
            model=groq_model_name or None,
            available=groq_available,
            summary=groq_output.summary if groq_output else groq_issue,
            confidence=mean([item.self_assessed_confidence for item in groq_findings]) if groq_findings else None,
            findings=groq_findings,
        ),
        AgentAssessment(
            agent="huggingface_semantic_matcher",
            outcome="completed" if semantic_available else "unavailable",
            provider="Hugging Face local embeddings",
            model=MODEL_NAME,
            available=semantic_available,
            summary=(f"Returned {len(semantic_findings)} semantic rule candidates. Similarity is a retrieval signal, not a deviation vote."
                     if semantic_available else "Local embedding model is unavailable; this does not count against findings."),
            findings=semantic_findings,
        ),
    ]
    now = datetime.now(timezone.utc)
    result = AnalysisResult(
        contract_id=contract_id,
        contract_name=contract_name or parsed.filename,
        playbook_id=playbook_id,
        status="failed" if available_count == 0 else ("needs_review" if findings else "completed"),
        created_at=created_at,
        completed_at=now,
        clauses=clauses,
        rule_matches=rule_matches,
        findings=findings,
        agents=agents,
        overall_confidence=_analysis_confidence(findings),
        warnings=warnings,
    )
    if store is not None:
        store.save_analysis(result)
    return result
