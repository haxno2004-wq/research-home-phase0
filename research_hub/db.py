"""Research Hub domain storage.

Separate SQLite file (data/research_hub.db) so research data evolves
independently from the Command Center hub tables. Cross-cutting metrics and
events still reach the main hub through core.database (used by the module agent).

Integrity rules implemented here:
- Every paper status change is recorded in paper_events with from/to status,
  timestamp and actor (actor is 'local_user' until authentication ships in Phase 2).
- Demonstration data is flagged is_demo=1 and can be cleared wholesale without
  touching real records. It must always be displayed labelled "DEMO DATA — NOT REAL".
- All queries are parameterised (no string interpolation of user input).
"""
import sqlite3
import json
import uuid
from datetime import date, datetime, timedelta, timezone

from core.config import DATA_DIR, ensure_directories

DB_PATH = DATA_DIR / "research_hub.db"

LIFECYCLE = [
    "idea", "literature_review", "manuscript_draft", "internal_review",
    "journal_selection", "preparing_submission", "submitted", "technical_check",
    "with_editor", "under_review", "revision_requested", "revised_submitted",
    "accepted", "rejected", "withdrawn", "published",
]

STATUS_LABELS = {
    "idea": "Idea",
    "literature_review": "Literature Review",
    "manuscript_draft": "Manuscript Draft",
    "internal_review": "Internal Review",
    "journal_selection": "Journal Selection",
    "preparing_submission": "Preparing Submission",
    "submitted": "Submitted",
    "technical_check": "Technical Check",
    "with_editor": "With Editor",
    "under_review": "Under Review",
    "revision_requested": "Revision Requested",
    "revised_submitted": "Revised Manuscript Submitted",
    "accepted": "Accepted",
    "rejected": "Rejected",
    "withdrawn": "Withdrawn",
    "published": "Published",
}

PAPER_FIELDS = {
    "title", "authors", "year", "venue", "doi", "status", "journal_name",
    "manuscript_id", "submission_date", "revision_deadline",
    "decision_date", "publication_date", "notes", "abstract", "keywords",
}

BUCKETS = {
    "preparing": {"idea", "literature_review", "manuscript_draft", "internal_review",
                  "journal_selection", "preparing_submission"},
    "submitted": {"submitted", "technical_check", "with_editor", "under_review"},
    "revision": {"revision_requested", "revised_submitted"},
    "decided": {"accepted", "rejected", "withdrawn"},
    "published": {"published"},
}

