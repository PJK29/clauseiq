from uuid import uuid4

from app.pipeline.consensus import compare_findings
from app.pipeline.rule_validation import RuleValidationResult
from app.schemas import AgentFinding


def _vote(agent, evidence="7 days' written notice", redline="at least 30 days' written notice"):
    return AgentFinding(
        agent=agent,
        provider=agent,
        clause_id=uuid4(),
        rule_id="termination_for_convenience",
        deviation_detected=True,
        original_text=evidence,
        reason="The notice period is below the playbook baseline.",
        evidence=evidence,
        suggested_redline=redline,
    )


def test_unanimous_llm_votes_and_valid_evidence_score_fully():
    result = compare_findings(
        [_vote("groq_analyst"), _vote("gemini_analyst")],
        source_clause="Either party may terminate for convenience upon 7 days' written notice.",
        available_llm_agents=2,
        rule_validation=RuleValidationResult("violation", "Seven days is below thirty days."),
    )
    assert result.detection_agreement == 100
    assert result.evidence_agreement == 100
    assert result.rule_validation == 100
    assert result.consensus_label == "unanimous"


def test_missing_provider_is_reduced_corroboration_not_a_no_vote():
    result = compare_findings(
        [_vote("gemini_analyst")],
        source_clause="Either party may terminate for convenience upon 7 days' written notice.",
        available_llm_agents=1,
        rule_validation=RuleValidationResult("violation", "Seven days is below thirty days."),
    )
    assert result.detection_agreement == 50
    assert result.evidence_agreement == 50
    assert result.consensus_label == "single_provider"

