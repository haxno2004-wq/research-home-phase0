"""Scope-locked HTTP and TLS helpers.

All requests are restricted to the configured target origin.  Redirects to
another origin are refused, and only GET/HEAD plus the two explicit auth POSTs
used by the flow/security agents are issued.  The client never crawls, fuzzes,
brute-forces or sends exploit payloads.
"""
from __future__ import annotations

import http.client
import http.cookiejar
import json
import socket
import ssl
import time
import urllib.error
import urllib.parse
import urllib.request
from dataclasses import dataclass, field
from datetime import datetime, timezone

USER_AGENT = "HAXNO-OpsDesk/0.1 (defensive monitor; no crawling)"
MAX_BODY = 512 * 1024


def _header_dict(headers) -> dict[str, str]:
    """Normalise HTTPMessage, mapping or missing headers without raising."""
    if not headers:
        return {}
    try:
        items = headers.items()
    except AttributeError:
        return {}
    return {str(key).lower(): str(value) for key, value in items}


def _set_cookie_lines(headers) -> list[str]:
    if not headers:
        return []
    try:
        values = headers.get_all("Set-Cookie")
    except AttributeError:
        values = None
    if values:
        return [str(value) for value in values]
    try:
        value = headers.get("Set-Cookie", "")
    except AttributeError:
        return []
    return [str(value)] if value else []


class ScopeError(RuntimeError):
    """The requested URL is outside the authorised monitoring scope."""


class HttpError(RuntimeError):
    """No HTTP response was received (connection/TLS/timeout failure)."""


@dataclass
class Response:
    status: int
    headers: dict[str, str]
    body: bytes
    elapsed_ms: int
    url: str
    set_cookies: list[str] = field(default_factory=list)

    def header(self, name: str, default: str = "") -> str:
        return self.headers.get(name.lower(), default)

    def text(self, limit: int = 5000) -> str:
        return self.body[:limit].decode("utf-8", errors="replace")

    def json(self):
        return json.loads(self.body.decode("utf-8"))


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


class _SafeRedirect(urllib.request.HTTPRedirectHandler):
    max_redirections = 3

    def __init__(self, client: "HttpClient"):
        self.client = client

    def redirect_request(self, req, fp, code, msg, headers, newurl):
        self.client.validate_url(newurl)
        return super().redirect_request(req, fp, code, msg, headers, newurl)


