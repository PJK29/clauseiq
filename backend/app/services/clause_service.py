"""Create API-ready clause evidence from an uploaded contract file."""

from pathlib import Path

from ..schemas import ClauseEvidence, ExtractedClause
from .document_parser import ParsedDocument, parse_contract


def extract_clauses(path: str | Path) -> tuple[ParsedDocument, list[ExtractedClause]]:
    """Parse a contract and preserve exact text and character offsets per clause."""
    parsed = parse_contract(path)
    clauses = [
        ExtractedClause(
            title=section.title,
            text=section.text,
            evidence=[
                ClauseEvidence(
                    text=section.text,
                    section=section.title,
                    page=section.page,
                    start_offset=section.start_offset,
                    end_offset=section.end_offset,
                )
            ],
        )
        for section in parsed.sections
    ]
    return parsed, clauses
