"""Owner administration service layer.

Every number returned here comes from SQLite, the filesystem or recorded
operations data. Missing or failed sources are reported as ``Unavailable``;
nothing is estimated or invented. No manuscript text, document contents or
credential values ever leave this module through an API.
"""

from __future__ import annotations

import json
import os
import sqlite3
import time
from collections import Counter
from datetime import datetime, timedelta, timezone
from pathlib import Path

from core.config import DATA_DIR
from research_hub import auth, billing, db, secretstore, sentinel, storage

CAPTURED_STATUSES = (
    "paid", "captured", "payment.captured", "order.paid",
    "order.completed", "succeeded", "captured.payment",
)
CAPTURED_SQL = ",".join("?" for _ in CAPTURED_STATUSES)

TABLE_COUNTS = (
    ("users", "Accounts"),
    ("sessions", "Sessions"),
    ("papers", "Papers"),
    ("documents", "Documents"),
    ("literature_items", "Literature items"),
    ("journal_recommendations", "Journal recommendations"),
    ("submission_packs", "Submission packs"),
    ("followed_authors", "Followed authors"),
    ("billing_plans", "Billing plans"),
    ("payment_orders", "Payment orders"),
    ("payment_events", "Payment events"),
    ("subscriptions", "Subscriptions"),
    ("refund_records", "Refund records"),
    ("invites", "Invites"),
    ("admin_audit", "Audit entries"),
    ("admin_secrets", "Stored credentials"),
    ("admin_settings", "Settings"),
)

SETTING_DEFS = {
    "session_ttl_days": {
        "default": "7", "kind": "int", "min": 1, "max": 30,
        "label": "Session lifetime",
        "unit": "days",
        "effect": "New sign-ins expire after this many days. Existing sessions keep their current expiry.",
    },
    "announcement": {
        "default": "", "kind": "text", "max": 280,
        "label": "Researcher announcement",
        "effect": "Shown as a banner in the researcher interface when non-empty.",
    },
    "maintenance_mode": {
        "default": "0", "kind": "bool",
        "label": "Maintenance mode",
        "effect": "Non-admin API calls return 503. The owner portal and sign-in stay available.",
    },
}

_RATE: dict[str, list[float]] = {}


class RateLimited(RuntimeError):
    def __init__(self, retry_after: int):
        super().__init__("Too many requests")
        self.retry_after = max(1, int(retry_after))


def reset_rate_limits() -> None:
    """Test hook."""
    _RATE.clear()


def check_rate_limit(bucket: str, limit: int, window_seconds: int) -> None:
    now = time.monotonic()
    hits = [stamp for stamp in _RATE.get(bucket, [])
            if now - stamp < window_seconds]
    if len(hits) >= limit:
        raise RateLimited(int(window_seconds - (now - hits[0])) + 1)
    hits.append(now)
    _RATE[bucket] = hits


def _iso(dt: datetime | None = None) -> str:
    return (dt or datetime.now(timezone.utc)).isoformat(timespec="seconds")


def _q(sql: str, params=()) -> list[dict]:
    con = db.connect()
    try:
        return [dict(row) for row in con.execute(sql, params).fetchall()]
    finally:
        con.close()


def _one(sql: str, params=()) -> dict | None:
    rows = _q(sql, params)
    return rows[0] if rows else None


def _scalar(sql: str, params=(), default=0):
    row = _one(sql, params)
    if not row:
        return default
    return next(iter(row.values()))


def _safe(label: str, fn, unavailable: list[str], fallback):
    try:
        return fn()
    except Exception:  # noqa: BLE001 - health surface must not crash the page
        unavailable.append(label)
        return fallback


def _parse_json(value, fallback):
    try:
        return json.loads(value or "")
    except (TypeError, ValueError):
        return fallback


def _count(table: str, where: str = "", params=()) -> int:
    allowed = {name for name, _label in TABLE_COUNTS}
    if table not in allowed:
        raise ValueError("table not allowed")
    sql = f"SELECT COUNT(*) AS c FROM {table}"
    if where:
        sql += f" WHERE {where}"
    return int(_scalar(sql, params, 0))


def _active_sessions_where() -> str:
    return "revoked_at = '' AND expires_at > ?"


def _backup_list(limit: int = 10) -> list[dict]:
    directory = Path(sentinel.BACKUP_DIR)
    if not directory.exists():
        return []
    files = sorted(directory.glob("research_hub_*.db"),
                   key=lambda p: p.stat().st_mtime, reverse=True)[:limit]
    now = time.time()
    out = []
    for path in files:
        try:
            stat = path.stat()
        except OSError:
            continue
        out.append({
            "name": path.name,
            "bytes": stat.st_size,
            "modified_at": datetime.fromtimestamp(
                stat.st_mtime, timezone.utc).isoformat(timespec="seconds"),
            "age_hours": round((now - stat.st_mtime) / 3600, 1),
        })
    return out


