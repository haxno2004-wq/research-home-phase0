"""Phase 7 account data controls: full export and irreversible deletion.

Export is a ZIP built in memory: `data.json` plus every stored document
version the account owns. It is returned only to the signed-in owner through
an authenticated download; nothing is sent to a third party.

Deletion requires the current password, removes every row owned by the
account and every stored file, then revokes all sessions. Administrator audit
entries are retained as security records; they contain no manuscript text.
The last remaining administrator cannot delete their account while other
accounts exist, so an installation can never be left without an admin.
"""
import io
import json
import zipfile
from datetime import datetime, timezone
from pathlib import Path

from research_hub import auth, storage
from research_hub.db import connect

EXPORT_VERSION = 1

PAPER_CHILD_TABLES = ("paper_events", "paper_sources", "paper_references",
                      "journal_recommendations", "authorship_declarations",
                      "submission_packs")


def _now() -> str:
    return datetime.now(timezone.utc).astimezone().isoformat(timespec="seconds")


def _rows(con, sql: str, params=()) -> list:
    return [dict(r) for r in con.execute(sql, params)]


def _loads(value, fallback):
    try:
        return json.loads(value)
    except (TypeError, ValueError):
        return fallback


def export_data(user_id: str) -> dict:
    """Collect every stored record owned by one account as JSON-safe data."""
    con = connect()
    try:
        user = con.execute("SELECT * FROM users WHERE id = ?",
                           (user_id,)).fetchone()
        if not user:
            raise KeyError(user_id)
        profile = {k: user[k] for k in user.keys() if k != "password_hash"}

        papers = _rows(
            con, "SELECT * FROM papers WHERE user_id = ? ORDER BY created_at",
            (user_id,))
        for paper in papers:
            paper["events"] = _rows(
                con, "SELECT event_type, from_status, to_status, note, actor, "
                     "created_at FROM paper_events WHERE paper_id = ? "
                     "AND user_id = ? ORDER BY id", (paper["id"], user_id))
            sources = _rows(
                con, "SELECT source, doi, payload, retrieved_at FROM paper_sources "
                     "WHERE paper_id = ? AND user_id = ? ORDER BY retrieved_at",
                (paper["id"], user_id))
            for source in sources:
                source["data"] = _loads(source.pop("payload"), {})
            paper["sources"] = sources
            paper["references"] = _rows(
                con, "SELECT position, title, authors, year, doi, venue, oa_id, "
                     "source, retrieved_at FROM paper_references "
                     "WHERE paper_id = ? AND user_id = ? ORDER BY position",
                (paper["id"], user_id))
            paper["declarations"] = _rows(
                con, "SELECT statement, ai_used, tools, scope, created_by, "
                     "created_at FROM authorship_declarations "
                     "WHERE paper_id = ? AND user_id = ? ORDER BY created_at",
                (paper["id"], user_id))
            packs = _rows(
                con, "SELECT id, journal_name, journal_facts, checklist, "
                     "cover_letter, include_declaration, declaration_text, "
                     "state, approved_by, approved_at, submitted_at, created_by, "
                     "created_at, updated_at FROM submission_packs "
                     "WHERE paper_id = ? AND user_id = ? ORDER BY created_at",
                (paper["id"], user_id))
            for pack in packs:
                pack["facts"] = _loads(pack.pop("journal_facts"), {})
                pack["checklist"] = _loads(pack.pop("checklist"), [])
                pack["include_declaration"] = bool(pack["include_declaration"])
            paper["submission_packs"] = packs

        documents = _rows(
            con, "SELECT id, paper_id, folder, title, filename, doc_type, "
                 "mime_type, size_bytes, sha256, version, tags, notes, is_demo, "
                 "created_at, updated_at FROM documents WHERE user_id = ? "
                 "ORDER BY created_at", (user_id,))
        for doc in documents:
            doc["versions"] = _rows(
                con, "SELECT version, filename, mime_type, size_bytes, sha256, "
                     "note, created_by, created_at FROM document_versions "
                     "WHERE document_id = ? ORDER BY version", (doc["id"],))
            doc["extracted_texts"] = _rows(
                con, "SELECT version, method, text, char_count, warnings, "
                     "extracted_by, created_at FROM document_texts "
                     "WHERE document_id = ? ORDER BY version", (doc["id"],))

        matrices = _rows(
            con, "SELECT id, title, columns, created_by, created_at, updated_at "
                 "FROM comparison_matrices WHERE user_id = ? ORDER BY created_at",
            (user_id,))
        for matrix in matrices:
            matrix["columns"] = _loads(matrix["columns"], [])
            rows = _rows(
                con, "SELECT id, source_id, label, cell_values, position, "
                     "updated_at FROM comparison_rows WHERE matrix_id = ? "
                     "AND user_id = ? ORDER BY position, rowid",
                (matrix["id"], user_id))
            for row in rows:
                row["values"] = _loads(row.pop("cell_values"), {})
            matrix["rows"] = rows

        runs = _rows(
            con, "SELECT id, document_id, compared_ids, overall, payload, "
                 "created_by, created_at FROM similarity_runs WHERE user_id = ? "
                 "ORDER BY created_at", (user_id,))
        for run in runs:
            run["compared_ids"] = _loads(run["compared_ids"], [])
            run["result"] = _loads(run.pop("payload"), {})

        return {
            "export_version": EXPORT_VERSION,
            "generated_at": _now(),
            "note": ("This archive contains the data stored by this Research Hub "
                     "account. Uploaded files are in documents/. Administrator "
                     "audit entries are security records and are not included."),
            "account": profile,
            "papers": papers,
            "documents": documents,
            "literature_items": _rows(
                con, "SELECT * FROM literature_items WHERE user_id = ? "
                     "ORDER BY created_at", (user_id,)),
            "comparison_matrices": matrices,
            "similarity_runs": runs,
            "followed_authors": _rows(
                con, "SELECT openalex_id, display_name, orcid, institution, "
                     "created_at FROM followed_authors WHERE user_id = ? "
                     "ORDER BY created_at", (user_id,)),
            "orcid_imports": _rows(
                con, "SELECT orcid, imported_at, created_count, linked_count, "
                     "skipped_count, total_count, status, message "
                     "FROM orcid_imports WHERE user_id = ? ORDER BY id",
                (user_id,)),
            "api_usage": _rows(
                con, "SELECT day, provider, calls FROM api_usage "
                     "WHERE user_id = ? ORDER BY day", (user_id,)),
        }
    finally:
        con.close()