class HttpClient:
    def __init__(self, base_url: str, allowed_hosts: tuple[str, ...],
                 timeout: float = 10.0, follow_redirects: bool = False):
        self.base_url = base_url.rstrip("/")
        self.allowed_hosts = tuple(h.lower() for h in allowed_hosts)
        self.timeout = timeout
        self.follow_redirects = follow_redirects
        self.jar = http.cookiejar.CookieJar()
        handlers = [
            urllib.request.HTTPCookieProcessor(self.jar),
            urllib.request.HTTPSHandler(
                context=ssl.create_default_context()),
            (_SafeRedirect(self) if follow_redirects else _NoRedirect()),
        ]
        self._opener = urllib.request.build_opener(*handlers)
        self.validate_url(self.base_url)

    def origin(self, url: str) -> tuple[str, str, int]:
        parts = urllib.parse.urlsplit(url)
        port = parts.port or (443 if parts.scheme == "https" else 80)
        return parts.scheme, (parts.hostname or "").lower(), port

    def validate_url(self, url: str) -> None:
        parts = urllib.parse.urlsplit(url)
        if parts.scheme not in ("http", "https"):
            raise ScopeError("only http/https targets are allowed")
        if parts.username or parts.password:
            raise ScopeError("target URLs must not contain credentials")
        if not parts.hostname:
            raise ScopeError("target URL has no hostname")
        if parts.hostname.lower() not in self.allowed_hosts:
            raise ScopeError("host is not in the authorised target list")
        if self.origin(url) != self.origin(self.base_url):
            raise ScopeError("request would leave the configured origin")
        if ".." in urllib.parse.unquote(parts.path):
            raise ScopeError("path traversal is not allowed")

    def _url(self, path: str) -> str:
        if path.startswith(("http://", "https://")):
            url = path
        else:
            url = self.base_url + "/" + path.lstrip("/")
        self.validate_url(url)
        return url

    def request(self, method: str, path: str, *, body: bytes | None = None,
                headers: dict | None = None) -> Response:
        url = self._url(path)
        request_headers = {
            "User-Agent": USER_AGENT,
            "Accept": "application/json, text/html;q=0.9, */*;q=0.5",
            "Connection": "close",
        }
        request_headers.update(headers or {})
        request = urllib.request.Request(
            url, data=body, headers=request_headers, method=method.upper())
        started = time.monotonic()
        try:
            with self._opener.open(request, timeout=self.timeout) as response:
                raw = response.read(MAX_BODY)
                return Response(
                    status=response.status,
                    headers=_header_dict(response.headers),
                    body=raw,
                    elapsed_ms=round((time.monotonic() - started) * 1000),
                    url=response.geturl(),
                    set_cookies=_set_cookie_lines(response.headers),
                )
        except urllib.error.HTTPError as exc:
            try:
                raw = exc.read(MAX_BODY)
            except (OSError, http.client.HTTPException):
                raw = b""
            return Response(
                status=exc.code,
                headers=_header_dict(exc.headers),
                body=raw,
                elapsed_ms=round((time.monotonic() - started) * 1000),
                url=url,
                set_cookies=_set_cookie_lines(exc.headers),
            )
        except urllib.error.URLError as exc:
            if isinstance(getattr(exc, "reason", None), ScopeError):
                raise exc.reason
            raise HttpError(f"{type(exc.reason).__name__}: {exc.reason}") from exc
        except (TimeoutError, socket.timeout, http.client.HTTPException,
                OSError) as exc:
            raise HttpError(f"{type(exc).__name__}: {exc}") from exc

    def get(self, path: str, headers: dict | None = None) -> Response:
        return self.request("GET", path, headers=headers)

    def head(self, path: str, headers: dict | None = None) -> Response:
        return self.request("HEAD", path, headers=headers)

    def post_json(self, path: str, payload: dict,
                  headers: dict | None = None) -> Response:
        merged = {"Content-Type": "application/json"}
        merged.update(headers or {})
        return self.request("POST", path,
                            body=json.dumps(payload).encode("utf-8"),
                            headers=merged)

    def cookies(self) -> dict[str, str]:
        return {cookie.name: cookie.value for cookie in self.jar}

    @property
    def csrf_token(self) -> str:
        return self.cookies().get("rh_csrf", "")


def tls_certificate_info(base_url: str, timeout: float = 10.0) -> dict:
    """Return certificate expiry/protocol info for an https target.

    Certificate verification is never disabled.  On failure this returns
    ``{"ok": False, "error": ...}`` rather than raising.
    """
    parts = urllib.parse.urlsplit(base_url)
    if parts.scheme != "https":
        return {"ok": False, "error": "target is not HTTPS"}
    host = parts.hostname or ""
    port = parts.port or 443
    context = ssl.create_default_context()
    try:
        with socket.create_connection((host, port), timeout=timeout) as sock:
            with context.wrap_socket(sock, server_hostname=host) as secure:
                cert = secure.getpeercert()
                protocol = secure.version()
                cipher = secure.cipher()
        not_after_raw = cert.get("notAfter", "")
        not_after = datetime.strptime(
            not_after_raw, "%b %d %H:%M:%S %Y %Z").replace(tzinfo=timezone.utc)
        days_left = (not_after - datetime.now(timezone.utc)).days
        issuer = ""
        for item in cert.get("issuer", ()):
            for key, value in item:
                if key == "commonName":
                    issuer = value
        return {
            "ok": True,
            "host": host,
            "not_after": not_after.isoformat(timespec="seconds"),
            "days_left": days_left,
            "issuer": issuer,
            "protocol": protocol,
            "cipher": cipher[0] if cipher else "",
        }
    except (ssl.SSLError, ssl.CertificateError, socket.error,
            TimeoutError, ValueError) as exc:
        return {"ok": False, "error": f"{type(exc).__name__}: {exc}"}
