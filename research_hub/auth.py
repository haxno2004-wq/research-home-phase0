"""Authentication foundation for the Research Hub (Phase 2).

Stdlib-only, in line with the Smart App Control / pure-Python constraint:

- Passwords: hashlib.scrypt with a per-user random salt, stored as
  "scrypt$N$r$p$salt$hash"; verification uses hmac.compare_digest.
- Sessions: opaque tokens from secrets.token_urlsafe; only the SHA-256
  digest is stored, so a database leak never exposes usable cookies.
- Sessions expire after SESSION_TTL_DAYS; logout revokes the token.

Deployment posture: loopback-only HTTP today. The cookie is HttpOnly +
SameSite=Lax; the Secure flag is added at deployment (Phase 9) when TLS
terminates in front of the app. Rate limiting is a deployment-phase gap —
documented in SECURITY_AND_COMPLIANCE.md.
"""
import hashlib
import hmac
import re
import secrets
from datetime import datetime, timedelta, timezone

from research_hub.db import claim_ownerless, connect, get_setting

SESSION_COOKIE = "rh_session"
CSRF_COOKIE = "rh_csrf"
SESSION_TTL_DAYS = 7
MIN_PASSWORD_LEN = 8
USERNAME_RE = re.compile(r"^[A-Za-z0-9_.-]{3,32}$")
INVITE_TTL_DAYS = 7
LOGIN_MAX_FAILURES = 5
LOGIN_WINDOW_SECONDS = 15 * 60
REGISTER_MAX_ATTEMPTS = 10
REGISTER_WINDOW_SECONDS = 60 * 60

PUBLIC_FIELDS = ("id", "username", "display_name", "email", "affiliation",
                 "orcid", "bio", "is_admin", "disabled", "disabled_at",
                 "disabled_reason", "created_at", "updated_at")


class UsernameTaken(ValueError):
    """The requested username already exists."""


class InviteInvalid(ValueError):
    """The invite code is missing, used, expired or revoked."""


def _iso(dt: datetime) -> str:
    return dt.isoformat(timespec="seconds")


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


# ---------- passwords ----------

def hash_password(password: str) -> str:
    if len(password or "") < MIN_PASSWORD_LEN:
        raise ValueError(f"Password must be at least {MIN_PASSWORD_LEN} characters")
    salt = secrets.token_bytes(16)
    digest = hashlib.scrypt(password.encode("utf-8"), salt=salt, n=2 ** 14, r=8, p=1)
    return f"scrypt$16384$8$1${salt.hex()}${digest.hex()}"


def verify_password(password: str, stored: str) -> bool:
    try:
        algo, n, r, p, salt_hex, hash_hex = (stored or "").split("$")
        if algo != "scrypt":
            return False
        digest = hashlib.scrypt(password.encode("utf-8"), salt=bytes.fromhex(salt_hex),
                                n=int(n), r=int(r), p=int(p))
        return hmac.compare_digest(digest.hex(), hash_hex)
    except (ValueError, TypeError):
        return False


# ---------- users ----------

def count_users() -> int:
    con = connect()
    try:
        return con.execute("SELECT COUNT(*) AS c FROM users").fetchone()["c"]
    finally:
        con.close()


def create_user(username: str, password: str, display_name: str = "", email: str = "",
                is_admin=None):
    username = (username or "").strip()
    if not USERNAME_RE.match(username):
        raise ValueError("Username must be 3-32 characters: letters, digits, "
                         "dot, dash, underscore")
    first_user = count_users() == 0
    admin = 1 if (first_user if is_admin is None else is_admin) else 0
    pw_hash = hash_password(password)
    con = connect()
    try:
        if con.execute("SELECT 1 FROM users WHERE username = ?", (username,)).fetchone():
            raise UsernameTaken("That username is already taken")
        uid = secrets.token_hex(6)
        now = _iso(_utcnow())
        with con:
            con.execute(
                "INSERT INTO users(id,username,password_hash,display_name,email,"
                "affiliation,orcid,bio,is_admin,created_at,updated_at) "
                "VALUES(?,?,?,?,?,?,?,?,?,?,?)",
                (uid, username, pw_hash, display_name, email, "", "", "",
                 admin, now, now))
    finally:
        con.close()
    if first_user:
        # Rows created before Phase 7 had no owner. The first administrator
        # inherits them so existing research is never orphaned or discarded.
        claim_ownerless(uid)
    return get_user(uid)


