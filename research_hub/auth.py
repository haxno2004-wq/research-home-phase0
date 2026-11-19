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

from research_hub.db import connect

SESSION_COOKIE = "rh_session"
SESSION_TTL_DAYS = 7
MIN_PASSWORD_LEN = 8
USERNAME_RE = re.compile(r"^[A-Za-z0-9_.-]{3,32}$")

PUBLIC_FIELDS = ("id", "username", "display_name", "email", "affiliation",
                 "orcid", "bio", "is_admin", "created_at", "updated_at")


class UsernameTaken(ValueError):
    """The requested username already exists."""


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


def create_user(username: str, password: str, display_name: str = "", email: str = ""):
    username = (username or "").strip()
    if not USERNAME_RE.match(username):
        raise ValueError("Username must be 3-32 characters: letters, digits, "
                         "dot, dash, underscore")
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
                "VALUES(?,?,?,?,?,?,?,?,'1',?,?)",
                (uid, username, pw_hash, display_name, email, "", "", "", now, now))
    finally:
        con.close()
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
    return {k: user[k] for k in PUBLIC_FIELDS if k in user}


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


# ---------- sessions ----------

def token_hash(token: str) -> str:
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


def create_session(user_id: str):
    """Create a session; returns (raw_token, expires_iso). Only the token
    digest is persisted."""
    token = secrets.token_urlsafe(32)
    now = _utcnow()
    expires = now + timedelta(days=SESSION_TTL_DAYS)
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
        return public_user(dict(user)) if user else None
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