def _backup_summary() -> dict:
    status = sentinel.backup_status()
    return {
        "exists": bool(status.get("exists")),
        "ok": bool(status.get("ok")),
        "age_hours": status.get("age_hours"),
        "detail": status.get("detail", ""),
        "latest_name": (Path(status["path"]).name
                        if status.get("path") else ""),
        "items": _backup_list(),
    }


def billing_mode() -> dict:
    mode = (os.environ.get("RH_PAYMENT_MODE") or "sandbox").strip().lower()
    return {
        "mode": mode if mode in ("sandbox", "live") else "unknown",
        "provider": (os.environ.get("RH_PAYMENT_PROVIDER") or "razorpay").strip(),
        "sandbox": mode != "live",
    }


def revenue_summary() -> list[dict]:
    rows = _q(
        f"SELECT currency, COALESCE(SUM(amount),0) AS amount, COUNT(*) AS orders "
        f"FROM payment_orders WHERE lower(status) IN ({CAPTURED_SQL}) "
        f"GROUP BY currency ORDER BY currency", CAPTURED_STATUSES)
    return [{"currency": row["currency"] or "INR",
             "amount": int(row["amount"] or 0),
             "orders": int(row["orders"] or 0)} for row in rows]


# ---------------------------------------------------------------------------
# overview
# ---------------------------------------------------------------------------

def overview() -> dict:
    unavailable: list[str] = []
    now = _iso()
    users = _safe("users", lambda: {
        "total": _count("users"),
        "admins": int(_scalar(
            "SELECT COUNT(*) AS c FROM users WHERE is_admin = 1", (), 0)),
        "enabled_admins": int(_scalar(
            "SELECT COUNT(*) AS c FROM users WHERE is_admin = 1 AND disabled = 0",
            (), 0)),
        "disabled": int(_scalar(
            "SELECT COUNT(*) AS c FROM users WHERE disabled = 1", (), 0)),
        "new_7d": int(_scalar(
            "SELECT COUNT(*) AS c FROM users WHERE created_at >= ?",
            (_iso(datetime.now(timezone.utc) - timedelta(days=7)),), 0)),
        "active_sessions": int(_scalar(
            f"SELECT COUNT(*) AS c FROM sessions WHERE {_active_sessions_where()}",
            (now,), 0)),
    }, unavailable, {})
    invites = _safe("invites", lambda: {
        "total": _count("invites"),
        "pending": int(_scalar(
            "SELECT COUNT(*) AS c FROM invites WHERE used_by = '' "
            "AND revoked_at = '' AND expires_at > ?", (now,), 0)),
    }, unavailable, {})
    research = _safe("research", lambda: {
        "papers": _count("papers"),
        "papers_by_status": {
            row["status"]: int(row["c"]) for row in _q(
                "SELECT status, COUNT(*) AS c FROM papers GROUP BY status "
                "ORDER BY c DESC")},
        "documents": _count("documents"),
        "document_bytes": int(_scalar(
            "SELECT COALESCE(SUM(size_bytes),0) AS s FROM documents", (), 0)),
        "literature_items": _count("literature_items"),
        "journal_recommendations": _count("journal_recommendations"),
        "submission_packs": _count("submission_packs"),
        "followed_authors": _count("followed_authors")
        if _table_exists("followed_authors") else 0,
    }, unavailable, {})
    billing_data = _safe("billing", lambda: {
        "plans": _count("billing_plans"),
        "orders": _count("payment_orders"),
        "captured_orders": int(_scalar(
            f"SELECT COUNT(*) AS c FROM payment_orders "
            f"WHERE lower(status) IN ({CAPTURED_SQL})",
            CAPTURED_STATUSES, 0)),
        "active_subscriptions": int(_scalar(
            "SELECT COUNT(*) AS c FROM subscriptions WHERE status = 'active'",
            (), 0)),
        "revenue": revenue_summary(),
        **billing_mode(),
    }, unavailable, {})
    storage_data = _safe("storage", lambda: {
        "db_bytes": Path(db.DB_PATH).stat().st_size if Path(db.DB_PATH).exists() else 0,
        "document_bytes": int(_scalar(
            "SELECT COALESCE(SUM(size_bytes),0) AS s FROM documents", (), 0)),
        "backup": _backup_summary(),
        "disk": sentinel.disk_status(DATA_DIR),
    }, unavailable, {})
    health = _safe("health", lambda: {
        "database": sentinel.db_quick_check(db.DB_PATH),
        "backup": _backup_summary(),
        "disk": sentinel.disk_status(DATA_DIR),
    }, unavailable, {})
    audit = _safe("audit", lambda: {
        "last_24h": int(_scalar(
            "SELECT COUNT(*) AS c FROM admin_audit WHERE created_at >= ?",
            (_iso(datetime.now(timezone.utc) - timedelta(hours=24)),), 0)),
        "recent": auth.list_audit(limit=8),
    }, unavailable, {})
    alerts = _safe("alerts", lambda: _alerts(), unavailable, [])
    return {
        "generated_at": now,
        "users": users,
        "invites": invites,
        "research": research,
        "billing": billing_data,
        "storage": storage_data,
        "health": health,
        "audit": audit,
        "alerts": alerts[:5],
        "alert_count": len(alerts),
        "unavailable": unavailable,
    }


