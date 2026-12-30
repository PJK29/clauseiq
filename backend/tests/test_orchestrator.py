from pathlib import Path
from uuid import uuid4

from app.agents.types import AnalystOutput, FindingProposal
from app.pipeline import orchestrator
from app.services.storage import LocalStore


SAMPLE = Path(__file__).resolve().parents[1] / "data" / "contracts" / "Northwind_Vendor_Services_Agreement.docx"


def test_orchestrator_builds_consensus_from_two_mocked_providers(tmp_path, monkeypatch):
    def proposal(clauses, matches, playbook, *, model=None):
        index = next(i for i, clause in enumerate(clauses) if "Limitation of Liability" in clause.text)
        return AnalystOutput(
            summary="One liability deviation found.",
            findings=[FindingProposal(
                clause_index=index,
                rule_id="liability_cap",
                title="Liability cap is outside the playbook baseline",
                severity="high",
                deviation="The cap uses three months of fees.",
                rationale="The playbook sets a twelve-month fee period.",
                redline_original_text="FEES PAID BY CUSTOMER IN THE THREE (3) MONTHS PRECEDING THE CLAIM",
                proposed_text="FEES PAID BY CUSTOMER IN THE TWELVE (12) MONTHS PRECEDING THE CLAIM",
                confidence=90,
            )],
        )

    def semantic_matches(clauses, playbook, *, encoder=None):
        return []

    def available_provider(label, analyzer, clauses, rule_matches, playbook, model):
        output = proposal(clauses, rule_matches, playbook, model=model)
        model_name = "mock-gemini" if label == "Gemini" else "mock-groq"
        return True, model_name, "", output

    monkeypatch.setattr(orchestrator, "_run_provider", available_provider)
    store = LocalStore(result_dir=tmp_path / "results", contract_dir=tmp_path / "contracts")
    result = orchestrator.run_analysis(uuid4(), SAMPLE, store=store, semantic_analyzer=semantic_matches)

    assert len(result.clauses) >= 8
    assert len(result.findings) == 1
    finding = result.findings[0]
    assert finding.redline is not None
    assert finding.consensus.detection_agreement == 100
    assert finding.consensus.rule_validation == 100
    assert finding.confidence.score >= 85
    assert store.get_analysis(result.id) is not None
    assert {agent.agent for agent in result.agents} == {
        "clause_extractor", "gemini_analyst", "groq_analyst", "huggingface_semantic_matcher"
    }


def test_all_seven_planted_deviations_keep_evidence_and_redlines(tmp_path, monkeypatch):
    examples = [
        ("liability_cap", "Limitation of Liability", "high", "THREE (3) MONTHS PRECEDING THE CLAIM", "Fees paid over the preceding twelve months."),
        ("termination_for_convenience", "Term and Termination", "medium", "7 days' written notice", "at least 30 days' written notice"),
        ("auto_renewal", "Term and Termination", "medium", "10 days prior to the end", "at least 30 days prior to the end, with penalty-free cancellation"),
        ("data_ownership", "Data Ownership", "critical", "owned by Vendor", "owned by Zycus or its customer; vendor use requires written authorization"),
        ("indemnification", "Indemnification", "high", "Customer shall indemnify", "Each party shall provide mutual indemnification obligations."),
        ("payment_terms", "Fees and Payment", "medium", "within 15 days of receipt", "within 30 days of receipt"),
        ("governing_law", "Governing Law", "medium", "jurisdiction in which Vendor's headquarters is located", "a mutually agreed neutral jurisdiction or a Zycus-favourable jurisdiction"),
    ]

    def all_findings(clauses, matches, playbook, *, model=None):
        findings = []
        for rule_id, title, severity, original, replacement in examples:
            index = next(i for i, clause in enumerate(clauses) if title in clause.text)
            findings.append(FindingProposal(
                clause_index=index,
                rule_id=rule_id,
                title=f"{rule_id.replace('_', ' ').title()} deviation",
                severity=severity,
                deviation=f"The contract departs from the {rule_id} playbook rule.",
                rationale=f"The evidence conflicts with the structured {rule_id} requirement.",
                redline_original_text=original,
                proposed_text=replacement,
                confidence=90,
            ))
        return AnalystOutput(summary="All seven planted deviations found.", findings=findings)

    def available_provider(label, analyzer, clauses, rule_matches, playbook, model):
        return True, f"mock-{label.lower()}", "", all_findings(clauses, rule_matches, playbook)

    monkeypatch.setattr(orchestrator, "_run_provider", available_provider)
    store = LocalStore(result_dir=tmp_path / "results", contract_dir=tmp_path / "contracts")
    result = orchestrator.run_analysis(
        uuid4(), SAMPLE, store=store,
        semantic_analyzer=lambda clauses, playbook, *, encoder=None: [],
    )

    assert {finding.rule_id for finding in result.findings} == {item[0] for item in examples}
    for finding in result.findings:
        assert finding.evidence and finding.evidence[0].text
        assert finding.deviation
        assert finding.severity
        assert finding.redline is not None
        assert finding.redline.explanation
        assert finding.redline.original_text.casefold() in finding.evidence[0].text.casefold()

