from __future__ import annotations

import io
import re
from dataclasses import dataclass
from hashlib import sha1

from pypdf import PdfReader

from app.config import Settings


class DocumentValidationError(ValueError):
    pass


@dataclass(frozen=True)
class TextChunk:
    chunk_id: str
    text: str
    document: str
    page: int


def validate_pdf(filename: str, content_type: str | None, content: bytes, settings: Settings) -> None:
    if not filename.lower().endswith(".pdf") or content_type not in {"application/pdf", "application/octet-stream", None}:
        raise DocumentValidationError("Only PDF files are supported")
    if not content:
        raise DocumentValidationError("The uploaded PDF is empty")
    if len(content) > settings.max_file_size_bytes:
        raise DocumentValidationError(f"PDF exceeds the {settings.max_file_size_mb} MB file-size limit")


def extract_pages(filename: str, content: bytes, settings: Settings) -> list[tuple[int, str]]:
    validate_pdf(filename, "application/pdf", content, settings)
    try:
        reader = PdfReader(io.BytesIO(content))
    except Exception as exc:
        raise DocumentValidationError("The uploaded file is not a readable PDF") from exc
    pages: list[tuple[int, str]] = []
    for page_number, page in enumerate(reader.pages, start=1):
        text = re.sub(r"\s+", " ", page.extract_text() or "").strip()
        if text:
            pages.append((page_number, text))
    if not pages:
        raise DocumentValidationError("No extractable text was found in the PDF")
    return pages


def chunk_pages(filename: str, pages: list[tuple[int, str]], settings: Settings) -> list[TextChunk]:
    chunks: list[TextChunk] = []
    size, overlap = settings.chunk_size, min(settings.chunk_overlap, settings.chunk_size // 2)
    for page_number, text in pages:
        start = 0
        while start < len(text):
            end = min(start + size, len(text))
            if end < len(text):
                boundary = max(text.rfind(" ", start, end), text.rfind(".", start, end))
                if boundary > start + size // 2:
                    end = boundary
            piece = text[start:end].strip()
            if piece:
                digest = sha1(f"{filename}:{page_number}:{start}:{piece}".encode()).hexdigest()[:12]
                chunks.append(TextChunk(f"{digest}", piece, filename, page_number))
            if end >= len(text):
                break
            start = max(end - overlap, start + 1)
    return chunks