def _table_exists(table: str) -> bool:
    return bool(_scalar(
        "SELECT COUNT(*) AS c FROM sqlite_master WHERE type='table' AND name=?",
        (table,), 0))


# ---------------------------------------------------------------------------
# users
# ---------------------------------------------------------------------------

def list_users() -> list[dict]:
    users = auth.list_users()
    counts = {row["user_id"]: row for row in _q(
        f"SELECT user_id, COUNT(*) AS active_sessions, MAX(created_at) AS last_seen "
        f"FROM sessions WHERE {_active_sessions_where()} GROUP BY user_id",
        (_iso(),))}
    for user in users:
        extra = counts.get(user["id"], {})
        user["active_sessions"] = int(extra.get("active_sessions", 0))
        user["last_session_at"] = extra.get("last_seen", "")
    return users


def user_detail(user_id: str) -> dict | None:
    user = auth.get_user(user_id)
    if not user:
        return None
    detail = auth.public_user(user)
    detail["counts"] = {
        "papers": int(_scalar(
            "SELECT COUNT(*) AS c FROM papers WHERE user_id = ?", (user_id,), 0)),
        "documents": int(_scalar(
            "SELECT COUNT(*) AS c FROM documents WHERE user_id = ?", (user_id,), 0)),
        "literature_items": int(_scalar(
            "SELECT COUNT(*) AS c FROM literature_items WHERE user_id = ?",
            (user_id,), 0)),
        "submissions": int(_scalar(
            "SELECT COUNT(*) AS c FROM submission_packs WHERE user_id = ?",
            (user_id,), 0)),
        "orders": int(_scalar(
            "SELECT COUNT(*) AS c FROM payment_orders WHERE user_id = ?",
            (user_id,), 0)),
    }
    detail["sessions"] = int(_scalar(
        f"SELECT COUNT(*) AS c FROM sessions WHERE user_id = ? AND "
        f"{_active_sessions_where()}", (user_id, _iso()), 0))
    detail["subscription"] = _one(
        "SELECT s.status, s.plan_id, s.current_period_end, p.name AS plan_name "
        "FROM subscriptions s LEFT JOIN billing_plans p ON p.id = s.plan_id "
        "WHERE s.user_id = ?", (user_id,))
    return detail


def set_user_disabled(user_id: str, disabled: bool, reason: str = "",
                      *, actor: dict | None = None, ip: str = "") -> dict:
    target = auth.get_user(user_id)
    if not target:
        raise KeyError(user_id)
    if actor and target["id"] == actor.get("id") and disabled:
        raise ValueError("You cannot disable your own account")
    user = auth.set_disabled(user_id, disabled, reason)
    auth.record_audit(
        actor or {}, "owner.user-disabled" if disabled else "owner.user-enabled",
        target=target["username"], detail=(reason or "")[:200], ip=ip)
    return user


def set_user_role(user_id: str, is_admin: bool, *, actor: dict | None = None,
                  ip: str = "") -> dict:
    target = auth.get_user(user_id)
    if not target:
        raise KeyError(user_id)
    actor = actor or {}
    if target["id"] == actor.get("id") and not is_admin:
        raise ValueError("You cannot remove your own administrator role")
    if (target.get("is_admin") and not is_admin
            and auth.count_enabled_admins() <= 1):
        raise ValueError("The final enabled administrator must stay an administrator")
    user = auth.set_admin(user_id, is_admin)
    auth.record_audit(
        actor, "owner.user-role" if is_admin else "owner.user-role-removed",
        target=target["username"],
        detail="administrator" if is_admin else "researcher", ip=ip)
    return user


def reset_user_password(user_id: str, *, actor: dict | None = None,
                        ip: str = "") -> dict:
    target = auth.get_user(user_id)
    if not target:
        raise KeyError(user_id)
    result = auth.reset_password(user_id)
    auth.record_audit(actor or {}, "owner.user-password-reset",
                      target=target["username"],
                      detail="one-time temporary password generated", ip=ip)
    return result


def invites() -> dict:
    return {"invites": auth.list_invites(), "ttl_days": auth.INVITE_TTL_DAYS}


def create_invite(days: int, note: str, *, actor: dict | None = None,
                  ip: str = "") -> dict:
    actor = actor or {}
    invite = auth.create_invite(actor.get("id", ""), days, note)
    auth.record_audit(actor, "owner.invite-created", target=invite["id"],
                      detail=(note or "")[:200], ip=ip)
    return invite


def revoke_invite(invite_id: str, *, actor: dict | None = None,
                  ip: str = "") -> bool:
    removed = auth.revoke_invite(invite_id)
    if removed:
        auth.record_audit(actor or {}, "owner.invite-revoked", target=invite_id,
                          ip=ip)
    return removed


