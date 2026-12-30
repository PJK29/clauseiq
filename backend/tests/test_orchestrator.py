from pathlib import Path
from uuid import uuid4

from app.agents.types import AnalystOutput, FindingProposal, ReviewerCheck, ReviewerOutput
from app.pipeline import orchestrator
from app.services.storage import LocalStore


SAMPLE = Path(__file__).resolve().parents[1] / "data" / "contracts" / "Northwind_Vendor_Services_Agreement.docx"


def test_orchestrator_runs_with_mocked_agents_and_saves_result(tmp_path, monkeypatch):
    def analyst(clauses, matches, playbook, *, model=None):
        index = next(i for i, clause in enumerate(clauses) if "Limitation of Liability" in clause.text)
        return AnalystOutput(
            summary="One liability deviation found.",
            findings=[FindingProposal(
                clause_index=index,
                rule_id="liability_cap",
                title="Liability cap is below the playbook baseline",
                severity="high",
                deviation="The cap uses three months of fees.",
                rationale="The playbook baseline uses a twelve-month fee period.",
                redline_original_text="FEES PAID BY CUSTOMER IN THE THREE (3) MONTHS PRECEDING THE CLAIM",
                proposed_text="FEES PAID BY CUSTOMER IN THE TWELVE (12) MONTHS PRECEDING THE CLAIM",
            )],
        )

    def reviewer(clauses, findings, playbook, *, model=None):
        return ReviewerOutput(checks=[ReviewerCheck(
            finding_index=0,
            agrees=True,
            evidence_supported=True,
            rule_match_supported=True,
            redline_supported=True,
            rationale="The evidence and rule mapping support the proposed finding.",
        )])

    monkeypatch.setattr(orchestrator, "analyze_playbook", analyst)
    monkeypatch.setattr(orchestrator, "review_findings", reviewer)
    store = LocalStore(result_dir=tmp_path / "results", contract_dir=tmp_path / "contracts")
    result = orchestrator.run_analysis(uuid4(), SAMPLE, store=store)

    assert len(result.clauses) >= 8
    assert len(result.findings) == 1
    assert result.findings[0].redline is not None
    assert result.findings[0].confidence.score >= 85
    assert store.get_analysis(result.id) is not None