SCHEMA = """
CREATE TABLE IF NOT EXISTS papers (
    id TEXT PRIMARY KEY,
    user_id TEXT NOT NULL DEFAULT '',
    title TEXT NOT NULL,
    authors TEXT NOT NULL DEFAULT '',
    year INTEGER,
    venue TEXT NOT NULL DEFAULT '',
    doi TEXT NOT NULL DEFAULT '',
    status TEXT NOT NULL DEFAULT 'idea',
    journal_name TEXT NOT NULL DEFAULT '',
    manuscript_id TEXT NOT NULL DEFAULT '',
    submission_date TEXT NOT NULL DEFAULT '',
    revision_deadline TEXT NOT NULL DEFAULT '',
    decision_date TEXT NOT NULL DEFAULT '',
    publication_date TEXT NOT NULL DEFAULT '',
    notes TEXT NOT NULL DEFAULT '',
    abstract TEXT NOT NULL DEFAULT '',
    keywords TEXT NOT NULL DEFAULT '',
    is_demo INTEGER NOT NULL DEFAULT 0,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS paper_events (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id TEXT NOT NULL DEFAULT '',
    paper_id TEXT NOT NULL REFERENCES papers(id) ON DELETE CASCADE,
    event_type TEXT NOT NULL,
    from_status TEXT NOT NULL DEFAULT '',
    to_status TEXT NOT NULL DEFAULT '',
    note TEXT NOT NULL DEFAULT '',
    actor TEXT NOT NULL DEFAULT 'local_user',
    created_at TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_events_paper ON paper_events(paper_id);
CREATE INDEX IF NOT EXISTS idx_papers_status ON papers(status);
CREATE TABLE IF NOT EXISTS users (
    id TEXT PRIMARY KEY,
    username TEXT UNIQUE NOT NULL,
    password_hash TEXT NOT NULL,
    display_name TEXT NOT NULL DEFAULT '',
    email TEXT NOT NULL DEFAULT '',
    affiliation TEXT NOT NULL DEFAULT '',
    orcid TEXT NOT NULL DEFAULT '',
    bio TEXT NOT NULL DEFAULT '',
    is_admin INTEGER NOT NULL DEFAULT 0,
    disabled INTEGER NOT NULL DEFAULT 0,
    disabled_at TEXT NOT NULL DEFAULT '',
    disabled_reason TEXT NOT NULL DEFAULT '',
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS sessions (
    id TEXT PRIMARY KEY,
    user_id TEXT NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    created_at TEXT NOT NULL,
    expires_at TEXT NOT NULL,
    revoked_at TEXT NOT NULL DEFAULT ''
);
CREATE TABLE IF NOT EXISTS documents (
    id TEXT PRIMARY KEY,
    user_id TEXT NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    paper_id TEXT NOT NULL DEFAULT '',
    folder TEXT NOT NULL DEFAULT '',
    title TEXT NOT NULL,
    filename TEXT NOT NULL,
    doc_type TEXT NOT NULL DEFAULT 'manuscript',
    mime_type TEXT NOT NULL DEFAULT '',
    size_bytes INTEGER NOT NULL DEFAULT 0,
    sha256 TEXT NOT NULL DEFAULT '',
    version INTEGER NOT NULL DEFAULT 1,
    tags TEXT NOT NULL DEFAULT '',
    notes TEXT NOT NULL DEFAULT '',
    is_demo INTEGER NOT NULL DEFAULT 0,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS document_versions (
    id TEXT PRIMARY KEY,
    document_id TEXT NOT NULL REFERENCES documents(id) ON DELETE CASCADE,
    version INTEGER NOT NULL,
    storage_name TEXT NOT NULL,
    filename TEXT NOT NULL,
    mime_type TEXT NOT NULL DEFAULT '',
    size_bytes INTEGER NOT NULL DEFAULT 0,
    sha256 TEXT NOT NULL,
    note TEXT NOT NULL DEFAULT '',
    created_by TEXT NOT NULL DEFAULT '',
    created_at TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_sessions_user ON sessions(user_id);
CREATE INDEX IF NOT EXISTS idx_documents_user ON documents(user_id);
CREATE INDEX IF NOT EXISTS idx_versions_doc ON document_versions(document_id);
CREATE TABLE IF NOT EXISTS paper_sources (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id TEXT NOT NULL DEFAULT '',
    paper_id TEXT NOT NULL REFERENCES papers(id) ON DELETE CASCADE,
    source TEXT NOT NULL,
    doi TEXT NOT NULL DEFAULT '',
    payload TEXT NOT NULL,
    retrieved_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS paper_references (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id TEXT NOT NULL DEFAULT '',
    paper_id TEXT NOT NULL REFERENCES papers(id) ON DELETE CASCADE,
    position INTEGER NOT NULL DEFAULT 0,
    title TEXT NOT NULL DEFAULT '',
    authors TEXT NOT NULL DEFAULT '',
    year INTEGER,
    doi TEXT NOT NULL DEFAULT '',
    venue TEXT NOT NULL DEFAULT '',
    oa_id TEXT NOT NULL DEFAULT '',
    source TEXT NOT NULL DEFAULT '',
    retrieved_at TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_ps_paper ON paper_sources(paper_id);
CREATE INDEX IF NOT EXISTS idx_pref_paper ON paper_references(paper_id);
CREATE TABLE IF NOT EXISTS journal_recommendations (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id TEXT NOT NULL DEFAULT '',
    paper_id TEXT NOT NULL REFERENCES papers(id) ON DELETE CASCADE,
    terms TEXT NOT NULL DEFAULT '[]',
    payload TEXT NOT NULL,
    retrieved_at TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_jrec_paper ON journal_recommendations(paper_id);

-- ---- Phase 4b: Literature & Integrity -------------------------------------
CREATE TABLE IF NOT EXISTS document_texts (
    document_id TEXT NOT NULL REFERENCES documents(id) ON DELETE CASCADE,
    version INTEGER NOT NULL,
    method TEXT NOT NULL,
    text TEXT NOT NULL DEFAULT '',
    paragraphs TEXT NOT NULL DEFAULT '[]',
    char_count INTEGER NOT NULL DEFAULT 0,
    warnings TEXT NOT NULL DEFAULT '[]',
    extracted_by TEXT NOT NULL DEFAULT '',
    created_at TEXT NOT NULL,
    PRIMARY KEY(document_id, version)
);
CREATE TABLE IF NOT EXISTS literature_items (
    id TEXT PRIMARY KEY,
    user_id TEXT NOT NULL DEFAULT '',
    doi TEXT NOT NULL DEFAULT '',
    title TEXT NOT NULL,
    authors TEXT NOT NULL DEFAULT '',
    year INTEGER,
    venue TEXT NOT NULL DEFAULT '',
    abstract TEXT NOT NULL DEFAULT '',
    url TEXT NOT NULL DEFAULT '',
    source TEXT NOT NULL DEFAULT 'manual',
    external_id TEXT NOT NULL DEFAULT '',
    retrieved_at TEXT NOT NULL,
    tags TEXT NOT NULL DEFAULT '',
    notes TEXT NOT NULL DEFAULT '',
    paper_id TEXT NOT NULL DEFAULT '',
    created_by TEXT NOT NULL DEFAULT '',
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_lit_paper ON literature_items(paper_id);
CREATE TABLE IF NOT EXISTS search_cache (
    key TEXT PRIMARY KEY,
    provider TEXT NOT NULL,
    payload TEXT NOT NULL,
    retrieved_at TEXT NOT NULL,
    expires_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS api_usage (
    user_id TEXT NOT NULL,
    day TEXT NOT NULL,
    provider TEXT NOT NULL,
    calls INTEGER NOT NULL DEFAULT 0,
    PRIMARY KEY(user_id, day, provider)
);
CREATE TABLE IF NOT EXISTS comparison_matrices (
    id TEXT PRIMARY KEY,
    user_id TEXT NOT NULL DEFAULT '',
    title TEXT NOT NULL,
    columns TEXT NOT NULL DEFAULT '[]',
    created_by TEXT NOT NULL DEFAULT '',
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS comparison_rows (
    id TEXT PRIMARY KEY,
    user_id TEXT NOT NULL DEFAULT '',
    matrix_id TEXT NOT NULL REFERENCES comparison_matrices(id) ON DELETE CASCADE,
    source_id TEXT NOT NULL DEFAULT '',
    label TEXT NOT NULL DEFAULT '',
    cell_values TEXT NOT NULL DEFAULT '{}',
    position INTEGER NOT NULL DEFAULT 0,
    updated_at TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_crow_matrix ON comparison_rows(matrix_id);
CREATE TABLE IF NOT EXISTS similarity_runs (
    id TEXT PRIMARY KEY,
    user_id TEXT NOT NULL DEFAULT '',
    document_id TEXT NOT NULL REFERENCES documents(id) ON DELETE CASCADE,
    compared_ids TEXT NOT NULL DEFAULT '[]',
    overall REAL NOT NULL DEFAULT 0,
    payload TEXT NOT NULL,
    created_by TEXT NOT NULL DEFAULT '',
    created_at TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_sim_doc ON similarity_runs(document_id);
CREATE TABLE IF NOT EXISTS authorship_declarations (
    id TEXT PRIMARY KEY,
    user_id TEXT NOT NULL DEFAULT '',
    paper_id TEXT NOT NULL REFERENCES papers(id) ON DELETE CASCADE,
    statement TEXT NOT NULL,
    ai_used INTEGER NOT NULL DEFAULT 0,
    tools TEXT NOT NULL DEFAULT '',
    scope TEXT NOT NULL DEFAULT '',
    created_by TEXT NOT NULL,
    created_at TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_decl_paper ON authorship_declarations(paper_id);

-- ---- Phase 6: submission packs --------------------------------------------
CREATE TABLE IF NOT EXISTS submission_packs (
    id TEXT PRIMARY KEY,
    user_id TEXT NOT NULL DEFAULT '',
    paper_id TEXT NOT NULL REFERENCES papers(id) ON DELETE CASCADE,
    journal_name TEXT NOT NULL DEFAULT '',
    journal_facts TEXT NOT NULL DEFAULT '{}',
    checklist TEXT NOT NULL DEFAULT '[]',
    cover_letter TEXT NOT NULL DEFAULT '',
    include_declaration INTEGER NOT NULL DEFAULT 0,
    declaration_text TEXT NOT NULL DEFAULT '',
    state TEXT NOT NULL DEFAULT 'draft',
    approved_by TEXT NOT NULL DEFAULT '',
    approved_at TEXT NOT NULL DEFAULT '',
    submitted_at TEXT NOT NULL DEFAULT '',
    created_by TEXT NOT NULL DEFAULT '',
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_pack_paper ON submission_packs(paper_id);

-- ---- Phase 8: billing and payment gateway ----------------------------------
CREATE TABLE IF NOT EXISTS billing_customers (
    id TEXT PRIMARY KEY,
    user_id TEXT NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    provider TEXT NOT NULL DEFAULT '',
    provider_customer_id TEXT NOT NULL DEFAULT '',
    email TEXT NOT NULL DEFAULT '',
    name TEXT NOT NULL DEFAULT '',
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);
CREATE UNIQUE INDEX IF NOT EXISTS idx_billing_customer_user ON billing_customers(user_id);
CREATE UNIQUE INDEX IF NOT EXISTS idx_billing_customer_provider ON billing_customers(provider, provider_customer_id);

CREATE TABLE IF NOT EXISTS billing_plans (
    id TEXT PRIMARY KEY,
    name TEXT NOT NULL,
    description TEXT NOT NULL DEFAULT '',
    amount INTEGER NOT NULL DEFAULT 0,
    currency TEXT NOT NULL DEFAULT 'INR',
    interval TEXT NOT NULL DEFAULT 'month',
    interval_count INTEGER NOT NULL DEFAULT 1,
    features TEXT NOT NULL DEFAULT '[]',
    active INTEGER NOT NULL DEFAULT 1,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS payment_orders (
    id TEXT PRIMARY KEY,
    user_id TEXT NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    provider TEXT NOT NULL DEFAULT '',
    provider_order_id TEXT NOT NULL DEFAULT '',
    amount INTEGER NOT NULL DEFAULT 0,
    currency TEXT NOT NULL DEFAULT 'INR',
    status TEXT NOT NULL DEFAULT 'created',
    receipt TEXT NOT NULL DEFAULT '',
    metadata TEXT NOT NULL DEFAULT '{}',
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL,
    paid_at TEXT NOT NULL DEFAULT ''
);
CREATE INDEX IF NOT EXISTS idx_payment_order_user ON payment_orders(user_id);
CREATE UNIQUE INDEX IF NOT EXISTS idx_payment_order_provider ON payment_orders(provider, provider_order_id);

CREATE TABLE IF NOT EXISTS payment_events (
    id TEXT PRIMARY KEY,
    provider TEXT NOT NULL DEFAULT '',
    event_id TEXT NOT NULL DEFAULT '',
    event_type TEXT NOT NULL DEFAULT '',
    payload TEXT NOT NULL DEFAULT '{}',
    processed INTEGER NOT NULL DEFAULT 0,
    created_at TEXT NOT NULL
);
CREATE UNIQUE INDEX IF NOT EXISTS idx_payment_event_provider ON payment_events(provider, event_id);

CREATE TABLE IF NOT EXISTS subscriptions (
    id TEXT PRIMARY KEY,
    user_id TEXT NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    plan_id TEXT NOT NULL REFERENCES billing_plans(id) ON DELETE CASCADE,
    provider TEXT NOT NULL DEFAULT '',
    provider_subscription_id TEXT NOT NULL DEFAULT '',
    status TEXT NOT NULL DEFAULT 'active',
    current_period_start TEXT NOT NULL DEFAULT '',
    current_period_end TEXT NOT NULL DEFAULT '',
    cancel_at_period_end INTEGER NOT NULL DEFAULT 0,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);
CREATE UNIQUE INDEX IF NOT EXISTS idx_subscription_user ON subscriptions(user_id);
CREATE UNIQUE INDEX IF NOT EXISTS idx_subscription_provider ON subscriptions(provider, provider_subscription_id);

CREATE TABLE IF NOT EXISTS refund_records (
    id TEXT PRIMARY KEY,
    payment_order_id TEXT NOT NULL REFERENCES payment_orders(id) ON DELETE CASCADE,
    user_id TEXT NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    amount INTEGER NOT NULL DEFAULT 0,
    currency TEXT NOT NULL DEFAULT 'INR',
    reason TEXT NOT NULL DEFAULT '',
    provider_refund_id TEXT NOT NULL DEFAULT '',
    status TEXT NOT NULL DEFAULT 'pending',
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_refund_user ON refund_records(user_id);

-- ---- Phase 7: invite-only accounts, admin audit, login throttling ----------
CREATE TABLE IF NOT EXISTS invites (
    id TEXT PRIMARY KEY,
    code_hash TEXT UNIQUE NOT NULL,
    created_by TEXT NOT NULL,
    note TEXT NOT NULL DEFAULT '',
    created_at TEXT NOT NULL,
    expires_at TEXT NOT NULL,
    used_by TEXT NOT NULL DEFAULT '',
    used_at TEXT NOT NULL DEFAULT '',
    revoked_at TEXT NOT NULL DEFAULT ''
);
CREATE INDEX IF NOT EXISTS idx_invites_creator ON invites(created_by);
CREATE TABLE IF NOT EXISTS admin_audit (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    actor_id TEXT NOT NULL DEFAULT '',
    actor_username TEXT NOT NULL DEFAULT '',
    action TEXT NOT NULL,
    target TEXT NOT NULL DEFAULT '',
    detail TEXT NOT NULL DEFAULT '',
    ip TEXT NOT NULL DEFAULT '',
    created_at TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_audit_created ON admin_audit(created_at);
CREATE TABLE IF NOT EXISTS login_attempts (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    key TEXT NOT NULL,
    attempted_at TEXT NOT NULL,
    success INTEGER NOT NULL DEFAULT 0
);
CREATE INDEX IF NOT EXISTS idx_login_attempt_key
    ON login_attempts(key, attempted_at);

-- ---- Phase 8: owner administration portal --------------------------------
-- Secrets are stored as ciphertext/nonce/tag only. There is deliberately no
-- plaintext column, and these tables are global (never included in account
-- export or per-user deletion).
CREATE TABLE IF NOT EXISTS admin_secrets (
    name TEXT PRIMARY KEY,
    provider TEXT NOT NULL DEFAULT '',
    ciphertext BLOB NOT NULL,
    nonce BLOB NOT NULL,
    tag BLOB NOT NULL,
    key_version INTEGER NOT NULL DEFAULT 1,
    updated_by TEXT NOT NULL DEFAULT '',
    updated_at TEXT NOT NULL,
    last_tested_at TEXT NOT NULL DEFAULT '',
    last_test_status TEXT NOT NULL DEFAULT '',
    last_test_detail TEXT NOT NULL DEFAULT ''
);
CREATE TABLE IF NOT EXISTS admin_settings (
    key TEXT PRIMARY KEY,
    value TEXT NOT NULL DEFAULT '',
    updated_by TEXT NOT NULL DEFAULT '',
    updated_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS owner_notification_state (
    notification_id TEXT NOT NULL,
    owner_id TEXT NOT NULL,
    read_at TEXT NOT NULL DEFAULT '',
    PRIMARY KEY (notification_id, owner_id)
);

-- ---- Phase 4c: private researcher follows (local only) --------------------
CREATE TABLE IF NOT EXISTS followed_authors (
    id TEXT PRIMARY KEY,
    user_id TEXT NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    openalex_id TEXT NOT NULL,
    display_name TEXT NOT NULL,
    orcid TEXT NOT NULL DEFAULT '',
    institution TEXT NOT NULL DEFAULT '',
    created_at TEXT NOT NULL
);
CREATE UNIQUE INDEX IF NOT EXISTS idx_follow_user_author
    ON followed_authors(user_id, openalex_id);
CREATE INDEX IF NOT EXISTS idx_follow_user ON followed_authors(user_id);

-- ---- Phase 5: ORCID public-record import (no OAuth tokens) ----------------
CREATE TABLE IF NOT EXISTS orcid_imports (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id TEXT NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    orcid TEXT NOT NULL,
    imported_at TEXT NOT NULL,
    created_count INTEGER NOT NULL DEFAULT 0,
    linked_count INTEGER NOT NULL DEFAULT 0,
    skipped_count INTEGER NOT NULL DEFAULT 0,
    total_count INTEGER NOT NULL DEFAULT 0,
    status TEXT NOT NULL DEFAULT 'ok',
    message TEXT NOT NULL DEFAULT ''
);
CREATE INDEX IF NOT EXISTS idx_orcid_import_user ON orcid_imports(user_id);
CREATE TABLE IF NOT EXISTS orcid_work_map (
    user_id TEXT NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    orcid TEXT NOT NULL,
    work_key TEXT NOT NULL,
    paper_id TEXT NOT NULL REFERENCES papers(id) ON DELETE CASCADE,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL,
    PRIMARY KEY (user_id, orcid, work_key)
);
CREATE INDEX IF NOT EXISTS idx_orcid_map_paper ON orcid_work_map(paper_id);

-- ---- Operations ledger: real orchestrator runtime telemetry ----------------
-- These tables are global admin telemetry, not user-owned research data, so
-- they are deliberately absent from OWNED_TABLES.
CREATE TABLE IF NOT EXISTS ops_agents (
    agent_id TEXT PRIMARY KEY,
    role TEXT NOT NULL DEFAULT '',
    status TEXT NOT NULL DEFAULT 'unknown',
    current_task_id TEXT NOT NULL DEFAULT '',
    session_id TEXT NOT NULL DEFAULT '',
    heartbeat_at TEXT NOT NULL DEFAULT '',
    last_seen_at TEXT NOT NULL DEFAULT '',
    metadata TEXT NOT NULL DEFAULT '{}',
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS ops_events (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    at TEXT NOT NULL,
    actor TEXT NOT NULL DEFAULT 'system',
    kind TEXT NOT NULL DEFAULT 'event',
    severity TEXT NOT NULL DEFAULT 'info',
    task_id TEXT NOT NULL DEFAULT '',
    message TEXT NOT NULL DEFAULT '',
    detail TEXT NOT NULL DEFAULT '{}'
);
CREATE INDEX IF NOT EXISTS idx_ops_events_at ON ops_events(at);
CREATE INDEX IF NOT EXISTS idx_ops_events_task ON ops_events(task_id);
CREATE TABLE IF NOT EXISTS ops_checks (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    at TEXT NOT NULL,
    name TEXT NOT NULL,
    status TEXT NOT NULL,
    summary TEXT NOT NULL DEFAULT '',
    duration_ms INTEGER NOT NULL DEFAULT 0,
    command TEXT NOT NULL DEFAULT '',
    output TEXT NOT NULL DEFAULT '',
    commit_sha TEXT NOT NULL DEFAULT '',
    actor TEXT NOT NULL DEFAULT 'system'
);
CREATE INDEX IF NOT EXISTS idx_ops_checks_at ON ops_checks(at);
CREATE INDEX IF NOT EXISTS idx_ops_checks_name ON ops_checks(name);
"""