def _stored_versions(user_id: str) -> list:
    con = connect()
    try:
        return _rows(
            con, "SELECT d.id AS document_id, v.version, v.filename, "
                 "v.storage_name FROM documents d "
                 "JOIN document_versions v ON v.document_id = d.id "
                 "WHERE d.user_id = ? ORDER BY d.id, v.version", (user_id,))
    finally:
        con.close()


def export_zip(user_id: str) -> bytes:
    """Build the account archive in memory."""
    data = export_data(user_id)
    versions = _stored_versions(user_id)
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w", zipfile.ZIP_DEFLATED) as archive:
        archive.writestr("data.json",
                         json.dumps(data, ensure_ascii=False, indent=2))
        archive.writestr("README.txt", (
            "HAXNO Research Hub — account export\n"
            f"Generated: {data['generated_at']}\n\n"
            "data.json contains your profile, papers with history and stored "
            "provider metadata, literature items, comparison matrices, "
            "declarations, submission packs, similarity runs, follows, ORCID "
            "import history and API usage.\n\n"
            "documents/ contains the stored file versions you uploaded. Files "
            "that were already missing from disk are not included.\n\n"
            "This archive was created locally and is not sent anywhere.\n"))
        for version in versions:
            path = storage.path_for(version["storage_name"])
            if not path:
                continue
            safe_name = Path(version["filename"] or "file").name or "file"
            archive.write(
                path,
                f"documents/{version['document_id']}/v{version['version']}-{safe_name}")
    return buffer.getvalue()


