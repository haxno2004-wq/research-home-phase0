"""Local encrypted credential vault for the owner administration portal.

The application is stdlib-first: no ``cryptography`` wheel and no native
binary. This module therefore uses a standard construction built from what
Python ships:

- scrypt derives a 32-byte key from ``RH_SECRET_KEY`` (recommended) or from a
  generated ``data/owner-secrets.key`` file with owner-only permissions.
- Encryption is an HMAC-SHA256 counter-mode keystream (a PRF stream cipher),
  followed by encrypt-then-MAC with a separate domain label.

Only ciphertext, nonce, tag and metadata reach SQLite. Values are never
returned by an API, logged, or written to the frontend. This is deliberately
small and auditable; it is not a substitute for an audited AEAD library, and
the report records that limitation.

Provider values use the same names as the environment variables, so an
existing deployment keeps working. A value stored in the vault takes
precedence over the environment; the effective source is reported to the
owner.
"""

from __future__ import annotations

import hashlib
import hmac
import os
import re
import secrets
from pathlib import Path

import httpx

from research_hub import db

KEY_VERSION = 1
KEY_FILE_NAME = "owner-secrets.key"
MIN_ENV_KEY_LEN = 16
MAX_VALUE_LEN = 512
_CONTROL_CHARS = re.compile(r"[\x00-\x1f\x7f]")

SECRET_SPECS: dict[str, dict] = {
    "RH_RAZORPAY_KEY_ID": {
        "provider": "razorpay",
        "label": "Razorpay key ID",
        "group": "Razorpay",
    },
    "RH_RAZORPAY_KEY_SECRET": {
        "provider": "razorpay",
        "label": "Razorpay key secret",
        "group": "Razorpay",
    },
    "RH_RAZORPAY_WEBHOOK_SECRET": {
        "provider": "razorpay",
        "label": "Razorpay webhook secret",
        "group": "Razorpay",
    },
    "RH_CASHFREE_APP_ID": {
        "provider": "cashfree",
        "label": "Cashfree app ID",
        "group": "Cashfree",
    },
    "RH_CASHFREE_SECRET_KEY": {
        "provider": "cashfree",
        "label": "Cashfree secret key",
        "group": "Cashfree",
    },
    "RH_OPENALEX_API_KEY": {
        "provider": "openalex",
        "label": "OpenAlex API key",
        "group": "OpenAlex",
    },
}

_ALLOWED = frozenset(SECRET_SPECS)
_KEY_CACHE: dict[str, object] = {"digest": "", "key": b""}


class VaultError(ValueError):
    """The requested credential operation is not allowed."""


class VaultLocked(RuntimeError):
    """No usable encryption key is configured."""


def key_path() -> Path:
    return Path(db.DB_PATH).parent / KEY_FILE_NAME


def _raw_key() -> tuple[bytes, str]:
    env_key = (os.environ.get("RH_SECRET_KEY") or "").strip()
    if env_key:
        if len(env_key) < MIN_ENV_KEY_LEN:
            raise VaultLocked(
                f"RH_SECRET_KEY must be at least {MIN_ENV_KEY_LEN} characters")
        return env_key.encode("utf-8"), "environment"
    path = key_path()
    if not path.exists():
        path.parent.mkdir(parents=True, exist_ok=True)
        raw = secrets.token_hex(32)
        try:
            fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
        except FileExistsError:
            pass
        else:
            with os.fdopen(fd, "w", encoding="utf-8") as handle:
                handle.write(raw)
            try:
                os.chmod(path, 0o600)
            except OSError:
                pass
    try:
        raw = path.read_text(encoding="utf-8").strip()
    except OSError as exc:
        raise VaultLocked("The local credential key file could not be read") from exc
    if len(raw) < MIN_ENV_KEY_LEN:
        raise VaultLocked("The local credential key file is invalid")
    return raw.encode("utf-8"), "key-file"


def _key() -> bytes:
    raw, _source = _raw_key()
    digest = hashlib.sha256(raw).hexdigest()
    if _KEY_CACHE["digest"] == digest and _KEY_CACHE["key"]:
        return _KEY_CACHE["key"]  # type: ignore[return-value]
    derived = hashlib.scrypt(
        raw, salt=b"researca-owner-secrets-v1",
        n=2 ** 14, r=8, p=1, dklen=32)
    _KEY_CACHE["digest"] = digest
    _KEY_CACHE["key"] = derived
    return derived


def reset_cache() -> None:
    """Test hook: forget the derived key after changing the environment."""
    _KEY_CACHE["digest"] = ""
    _KEY_CACHE["key"] = b""


def key_status() -> dict:
    """Describe the key source without revealing any key material."""
    try:
        _raw_key()
    except VaultLocked as exc:
        return {"ready": False, "source": "unavailable", "detail": str(exc)}
    source = ("environment" if (os.environ.get("RH_SECRET_KEY") or "").strip()
              else "key-file")
    detail = ("Key supplied by RH_SECRET_KEY."
              if source == "environment"
              else f"Generated local key file: data/{KEY_FILE_NAME} (owner-only).")
    return {"ready": True, "source": source, "detail": detail}


