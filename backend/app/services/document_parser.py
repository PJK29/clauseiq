"""Extract readable text and source locations from contract files."""

from dataclasses import dataclass
from pathlib import Path
import re
from typing import Iterable, Optional

from docx import Document
from docx.oxml.table import CT_Tbl
from docx.oxml.text.paragraph import CT_P
from docx.table import Table
from docx.text.paragraph import Paragraph
from pypdf import PdfReader


class DocumentParseError(ValueError):
    """Raised when a contract cannot be read as a supported document."""


@dataclass(frozen=True)
class ParsedSection:
    title: Optional[str]
    text: str
    start_offset: int
    end_offset: int
    page: Optional[int] = None


@dataclass(frozen=True)
class ParsedDocument:
    filename: str
    text: str
    sections: list[ParsedSection]


def _docx_blocks(document: Document) -> Iterable[tuple[str, Optional[str]]]:
    """Yield paragraphs and table rows in their document order."""
    for child in document.element.body.iterchildren():
        if isinstance(child, CT_P):
            paragraph = Paragraph(child, document)
            text = paragraph.text.strip()
            if text:
                style_name = paragraph.style.name if paragraph.style else None
                heading = text if style_name and style_name.lower().startswith("heading") else None
                yield text, heading
        elif isinstance(child, CT_Tbl):
            table = Table(child, document)
            for row in table.rows:
                cells = [cell.text.strip().replace("\n", " ") for cell in row.cells]
                text = " | ".join(cell for cell in cells if cell)
                if text:
                    yield text, None


def _numbered_title(text: str) -> Optional[str]:
    match = re.match(r"^(\d+(?:\.\d+)*\.?\s+[^.]{1,100})\.", text)
    return match.group(1).strip() if match else None


def _contract_content_blocks(blocks: list[tuple[str, Optional[str]]]) -> list[tuple[str, Optional[str]]]:
    """When the supplied reference pack is used, isolate its actual agreement."""
    start = next((index for index, (text, _) in enumerate(blocks) if text.strip().casefold() == "vendor services agreement"), None)
    if start is None:
        return blocks
    end = next(
        (index for index in range(start + 1, len(blocks))
         if blocks[index][0].strip().casefold().startswith("4. what your agent should catch")),
        len(blocks),
    )
    return blocks[start:end]


def _assemble(filename: str, blocks: Iterable[tuple[str, Optional[str], Optional[int]]]) -> ParsedDocument:
    full_parts: list[str] = []
    sections: list[ParsedSection] = []
    current_heading: Optional[str] = None
    offset = 0

    for raw_text, style_heading, page in blocks:
        text = raw_text.strip()
        if not text:
            continue
        title = style_heading or _numbered_title(text) or current_heading
        if style_heading:
            current_heading = style_heading
        elif _numbered_title(text):
            current_heading = _numbered_title(text)

        if full_parts:
            full_parts.append("\n\n")
            offset += 2
        start = offset
        full_parts.append(text)
        offset += len(text)
        sections.append(ParsedSection(title, text, start, offset, page))

    return ParsedDocument(filename=filename, text="".join(full_parts), sections=sections)


def parse_contract(path: str | Path) -> ParsedDocument:
    """Read DOCX, PDF, or plain-text contract content with section offsets."""
    file_path = Path(path)
    if not file_path.is_file():
        raise DocumentParseError(f"Contract file does not exist: {file_path}")

    suffix = file_path.suffix.lower()
    if suffix == ".docx":
        try:
            document = Document(file_path)
            source_blocks = list(_docx_blocks(document))
            selected_blocks = _contract_content_blocks(source_blocks)
            blocks = ((text, heading, None) for text, heading in selected_blocks)
            return _assemble(file_path.name, blocks)
        except Exception as exc:
            raise DocumentParseError(f"Could not read DOCX contract '{file_path.name}': {exc}") from exc

    if suffix == ".pdf":
        try:
            reader = PdfReader(str(file_path))
            blocks = (
                (text, None, page_number)
                for page_number, page in enumerate(reader.pages, start=1)
                for text in (page.extract_text() or "").splitlines()
                if text.strip()
            )
            return _assemble(file_path.name, blocks)
        except Exception as exc:
            raise DocumentParseError(f"Could not read PDF contract '{file_path.name}': {exc}") from exc

    if suffix in {".txt", ".md"}:
        try:
            text = file_path.read_text(encoding="utf-8")
        except UnicodeDecodeError:
            text = file_path.read_text(encoding="utf-8-sig")
        return _assemble(file_path.name, ((part, None, None) for part in text.splitlines() if part.strip()))

    raise DocumentParseError("Supported contract formats are DOCX, PDF, TXT, and MD.")
