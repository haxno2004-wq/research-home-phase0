"""Local text extraction for uploaded documents (Phase 4b).

Everything here runs on this machine: uploaded files are never transmitted
to any provider. DOCX/TXT/MD/TEX/CSV/BIB are parsed with the standard
library; PDF uses `pypdf` (pure Python — verified installable on this
Windows machine). Legacy .doc, .rtf and .zip archives are reported as
unsupported instead of guessing at their contents.

The result is a list of paragraphs with exact character offsets so the
similarity engine can point at matched passages. Nothing is invented: an
empty extraction (e.g. a scanned PDF) returns an explicit warning.
"""
import io
import re
import zipfile
from pathlib import Path
from xml.etree import ElementTree

MAX_TEXT_CHARS = 1_500_000
MAX_PARAGRAPHS = 20_000

_W = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"

TEXT_EXT = {".txt", ".md", ".tex", ".csv", ".bib"}


class ExtractionError(ValueError):
    """Extraction is not possible for this file — the message is shown as-is."""


def _assemble(paragraph_texts, page_of=None):
    """Join paragraphs with blank lines and record exact character offsets."""
    paragraphs, chunks, cursor = [], [], 0
    for idx, raw in enumerate(paragraph_texts):
        text = re.sub(r"[ \t]+", " ", (raw or "").replace("\r", "")).strip()
        if not text:
            continue
        if cursor:
            cursor += 2  # the "\n\n" separator
        start = cursor
        chunks.append(text)
        paragraphs.append({
            "index": idx,
            "start": start,
            "end": start + len(text),
            "text": text,
            "page": (page_of[idx] if page_of else None),
        })
        cursor = start + len(text)
        if len(paragraphs) >= MAX_PARAGRAPHS:
            break
    text = "\n\n".join(chunks)
    return text[:MAX_TEXT_CHARS], paragraphs


def _decode(data: bytes):
    for enc in ("utf-8-sig", "cp1252"):
        try:
            return data.decode(enc), enc
        except UnicodeDecodeError:
            continue
    return data.decode("latin-1", errors="replace"), "latin-1"


def _paragraphs_from_plain(text):
    blocks = re.split(r"\n\s*\n", text)
    if len(blocks) <= 1:
        # Notes and LaTeX are often line-structured; keep lines as paragraphs.
        blocks = text.splitlines()
    return blocks


def extract_docx(data: bytes):
    try:
        with zipfile.ZipFile(io.BytesIO(data)) as zf:
            if "word/document.xml" not in zf.namelist():
                raise ExtractionError(
                    "This file is a ZIP archive without a Word document inside — "
                    "it cannot be extracted as DOCX")
            xml = zf.read("word/document.xml")
    except zipfile.BadZipFile:
        raise ExtractionError("The DOCX file is damaged or not a real DOCX file")
    try:
        root = ElementTree.fromstring(xml)
    except ElementTree.ParseError:
        raise ExtractionError("The DOCX document XML could not be parsed")
    texts = []
    for p in root.iter(_W + "p"):
        parts = []
        for node in p.iter():
            if node.tag == _W + "t" and node.text:
                parts.append(node.text)
            elif node.tag == _W + "tab":
                parts.append(" ")
            elif node.tag in (_W + "br", _W + "cr"):
                parts.append("\n")
        texts.append("".join(parts))
    text, paragraphs = _assemble(texts)
    warnings = []
    if not text.strip():
        warnings.append("No text found in this DOCX (it may contain only images)")
    return {"text": text, "paragraphs": paragraphs, "warnings": warnings,
            "encoding": "utf-8"}


def extract_pdf(data: bytes):
    try:
        from pypdf import PdfReader
    except ImportError:
        raise ExtractionError(
            "PDF extraction is unavailable on this installation (pypdf is not "
            "installed). Upload DOCX/TXT instead, or paste the text.")
    try:
        reader = PdfReader(io.BytesIO(data))
    except Exception:
        raise ExtractionError("The PDF could not be opened — it may be damaged")
    if getattr(reader, "is_encrypted", False):
        try:
            reader.decrypt("")
        except Exception:
            pass
        if getattr(reader, "is_encrypted", False):
            raise ExtractionError(
                "This PDF is password-protected — extraction is not possible")
    texts, pages, warnings = [], [], []
    for page_no, page in enumerate(reader.pages, start=1):
        try:
            page_text = page.extract_text() or ""
        except Exception:
            page_text = ""
            warnings.append(f"Page {page_no} could not be read")
        # PDF line breaks are hard wraps; blank lines delimit paragraphs.
        for block in re.split(r"\n\s*\n", page_text):
            block = block.replace("\n", " ").strip()
            if block:
                texts.append(block)
                pages.append(page_no)
    text, paragraphs = _assemble(texts, pages)
    if not text.strip():
        warnings.append(
            "No extractable text — this looks like a scanned PDF. OCR is not "
            "available; upload a text-based PDF or paste the text.")
    return {"text": text, "paragraphs": paragraphs, "warnings": warnings,
            "encoding": ""}


def extract_document(filename: str, data: bytes):
    """Extract text from an uploaded file. Raises ExtractionError honestly."""
    if not data:
        raise ExtractionError("The file is empty — nothing to extract")
    ext = Path(filename or "").suffix.lower()
    if ext == ".docx":
        out = extract_docx(data)
        method = "docx"
    elif ext == ".pdf":
        out = extract_pdf(data)
        method = "pdf"
    elif ext in TEXT_EXT:
        text, encoding = _decode(data)
        body, paragraphs = _assemble(_paragraphs_from_plain(text))
        out = {"text": body, "paragraphs": paragraphs,
               "warnings": [] if body.strip() else ["The file contains no text"],
               "encoding": encoding}
        method = "text"
    elif ext == ".doc":
        raise ExtractionError(
            "Legacy .doc files are not supported. Open the file in Word and "
            "save it as .docx, then upload again.")
    elif ext == ".rtf":
        raise ExtractionError(
            "RTF extraction is not supported. Save the file as DOCX or TXT, "
            "then upload again.")
    elif ext == ".zip":
        raise ExtractionError(
            "ZIP archives are not extracted. Upload the DOCX/TXT files inside "
            "individually.")
    else:
        raise ExtractionError(
            f"Text extraction is not available for '{ext or 'this file type'}'.")
    if not out["text"].strip():
        out.setdefault("warnings", []).append("Extraction produced no text")
    return {"ok": True, "method": method, "filename": Path(filename).name,
            "char_count": len(out["text"]), "text": out["text"],
            "paragraphs": out["paragraphs"], "warnings": out["warnings"],
            "encoding": out["encoding"]}


def extract_named_bytes(filename: str, data: bytes) -> dict:
    return extract_document(filename, data)