def _stream(key: bytes, nonce: bytes, length: int) -> bytes:
    chunks = []
    counter = 0
    while sum(len(c) for c in chunks) < length:
        chunks.append(hmac.new(
            key, b"researca-secret-stream-v1" + nonce
            + counter.to_bytes(8, "big"), hashlib.sha256).digest())
        counter += 1
    return b"".join(chunks)[:length]


def seal(value: str) -> dict:
    data = value.encode("utf-8")
    nonce = secrets.token_bytes(16)
    key = _key()
    stream = _stream(key, nonce, len(data))
    ciphertext = bytes(a ^ b for a, b in zip(data, stream))
    tag = hmac.new(
        key, b"researca-secret-tag-v1" + nonce + ciphertext,
        hashlib.sha256).digest()
    return {"ciphertext": ciphertext, "nonce": nonce, "tag": tag,
            "key_version": KEY_VERSION}


def unseal(ciphertext: bytes, nonce: bytes, tag: bytes) -> str:
    key = _key()
    expected = hmac.new(
        key, b"researca-secret-tag-v1" + bytes(nonce) + bytes(ciphertext),
        hashlib.sha256).digest()
    if not hmac.compare_digest(expected, bytes(tag)):
        raise VaultError("Stored credential failed its integrity check")
    stream = _stream(key, bytes(nonce), len(ciphertext))
    return bytes(a ^ b for a, b in zip(bytes(ciphertext), stream)).decode("utf-8")


def _validate_name(name: str) -> str:
    clean = (name or "").strip()
    if clean not in _ALLOWED:
        raise VaultError("Unknown credential name")
    return clean


def _validate_value(value: str) -> str:
    clean = (value or "").strip()
    if not clean:
        raise VaultError("Credential value cannot be empty")
    if len(clean) > MAX_VALUE_LEN:
        raise VaultError(f"Credential value must be at most {MAX_VALUE_LEN} characters")
    if _CONTROL_CHARS.search(clean):
        raise VaultError("Credential value contains control characters")
    return clean


def set_secret(name: str, value: str, *, actor: str = "") -> dict:
    name = _validate_name(name)
    clean = _validate_value(value)
    sealed = seal(clean)
    now = db._now()
    con = db.connect()
    try:
        with con:
            con.execute(
                "INSERT INTO admin_secrets(name,provider,ciphertext,nonce,tag,"
                "key_version,updated_by,updated_at,last_tested_at,"
                "last_test_status,last_test_detail) "
                "VALUES(?,?,?,?,?,?,?,?,'','','') "
                "ON CONFLICT(name) DO UPDATE SET provider=excluded.provider,"
                "ciphertext=excluded.ciphertext,nonce=excluded.nonce,"
                "tag=excluded.tag,key_version=excluded.key_version,"
                "updated_by=excluded.updated_by,updated_at=excluded.updated_at,"
                "last_tested_at='',last_test_status='',last_test_detail=''",
                (name, SECRET_SPECS[name]["provider"], sealed["ciphertext"],
                 sealed["nonce"], sealed["tag"], sealed["key_version"],
                 actor[:120], now))
    finally:
        con.close()
    return describe(name)


def delete_secret(name: str) -> bool:
    name = _validate_name(name)
    con = db.connect()
    try:
        with con:
            cur = con.execute("DELETE FROM admin_secrets WHERE name = ?", (name,))
            return cur.rowcount > 0
    finally:
        con.close()


def _row(name: str):
    con = db.connect()
    try:
        return con.execute(
            "SELECT * FROM admin_secrets WHERE name = ?", (name,)).fetchone()
    finally:
        con.close()


def get_value(name: str) -> tuple[str, str]:
    """Return ``(value, source)`` for server-side use only.

    ``source`` is ``vault``, ``environment`` or ``missing``. The value must
    never be serialised into an API response.
    """
    name = _validate_name(name)
    row = _row(name)
    if row:
        return unseal(row["ciphertext"], row["nonce"], row["tag"]), "vault"
    env_value = (os.environ.get(name) or "").strip()
    if env_value:
        return env_value, "environment"
    return "", "missing"


def describe(name: str) -> dict:
    name = _validate_name(name)
    spec = SECRET_SPECS[name]
    row = _row(name)
    env_configured = bool((os.environ.get(name) or "").strip())
    if row:
        configured, source = True, "vault"
    elif env_configured:
        configured, source = True, "environment"
    else:
        configured, source = False, "missing"
    return {
        "name": name,
        "label": spec["label"],
        "group": spec["group"],
        "provider": spec["provider"],
        "configured": configured,
        "source": source,
        "masked": "••••••••" if configured else "",
        "updated_at": row["updated_at"] if row else "",
        "updated_by": row["updated_by"] if row else "",
        "last_tested_at": row["last_tested_at"] if row else "",
        "last_test_status": row["last_test_status"] if row else "",
        "last_test_detail": row["last_test_detail"] if row else "",
        "env_fallback": env_configured,
    }


