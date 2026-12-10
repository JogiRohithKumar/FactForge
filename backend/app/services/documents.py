"""Bounded local document parsing with explicit source coordinates."""
from dataclasses import dataclass
from io import BytesIO
from zipfile import ZipFile
from pypdf import PdfReader
from docx import Document

MAX_BYTES = 5 * 1024 * 1024
MAX_CHARS = 100000
MAX_PAGES = 100

@dataclass(frozen=True)
class Chunk:
    text: str
    locator: str

def parse_document(data: bytes, kind: str) -> list[Chunk]:
    if not data or len(data) > MAX_BYTES:
        raise ValueError("Invalid document size")
    chunks = []
    if kind == "text":
        chunks = [Chunk(line, f"line:{i}") for i, line in enumerate(data.decode("utf-8").splitlines(), 1) if line.strip()]
    elif kind == "pdf":
        if not data.startswith(b"%PDF-"):
            raise ValueError("Invalid PDF signature")
        reader = PdfReader(BytesIO(data))
        if reader.is_encrypted or len(reader.pages) > MAX_PAGES:
            raise ValueError("Encrypted or oversized PDF")
        for i, page in enumerate(reader.pages, 1):
            chunks.append(Chunk(page.extract_text() or "", f"page:{i}"))
    elif kind == "docx":
        with ZipFile(BytesIO(data)) as archive:
            entries = archive.infolist()
            if len(entries) > 1000 or sum(e.file_size for e in entries) > 20 * MAX_BYTES:
                raise ValueError("Oversized document archive")
            if "word/document.xml" not in archive.namelist():
                raise ValueError("Invalid DOCX")
        doc = Document(BytesIO(data))
        chunks = [Chunk(p.text, f"paragraph:{i}") for i, p in enumerate(doc.paragraphs, 1) if p.text.strip()]
        for i, table in enumerate(doc.tables, 1):
            for j, row in enumerate(table.rows, 1):
                chunks.append(Chunk(" | ".join(c.text for c in row.cells), f"table:{i}:row:{j}"))
    else:
        raise ValueError("Unsupported document format")
    chunks = [c for c in chunks if c.text.strip()]
    if not chunks or sum(len(c.text) for c in chunks) > MAX_CHARS:
        raise ValueError("Empty or oversized extracted text")
    return chunks