def revoke_user_sessions(user_id: str, *, actor: dict | None = None,
                         ip: str = "", except_hash: str = "") -> int:
    target = auth.get_user(user_id)
    if not target:
        raise KeyError(user_id)
    before = int(_scalar(
        f"SELECT COUNT(*) AS c FROM sessions WHERE user_id = ? AND "
        f"{_active_sessions_where()}", (user_id, _iso()), 0))
    auth.revoke_all_for_user(user_id, except_token_hash=except_hash or None)
    auth.record_audit(actor or {}, "owner.sessions-revoked",
                      target=target["username"],
                      detail=f"{before} active session(s) revoked", ip=ip)
    return before


# ---------------------------------------------------------------------------
# platform / analytics
# ---------------------------------------------------------------------------

MODULES = (
    ("papers", "Manuscripts", "Research lifecycle records"),
    ("documents", "Documents", "Uploaded files and versions"),
    ("literature_items", "Literature", "Saved literature records"),
    ("journal_recommendations", "Journal intelligence", "Journal recommendation runs"),
    ("submission_packs", "Submissions", "Prepared submission packs"),
    ("followed_authors", "Followed authors", "Private author follows"),
    ("billing_plans", "Billing plans", "Configured plans"),
    ("payment_orders", "Payment orders", "Provider orders"),
)


def platform() -> dict:
    modules = []
    for table, label, description in MODULES:
        modules.append({
            "table": table,
            "label": label,
            "description": description,
            "rows": _count(table) if _table_exists(table) else 0,
            "available": _table_exists(table),
        })
    return {
        "generated_at": _iso(),
        "modules": modules,
        "papers_by_status": [
            {"status": row["status"], "count": int(row["c"])} for row in _q(
                "SELECT status, COUNT(*) AS c FROM papers GROUP BY status "
                "ORDER BY c DESC")],
        "users_7d": int(_scalar(
            "SELECT COUNT(*) AS c FROM users WHERE created_at >= ?",
            (_iso(datetime.now(timezone.utc) - timedelta(days=7)),), 0)),
        "documents_bytes": int(_scalar(
            "SELECT COALESCE(SUM(size_bytes),0) AS s FROM documents", (), 0)),
        "integrations": _integration_status(),
        "privacy_note": (
            "Counts and status metadata only. Manuscript titles, text, notes "
            "and document contents are never read by the owner portal."),
    }


def _integration_status() -> list[dict]:
    out = []
    for name in ("RH_RAZORPAY_KEY_ID", "RH_CASHFREE_APP_ID",
                 "RH_OPENALEX_API_KEY"):
        item = secretstore.describe(name)
        out.append({"name": name, "label": item["label"],
                    "configured": item["configured"],
                    "source": item["source"]})
    return out


def analytics(days: int = 30) -> dict:
    days = max(7, min(int(days or 30), 90))
    today = datetime.now(timezone.utc).date()
    start = today - timedelta(days=days - 1)
    start_iso = start.isoformat()
    series = {start + timedelta(days=i): {
        "date": (start + timedelta(days=i)).isoformat(),
        "signups": 0, "papers": 0, "documents": 0,
        "orders": 0, "revenue": 0, "audit": 0,
    } for i in range(days)}
    unavailable: list[str] = []

    def fill(sql: str, key: str, params=()):
        try:
            for row in _q(sql, params):
                day = row.get("day") or ""
                try:
                    day_key = datetime.strptime(day, "%Y-%m-%d").date()
                except ValueError:
                    continue
                if day_key in series:
                    series[day_key][key] = int(row.get("c") or 0)
        except Exception:  # noqa: BLE001
            unavailable.append(key)

    fill("SELECT substr(created_at,1,10) AS day, COUNT(*) AS c "
         "FROM users WHERE created_at >= ? GROUP BY day", "signups", (start_iso,))
    fill("SELECT substr(created_at,1,10) AS day, COUNT(*) AS c "
         "FROM papers WHERE created_at >= ? GROUP BY day", "papers", (start_iso,))
    fill("SELECT substr(created_at,1,10) AS day, COUNT(*) AS c "
         "FROM documents WHERE created_at >= ? GROUP BY day", "documents", (start_iso,))
    fill("SELECT substr(created_at,1,10) AS day, COUNT(*) AS c "
         "FROM payment_orders WHERE created_at >= ? GROUP BY day", "orders",
         (start_iso,))
    revenue_currencies = sorted({
        (row["currency"] or "INR").upper() for row in _q(
            f"SELECT DISTINCT currency FROM payment_orders "
            f"WHERE lower(status) IN ({CAPTURED_SQL})", CAPTURED_STATUSES)})
    primary_currency = ("INR" if ("INR" in revenue_currencies
                                  or not revenue_currencies)
                        else revenue_currencies[0])
    fill(f"SELECT substr(COALESCE(NULLIF(paid_at,''), created_at),1,10) AS day, "
         f"COALESCE(SUM(amount),0) AS c FROM payment_orders "
         f"WHERE lower(status) IN ({CAPTURED_SQL}) AND upper(currency) = ? "
         f"AND COALESCE(NULLIF(paid_at,''), created_at) >= ? GROUP BY day",
         "revenue", (*CAPTURED_STATUSES, primary_currency, start_iso))
    fill("SELECT substr(created_at,1,10) AS day, COUNT(*) AS c "
         "FROM admin_audit WHERE created_at >= ? GROUP BY day", "audit",
         (start_iso,))

    rows = list(series.values())
    totals = {key: sum(row[key] for row in rows)
              for key in ("signups", "papers", "documents", "orders",
                          "revenue", "audit")}
    return {
        "generated_at": _iso(),
        "days": days,
        "start": start_iso,
        "end": today.isoformat(),
        "series": rows,
        "totals": totals,
        "revenue_currency": primary_currency,
        "revenue_currencies": revenue_currencies,
        "unavailable": unavailable,
        "note": ("Each bar is a count of rows recorded on that local date. "
                 "A zero means no row was recorded, not that data is missing."),
        "revenue_note": (f"Captured amount is shown for {primary_currency} only. "
                         "Sandbox orders are not revenue."
                         + (" Other captured currencies exist and are not mixed in."
                            if len(revenue_currencies) > 1 else "")),
    }


