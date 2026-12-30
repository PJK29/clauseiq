"""Deterministic clause extraction agent backed by document parsing."""

from pathlib import Path

from ..schemas import ExtractedClause
from ..services.clause_service import extract_clauses
from ..services.document_parser import ParsedDocument


def extract_contract(path: str | Path) -> tuple[ParsedDocument, list[ExtractedClause]]:
    """Extract clause text and exact source evidence without an LLM call."""
    return extract_clauses(path)
