"""Document library domain layer (Phase 2): documents + version history.

Every document is owned by a user (user_id scoping everywhere — this is the
row-level pattern that multi-tenant isolation in Phase 7 builds on). Uploaded
files are validated and stored by research_hub.storage; this module only
handles metadata, dedupe, versions and queries.

Integrity rules:
- Identical content (same user + sha256) is rejected as a duplicate.
- A new version identical to the current version is rejected.
- Deleting a document removes all of its stored version files.
"""
import uuid
from datetime import datetime, timezone
from pathlib import Path

from research_hub import storage
from research_hub.db import connect

DOC_TYPES = ("manuscript", "reference", "notes", "dataset", "review",
             "correspondence", "other")

_EDITABLE = ("title", "folder", "doc_type", "tags", "notes", "paper_id")


class DuplicateDocument(ValueError):
    """The same user already stored a file with this exact content."""


def _now() -> str:
    return datetime.now(timezone.utc).astimezone().isoformat(timespec="seconds")


def _pub_doc(row) -> dict:
    d = dict(row)
    return d


def _pub_version(row) -> dict:
    v = dict(row)
    v.pop("storage_name", None)   # internal detail; downloads go through the API
    return v


def _check_paper_link(con, paper_id, user_id):
    if paper_id and not con.execute(
            "SELECT 1 FROM papers WHERE id = ? AND user_id = ?",
            (paper_id, user_id)).fetchone():
        raise ValueError("Linked paper not found")


def create_document(user_id: str, filename: str, content: bytes, title: str = "",
                    folder: str = "", doc_type: str = "manuscript", tags: str = "",
                    notes: str = "", paper_id: str = "", actor: str = "") -> dict:
    if doc_type not in DOC_TYPES:
        raise ValueError("Unknown document type: " + str(doc_type))
    info = storage.save_bytes(content, filename)
    con = connect()
    try:
        dup = con.execute(
            "SELECT title FROM documents WHERE user_id = ? AND sha256 = ?",
            (user_id, info["sha256"])).fetchone()
        if dup:
            storage.delete_file(info["storage_name"])
            raise DuplicateDocument(
                f"An identical file is already stored as \"{dup['title']}\" — "
                "duplicate uploads are blocked")
        try:
            _check_paper_link(con, paper_id, user_id)
        except ValueError:
            storage.delete_file(info["storage_name"])
            raise
        doc_id = uuid.uuid4().hex[:12]
        now = _now()
        clean_title = (title or "").strip() or Path(filename).stem or "Untitled document"
        with con:
            con.execute(
                "INSERT INTO documents(id,user_id,paper_id,folder,title,filename,"
                "doc_type,mime_type,size_bytes,sha256,version,tags,notes,is_demo,"
                "created_at,updated_at) VALUES(?,?,?,?,?,?,?,?,?,?,1,?,?,0,?,?)",
                (doc_id, user_id, paper_id, (folder or "").strip(), clean_title,
                 Path(filename).name, doc_type, info["mime_type"], info["size_bytes"],
                 info["sha256"], (tags or "").strip(), notes or "", now, now))
            con.execute(
                "INSERT INTO document_versions(id,document_id,version,storage_name,"
                "filename,mime_type,size_bytes,sha256,note,created_by,created_at) "
                "VALUES(?,?,?,?,?,?,?,?,?,?,?)",
                (uuid.uuid4().hex[:12], doc_id, 1, info["storage_name"],
                 Path(filename).name, info["mime_type"], info["size_bytes"],
                 info["sha256"], "Initial upload", actor or user_id, now))
    finally:
        con.close()
    return get_document(user_id, doc_id)


def new_version(user_id: str, doc_id: str, filename: str, content: bytes,
                note: str = "", actor: str = "") -> dict:
    con = connect()
    try:
        row = con.execute("SELECT * FROM documents WHERE id = ? AND user_id = ?",
                          (doc_id, user_id)).fetchone()
        if not row:
            raise KeyError(doc_id)
        info = storage.save_bytes(content, filename)
        if info["sha256"] == row["sha256"]:
            storage.delete_file(info["storage_name"])
            raise ValueError("This file is identical to the current version")
        version = row["version"] + 1
        now = _now()
        with con:
            con.execute(
                "UPDATE documents SET filename=?, mime_type=?, size_bytes=?, "
                "sha256=?, version=?, updated_at=? WHERE id=?",
                (Path(filename).name, info["mime_type"], info["size_bytes"],
                 info["sha256"], version, now, doc_id))
            con.execute(
                "INSERT INTO document_versions(id,document_id,version,storage_name,"
                "filename,mime_type,size_bytes,sha256,note,created_by,created_at) "
                "VALUES(?,?,?,?,?,?,?,?,?,?,?)",
                (uuid.uuid4().hex[:12], doc_id, version, info["storage_name"],
                 Path(filename).name, info["mime_type"], info["size_bytes"],
                 info["sha256"], note or "", actor or user_id, now))
    finally:
        con.close()
    return get_document(user_id, doc_id)