# ---------------------------------------------------------------------------
# payments
# ---------------------------------------------------------------------------

def payments() -> dict:
    plans = []
    for row in _q("SELECT * FROM billing_plans ORDER BY amount, id"):
        item = dict(row)
        item["features"] = _parse_json(item.get("features"), [])
        item["active"] = bool(item.get("active"))
        plans.append(item)
    orders = []
    for row in _q(
            "SELECT o.id, o.provider, o.provider_order_id, o.amount, o.currency, "
            "o.status, o.receipt, o.created_at, o.paid_at, o.metadata, "
            "COALESCE(u.username,'') AS username "
            "FROM payment_orders o LEFT JOIN users u ON u.id = o.user_id "
            "ORDER BY o.created_at DESC, o.rowid DESC LIMIT 100"):
        item = dict(row)
        metadata = _parse_json(item.pop("metadata", ""), {})
        item["plan_id"] = metadata.get("plan_id", "") if isinstance(metadata, dict) else ""
        orders.append(item)
    subscriptions = [dict(row) for row in _q(
        "SELECT s.id, s.user_id, s.plan_id, s.provider, s.status, "
        "s.current_period_start, s.current_period_end, s.cancel_at_period_end, "
        "s.created_at, COALESCE(u.username,'') AS username, "
        "COALESCE(p.name,'') AS plan_name "
        "FROM subscriptions s LEFT JOIN users u ON u.id = s.user_id "
        "LEFT JOIN billing_plans p ON p.id = s.plan_id "
        "ORDER BY s.created_at DESC LIMIT 100")]
    for item in subscriptions:
        item["cancel_at_period_end"] = bool(item.get("cancel_at_period_end"))
    refunds = [dict(row) for row in _q(
        "SELECT r.id, r.payment_order_id, r.amount, r.currency, r.reason, "
        "r.status, r.created_at, COALESCE(u.username,'') AS username "
        "FROM refund_records r LEFT JOIN users u ON u.id = r.user_id "
        "ORDER BY r.created_at DESC LIMIT 50")]
    events = [dict(row) for row in _q(
        "SELECT id, provider, event_type, processed, created_at "
        "FROM payment_events ORDER BY created_at DESC LIMIT 50")]
    for item in events:
        item["processed"] = bool(item.get("processed"))
    status_counts = {row["status"]: int(row["c"]) for row in _q(
        "SELECT status, COUNT(*) AS c FROM payment_orders "
        "GROUP BY status ORDER BY c DESC")}
    return {
        "generated_at": _iso(),
        "mode": billing_mode(),
        "plans": plans,
        "orders": orders,
        "subscriptions": subscriptions,
        "refunds": refunds,
        "events": events,
        "status_counts": status_counts,
        "revenue": revenue_summary(),
        "note": ("Orders and revenue are read from the local ledger only. "
                 "Sandbox orders are provider simulations, not money received."),
    }


def set_plan_active(plan_id: str, active: bool, *, actor: dict | None = None,
                    ip: str = "") -> dict:
    con = db.connect()
    try:
        with con:
            cur = con.execute(
                "UPDATE billing_plans SET active = ?, updated_at = ? WHERE id = ?",
                (1 if active else 0, db._now(), plan_id))
            if not cur.rowcount:
                raise KeyError(plan_id)
    finally:
        con.close()
    auth.record_audit(actor or {}, "owner.plan-updated", target=plan_id,
                      detail="active" if active else "inactive", ip=ip)
    row = _one("SELECT * FROM billing_plans WHERE id = ?", (plan_id,))
    if row:
        row["features"] = _parse_json(row.get("features"), [])
        row["active"] = bool(row.get("active"))
    return row or {}


