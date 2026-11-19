"""Stored local text extractions (Phase 4b).

Extracted text never leaves the machine. It is keyed to the document version
that produced it, so a new upload version does not silently reuse stale text.
"""
import json
from datetime import datetime, timezone

from research_hub import db, documents


def _now() -> str:
    return datetime.now(timezone.utc).astimezone().isoformat(timespec="seconds")


def save_extraction(user_id: str, doc_id: str, payload: dict, actor: str = "") -> dict:
    doc = documents.get_document(user_id, doc_id)
    if not doc:
        raise KeyError(doc_id)
    version = doc["version"]
    con = db.connect()
    try:
        with con:
            con.execute(
                "INSERT INTO document_texts(document_id,version,method,text,"
                "paragraphs,char_count,warnings,extracted_by,created_at) "
                "VALUES(?,?,?,?,?,?,?,?,?) "
                "ON CONFLICT(document_id,version) DO UPDATE SET "
                "method=excluded.method, text=excluded.text, "
                "paragraphs=excluded.paragraphs, char_count=excluded.char_count, "
                "warnings=excluded.warnings, extracted_by=excluded.extracted_by, "
                "created_at=excluded.created_at",
                (doc_id, version, payload.get("method", ""),
                 payload.get("text", "")[:2_000_000],
                 json.dumps(payload.get("paragraphs") or []),
                 int(payload.get("char_count") or 0),
                 json.dumps(payload.get("warnings") or []),
                 actor, _now()))
    finally:
        con.close()
    return get_extraction(user_id, doc_id, version)


def get_extraction(user_id: str, doc_id: str, version: int | None = None):
    doc = documents.get_document(user_id, doc_id)
    if not doc:
        raise KeyError(doc_id)
    version = version or doc["version"]
    con = db.connect()
    try:
        row = con.execute(
            "SELECT * FROM document_texts WHERE document_id = ? AND version = ?",
            (doc_id, version)).fetchone()
        if not row:
            return None
        out = dict(row)
        out["paragraphs"] = json.loads(out["paragraphs"] or "[]")
        out["warnings"] = json.loads(out["warnings"] or "[]")
        out["document_title"] = doc["title"]
        out["document_version"] = version
        out["current_version"] = doc["version"]
        out["stale"] = version != doc["version"]
        return out
    finally:
        con.close()


def list_status(user_id: str) -> list:
    """Extraction availability per document for the Compare/Originality tabs."""
    docs = documents.list_documents(user_id)
    con = db.connect()
    try:
        out = []
        for d in docs:
            row = con.execute(
                "SELECT version, method, char_count, created_at FROM document_texts "
                "WHERE document_id = ? ORDER BY version DESC LIMIT 1",
                (d["id"],)).fetchone()
            out.append({
                "id": d["id"], "title": d["title"], "filename": d["filename"],
                "version": d["version"], "doc_type": d["doc_type"],
                "paper_id": d["paper_id"], "paper_title": d.get("paper_title", ""),
                "extracted": bool(row and row["version"] == d["version"]),
                "extracted_version": row["version"] if row else None,
                "method": row["method"] if row else "",
                "char_count": row["char_count"] if row else 0,
                "extracted_at": row["created_at"] if row else "",
            })
        return out
    finally:
        con.close()