# Demonstration data. Titles are prefixed "DEMO —" and rows are is_demo=1 so the
# UI can (and must) label them. Dates are computed relative to today so the demo
# board always looks live. Never presented as real research records.
def _demo_rows():
    today = date.today()
    plus = lambda days: (today + timedelta(days=days)).isoformat()   # noqa: E731
    minus = lambda days: (today - timedelta(days=days)).isoformat()  # noqa: E731
    return [
        ("DEMO — Data-Driven Fatigue Life Prediction for Aircraft Aluminium Alloys",
         "A. Researcher, D. Scholar", 2025, "submitted",
         "Demo Journal of Aerospace Engineering", minus(30), plus(14)),
        ("DEMO — Systematic Review of Composite Delamination Detection Methods",
         "A. Researcher", 2026, "under_review", "", minus(12), plus(30)),
        ("DEMO — Machine-Learning Surrogates for Turbulence Modelling: A Survey",
         "D. Scholar", 2026, "revision_requested", "", minus(120), plus(7)),
        ("DEMO — Low-Cost Wind-Tunnel Flow Visualisation for Undergraduate Labs",
         "T. Student", 2025, "published", "", minus(160), ""),
        ("DEMO — Aeroelastic Analysis of a Flexible UAV Wing Using Open-Source Tools",
         "A. Researcher, T. Student", 2026, "manuscript_draft", "", "", ""),
        ("DEMO — Scoping Review of Digital-Twin Adoption in Aircraft MRO",
         "D. Scholar", 2026, "idea", "", "", ""),
    ]