# ---------------------------------------------------------------------------
# storage
# ---------------------------------------------------------------------------

def storage_detail() -> dict:
    db_path = Path(db.DB_PATH)
    db_info = {
        "name": db_path.name,
        "exists": db_path.exists(),
        "bytes": db_path.stat().st_size if db_path.exists() else 0,
        "page_count": 0,
        "page_size": 0,
        "freelist_count": 0,
        "journal_mode": "",
    }
    try:
        con = db.connect()
        try:
            db_info["page_count"] = int(
                con.execute("PRAGMA page_count").fetchone()[0])
            db_info["page_size"] = int(
                con.execute("PRAGMA page_size").fetchone()[0])
            db_info["freelist_count"] = int(
                con.execute("PRAGMA freelist_count").fetchone()[0])
            db_info["journal_mode"] = str(
                con.execute("PRAGMA journal_mode").fetchone()[0])
        finally:
            con.close()
    except sqlite3.Error as exc:
        db_info["error"] = f"{type(exc).__name__}: {exc}"

    tables = []
    for table, label in TABLE_COUNTS:
        try:
            tables.append({"table": table, "label": label,
                           "rows": _count(table)})
        except sqlite3.Error:
            tables.append({"table": table, "label": label, "rows": None})

    documents_dir = Path(storage.DOCS_DIR)
    files = 0
    bytes_on_disk = 0
    try:
        for path in documents_dir.rglob("*"):
            if path.is_file():
                files += 1
                bytes_on_disk += path.stat().st_size
    except OSError:
        files = -1

    return {
        "generated_at": _iso(),
        "database": db_info,
        "tables": tables,
        "documents": {
            "records": _count("documents"),
            "record_bytes": int(_scalar(
                "SELECT COALESCE(SUM(size_bytes),0) AS s FROM documents", (), 0)),
            "files_on_disk": files,
            "disk_bytes": bytes_on_disk,
        },
        "quick_check": sentinel.db_quick_check(db.DB_PATH),
        "backups": _backup_summary(),
        "disk": sentinel.disk_status(DATA_DIR),
        "note": ("File names inside data/documents are never exposed. "
                 "Only counts and byte sizes are shown."),
    }


def create_backup(*, actor: dict | None = None, ip: str = "") -> dict:
    path = sentinel.create_backup(db.DB_PATH)
    auth.record_audit(actor or {}, "owner.backup-created", target=path.name,
                      detail=f"{path.stat().st_size} bytes", ip=ip)
    return {"name": path.name, "bytes": path.stat().st_size,
            "modified_at": datetime.fromtimestamp(
                path.stat().st_mtime, timezone.utc).isoformat(timespec="seconds")}


def integrity_check(*, actor: dict | None = None, ip: str = "") -> dict:
    quick = sentinel.db_quick_check(db.DB_PATH)
    foreign = {"ok": False, "detail": "unavailable"}
    try:
        con = db.connect()
        try:
            rows = con.execute("PRAGMA foreign_key_check").fetchall()
            foreign = {"ok": len(rows) == 0,
                       "detail": f"{len(rows)} violation(s)"}
        finally:
            con.close()
    except sqlite3.Error as exc:
        foreign = {"ok": False, "detail": f"{type(exc).__name__}: {exc}"}
    auth.record_audit(actor or {}, "owner.integrity-check",
                      detail=f"quick_check={quick['ok']}, foreign_keys={foreign['ok']}",
                      ip=ip)
    return {"quick_check": quick, "foreign_keys": foreign, "at": _iso()}


# ---------------------------------------------------------------------------
# security
# ---------------------------------------------------------------------------

def _mask_login_key(key: str) -> str:
    parts = (key or "").split("|")
    if parts[0] == "invite":
        ip = parts[-1] if len(parts) > 1 else ""
        return f"registration · {_mask_ip(ip)}"
    identifier = parts[1] if len(parts) > 1 else ""
    ip = parts[2] if len(parts) > 2 else ""
    if len(identifier) > 2:
        identifier = identifier[:2] + "***"
    return f"{identifier or 'unknown'} · {_mask_ip(ip)}"


def _mask_ip(ip: str) -> str:
    parts = (ip or "").split(".")
    if len(parts) == 4:
        return ".".join(parts[:3] + ["x"])
    return (ip[:12] + "…") if ip else "unknown"