def get_user(user_id: str):
    con = connect()
    try:
        row = con.execute("SELECT * FROM users WHERE id = ?", (user_id,)).fetchone()
        return dict(row) if row else None
    finally:
        con.close()


def get_user_by_username(username: str):
    con = connect()
    try:
        row = con.execute("SELECT * FROM users WHERE username = ?",
                          ((username or "").strip(),)).fetchone()
        return dict(row) if row else None
    finally:
        con.close()


def get_user_by_login(identifier: str):
    """Accept either a username or a non-empty email (case-insensitive)."""
    ident = (identifier or "").strip()
    con = connect()
    try:
        row = con.execute(
            "SELECT * FROM users WHERE username = ? "
            "OR (email <> '' AND lower(email) = lower(?))",
            (ident, ident)).fetchone()
        return dict(row) if row else None
    finally:
        con.close()


def public_user(user) -> dict | None:
    if not user:
        return None
    out = {k: user[k] for k in PUBLIC_FIELDS if k in user}
    for flag in ("is_admin", "disabled"):
        if flag in out:
            out[flag] = bool(out[flag])
    return out


def update_profile(user_id: str, fields: dict):
    allowed = {k: v for k, v in fields.items()
               if k in ("display_name", "email", "affiliation", "orcid", "bio")
               and v is not None}
    if allowed:
        con = connect()
        try:
            sets = ", ".join(f"{k} = ?" for k in allowed)
            params = list(allowed.values()) + [_iso(_utcnow()), user_id]
            with con:
                con.execute(f"UPDATE users SET {sets}, updated_at = ? WHERE id = ?", params)
        finally:
            con.close()
    return public_user(get_user(user_id))


def set_password(user_id: str, password_hash: str):
    con = connect()
    try:
        with con:
            con.execute("UPDATE users SET password_hash = ?, updated_at = ? WHERE id = ?",
                        (password_hash, _iso(_utcnow()), user_id))
    finally:
        con.close()


def list_users() -> list:
    """Public account fields only — never password hashes or session tokens."""
    con = connect()
    try:
        rows = con.execute(
            "SELECT id, username, display_name, email, affiliation, orcid, bio, "
            "is_admin, disabled, disabled_at, disabled_reason, created_at, "
            "updated_at FROM users "
            "ORDER BY is_admin DESC, created_at, rowid").fetchall()
        return [public_user(dict(row)) for row in rows]
    finally:
        con.close()


def count_admins() -> int:
    con = connect()
    try:
        return con.execute(
            "SELECT COUNT(*) AS c FROM users WHERE is_admin = 1").fetchone()["c"]
    finally:
        con.close()


def count_enabled_admins() -> int:
    con = connect()
    try:
        return con.execute(
            "SELECT COUNT(*) AS c FROM users "
            "WHERE is_admin = 1 AND disabled = 0").fetchone()["c"]
    finally:
        con.close()