def _now() -> str:
    return datetime.now(timezone.utc).astimezone().isoformat(timespec="seconds")


def connect():
    ensure_directories()
    con = sqlite3.connect(DB_PATH)
    con.row_factory = sqlite3.Row
    con.execute("PRAGMA foreign_keys = ON")
    # Master-agent heartbeats and the web app can write concurrently on Windows.
    con.execute("PRAGMA busy_timeout = 5000")
    return con


def get_setting(key: str, default: str = "") -> str:
    """Read one owner setting; falls back to ``default`` when unset.

    Kept here (rather than in the owner service) because authentication reads
    the session lifetime and must not import a higher-level module.
    """
    con = connect()
    try:
        row = con.execute(
            "SELECT value FROM admin_settings WHERE key = ?", (key,)).fetchone()
        return str(row["value"]) if row else default
    except sqlite3.Error:
        return default
    finally:
        con.close()


def init_db():
    con = connect()
    try:
        with con:
            con.executescript(SCHEMA)
            # additive migrations for databases created before a column existed
            cols = {r["name"] for r in con.execute("PRAGMA table_info(papers)")}
            for col in ("abstract", "keywords"):
                if col not in cols:
                    con.execute(f"ALTER TABLE papers ADD COLUMN {col} "
                                "TEXT NOT NULL DEFAULT ''")
            user_cols = {r["name"] for r in con.execute("PRAGMA table_info(users)")}
            for col, ddl in (
                    ("disabled", "INTEGER NOT NULL DEFAULT 0"),
                    ("disabled_at", "TEXT NOT NULL DEFAULT ''"),
                    ("disabled_reason", "TEXT NOT NULL DEFAULT ''")):
                if col not in user_cols:
                    con.execute(f"ALTER TABLE users ADD COLUMN {col} {ddl}")
            _migrate_ownership(con)
            _backfill_ownerless(con)
            # The old DOI index was global; ownership makes it per user.
            con.execute("DROP INDEX IF EXISTS idx_lit_doi")
            con.execute("CREATE UNIQUE INDEX IF NOT EXISTS idx_lit_doi "
                        "ON literature_items(user_id, doi) WHERE doi <> ''")
    finally:
        con.close()


