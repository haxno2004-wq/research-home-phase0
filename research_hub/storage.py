"""Document file storage for the Research Hub (Phase 2).

Files live under data/documents/ — outside every web-served directory — and
are reachable only through the authenticated download endpoint. Uploads are
validated by extension whitelist plus magic-byte sniffing so a renamed
executable cannot pass as a PDF/DOCX. Size is capped.

Pure stdlib; no native dependencies (Windows Smart App Control constraint).
"""
import hashlib
import mimetypes
import uuid
from pathlib import Path

from core.config import DATA_DIR

DOCS_DIR = Path(DATA_DIR) / "documents"   # monkeypatched in tests
MAX_UPLOAD_BYTES = 25 * 1024 * 1024

ALLOWED_EXT = {".pdf", ".docx", ".doc", ".txt", ".md", ".tex", ".csv",
               ".bib", ".rtf", ".zip"}

_MAGIC = {
    ".pdf": b"%PDF",
    ".docx": b"PK\x03\x04",
    ".zip": b"PK\x03\x04",
    ".doc": b"\xd0\xcf\x11\xe0\xa1\xb1\x1a\xe1",   # OLE2 container
    ".rtf": b"{\\rtf",
}


class UploadError(ValueError):
    """The upload violates the validation rules and is rejected."""


def save_bytes(content: bytes, original_name: str) -> dict:
    """Validate and store an upload. Returns metadata for the DB layer."""
    if not content:
        raise UploadError("The selected file is empty — nothing to store")
    if len(content) > MAX_UPLOAD_BYTES:
        raise UploadError(
            f"File exceeds the {MAX_UPLOAD_BYTES // (1024 * 1024)} MB upload limit")
    name = Path(original_name or "").name
    if not name:
        raise UploadError("A file name is required")
    ext = Path(name).suffix.lower()
    if ext not in ALLOWED_EXT:
        raise UploadError(
            f"File type '{ext or 'unknown'}' is not allowed. Allowed: "
            + ", ".join(sorted(e.lstrip('.') for e in ALLOWED_EXT)))
    expected = _MAGIC.get(ext)
    if expected and not content.startswith(expected):
        raise UploadError(
            f"File content does not look like a real {ext.lstrip('.').upper()} "
            "file — upload rejected for safety")
    digest = hashlib.sha256(content).hexdigest()
    storage_name = uuid.uuid4().hex + ext
    DOCS_DIR.mkdir(parents=True, exist_ok=True)
    (DOCS_DIR / storage_name).write_bytes(content)
    mime = mimetypes.guess_type(name)[0] or "application/octet-stream"
    return {"storage_name": storage_name, "size_bytes": len(content),
            "sha256": digest, "mime_type": mime}


def path_for(storage_name: str) -> Path | None:
    """Resolve a stored file, refusing anything that is not a bare file name."""
    if not storage_name or Path(storage_name).name != storage_name:
        return None
    p = DOCS_DIR / storage_name
    return p if p.is_file() else None


def delete_file(storage_name: str):
    p = path_for(storage_name)
    if p:
        p.unlink(missing_ok=True)
