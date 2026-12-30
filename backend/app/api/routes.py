"""HTTP endpoints for contract upload, analysis, playbook, and review."""

import json
import logging
from pathlib import Path
from uuid import UUID

from fastapi import APIRouter, File, HTTPException, UploadFile
from fastapi.responses import FileResponse

from ..config import LLMConfigurationError, get_groq_settings, get_llm_settings
from ..pipeline.orchestrator import run_analysis
from ..schemas import (
    AnalysisListResponse,
    AnalysisRequest,
    AnalysisResult,
    ContractListResponse,
    ContractRecord,
    ReviewRecord,
    ReviewRequest,
)
from ..services.playbook_matcher import DEFAULT_PLAYBOOK_PATH
from ..services.storage import LocalStore


logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api")
store = LocalStore()
ALLOWED_SUFFIXES = {".docx", ".pdf", ".txt", ".md"}
MAX_UPLOAD_BYTES = 20 * 1024 * 1024


@router.get("/contracts", response_model=ContractListResponse, tags=["contracts"])
def list_contracts() -> ContractListResponse:
    return store.list_contracts()


@router.post("/contracts", response_model=ContractRecord, status_code=201, tags=["contracts"])
async def upload_contract(file: UploadFile = File(...)) -> ContractRecord:
    filename = Path(file.filename or "contract").name
    if Path(filename).suffix.lower() not in ALLOWED_SUFFIXES:
        raise HTTPException(status_code=415, detail="Upload a DOCX, PDF, TXT, or MD contract.")
    content = await file.read(MAX_UPLOAD_BYTES + 1)
    if not content:
        raise HTTPException(status_code=400, detail="The uploaded contract is empty.")
    if len(content) > MAX_UPLOAD_BYTES:
        raise HTTPException(status_code=413, detail="Contract files must be 20 MB or smaller.")
    return store.add_contract(filename, content, file.content_type)


@router.get("/playbook", tags=["playbook"])
def get_playbook() -> dict:
    return json.loads(DEFAULT_PLAYBOOK_PATH.read_text(encoding="utf-8"))


@router.post("/analyses", response_model=AnalysisResult, status_code=201, tags=["analysis"])
def create_analysis(request: AnalysisRequest) -> AnalysisResult:
    if request.playbook_id != "zycus_standard":
        raise HTTPException(status_code=404, detail="Playbook not found.")
    contract_path = store.contract_path(request.contract_id)
    if contract_path is None:
        raise HTTPException(status_code=404, detail="Contract not found. Upload it before analysis.")
    try:
        result = run_analysis(
            contract_id=request.contract_id,
            contract_path=contract_path,
            playbook_id=request.playbook_id,
            contract_name=contract_path.name,
            store=store,
        )
        if result.status == "failed":
            raise HTTPException(status_code=503, detail="No LLM provider is configured. Check Developer Diagnostics.")
        return result
    except HTTPException:
        raise
    except LLMConfigurationError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    except Exception as exc:
        logger.exception("Contract analysis failed")
        raise HTTPException(status_code=502, detail="Analysis failed. Check Developer Diagnostics and server logs.") from exc


@router.get("/analyses", response_model=AnalysisListResponse, tags=["analysis"])
def list_analyses() -> AnalysisListResponse:
    items = store.list_analyses()
    return AnalysisListResponse(items=items, total=len(items))


@router.get("/history.csv", tags=["history"])
def export_history_csv() -> FileResponse:
    return FileResponse(store.history_csv_path(), media_type="text/csv", filename="clauseiq_history.csv")


@router.get("/reviews.csv", tags=["history"])
def export_reviews_csv() -> FileResponse:
    return FileResponse(store.review_csv_path(), media_type="text/csv", filename="clauseiq_reviews.csv")


@router.get("/analyses/{analysis_id}", response_model=AnalysisResult, tags=["analysis"])
def get_analysis(analysis_id: UUID) -> AnalysisResult:
    analysis = store.get_analysis(analysis_id)
    if analysis is None:
        raise HTTPException(status_code=404, detail="Analysis not found.")
    return analysis


@router.post("/analyses/{analysis_id}/findings/{finding_id}/review", response_model=ReviewRecord, tags=["review"])
def review_finding(analysis_id: UUID, finding_id: UUID, request: ReviewRequest) -> ReviewRecord:
    try:
        record = store.save_review(analysis_id, finding_id, request)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    if record is None:
        raise HTTPException(status_code=404, detail="Analysis or finding not found.")
    return record


@router.get("/diagnostics", tags=["diagnostics"])
def diagnostics() -> dict[str, str | bool | None]:
    try:
        model, _ = get_llm_settings()
        gemini_configured = True
    except LLMConfigurationError:
        model = ""
        gemini_configured = False
    try:
        groq_model, _ = get_groq_settings()
        groq_configured = True
    except LLMConfigurationError:
        groq_model = None
        groq_configured = False
    return {
        "gemini_model": model or None,
        "gemini_configured": gemini_configured,
        "groq_model": groq_model,
        "groq_configured": groq_configured,
        "huggingface_provider": "local semantic embedding matcher",
        "huggingface_model": "sentence-transformers/all-MiniLM-L6-v2",
        "persistence": "local JSON and CSV",
    }
