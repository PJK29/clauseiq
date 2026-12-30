from datetime import datetime, timezone
from uuid import uuid4

from app.schemas import (
    AnalysisResult,
    ConfidenceAssessment,
    ConfidenceBand,
    ConfidenceComponents,
    Finding,
    Redline,
    ReviewRequest,
    ReviewStatus,
    Severity,
)
from app.services.storage import LocalStore


def _analysis():
    now = datetime.now(timezone.utc)
    confidence = ConfidenceAssessment(
        score=90,
        band=ConfidenceBand.HIGH,
        components=ConfidenceComponents(evidence=100, playbook_match=90, reviewer_agreement=90, extraction_quality=80),
        human_review_required=True,
    )
    finding = Finding(
        rule_id="liability_cap",
        title="Liability cap",
        severity=Severity.HIGH,
        deviation="The cap period is shorter than the playbook baseline.",
        evidence=[],
        redline=Redline(original_text="Three months", proposed_text="Twelve months", explanation="Align with the playbook."),
        confidence=confidence,
        review_status=ReviewStatus.REQUIRED,
    )
    return AnalysisResult(
        contract_id=uuid4(),
        contract_name="sample.docx",
        playbook_id="zycus_standard",
        status="needs_review",
        created_at=now,
        completed_at=now,
        findings=[finding],
    )


def test_analysis_and_review_are_persisted_as_json_and_csv(tmp_path):
    store = LocalStore(result_dir=tmp_path / "results", contract_dir=tmp_path / "contracts")
    analysis = _analysis()
    store.save_analysis(analysis)

    loaded = store.get_analysis(analysis.id)
    assert loaded is not None
    assert loaded.findings[0].rule_id == "liability_cap"
    assert store.history_csv_path().is_file()

    record = store.save_review(
        analysis.id,
        analysis.findings[0].id,
        ReviewRequest(decision="edit", edited_redline="Updated replacement language", note="Reviewed."),
    )
    assert record is not None
    updated = store.get_analysis(analysis.id)
    assert updated is not None
    assert updated.findings[0].review_status == ReviewStatus.EDITED
    assert updated.findings[0].redline.proposed_text == "Updated replacement language"
    assert store.review_csv_path().is_file()


def test_contract_upload_registry_resolves_uploaded_file(tmp_path):
    store = LocalStore(result_dir=tmp_path / "results", contract_dir=tmp_path / "contracts")
    record = store.add_contract("vendor.txt", b"1. Term. The agreement begins.", "text/plain")
    contract_path = store.contract_path(record.id)
    assert contract_path is not None
    assert contract_path.read_bytes() == b"1. Term. The agreement begins."
    assert any(item.id == record.id for item in store.list_contracts().items)