def set_disabled(user_id: str, disabled: bool, reason: str = "") -> dict:
    """Disable or re-enable an account. Disabling revokes all its sessions.

    Refuses to disable the final enabled administrator; callers also guard
    against self-disable so an owner cannot lock themselves out.
    """
    con = connect()
    try:
        target = con.execute(
            "SELECT id, is_admin, disabled FROM users WHERE id = ?",
            (user_id,)).fetchone()
        if not target:
            raise KeyError(user_id)
        if disabled and target["is_admin"]:
            enabled_admins = con.execute(
                "SELECT COUNT(*) AS c FROM users "
                "WHERE is_admin = 1 AND disabled = 0").fetchone()["c"]
            if enabled_admins <= 1:
                raise ValueError("The final enabled administrator cannot be disabled")
        with con:
            con.execute(
                "UPDATE users SET disabled = ?, disabled_at = ?, "
                "disabled_reason = ?, updated_at = ? WHERE id = ?",
                (1 if disabled else 0,
                 _iso(_utcnow()) if disabled else "",
                 (reason or "").strip()[:200] if disabled else "",
                 _iso(_utcnow()), user_id))
            if disabled:
                con.execute(
                    "UPDATE sessions SET revoked_at = ? "
                    "WHERE user_id = ? AND revoked_at = ''",
                    (_iso(_utcnow()), user_id))
    finally:
        con.close()
    return public_user(get_user(user_id))


def set_admin(user_id: str, is_admin: bool) -> dict:
    con = connect()
    try:
        with con:
            cur = con.execute(
                "UPDATE users SET is_admin = ?, updated_at = ? WHERE id = ?",
                (1 if is_admin else 0, _iso(_utcnow()), user_id))
            if not cur.rowcount:
                raise KeyError(user_id)
    finally:
        con.close()
    return public_user(get_user(user_id))


def reset_password(user_id: str, new_password: str = ""):
    """Admin password reset without email. Returns a one-time temporary
    password only when one was generated; the admin never sees the hash."""
    user = get_user(user_id)
    if not user:
        raise KeyError(user_id)
    generated = not (new_password or "").strip()
    password = new_password if not generated else secrets.token_urlsafe(12)
    set_password(user_id, hash_password(password))
    revoke_all_for_user(user_id)
    return {"temporary_password": password if generated else "",
            "generated": generated}


# ---------- invites (Phase 7) ----------

def _invite_state(row) -> str:
    now = _iso(_utcnow())
    if row["revoked_at"]:
        return "revoked"
    if row["used_by"]:
        return "used"
    if row["expires_at"] <= now:
        return "expired"
    return "active"


def create_invite(admin_id: str, days: int = INVITE_TTL_DAYS, note: str = "") -> dict:
    try:
        days = int(days)
    except (TypeError, ValueError):
        raise ValueError("Invite expiry must be a whole number of days")
    if days < 1 or days > 30:
        raise ValueError("Invite expiry must be between 1 and 30 days")
    code = "hx_" + secrets.token_urlsafe(24)
    now = _utcnow()
    invite_id = secrets.token_hex(6)
    con = connect()
    try:
        with con:
            con.execute(
                "INSERT INTO invites(id,code_hash,created_by,note,created_at,"
                "expires_at) VALUES(?,?,?,?,?,?)",
                (invite_id, token_hash(code), admin_id, (note or "").strip()[:200],
                 _iso(now), _iso(now + timedelta(days=days))))
    finally:
        con.close()
    return {"id": invite_id, "code": code, "expires_at": _iso(now + timedelta(days=days)),
            "note": (note or "").strip()[:200]}


def list_invites() -> list:
    con = connect()
    try:
        rows = con.execute(
            "SELECT i.id, i.created_by, i.note, i.created_at, i.expires_at, "
            "i.used_by, i.used_at, i.revoked_at, "
            "COALESCE(c.username, '') AS created_by_username, "
            "COALESCE(u.username, '') AS used_by_username "
            "FROM invites i "
            "LEFT JOIN users c ON c.id = i.created_by "
            "LEFT JOIN users u ON u.id = i.used_by "
            "ORDER BY i.created_at DESC, i.rowid DESC").fetchall()
        out = []
        for row in rows:
            item = dict(row)
            item["state"] = _invite_state(row)
            out.append(item)
        return out
    finally:
        con.close()


def revoke_invite(invite_id: str) -> bool:
    con = connect()
    try:
        with con:
            cur = con.execute(
                "UPDATE invites SET revoked_at = ? "
                "WHERE id = ? AND used_by = '' AND revoked_at = ''",
                (_iso(_utcnow()), invite_id))
        return cur.rowcount > 0
    finally:
        con.close()