# Tables whose rows belong to one user. Child tables keep a copy of the owner
# so every query can be filtered without relying on a join alone.
OWNED_TABLES = (
    "papers", "paper_events", "paper_sources", "paper_references",
    "journal_recommendations", "literature_items", "comparison_matrices",
    "comparison_rows", "similarity_runs", "authorship_declarations",
    "submission_packs",
    "billing_customers", "payment_orders", "payment_events",
    "subscriptions", "refund_records",
)


def _migrate_ownership(con):
    """Add Phase 7 user_id columns to databases created before multi-user."""
    for table in OWNED_TABLES:
        cols = {r["name"] for r in con.execute(f"PRAGMA table_info({table})")}
        if "user_id" not in cols:
            con.execute(f"ALTER TABLE {table} ADD COLUMN user_id "
                        "TEXT NOT NULL DEFAULT ''")
    # Indexes are created after the columns exist on upgraded databases.
    for table in OWNED_TABLES:
        con.execute(f"CREATE INDEX IF NOT EXISTS idx_{table}_user "
                    f"ON {table}(user_id)")


def _legacy_owner(con) -> str:
    row = con.execute(
        "SELECT id FROM users ORDER BY is_admin DESC, created_at, rowid LIMIT 1"
    ).fetchone()
    return row["id"] if row else ""


def _sync_child_owners(con):
    """Copy the owner from the parent row for paper/matrix/document children."""
    paper_children = ("paper_events", "paper_sources", "paper_references",
                      "journal_recommendations", "authorship_declarations",
                      "submission_packs")
    for table in paper_children:
        con.execute(
            f"UPDATE {table} SET user_id = COALESCE(("
            f"SELECT p.user_id FROM papers p WHERE p.id = {table}.paper_id), '') "
            f"WHERE user_id = '' OR user_id <> COALESCE(("
            f"SELECT p.user_id FROM papers p WHERE p.id = {table}.paper_id), '')")
    con.execute(
        "UPDATE comparison_rows SET user_id = COALESCE(("
        "SELECT m.user_id FROM comparison_matrices m "
        "WHERE m.id = comparison_rows.matrix_id), '') "
        "WHERE user_id = '' OR user_id <> COALESCE(("
        "SELECT m.user_id FROM comparison_matrices m "
        "WHERE m.id = comparison_rows.matrix_id), '')")
    con.execute(
        "UPDATE similarity_runs SET user_id = COALESCE(("
        "SELECT d.user_id FROM documents d WHERE d.id = similarity_runs.document_id), '') "
        "WHERE user_id = '' OR user_id <> COALESCE(("
        "SELECT d.user_id FROM documents d WHERE d.id = similarity_runs.document_id), '')")


def _backfill_ownerless(con):
    """Assign pre-Phase-7 rows to the first administrator, once, at startup."""
    owner = _legacy_owner(con)
    if not owner:
        return 0
    moved = 0
    for table in ("papers", "literature_items", "comparison_matrices"):
        cur = con.execute(f"UPDATE {table} SET user_id = ? WHERE user_id = ''",
                          (owner,))
        moved += cur.rowcount
    _sync_child_owners(con)
    return moved