def list_documents(user_id: str, q=None, folder=None, doc_type=None,
                   tag=None, paper_id=None) -> list:
    sql = ("SELECT d.*, (SELECT title FROM papers p WHERE p.id = d.paper_id) "
           "AS paper_title FROM documents d WHERE d.user_id = ?")
    params = [user_id]
    if folder:
        sql += " AND d.folder = ?"
        params.append(folder)
    if doc_type in DOC_TYPES:
        sql += " AND d.doc_type = ?"
        params.append(doc_type)
    if paper_id:
        sql += " AND d.paper_id = ?"
        params.append(paper_id)
    if q:
        sql += (" AND (d.title LIKE ? OR d.filename LIKE ? OR d.notes LIKE ? "
                "OR d.tags LIKE ?)")
        params += [f"%{q}%"] * 4
    sql += " ORDER BY d.updated_at DESC"
    con = connect()
    try:
        rows = [dict(r) for r in con.execute(sql, params)]
    finally:
        con.close()
    if tag:
        want = tag.strip().lower()
        rows = [r for r in rows if want in
                [t.strip().lower() for t in (r["tags"] or "").split(",") if t.strip()]]
    return [_pub_doc(r) for r in rows]


def stats_for_user(user_id: str) -> dict:
    """Aggregate counts for the portfolio page (never fabricated)."""
    con = connect()
    try:
        row = con.execute(
            "SELECT COUNT(*) AS c, COALESCE(SUM(size_bytes), 0) AS s "
            "FROM documents WHERE user_id = ?", (user_id,)).fetchone()
    finally:
        con.close()
    return {"count": row["c"], "size_bytes": row["s"]}


def facets(user_id: str) -> dict:
    con = connect()
    try:
        folders = sorted({r["folder"] for r in con.execute(
            "SELECT DISTINCT folder FROM documents WHERE user_id = ? AND folder != ''",
            (user_id,))})
        tags = set()
        for r in con.execute("SELECT tags FROM documents WHERE user_id = ?", (user_id,)):
            tags.update(t.strip() for t in (r["tags"] or "").split(",") if t.strip())
        return {"folders": folders, "tags": sorted(tags)}
    finally:
        con.close()


def get_document(user_id: str, doc_id: str) -> dict | None:
    con = connect()
    try:
        row = con.execute(
            "SELECT d.*, (SELECT title FROM papers p WHERE p.id = d.paper_id) "
            "AS paper_title FROM documents d WHERE d.id = ? AND d.user_id = ?",
            (doc_id, user_id)).fetchone()
        if not row:
            return None
        doc = _pub_doc(dict(row))
        doc["versions"] = [_pub_version(dict(v)) for v in con.execute(
            "SELECT * FROM document_versions WHERE document_id = ? ORDER BY version DESC",
            (doc_id,))]
        return doc
    finally:
        con.close()


def update_document(user_id: str, doc_id: str, fields: dict) -> dict:
    allowed = {k: (str(v).strip() if isinstance(v, str) else v)
               for k, v in fields.items() if k in _EDITABLE and v is not None}
    if "doc_type" in allowed and allowed["doc_type"] not in DOC_TYPES:
        raise ValueError("Unknown document type: " + str(allowed["doc_type"]))
    con = connect()
    try:
        if not con.execute("SELECT 1 FROM documents WHERE id = ? AND user_id = ?",
                           (doc_id, user_id)).fetchone():
            raise KeyError(doc_id)
        _check_paper_link(con, allowed.get("paper_id", ""), user_id)
        if allowed:
            sets = ", ".join(f"{k} = ?" for k in allowed)
            params = list(allowed.values()) + [_now(), doc_id]
            with con:
                con.execute(f"UPDATE documents SET {sets}, updated_at = ? WHERE id = ?",
                            params)
    finally:
        con.close()
    return get_document(user_id, doc_id)


def delete_document(user_id: str, doc_id: str) -> bool:
    con = connect()
    try:
        row = con.execute("SELECT id FROM documents WHERE id = ? AND user_id = ?",
                          (doc_id, user_id)).fetchone()
        if not row:
            return False
        stored = [r["storage_name"] for r in con.execute(
            "SELECT storage_name FROM document_versions WHERE document_id = ?",
            (doc_id,))]
        with con:
            con.execute("DELETE FROM document_versions WHERE document_id = ?", (doc_id,))
            con.execute("DELETE FROM documents WHERE id = ?", (doc_id,))
    finally:
        con.close()
    for name in stored:
        storage.delete_file(name)
    return True


def storage_for(user_id: str, doc_id: str, version: int | None = None) -> dict:
    """Locate the stored file for download (current or a specific version)."""
    con = connect()
    try:
        doc = con.execute("SELECT id FROM documents WHERE id = ? AND user_id = ?",
                          (doc_id, user_id)).fetchone()
        if not doc:
            raise KeyError(doc_id)
        if version:
            vrow = con.execute(
                "SELECT * FROM document_versions WHERE document_id = ? AND version = ?",
                (doc_id, version)).fetchone()
        else:
            vrow = con.execute(
                "SELECT * FROM document_versions WHERE document_id = ? "
                "ORDER BY version DESC LIMIT 1", (doc_id,)).fetchone()
        if not vrow:
            raise KeyError(doc_id)
        return dict(vrow)
    finally:
        con.close()