def register_with_invite(code: str, username: str, password: str,
                         display_name: str = "", email: str = "") -> dict:
    """Consume a one-time invite and create a researcher account.

    The invite is marked used in the same transaction as the account insert,
    so a failed registration never burns the code.
    """
    code = (code or "").strip()
    if not code:
        raise InviteInvalid("An invite code is required")
    username = (username or "").strip()
    if not USERNAME_RE.match(username):
        raise ValueError("Username must be 3-32 characters: letters, digits, "
                         "dot, dash, underscore")
    pw_hash = hash_password(password)      # validates length before consuming
    con = connect()
    try:
        row = con.execute("SELECT * FROM invites WHERE code_hash = ?",
                          (token_hash(code),)).fetchone()
        if not row:
            raise InviteInvalid("That invite code is not valid")
        if row["revoked_at"]:
            raise InviteInvalid("That invite code was revoked")
        if row["used_by"]:
            raise InviteInvalid("That invite code has already been used")
        if row["expires_at"] <= _iso(_utcnow()):
            raise InviteInvalid("That invite code has expired")
        if con.execute("SELECT 1 FROM users WHERE username = ?",
                       (username,)).fetchone():
            raise UsernameTaken("That username is already taken")
        uid = secrets.token_hex(6)
        now = _iso(_utcnow())
        with con:
            cur = con.execute(
                "UPDATE invites SET used_by = ?, used_at = ? "
                "WHERE id = ? AND used_by = '' AND revoked_at = ''",
                (uid, now, row["id"]))
            if cur.rowcount != 1:
                raise InviteInvalid("That invite code is no longer available")
            con.execute(
                "INSERT INTO users(id,username,password_hash,display_name,email,"
                "affiliation,orcid,bio,is_admin,created_at,updated_at) "
                "VALUES(?,?,?,?,?,?,?,?,0,?,?)",
                (uid, username, pw_hash, display_name, email, "", "", "", now, now))
    finally:
        con.close()
    return get_user(uid)


# ---------- admin audit ----------

def record_audit(actor, action: str, target: str = "", detail: str = "",
                 ip: str = ""):
    actor = actor or {}
    con = connect()
    try:
        with con:
            con.execute(
                "INSERT INTO admin_audit(actor_id,actor_username,action,target,"
                "detail,ip,created_at) VALUES(?,?,?,?,?,?,?)",
                (actor.get("id", ""), actor.get("username", ""), action,
                 target, detail[:500], ip[:100], _iso(_utcnow())))
    finally:
        con.close()


def list_audit(limit: int = 100) -> list:
    limit = max(1, min(int(limit or 100), 500))
    con = connect()
    try:
        return [dict(r) for r in con.execute(
            "SELECT id, actor_id, actor_username, action, target, detail, ip, "
            "created_at FROM admin_audit ORDER BY id DESC LIMIT ?", (limit,))]
    finally:
        con.close()


# ---------- login / registration throttling ----------

def _attempt_key(identifier: str, ip: str) -> str:
    return "login|" + (identifier or "").strip().lower()[:200] + "|" + (ip or "")


def _count_attempts(key: str, window_seconds: int) -> int:
    cutoff = _iso(_utcnow() - timedelta(seconds=window_seconds))
    con = connect()
    try:
        return con.execute(
            "SELECT COUNT(*) AS c FROM login_attempts "
            "WHERE key = ? AND success = 0 AND attempted_at >= ?",
            (key, cutoff)).fetchone()["c"]
    finally:
        con.close()


def login_blocked(identifier: str, ip: str) -> bool:
    return _count_attempts(_attempt_key(identifier, ip), LOGIN_WINDOW_SECONDS) \
        >= LOGIN_MAX_FAILURES


def record_login_failure(identifier: str, ip: str):
    _record_attempt(_attempt_key(identifier, ip))