def claim_ownerless(user_id: str) -> int:
    """Attach legacy rows to the first account created after an upgrade."""
    con = connect()
    try:
        with con:
            moved = 0
            for table in ("papers", "literature_items", "comparison_matrices"):
                cur = con.execute(
                    f"UPDATE {table} SET user_id = ? WHERE user_id = ''",
                    (user_id,))
                moved += cur.rowcount
            _sync_child_owners(con)
            # Runs whose document is already owned get that owner; anything
            # still unowned can safely follow the first account.
            con.execute("UPDATE similarity_runs SET user_id = ? WHERE user_id = ''",
                        (user_id,))
            return moved
    finally:
        con.close()


def _insert_paper(con, data, user_id="", is_demo=0, actor="local_user",
                  note="Paper created"):
    pid = uuid.uuid4().hex[:12]
    now = _now()
    con.execute(
        "INSERT INTO papers(id,user_id,title,authors,year,venue,doi,status,"
        "journal_name,manuscript_id,submission_date,revision_deadline,"
        "decision_date,publication_date,notes,abstract,keywords,is_demo,"
        "created_at,updated_at) "
        "VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
        (pid, user_id, data["title"], data["authors"], data["year"], data["venue"],
         data["doi"], data["status"], data["journal_name"], data["manuscript_id"],
         data["submission_date"], data["revision_deadline"], data["decision_date"],
         data["publication_date"], data["notes"], data.get("abstract", ""),
         data.get("keywords", ""), is_demo, now, now))
    con.execute(
        "INSERT INTO paper_events(user_id,paper_id,event_type,from_status,"
        "to_status,note,actor,created_at) VALUES(?,?,?,?,?,?,?,?)",
        (user_id, pid, "created", "", data["status"], note, actor, now))
    return pid


def create_paper(fields: dict, user_id="", actor="local_user"):
    data = {k: fields.get(k, "") for k in PAPER_FIELDS}
    if not str(data["title"]).strip():
        raise ValueError("title is required")
    if data["status"] not in LIFECYCLE:
        data["status"] = "idea"
    if data["year"] in ("", None):
        data["year"] = None
    else:
        data["year"] = int(data["year"])
    con = connect()
    try:
        with con:
            pid = _insert_paper(con, data, user_id=user_id, actor=actor)
    finally:
        con.close()
    return get_paper(pid, user_id or None)


def list_papers(user_id=None, status=None, q=None):
    sql = "SELECT * FROM papers WHERE 1=1"
    params = []
    if user_id is not None:
        sql += " AND user_id = ?"
        params.append(user_id)
    if status in LIFECYCLE:
        sql += " AND status = ?"
        params.append(status)
    if q:
        sql += " AND (title LIKE ? OR authors LIKE ? OR journal_name LIKE ? OR doi LIKE ?)"
        params += [f"%{q}%"] * 4
    sql += " ORDER BY updated_at DESC"
    con = connect()
    try:
        return [dict(r) for r in con.execute(sql, params)]
    finally:
        con.close()


def get_paper(paper_id, user_id=None):
    con = connect()
    try:
        sql = "SELECT * FROM papers WHERE id = ?"
        params = [paper_id]
        if user_id is not None:
            sql += " AND user_id = ?"
            params.append(user_id)
        row = con.execute(sql, params).fetchone()
        if not row:
            return None
        paper = dict(row)
        paper["events"] = [dict(e) for e in con.execute(
            "SELECT * FROM paper_events WHERE paper_id = ? ORDER BY id DESC",
            (paper_id,))]
        return paper
    finally:
        con.close()


def update_paper(paper_id, fields, actor="local_user", user_id=None):
    allowed = {k: v for k, v in fields.items() if k in PAPER_FIELDS and k != "status"}
    if allowed and "year" in allowed and allowed["year"] in ("", None):
        allowed["year"] = None
    if allowed:
        con = connect()
        try:
            sql = "SELECT * FROM papers WHERE id = ?"
            params = [paper_id]
            if user_id is not None:
                sql += " AND user_id = ?"
                params.append(user_id)
            row = con.execute(sql, params).fetchone()
            if not row:
                raise KeyError(paper_id)
            sets, params = [], []
            for k, v in allowed.items():
                sets.append(f"{k} = ?")
                params.append(v)
            sets.append("updated_at = ?")
            params.append(_now())
            params.append(paper_id)
            with con:
                con.execute(f"UPDATE papers SET {', '.join(sets)} WHERE id = ?", params)
                con.execute(
                    "INSERT INTO paper_events(user_id,paper_id,event_type,"
                    "from_status,to_status,note,actor,created_at) "
                    "VALUES(?,?,?,?,?,?,?,?)",
                    (row["user_id"], paper_id, "update", "", "",
                     "Details updated: " + ", ".join(sorted(allowed)), actor, _now()))
        finally:
            con.close()
    return get_paper(paper_id, user_id)


def change_status(paper_id, new_status, note="", actor="local_user", user_id=None):
    if new_status not in LIFECYCLE:
        raise ValueError("Unknown status: " + str(new_status))
    con = connect()
    try:
        sql = "SELECT * FROM papers WHERE id = ?"
        params = [paper_id]
        if user_id is not None:
            sql += " AND user_id = ?"
            params.append(user_id)
        row = con.execute(sql, params).fetchone()
        if not row:
            raise KeyError(paper_id)
        if row["status"] == new_status:
            raise ValueError(f"Paper is already in status '{new_status}'")
        with con:
            con.execute("UPDATE papers SET status = ?, updated_at = ? WHERE id = ?",
                        (new_status, _now(), paper_id))
            con.execute(
                "INSERT INTO paper_events(user_id,paper_id,event_type,"
                "from_status,to_status,note,actor,created_at) "
                "VALUES(?,?,?,?,?,?,?,?)",
                (row["user_id"], paper_id, "status_change", row["status"],
                 new_status, note, actor, _now()))
    finally:
        con.close()
    return get_paper(paper_id, user_id)


