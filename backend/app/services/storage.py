"""Local JSON and CSV persistence for contracts, analyses, and reviews."""

import csv
import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Optional
from uuid import UUID, uuid4, uuid5, NAMESPACE_URL

from ..schemas import (
    AnalysisResult,
    ContractListResponse,
    ContractRecord,
    Finding,
    ReviewRecord,
    ReviewRequest,
    ReviewStatus,
)


BACKEND_ROOT = Path(__file__).resolve().parents[2]
CONTRACT_DIR = BACKEND_ROOT / "data" / "contracts"
RESULT_DIR = BACKEND_ROOT / "data" / "results"
SAMPLE_ID = uuid5(NAMESPACE_URL, "clauseiq:Northwind_Vendor_Services_Agreement.docx")


class LocalStore:
    """Small local store intended for this single-user prototype."""

    def __init__(self, result_dir: Path = RESULT_DIR, contract_dir: Path = CONTRACT_DIR):
        self.result_dir = result_dir
        self.contract_dir = contract_dir
        self.result_dir.mkdir(parents=True, exist_ok=True)
        self.contract_dir.mkdir(parents=True, exist_ok=True)

    @property
    def contracts_index(self) -> Path:
        return self.result_dir / "contracts.json"

    def _contract_rows(self) -> list[dict]:
        if not self.contracts_index.exists():
            return []
        return json.loads(self.contracts_index.read_text(encoding="utf-8"))

    def _write_contract_rows(self, rows: list[dict]) -> None:
        self.contracts_index.write_text(json.dumps(rows, indent=2), encoding="utf-8")

    def add_contract(self, filename: str, content: bytes, content_type: Optional[str]) -> ContractRecord:
        contract_id = uuid4()
        upload_dir = self.contract_dir / "uploads"
        upload_dir.mkdir(parents=True, exist_ok=True)
        safe_name = Path(filename).name
        stored_name = f"{contract_id}_{safe_name}"
        (upload_dir / stored_name).write_bytes(content)
        uploaded_at = datetime.now(timezone.utc)
        rows = self._contract_rows()
        rows.append({
            "id": str(contract_id),
            "filename": safe_name,
            "stored_name": stored_name,
            "content_type": content_type,
            "uploaded_at": uploaded_at.isoformat(),
        })
        self._write_contract_rows(rows)
        return ContractRecord(id=contract_id, filename=safe_name, uploaded_at=uploaded_at)

    def list_contracts(self) -> ContractListResponse:
        rows = self._contract_rows()
        items = [
            ContractRecord(id=UUID(row["id"]), filename=row["filename"], uploaded_at=datetime.fromisoformat(row["uploaded_at"]))
            for row in rows
        ]
        sample_path = self.contract_dir / "Northwind_Vendor_Services_Agreement.docx"
        if sample_path.is_file():
            items.append(ContractRecord(
                id=SAMPLE_ID,
                filename=sample_path.name,
                uploaded_at=datetime.fromtimestamp(sample_path.stat().st_mtime, timezone.utc),
                is_sample=True,
            ))
        items.sort(key=lambda item: item.uploaded_at, reverse=True)
        return ContractListResponse(items=items, total=len(items))

    def contract_path(self, contract_id: UUID) -> Optional[Path]:
        if contract_id == SAMPLE_ID:
            sample_path = self.contract_dir / "Northwind_Vendor_Services_Agreement.docx"
            return sample_path if sample_path.is_file() else None
        for row in self._contract_rows():
            if row["id"] == str(contract_id):
                path = self.contract_dir / "uploads" / row["stored_name"]
                return path if path.is_file() else None
        return None

    def save_analysis(self, analysis: AnalysisResult) -> None:
        path = self.result_dir / f"{analysis.id}.json"
        path.write_text(json.dumps(analysis.model_dump(mode="json"), indent=2), encoding="utf-8")
        self._rebuild_history_csv()

    def get_analysis(self, analysis_id: UUID) -> Optional[AnalysisResult]:
        path = self.result_dir / f"{analysis_id}.json"
        if not path.is_file():
            return None
        return AnalysisResult.model_validate_json(path.read_text(encoding="utf-8"))

    def list_analyses(self) -> list[AnalysisResult]:
        analyses = []
        for path in self.result_dir.glob("*.json"):
            if path.name == "contracts.json":
                continue
            try:
                analyses.append(AnalysisResult.model_validate_json(path.read_text(encoding="utf-8")))
            except (ValueError, OSError):
                continue
        return sorted(analyses, key=lambda item: item.created_at, reverse=True)

    def save_review(self, analysis_id: UUID, finding_id: UUID, request: ReviewRequest) -> Optional[ReviewRecord]:
        analysis = self.get_analysis(analysis_id)
        if analysis is None:
            return None
        finding_index = next((index for index, finding in enumerate(analysis.findings) if finding.id == finding_id), None)
        if finding_index is None:
            return None

        statuses = {"approve": ReviewStatus.APPROVED, "reject": ReviewStatus.REJECTED, "edit": ReviewStatus.EDITED}
        if request.decision == "edit" and not request.edited_redline:
            raise ValueError("edited_redline is required when decision is edit.")
        status = statuses[request.decision]
        findings = list(analysis.findings)
        finding = findings[finding_index]
        updated_redline = finding.redline
        if request.decision == "edit" and updated_redline is None:
            raise ValueError("This finding has no proposed redline to edit.")
        if request.decision == "edit" and updated_redline is not None:
            updated_redline = updated_redline.model_copy(update={"proposed_text": request.edited_redline})
        findings[finding_index] = finding.model_copy(update={"review_status": status, "redline": updated_redline})
        updated_analysis = analysis.model_copy(update={"findings": findings})
        self.save_analysis(updated_analysis)

        record = ReviewRecord(
            id=uuid4(),
            analysis_id=analysis_id,
            finding_id=finding_id,
            decision=request.decision,
            status=status,
            edited_redline=request.edited_redline,
            note=request.note,
            reviewed_at=datetime.now(timezone.utc),
        )
        self._append_review_csv(record)
        return record

    def _rebuild_history_csv(self) -> None:
        path = self.result_dir / "history.csv"
        fields = ["analysis_id", "contract_id", "contract_name", "status", "created_at", "finding_count"]
        with path.open("w", newline="", encoding="utf-8") as csv_file:
            writer = csv.DictWriter(csv_file, fieldnames=fields)
            writer.writeheader()
            for analysis in self.list_analyses():
                writer.writerow({
                    "analysis_id": str(analysis.id),
                    "contract_id": str(analysis.contract_id),
                    "contract_name": analysis.contract_name,
                    "status": analysis.status,
                    "created_at": analysis.created_at.isoformat(),
                    "finding_count": len(analysis.findings),
                })

    def _append_review_csv(self, record: ReviewRecord) -> None:
        path = self.result_dir / "reviews.csv"
        fields = ["id", "analysis_id", "finding_id", "decision", "status", "edited_redline", "note", "reviewed_at"]
        exists = path.exists()
        with path.open("a", newline="", encoding="utf-8") as csv_file:
            writer = csv.DictWriter(csv_file, fieldnames=fields)
            if not exists:
                writer.writeheader()
            writer.writerow({key: str(value) if value is not None else "" for key, value in record.model_dump(mode="json").items()})

    def history_csv_path(self) -> Path:
        self._rebuild_history_csv()
        return self.result_dir / "history.csv"

    def review_csv_path(self) -> Path:
        path = self.result_dir / "reviews.csv"
        if not path.exists():
            fields = ["id", "analysis_id", "finding_id", "decision", "status", "edited_redline", "note", "reviewed_at"]
            with path.open("w", newline="", encoding="utf-8") as csv_file:
                csv.writer(csv_file).writerow(fields)
        return path
