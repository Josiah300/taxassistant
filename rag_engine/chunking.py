import io
import os
import re
import shutil
from pathlib import Path

from langchain_text_splitters import RecursiveCharacterTextSplitter

from rag_engine.config import CHUNK_SIZE, CHUNK_OVERLAP, SECTION_PATTERNS

# Locate Tesseract binary
_TESSERACT_CMD = shutil.which("tesseract")
if not _TESSERACT_CMD:
    for p in [
        r"C:\Program Files\Tesseract-OCR\tesseract.exe",
        r"C:\Program Files (x86)\Tesseract-OCR\tesseract.exe",
        "/usr/bin/tesseract",
    ]:
        if os.path.exists(p):
            _TESSERACT_CMD = p
            break


def _ocr_pdf(file_path: str) -> list[dict]:
    """OCR a scanned PDF using PyMuPDF + Tesseract."""
    import fitz
    import pytesseract
    from PIL import Image

    if _TESSERACT_CMD:
        pytesseract.pytesseract.tesseract_cmd = _TESSERACT_CMD

    doc = fitz.open(file_path)
    pages = []
    for i, page in enumerate(doc):
        pix = page.get_pixmap(dpi=300)
        img = Image.open(io.BytesIO(pix.tobytes("png")))
        text = pytesseract.image_to_string(img)
        if len(text.strip()) >= 20:
            pages.append({"page": i + 1, "text": text})
    doc.close()
    return pages


def extract_text_from_pdf(file_path: str) -> list[dict]:
    """Extract text from PDF. Falls back to OCR for scanned documents."""
    from pypdf import PdfReader

    reader = PdfReader(file_path)
    pages = []
    for i, page in enumerate(reader.pages):
        text = page.extract_text() or ""
        if len(text.strip()) >= 20:
            pages.append({"page": i + 1, "text": text})

    # If pypdf extracted very little text, try OCR
    if len(pages) < len(reader.pages) * 0.3 and _TESSERACT_CMD:
        print(f"  Falling back to OCR for: {Path(file_path).name}")
        return _ocr_pdf(file_path)

    return pages


def extract_text_from_docx(file_path: str) -> list[dict]:
    """Extract text from DOCX, returning as a single page."""
    from docx import Document

    doc = Document(file_path)
    full_text = "\n".join(para.text for para in doc.paragraphs if para.text.strip())
    if len(full_text.strip()) < 20:
        return []
    return [{"page": 1, "text": full_text}]


def detect_section_header(text: str) -> str:
    """Try to detect a section/part header at the start of a chunk."""
    for line in text.split("\n")[:3]:
        line = line.strip()
        for pattern in SECTION_PATTERNS:
            if re.match(pattern, line, re.IGNORECASE):
                return line
    return ""


def chunk_document(file_path: str) -> list[dict]:
    """Parse and chunk a document into pieces with metadata.

    Returns:
        List of dicts: {text, page, chunk_index, section_header}
    """
    path = Path(file_path)
    ext = path.suffix.lower()

    if ext == ".pdf":
        pages = extract_text_from_pdf(file_path)
    elif ext == ".docx":
        pages = extract_text_from_docx(file_path)
    else:
        return []

    splitter = RecursiveCharacterTextSplitter(
        chunk_size=CHUNK_SIZE,
        chunk_overlap=CHUNK_OVERLAP,
        separators=["\n\n", "\n", ". ", " ", ""],
    )

    chunks = []
    chunk_index = 0

    for page_data in pages:
        page_chunks = splitter.split_text(page_data["text"])
        for chunk_text in page_chunks:
            chunks.append({
                "text": chunk_text,
                "page": page_data["page"],
                "chunk_index": chunk_index,
                "section_header": detect_section_header(chunk_text),
            })
            chunk_index += 1

    return chunks