def delete_paper(paper_id, user_id=None):
    con = connect()
    try:
        sql = "SELECT id FROM papers WHERE id = ?"
        params = [paper_id]
        if user_id is not None:
            sql += " AND user_id = ?"
            params.append(user_id)
        row = con.execute(sql, params).fetchone()
        if not row:
            return False
        with con:
            cur = con.execute("DELETE FROM papers WHERE id = ?", (paper_id,))
            con.execute("DELETE FROM paper_events WHERE paper_id = ?", (paper_id,))
            # keep documents, but drop their link to the deleted paper
            con.execute("UPDATE documents SET paper_id = '' WHERE paper_id = ?", (paper_id,))
        return cur.rowcount > 0
    finally:
        con.close()


def summary(user_id=None):
    con = connect()
    try:
        where, params = "", []
        if user_id is not None:
            where = " WHERE user_id = ?"
            params = [user_id]
        by_status = {r["status"]: r["c"] for r in con.execute(
            f"SELECT status, COUNT(*) AS c FROM papers{where} GROUP BY status", params)}
        total = sum(by_status.values())
        buckets = {name: sum(by_status.get(s, 0) for s in statuses)
                   for name, statuses in BUCKETS.items()}
        has_demo = bool(con.execute(
            f"SELECT 1 FROM papers{where}{' AND' if where else ' WHERE'} is_demo = 1 LIMIT 1",
            params).fetchone())
        today = date.today().isoformat()
        deadlines = [dict(r) for r in con.execute(
            f"SELECT id, title, journal_name, revision_deadline FROM papers"
            f"{where}{' AND' if where else ' WHERE'} revision_deadline != '' "
            "AND revision_deadline >= ? ORDER BY revision_deadline LIMIT 8",
            params + [today])]
        event_where, event_params = "", []
        if user_id is not None:
            event_where = " WHERE e.user_id = ?"
            event_params = [user_id]
        activity = [dict(r) for r in con.execute(
            "SELECT e.id, e.paper_id, e.event_type, e.from_status, e.to_status, "
            "e.note, e.actor, e.created_at, p.title "
            "FROM paper_events e LEFT JOIN papers p ON p.id = e.paper_id "
            f"{event_where} ORDER BY e.id DESC LIMIT 12", event_params)]
        return {"total_papers": total, "by_status": by_status, "buckets": buckets,
                "has_demo": has_demo, "upcoming_deadlines": deadlines,
                "recent_activity": activity}
    finally:
        con.close()


def demo_load(user_id=""):
    con = connect()
    n = 0
    try:
        with con:
            for (title, authors, year, status, journal, sub_date, rev_dead) in _demo_rows():
                _insert_paper(con, {
                    "title": title, "authors": authors, "year": year, "venue": "",
                    "doi": "", "status": status, "journal_name": journal,
                    "manuscript_id": "", "submission_date": sub_date,
                    "revision_deadline": rev_dead, "decision_date": "",
                    "publication_date": "", "notes": "Demo record for UI exploration.",
                }, user_id=user_id, is_demo=1, actor="demo_loader",
                    note="Demo paper loaded — labelled DEMO DATA — NOT REAL.")
                n += 1
    finally:
        con.close()
    return n


def demo_clear(user_id=None):
    con = connect()
    try:
        sql = "SELECT id FROM papers WHERE is_demo = 1"
        params = []
        if user_id is not None:
            sql += " AND user_id = ?"
            params.append(user_id)
        ids = [r["id"] for r in con.execute(sql, params)]
        with con:
            con.executemany("DELETE FROM paper_events WHERE paper_id = ?",
                            [(i,) for i in ids])
            con.execute("DELETE FROM papers WHERE is_demo = 1"
                        + (" AND user_id = ?" if user_id is not None else ""),
                        ((user_id,) if user_id is not None else ()))
        return len(ids)
    finally:
        con.close()


# ---------- verified external sources (Phase 3: never fabricated) ----------

def _paper_owner(con, paper_id: str) -> str:
    row = con.execute("SELECT user_id FROM papers WHERE id = ?", (paper_id,)).fetchone()
    return row["user_id"] if row else ""


def record_source(paper_id: str, source: str, doi: str, payload: dict) -> str:
    """Store one provider result, replacing any previous row for that source
    (the UI shows the latest retrieval). Returns the retrieval timestamp."""
    con = connect()
    try:
        con.execute("PRAGMA foreign_keys = ON")
        owner = _paper_owner(con, paper_id)
        retrieved = _now()
        with con:
            con.execute("DELETE FROM paper_sources WHERE paper_id = ? AND source = ?",
                        (paper_id, source))
            con.execute(
                "INSERT INTO paper_sources(user_id,paper_id,source,doi,payload,"
                "retrieved_at) VALUES(?,?,?,?,?,?)",
                (owner, paper_id, source, doi, json.dumps(payload), retrieved))
        return retrieved
    finally:
        con.close()


def get_sources(paper_id: str, user_id=None) -> list:
    con = connect()
    try:
        sql = ("SELECT source, doi, payload, retrieved_at FROM paper_sources "
               "WHERE paper_id = ?")
        params = [paper_id]
        if user_id is not None:
            sql += " AND user_id = ?"
            params.append(user_id)
        rows = [dict(r) for r in con.execute(sql + " ORDER BY retrieved_at", params)]
    finally:
        con.close()
    for r in rows:
        r["data"] = json.loads(r.pop("payload") or "{}")
    return rows


def source_names_for(paper_ids) -> dict:
    """Map each paper id to the distinct source names stored for it."""
    ids = [p for p in (paper_ids or []) if p]
    if not ids:
        return {}
    placeholders = ",".join("?" for _ in ids)
    con = connect()
    try:
        rows = con.execute(
            f"SELECT paper_id, source FROM paper_sources "
            f"WHERE paper_id IN ({placeholders})", ids).fetchall()
    finally:
        con.close()
    out = {}
    for row in rows:
        out.setdefault(row["paper_id"], set()).add(row["source"])
    return {pid: sorted(names) for pid, names in out.items()}