def security(current_token_hash: str = "") -> dict:
    sessions = []
    for row in _q(
            "SELECT s.user_id, s.created_at, s.expires_at, s.id, "
            "COALESCE(u.username,'') AS username, COALESCE(u.is_admin,0) AS is_admin "
            "FROM sessions s LEFT JOIN users u ON u.id = s.user_id "
            "WHERE s.revoked_at = '' AND s.expires_at > ? "
            "ORDER BY s.created_at DESC LIMIT 100", (_iso(),)):
        sessions.append({
            "user_id": row["user_id"],
            "username": row["username"],
            "is_admin": bool(row["is_admin"]),
            "created_at": row["created_at"],
            "expires_at": row["expires_at"],
            "current": bool(current_token_hash and row["id"] == current_token_hash),
        })
    now = datetime.now(timezone.utc)
    day_counts = {row["day"]: int(row["c"]) for row in _q(
        "SELECT substr(attempted_at,1,10) AS day, COUNT(*) AS c "
        "FROM login_attempts WHERE success = 0 AND attempted_at >= ? "
        "GROUP BY day", (_iso(now - timedelta(days=7)),))}
    recent_attempts = [{
        "at": row["attempted_at"],
        "masked": _mask_login_key(row["key"]),
        "kind": "registration" if row["key"].startswith("invite|") else "sign-in",
    } for row in _q(
        "SELECT key, attempted_at FROM login_attempts "
        "WHERE success = 0 ORDER BY id DESC LIMIT 20")]
    failed_24h = int(_scalar(
        "SELECT COUNT(*) AS c FROM login_attempts WHERE success = 0 "
        "AND attempted_at >= ?", (_iso(now - timedelta(hours=24)),), 0))
    failed_7d = int(_scalar(
        "SELECT COUNT(*) AS c FROM login_attempts WHERE success = 0 "
        "AND attempted_at >= ?", (_iso(now - timedelta(days=7)),), 0))
    vault = secretstore.key_status()
    return {
        "generated_at": _iso(),
        "posture": {
            "csrf_protected": True,
            "session_cookie_httponly": True,
            "session_cookie_samesite": "Lax",
            "secure_cookie_when_https": True,
            "password_hashing": "scrypt",
            "login_throttle": "5 failures / 15 minutes",
            "session_ttl_days": auth.session_ttl_days(),
            "admin_accounts": auth.count_admins(),
            "enabled_admins": auth.count_enabled_admins(),
            "disabled_accounts": int(_scalar(
                "SELECT COUNT(*) AS c FROM users WHERE disabled = 1", (), 0)),
            "active_sessions": len(sessions),
            "failed_logins_24h": failed_24h,
            "audit_events_24h": int(_scalar(
                "SELECT COUNT(*) AS c FROM admin_audit WHERE created_at >= ?",
                (_iso(now - timedelta(hours=24)),), 0)),
            "stored_credentials": _count("admin_secrets"),
            "vault_key_source": vault["source"],
            "vault_ready": vault["ready"],
            "maintenance_mode": maintenance_enabled(),
        },
        "sessions": sessions,
        "failed_logins": {
            "last_24h": failed_24h,
            "last_7d": failed_7d,
            "by_day": [{"date": (now.date() - timedelta(days=i)).isoformat(),
                        "count": day_counts.get(
                            (now.date() - timedelta(days=i)).isoformat(), 0)}
                       for i in range(6, -1, -1)],
            "recent": recent_attempts,
        },
        "audit": auth.list_audit(limit=100),
    }


def purge_login_attempts(*, actor: dict | None = None, ip: str = "") -> int:
    cutoff = _iso(datetime.now(timezone.utc) - timedelta(days=7))
    con = db.connect()
    try:
        with con:
            cur = con.execute(
                "DELETE FROM login_attempts WHERE attempted_at < ?", (cutoff,))
            removed = cur.rowcount
    finally:
        con.close()
    auth.record_audit(actor or {}, "owner.login-attempts-purged",
                      detail=f"{removed} row(s) older than 7 days", ip=ip)
    return removed


# ---------------------------------------------------------------------------
# notifications
# ---------------------------------------------------------------------------

def _alerts() -> list[dict]:
    alerts: list[dict] = []
    backup = _backup_summary()
    if not backup["exists"]:
        alerts.append({
            "id": "backup-missing", "severity": "warn",
            "title": "No database backup recorded",
            "detail": "Create a backup from Database & storage.",
            "section": "storage", "detected_at": _iso(),
        })
    elif not backup["ok"]:
        alerts.append({
            "id": "backup-stale", "severity": "warn",
            "title": "Latest backup is stale",
            "detail": backup["detail"] + ".",
            "section": "storage", "detected_at": _iso(),
        })
    disk = sentinel.disk_status(DATA_DIR)
    if not disk.get("ok"):
        alerts.append({
            "id": "disk-low", "severity": "error",
            "title": "Low disk space",
            "detail": disk.get("detail", "Disk check failed"),
            "section": "storage", "detected_at": _iso(),
        })
    failed = int(_scalar(
        "SELECT COUNT(*) AS c FROM login_attempts WHERE success = 0 "
        "AND attempted_at >= ?",
        (_iso(datetime.now(timezone.utc) - timedelta(hours=1)),), 0))
    if failed >= 5:
        alerts.append({
            "id": "login-spike", "severity": "warn",
            "title": "Failed sign-in spike",
            "detail": f"{failed} failed attempts in the last hour.",
            "section": "security", "detected_at": _iso(),
        })
    pending_events = int(_scalar(
        "SELECT COUNT(*) AS c FROM payment_events WHERE processed = 0 "
        "AND created_at < ?",
        (_iso(datetime.now(timezone.utc) - timedelta(hours=1)),), 0))
    if pending_events:
        alerts.append({
            "id": "webhook-pending", "severity": "warn",
            "title": "Unprocessed payment events",
            "detail": f"{pending_events} event(s) older than one hour.",
            "section": "payments", "detected_at": _iso(),
        })
    expired_invites = int(_scalar(
        "SELECT COUNT(*) AS c FROM invites WHERE used_by = '' "
        "AND revoked_at = '' AND expires_at <= ?", (_iso(),), 0))
    if expired_invites:
        alerts.append({
            "id": "invites-expired", "severity": "info",
            "title": "Expired invitations",
            "detail": f"{expired_invites} unused invite(s) have expired.",
            "section": "users", "detected_at": _iso(),
        })
    if maintenance_enabled():
        alerts.append({
            "id": "maintenance-on", "severity": "info",
            "title": "Maintenance mode is on",
            "detail": "Researcher API calls are returning 503.",
            "section": "settings", "detected_at": _iso(),
        })
    return alerts


