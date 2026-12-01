"""Authorship / AI-use declarations (Phase 4b).

An author records — with a timestamp and their username — whether generative
AI tools were used, which tools, and for what. This is an attestation for the
submission pack, not automated detection and not a "humanizer". Declarations
are append-only so the history is auditable; a later declaration supersedes
an earlier one without erasing it.
"""
import uuid
from datetime import datetime, timezone

from research_hub import db

MIN_STATEMENT = 20
MAX_STATEMENT = 4000


def _now() -> str:
    return datetime.now(timezone.utc).astimezone().isoformat(timespec="seconds")


def create_declaration(paper_id: str, statement: str, ai_used: bool,
                       tools: str = "", scope: str = "", actor: str = "",
                       user_id=None) -> dict:
    statement = (statement or "").strip()
    tools = (tools or "").strip()
    scope = (scope or "").strip()
    paper = db.get_paper(paper_id, user_id)
    if not paper:
        raise KeyError(paper_id)
    if len(statement) < MIN_STATEMENT:
        raise ValueError(
            f"The declaration statement must be at least {MIN_STATEMENT} characters")
    if len(statement) > MAX_STATEMENT:
        raise ValueError(
            f"The declaration statement is limited to {MAX_STATEMENT} characters")
    if ai_used and not tools:
        raise ValueError(
            "Name the AI tools used — most journals require specific disclosure")
    if ai_used and not scope:
        raise ValueError(
            "Describe what the AI tools were used for (e.g. language editing)")
    if not actor:
        raise ValueError("A signed-in author is required to sign a declaration")
    did = uuid.uuid4().hex[:12]
    now = _now()
    con = db.connect()
    try:
        with con:
            con.execute(
                "INSERT INTO authorship_declarations(id,user_id,paper_id,statement,"
                "ai_used,tools,scope,created_by,created_at) "
                "VALUES(?,?,?,?,?,?,?,?,?)",
                (did, paper["user_id"], paper_id, statement, 1 if ai_used else 0,
                 tools, scope, actor, now))
    finally:
        con.close()
    return get_declaration(did)


def _pub(row) -> dict:
    d = dict(row)
    d["ai_used"] = bool(d["ai_used"])
    d["attestation"] = (
        "Author attestation — recorded by the signed-in user with a timestamp. "
        "It is not independently verified.")
    d["disclosure"] = _disclosure_text(d)
    return d


def _disclosure_text(d: dict) -> str:
    if d["ai_used"]:
        return (f"{d['statement']} Generative AI tools used: {d['tools']}. "
                f"Purpose: {d['scope']}. The author(s) reviewed and edited all "
                "AI-assisted output and take full responsibility for the content.")
    return (f"{d['statement']} No generative AI tools were used in the preparation "
            "of this work.")


def get_declaration(did: str, user_id=None):
    con = db.connect()
    try:
        sql = "SELECT * FROM authorship_declarations WHERE id = ?"
        params = [did]
        if user_id is not None:
            sql += " AND user_id = ?"
            params.append(user_id)
        row = con.execute(sql, params).fetchone()
        return _pub(row) if row else None
    finally:
        con.close()


def latest_for_paper(paper_id: str, user_id=None):
    con = db.connect()
    try:
        sql = ("SELECT * FROM authorship_declarations WHERE paper_id = ?")
        params = [paper_id]
        if user_id is not None:
            sql += " AND user_id = ?"
            params.append(user_id)
        row = con.execute(
            sql + " ORDER BY created_at DESC, rowid DESC LIMIT 1", params).fetchone()
        return _pub(row) if row else None
    finally:
        con.close()


def history_for_paper(paper_id: str, limit: int = 20, user_id=None) -> list:
    con = db.connect()
    try:
        sql = "SELECT * FROM authorship_declarations WHERE paper_id = ?"
        params = [paper_id]
        if user_id is not None:
            sql += " AND user_id = ?"
            params.append(user_id)
        params.append(limit)
        rows = con.execute(
            sql + " ORDER BY created_at DESC, rowid DESC LIMIT ?", params).fetchall()
        return [_pub(r) for r in rows]
    finally:
        con.close()
