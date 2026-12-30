"""Coordinate extraction, playbook analysis, redlining, review, and confidence."""

from datetime import datetime, timezone
from pathlib import Path
from statistics import mean
from uuid import UUID

from ..agents.analyst import analyze_playbook
from ..agents.extractor import extract_contract
from ..agents.redline import build_redline
from ..agents.reviewer import review_findings
from ..agents.types import ReviewerCheck
from ..schemas import (
    AgentAssessment,
    AnalysisResult,
    ConfidenceAssessment,
    ExtractedClause,
    Finding,
    ReviewStatus,
    Severity,
)
from ..services.playbook_matcher import load_playbook, match_clause_to_rules
from ..services.storage import LocalStore
from .confidence import calculate_confidence
from .validator import validate_finding


def _overall_confidence(findings: list[Finding]) -> ConfidenceAssessment | None:
    if not findings:
        return None
    component_values = {
        key: mean(getattr(finding.confidence.components, key) for finding in findings)
        for key in ("evidence", "playbook_match", "reviewer_agreement", "extraction_quality")
    }
    return calculate_confidence(**component_values, agent_disagreement=any("agent_disagreement" in item.flags for item in findings))


def run_analysis(
    contract_id: UUID,
    contract_path: str | Path,
    *,
    playbook_id: str = "zycus_standard",
    contract_name: str | None = None,
    store: LocalStore | None = None,
    analyst_model=None,
    reviewer_model=None,
) -> AnalysisResult:
    """Run the whole analysis with two LLM calls at most, then persist it."""
    created_at = datetime.now(timezone.utc)
    parsed, clauses = extract_contract(contract_path)
    playbook = load_playbook()
    rule_matches = match_clause_to_rules(clauses)
    analyst_output = analyze_playbook(clauses, rule_matches, playbook, model=analyst_model)

    finding_clauses: list[ExtractedClause] = []
    findings: list[Finding] = []
    mapped_pairs = {(str(match.clause_id), match.rule_id) for match in rule_matches}
    for proposal in analyst_output.findings:
        clause = clauses[proposal.clause_index]
        if (str(clause.id), proposal.rule_id) not in mapped_pairs:
            continue
        redline = build_redline(proposal)
        finding = Finding(
            rule_id=proposal.rule_id,
            title=proposal.title,
            severity=Severity(proposal.severity),
            deviation=proposal.deviation,
            evidence=clause.evidence,
            redline=redline,
            confidence=calculate_confidence(evidence=100, playbook_match=100, reviewer_agreement=50, extraction_quality=90),
            review_status=ReviewStatus.REQUIRED,
        )
        findings.append(finding)
        finding_clauses.append(clause)

    reviewer_output = review_findings(clauses, findings, playbook, model=reviewer_model)
    checks_by_index = {check.finding_index: check for check in reviewer_output.checks}
    finalized: list[Finding] = []
    reviewer_checks: list[ReviewerCheck] = []
    for index, finding in enumerate(findings):
        check = checks_by_index.get(index)
        if check is None:
            check = ReviewerCheck(
                finding_index=index,
                agrees=False,
                evidence_supported=False,
                rule_match_supported=False,
                redline_supported=False,
                rationale="Independent reviewer returned no assessment for this finding.",
            )
        reviewer_checks.append(check)
        validation = validate_finding(finding, agent_disagreement=not check.agrees)
        unsupported_redline = finding.redline is not None and (
            not check.redline_supported or not validation.redline_accepted
        )
        flags = list(validation.flags)
        if not check.evidence_supported and "missing_evidence" not in flags:
            flags.append("evidence_disputed")
        if not check.rule_match_supported:
            flags.append("rule_match_disputed")
        if not check.agrees and "agent_disagreement" not in flags:
            flags.append("agent_disagreement")
        if unsupported_redline and "unsupported_redline" not in flags:
            flags.append("unsupported_redline")

        confidence = calculate_confidence(
            evidence=100 if check.evidence_supported else 0,
            playbook_match=100 if check.rule_match_supported else 0,
            reviewer_agreement=100 if check.agrees and check.evidence_supported and check.rule_match_supported else 0,
            extraction_quality=90 if finding_clauses[index].text else 0,
            missing_evidence=not finding.evidence,
            agent_disagreement=not check.agrees or not check.evidence_supported or not check.rule_match_supported,
            critical_deviation=finding.severity == Severity.CRITICAL,
            unsupported_redline=unsupported_redline,
        )
        finalized.append(finding.model_copy(update={
            "redline": None if unsupported_redline else finding.redline,
            "confidence": confidence,
            "flags": flags,
            "review_status": ReviewStatus.REQUIRED if flags or confidence.band != "high" else ReviewStatus.NOT_REVIEWED,
        }))

    now = datetime.now(timezone.utc)
    analyst_ids = [finding.id for finding in finalized]
    agents = [
        AgentAssessment(
            agent="clause_extractor",
            outcome="completed" if clauses else "no_clauses",
            summary=f"Parsed {len(clauses)} clause segments with source text.",
            confidence=90 if clauses else 0,
        ),
        AgentAssessment(
            agent="playbook_analyst_and_redline_generator",
            outcome="completed",
            summary=analyst_output.summary,
            confidence=mean([finding.confidence.components.playbook_match for finding in finalized]) if finalized else 100,
            finding_ids=analyst_ids,
        ),
        AgentAssessment(
            agent="independent_reviewer",
            outcome="disagreement" if any(not check.agrees for check in reviewer_checks) else "completed",
            summary="; ".join(check.rationale for check in reviewer_checks) or "No findings required independent review.",
            confidence=mean([100 if check.agrees else 0 for check in reviewer_checks]) if reviewer_checks else 100,
            finding_ids=analyst_ids,
            disagreement_notes=[check.rationale for check in reviewer_checks if not check.agrees],
        ),
    ]
    result = AnalysisResult(
        contract_id=contract_id,
        contract_name=contract_name or parsed.filename,
        playbook_id=playbook_id,
        status="needs_review" if finalized else "completed",
        created_at=created_at,
        completed_at=now,
        clauses=clauses,
        rule_matches=rule_matches,
        findings=finalized,
        agents=agents,
        overall_confidence=_overall_confidence(finalized),
    )
    if store is not None:
        store.save_analysis(result)
    return result