def record_orcid_import(user_id: str, orcid: str, created: int, linked: int,
                        skipped: int, total: int, status="ok",
                        message="") -> dict:
    """Append one ORCID import attempt and return the stored row."""
    con = connect()
    try:
        with con:
            cur = con.execute(
                "INSERT INTO orcid_imports(user_id,orcid,imported_at,"
                "created_count,linked_count,skipped_count,total_count,status,"
                "message) VALUES(?,?,?,?,?,?,?,?,?)",
                (user_id, orcid, _now(), created, linked, skipped, total,
                 status, message))
            run_id = cur.lastrowid
        row = con.execute(
            "SELECT id, orcid, imported_at, created_count AS created, "
            "linked_count AS linked, skipped_count AS skipped, "
            "total_count AS total, status, message "
            "FROM orcid_imports WHERE id = ?", (run_id,)).fetchone()
        return dict(row)
    finally:
        con.close()


def latest_orcid_import(user_id: str):
    """The user's most recent import attempt, successful or failed."""
    con = connect()
    try:
        row = con.execute(
            "SELECT id, orcid, imported_at, created_count AS created, "
            "linked_count AS linked, skipped_count AS skipped, "
            "total_count AS total, status, message "
            "FROM orcid_imports WHERE user_id = ? "
            "ORDER BY id DESC LIMIT 1", (user_id,)).fetchone()
        return dict(row) if row else None
    finally:
        con.close()


def orcid_work_paper(user_id: str, orcid: str, work_key: str) -> str:
    """Return the paper already mapped to one ORCID work, or ""."""
    con = connect()
    try:
        row = con.execute(
            "SELECT paper_id FROM orcid_work_map "
            "WHERE user_id = ? AND orcid = ? AND work_key = ?",
            (user_id, orcid, work_key)).fetchone()
        return row["paper_id"] if row else ""
    finally:
        con.close()


def link_orcid_work(user_id: str, orcid: str, work_key: str, paper_id: str):
    """Remember that one ORCID work maps to one paper (safe re-import)."""
    con = connect()
    try:
        now = _now()
        with con:
            con.execute(
                "INSERT INTO orcid_work_map(user_id,orcid,work_key,paper_id,"
                "created_at,updated_at) VALUES(?,?,?,?,?,?) "
                "ON CONFLICT(user_id,orcid,work_key) DO UPDATE SET "
                "paper_id = excluded.paper_id, updated_at = excluded.updated_at",
                (user_id, orcid, work_key, paper_id, now, now))
    finally:
        con.close()


def replace_references(paper_id: str, refs: list, source: str, retrieved_at: str):
    con = connect()
    try:
        con.execute("PRAGMA foreign_keys = ON")
        owner = _paper_owner(con, paper_id)
        with con:
            con.execute("DELETE FROM paper_references WHERE paper_id = ?", (paper_id,))
            con.executemany(
                "INSERT INTO paper_references(user_id,paper_id,position,title,"
                "authors,year,doi,venue,oa_id,source,retrieved_at) "
                "VALUES(?,?,?,?,?,?,?,?,?,?,?)",
                [(owner, paper_id, r.get("position", i + 1), r.get("title", ""),
                  r.get("authors", ""), r.get("year"), r.get("doi", ""),
                  r.get("venue", ""), r.get("oa_id", ""), source, retrieved_at)
                 for i, r in enumerate(refs)])
    finally:
        con.close()


def get_references(paper_id: str, user_id=None) -> list:
    con = connect()
    try:
        sql = ("SELECT position, title, authors, year, doi, venue, oa_id, source, "
               "retrieved_at FROM paper_references WHERE paper_id = ?")
        params = [paper_id]
        if user_id is not None:
            sql += " AND user_id = ?"
            params.append(user_id)
        return [dict(r) for r in con.execute(sql + " ORDER BY position", params)]
    finally:
        con.close()


def verified_paper_count(user_id=None) -> int:
    """Papers with an official Crossref or OpenAlex record.

    ORCID-imported and DOAJ-only rows are provenance, not independent
    bibliographic verification, so they must not inflate this number.
    """
    con = connect()
    try:
        sql = ("SELECT COUNT(DISTINCT paper_id) AS c FROM paper_sources "
               "WHERE source IN ('crossref', 'openalex')")
        params = []
        if user_id is not None:
            sql += " AND user_id = ?"
            params.append(user_id)
        return con.execute(sql, params).fetchone()["c"]
    finally:
        con.close()


def save_recommendations(paper_id: str, terms: list, payload: dict) -> str:
    """Store one recommendation run per paper (a new run replaces the last)."""
    con = connect()
    try:
        con.execute("PRAGMA foreign_keys = ON")
        owner = _paper_owner(con, paper_id)
        retrieved = payload.get("retrieved_at") or _now()
        with con:
            con.execute("DELETE FROM journal_recommendations WHERE paper_id = ?",
                        (paper_id,))
            con.execute(
                "INSERT INTO journal_recommendations(user_id,paper_id,terms,payload,"
                "retrieved_at) VALUES(?,?,?,?,?)",
                (owner, paper_id, json.dumps(terms), json.dumps(payload), retrieved))
        return retrieved
    finally:
        con.close()


def get_recommendations(paper_id: str, user_id=None):
    """The stored recommendation run for a paper, or None."""
    con = connect()
    try:
        sql = "SELECT payload FROM journal_recommendations WHERE paper_id = ?"
        params = [paper_id]
        if user_id is not None:
            sql += " AND user_id = ?"
            params.append(user_id)
        row = con.execute(sql, params).fetchone()
    finally:
        con.close()
    return json.loads(row["payload"]) if row else None


def verified_citation_sum(user_id=None):
    """Sum of citation counts across Crossref-verified papers, or None when
    nothing is verified (the UI shows 'Data unavailable' instead of 0)."""
    con = connect()
    try:
        sql = "SELECT payload FROM paper_sources WHERE source = 'crossref'"
        params = []
        if user_id is not None:
            sql += " AND user_id = ?"
            params.append(user_id)
        rows = con.execute(sql, params).fetchall()
    finally:
        con.close()
    total = 0
    numeric_seen = False
    for r in rows:
        c = (json.loads(r["payload"]) or {}).get("citations_crossref")
        if isinstance(c, int):
            numeric_seen = True
            total += c
    return total if numeric_seen else None