def clear_login_failures(identifier: str, ip: str):
    con = connect()
    try:
        with con:
            con.execute("DELETE FROM login_attempts WHERE key = ?",
                        (_attempt_key(identifier, ip),))
    finally:
        con.close()


def register_blocked(ip: str) -> bool:
    return _count_attempts("invite|" + (ip or ""), REGISTER_WINDOW_SECONDS) \
        >= REGISTER_MAX_ATTEMPTS


def record_register_attempt(ip: str):
    _record_attempt("invite|" + (ip or ""))


def clear_register_attempts(ip: str):
    con = connect()
    try:
        with con:
            con.execute("DELETE FROM login_attempts WHERE key = ?",
                        ("invite|" + (ip or ""),))
    finally:
        con.close()


def _record_attempt(key: str):
    con = connect()
    try:
        with con:
            con.execute(
                "INSERT INTO login_attempts(key,attempted_at,success) VALUES(?,?,0)",
                (key, _iso(_utcnow())))
            # Bounded cleanup: keep the table small without deleting the
            # current window.
            con.execute(
                "DELETE FROM login_attempts WHERE attempted_at < ?",
                (_iso(_utcnow() - timedelta(days=7)),))
    finally:
        con.close()


# ---------- CSRF ----------

def new_csrf_token() -> str:
    return secrets.token_urlsafe(24)


def csrf_matches(cookie: str, header: str) -> bool:
    return bool(cookie) and bool(header) and hmac.compare_digest(cookie, header)


# ---------- sessions ----------

def token_hash(token: str) -> str:
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


def session_ttl_days() -> int:
    """Owner-configured session lifetime, clamped to a safe range."""
    raw = get_setting("session_ttl_days", str(SESSION_TTL_DAYS))
    try:
        days = int(raw)
    except (TypeError, ValueError):
        days = SESSION_TTL_DAYS
    return max(1, min(days, 30))


def create_session(user_id: str):
    """Create a session; returns (raw_token, expires_iso). Only the token
    digest is persisted."""
    token = secrets.token_urlsafe(32)
    now = _utcnow()
    expires = now + timedelta(days=session_ttl_days())
    con = connect()
    try:
        with con:
            con.execute(
                "INSERT INTO sessions(id,user_id,created_at,expires_at,revoked_at) "
                "VALUES(?,?,?,?, '')",
                (token_hash(token), user_id, _iso(now), _iso(expires)))
    finally:
        con.close()
    return token, _iso(expires)


def session_user(token: str):
    if not token:
        return None
    con = connect()
    try:
        row = con.execute("SELECT * FROM sessions WHERE id = ?",
                          (token_hash(token),)).fetchone()
        if not row or row["revoked_at"] or _iso(_utcnow()) >= row["expires_at"]:
            return None
        user = con.execute("SELECT * FROM users WHERE id = ?",
                           (row["user_id"],)).fetchone()
        if not user or user["disabled"]:
            return None
        return public_user(dict(user))
    finally:
        con.close()


def revoke_session(token: str):
    if not token:
        return
    con = connect()
    try:
        with con:
            con.execute("UPDATE sessions SET revoked_at = ? WHERE id = ? AND revoked_at = ''",
                        (_iso(_utcnow()), token_hash(token)))
    finally:
        con.close()


def revoke_all_for_user(user_id: str, except_token_hash: str | None = None):
    con = connect()
    try:
        with con:
            if except_token_hash:
                con.execute(
                    "UPDATE sessions SET revoked_at = ? WHERE user_id = ? "
                    "AND id != ? AND revoked_at = ''",
                    (_iso(_utcnow()), user_id, except_token_hash))
            else:
                con.execute(
                    "UPDATE sessions SET revoked_at = ? WHERE user_id = ? AND revoked_at = ''",
                    (_iso(_utcnow()), user_id))
    finally:
        con.close()


def purge_expired():
    con = connect()
    try:
        with con:
            con.execute("DELETE FROM sessions WHERE expires_at < ?", (_iso(_utcnow()),))
    finally:
        con.close()