def notifications(owner_id: str) -> dict:
    alerts = _alerts()
    state = {row["notification_id"]: row for row in _q(
        "SELECT notification_id, read_at FROM owner_notification_state "
        "WHERE owner_id = ?", (owner_id,))}
    for alert in alerts:
        alert["read"] = bool((state.get(alert["id"]) or {}).get("read_at"))
    unread = sum(1 for alert in alerts if not alert["read"])
    return {"generated_at": _iso(), "alerts": alerts, "unread": unread,
            "note": "Alerts are derived from recorded health and payment data; "
                    "no synthetic notifications are created."}


def mark_notifications_read(owner_id: str, ids: list[str] | None = None) -> int:
    known = {alert["id"] for alert in _alerts()}
    targets = [str(item) for item in (ids or list(known))
               if str(item) in known]
    if not targets:
        return 0
    now = _iso()
    con = db.connect()
    try:
        with con:
            for notification_id in targets:
                con.execute(
                    "INSERT INTO owner_notification_state(notification_id,"
                    "owner_id,read_at) VALUES(?,?,?) "
                    "ON CONFLICT(notification_id,owner_id) DO UPDATE SET "
                    "read_at=excluded.read_at",
                    (notification_id, owner_id, now))
    finally:
        con.close()
    return len(targets)


# ---------------------------------------------------------------------------
# settings
# ---------------------------------------------------------------------------

def get_settings() -> dict:
    stored = {row["key"]: row for row in _q("SELECT * FROM admin_settings")}
    values = {}
    for key, spec in SETTING_DEFS.items():
        row = stored.get(key)
        values[key] = row["value"] if row else spec["default"]
    return {
        "values": values,
        "definitions": SETTING_DEFS,
        "updated": {key: {"updated_at": row["updated_at"],
                          "updated_by": row["updated_by"]}
                    for key, row in stored.items() if key in SETTING_DEFS},
    }


def validate_settings(changes: dict) -> dict:
    clean = {}
    for key, value in changes.items():
        spec = SETTING_DEFS.get(key)
        if not spec:
            raise ValueError(f"Unknown setting: {key}")
        if spec["kind"] == "int":
            try:
                number = int(value)
            except (TypeError, ValueError):
                raise ValueError(f"{spec['label']} must be a whole number")
            if number < spec["min"] or number > spec["max"]:
                raise ValueError(
                    f"{spec['label']} must be between {spec['min']} and {spec['max']}")
            clean[key] = str(number)
        elif spec["kind"] == "bool":
            clean[key] = "1" if bool(value) else "0"
        else:
            text = str(value or "").strip()
            if len(text) > spec["max"]:
                raise ValueError(
                    f"{spec['label']} must be at most {spec['max']} characters")
            clean[key] = text
    if not clean:
        raise ValueError("No settings supplied")
    return clean


def update_settings(changes: dict, *, actor: dict | None = None,
                    ip: str = "") -> dict:
    clean = validate_settings(changes)
    now = _iso()
    con = db.connect()
    try:
        with con:
            for key, value in clean.items():
                con.execute(
                    "INSERT INTO admin_settings(key,value,updated_by,updated_at) "
                    "VALUES(?,?,?,?) ON CONFLICT(key) DO UPDATE SET "
                    "value=excluded.value,updated_by=excluded.updated_by,"
                    "updated_at=excluded.updated_at",
                    (key, value, (actor or {}).get("username", ""), now))
    finally:
        con.close()
    auth.record_audit(actor or {}, "owner.settings-updated",
                      detail=", ".join(sorted(clean)), ip=ip)
    return get_settings()


def maintenance_enabled() -> bool:
    return db.get_setting("maintenance_mode", "0").strip() == "1"


def public_state() -> dict:
    return {
        "announcement": db.get_setting("announcement", "").strip(),
        "maintenance": maintenance_enabled(),
    }
