"""
Resume text extraction from PDF and DOCX files.
"""

from __future__ import annotations

import structlog
from pathlib import Path

log = structlog.get_logger()


def extract_text(file_path: Path, content_type: str) -> str:
    """Extract plain text from a PDF or DOCX resume file."""
    if content_type == "application/pdf" or file_path.suffix.lower() == ".pdf":
        text = _extract_pdf(file_path)
    elif content_type in (
        "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
        "application/msword",
    ) or file_path.suffix.lower() in (".docx", ".doc"):
        text = _extract_docx(file_path)
    else:
        raise ValueError(
            f"Unsupported file type: {content_type!r}. "
            "Only PDF (.pdf) and Word documents (.docx, .doc) are supported."
        )

    if not text.strip():
        log.warning(
            "extract.empty_text",
            path=str(file_path),
            content_type=content_type,
            message="No text could be extracted from the uploaded file. "
                    "The file may be image-based or password-protected.",
        )

    return text


def _extract_pdf(file_path: Path) -> str:
    try:
        import fitz  # PyMuPDF
    except ImportError as exc:
        raise ImportError(
            "PyMuPDF is not installed — required to extract text from PDF resumes.\n"
            "  Fix: pip install pymupdf"
        ) from exc

    doc = fitz.open(str(file_path))
    text_parts = []
    for page in doc:
        text_parts.append(page.get_text("text"))
    doc.close()
    return "\n".join(text_parts).strip()


def _extract_docx(file_path: Path) -> str:
    try:
        from docx import Document
    except ImportError as exc:
        raise ImportError(
            "python-docx is not installed — required to extract text from Word resumes.\n"
            "  Fix: pip install python-docx"
        ) from exc

    doc = Document(str(file_path))
    paragraphs = []
    for para in doc.paragraphs:
        if para.text.strip():
            paragraphs.append(para.text)
    # Also extract from tables
    for table in doc.tables:
        for row in table.rows:
            for cell in row.cells:
                if cell.text.strip():
                    paragraphs.append(cell.text)
    return "\n".join(paragraphs).strip()