def list_secrets() -> list[dict]:
    return [describe(name) for name in SECRET_SPECS]


def _store_test(name: str, status: str, detail: str) -> None:
    con = db.connect()
    try:
        with con:
            con.execute(
                "UPDATE admin_secrets SET last_tested_at = ?, "
                "last_test_status = ?, last_test_detail = ? WHERE name = ?",
                (db._now(), status[:20], detail[:300], name))
    finally:
        con.close()


def provider_credentials(provider: str) -> dict:
    """Collect provider values from the vault or environment (server-side)."""
    wanted = [name for name, spec in SECRET_SPECS.items()
              if spec["provider"] == provider]
    out = {}
    for name in wanted:
        try:
            value, source = get_value(name)
        except VaultLocked:
            value, source = "", "unavailable"
        out[name] = {"value": value, "source": source}
    return out


def _http_get(url: str, *, auth=None, headers=None, params=None) -> httpx.Response:
    with httpx.Client(timeout=8.0, follow_redirects=False) as client:
        return client.get(url, auth=auth, headers=headers, params=params)


def test_provider(provider: str) -> dict:
    """Run a real, read-only connection test. Never fabricates a pass."""
    provider = (provider or "").strip().lower()
    if provider == "razorpay":
        names = ("RH_RAZORPAY_KEY_ID", "RH_RAZORPAY_KEY_SECRET")
        missing = [n for n in names if get_value(n)[1] == "missing"]
        if missing:
            return {"status": "unconfigured",
                    "detail": "Key ID and key secret are required",
                    "tested": []}
        key_id, _ = get_value(names[0])
        key_secret, _ = get_value(names[1])
        try:
            response = _http_get(
                "https://api.razorpay.com/v1/payments",
                auth=(key_id, key_secret), params={"count": 1})
        except httpx.HTTPError:
            result = {"status": "error", "detail": "Network request failed",
                      "tested": list(names)}
        else:
            if 200 <= response.status_code < 300:
                result = {"status": "pass", "detail": "Razorpay accepted the credentials",
                          "tested": list(names)}
            elif response.status_code in (401, 403):
                result = {"status": "fail", "detail": "Razorpay rejected the credentials",
                          "tested": list(names)}
            else:
                result = {"status": "fail",
                          "detail": f"Razorpay returned HTTP {response.status_code}",
                          "tested": list(names)}
    elif provider == "cashfree":
        names = ("RH_CASHFREE_APP_ID", "RH_CASHFREE_SECRET_KEY")
        missing = [n for n in names if get_value(n)[1] == "missing"]
        if missing:
            return {"status": "unconfigured",
                    "detail": "App ID and secret key are required",
                    "tested": []}
        app_id, _ = get_value(names[0])
        secret, _ = get_value(names[1])
        try:
            response = _http_get(
                "https://api.cashfree.com/pg/orders",
                headers={"x-client-id": app_id, "x-client-secret": secret,
                         "x-api-version": "2023-08-01"},
                params={"limit": 1})
        except httpx.HTTPError:
            result = {"status": "error", "detail": "Network request failed",
                      "tested": list(names)}
        else:
            if 200 <= response.status_code < 300:
                result = {"status": "pass", "detail": "Cashfree accepted the credentials",
                          "tested": list(names)}
            elif response.status_code in (401, 403):
                result = {"status": "fail", "detail": "Cashfree rejected the credentials",
                          "tested": list(names)}
            else:
                result = {"status": "fail",
                          "detail": f"Cashfree returned HTTP {response.status_code}",
                          "tested": list(names)}
    elif provider == "openalex":
        name = "RH_OPENALEX_API_KEY"
        value, source = get_value(name)
        if source == "missing":
            return {"status": "unconfigured", "detail": "API key is not configured",
                    "tested": []}
        try:
            response = _http_get(
                "https://api.openalex.org/works",
                params={"per-page": 1, "api_key": value})
        except httpx.HTTPError:
            result = {"status": "error", "detail": "Network request failed",
                      "tested": [name]}
        else:
            if 200 <= response.status_code < 300:
                result = {"status": "pass", "detail": "OpenAlex accepted the API key",
                          "tested": [name]}
            elif response.status_code in (401, 403):
                result = {"status": "fail", "detail": "OpenAlex rejected the API key",
                          "tested": [name]}
            else:
                result = {"status": "fail",
                          "detail": f"OpenAlex returned HTTP {response.status_code}",
                          "tested": [name]}
    else:
        raise VaultError("Unknown provider")

    # Persist the result against the primary stored key, if one exists.
    primary = {"razorpay": "RH_RAZORPAY_KEY_ID",
               "cashfree": "RH_CASHFREE_APP_ID",
               "openalex": "RH_OPENALEX_API_KEY"}[provider]
    if _row(primary):
        _store_test(primary, result["status"], result["detail"])
    return result