def _count(con, table: str, user_id: str) -> int:
    return con.execute(f"SELECT COUNT(*) AS c FROM {table} WHERE user_id = ?",
                       (user_id,)).fetchone()["c"]


def delete_account(user: dict, password: str) -> dict:
    """Delete the account, its research data and its stored files."""
    user_id = (user or {}).get("id", "")
    full = auth.get_user(user_id)
    if not full or not auth.verify_password(password or "", full["password_hash"]):
        raise PermissionError("Password is incorrect")
    if (full.get("is_admin") and auth.count_users() > 1
            and auth.count_admins() <= 1):
        raise ValueError(
            "Promote another administrator before deleting the last admin account")

    versions = _stored_versions(user_id)
    con = connect()
    try:
        counts = {
            "papers": _count(con, "papers", user_id),
            "documents": _count(con, "documents", user_id),
            "literature_items": _count(con, "literature_items", user_id),
            "comparison_matrices": _count(con, "comparison_matrices", user_id),
            "similarity_runs": _count(con, "similarity_runs", user_id),
            "followed_authors": _count(con, "followed_authors", user_id),
        }
        with con:
            for table in PAPER_CHILD_TABLES:
                con.execute(
                    f"DELETE FROM {table} WHERE user_id = ? OR paper_id IN "
                    "(SELECT id FROM papers WHERE user_id = ?)",
                    (user_id, user_id))
            con.execute(
                "DELETE FROM orcid_work_map WHERE user_id = ? OR paper_id IN "
                "(SELECT id FROM papers WHERE user_id = ?)", (user_id, user_id))
            con.execute("DELETE FROM papers WHERE user_id = ?", (user_id,))

            con.execute(
                "DELETE FROM document_texts WHERE document_id IN "
                "(SELECT id FROM documents WHERE user_id = ?)", (user_id,))
            con.execute(
                "DELETE FROM similarity_runs WHERE user_id = ? OR document_id IN "
                "(SELECT id FROM documents WHERE user_id = ?)", (user_id, user_id))
            con.execute(
                "DELETE FROM document_versions WHERE document_id IN "
                "(SELECT id FROM documents WHERE user_id = ?)", (user_id,))
            con.execute("DELETE FROM documents WHERE user_id = ?", (user_id,))

            con.execute(
                "DELETE FROM comparison_rows WHERE user_id = ? OR matrix_id IN "
                "(SELECT id FROM comparison_matrices WHERE user_id = ?)",
                (user_id, user_id))
            con.execute("DELETE FROM comparison_matrices WHERE user_id = ?",
                        (user_id,))
            con.execute("DELETE FROM literature_items WHERE user_id = ?",
                        (user_id,))
            con.execute("DELETE FROM followed_authors WHERE user_id = ?",
                        (user_id,))
            con.execute("DELETE FROM orcid_imports WHERE user_id = ?", (user_id,))
            con.execute("DELETE FROM api_usage WHERE user_id = ?", (user_id,))
            con.execute("DELETE FROM sessions WHERE user_id = ?", (user_id,))
            # Invites this account created but nobody used are revoked; used
            # invites stay as a historical record.
            con.execute(
                "UPDATE invites SET revoked_at = ? WHERE created_by = ? "
                "AND used_by = '' AND revoked_at = ''",
                (auth._iso(auth._utcnow()), user_id))
            con.execute("DELETE FROM users WHERE id = ?", (user_id,))
    finally:
        con.close()

    removed_files = 0
    for version in versions:
        try:
            storage.delete_file(version["storage_name"])
            removed_files += 1
        except OSError:
            pass
    return {"deleted": True, "username": full["username"],
            "removed": counts, "files_removed": removed_files}
