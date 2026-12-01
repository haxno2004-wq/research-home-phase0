"""Defensive security configuration agent.

This is not a penetration-testing tool.  It performs only non-destructive
checks against the configured origin: response headers, cookie flags, auth and
role boundaries, CSRF enforcement on a logout canary, accidental file exposure,
TLS certificate expiry and the local Python runtime.  It never fuzzes, exploits,
brute-forces, scans other hosts or writes research data.
"""
from __future__ import annotations

import re
import sys

from ops.agents.base import Agent, check
from ops.http import HttpClient, HttpError, ScopeError, tls_certificate_info
from ops.models import AgentResult, now_iso, sanitize

EXPOSURE_PATHS = (
    "/.env",
    "/data/research_hub.db",
    "/data/haxno.db",
    "/.git/config",
    "/research_hub/__pycache__/app.cpython-312.pyc",
)
UNAUTH_ENDPOINTS = ("/api/papers", "/api/admin/users", "/api/sentinel/status")


def _csp_directives(value: str) -> dict[str, str]:
    directives = {}
    for part in value.split(";"):
        part = part.strip()
        if not part:
            continue
        name, _, rest = part.partition(" ")
        directives[name.lower()] = rest.strip().lower()
    return directives


def _cookie_line(lines: list[str], name: str) -> str:
    prefix = name.lower() + "="
    for line in lines:
        if line.split(";", 1)[0].strip().lower().startswith(prefix):
            return line
    return ""


def _json_or_none(response):
    try:
        return response.json()
    except ValueError:
        return None


class SecurityAgent(Agent):
    name = "security"

    def run(self, config) -> AgentResult:
        started = now_iso()
        checks = []
        client = HttpClient(
            config.target.base_url, config.target.allowed_hosts,
            timeout=config.target.timeout_seconds)
        try:
            shell = client.get("/")
        except (HttpError, ScopeError) as exc:
            return AgentResult(
                agent=self.name, started_at=started, finished_at=now_iso(),
                checks=[check(
                    "security.shell", "Application shell reachable", "fail",
                    "high", sanitize(exc),
                    remediation="Confirm the service is running before trusting "
                                "security results.")],
                error="")

        checks.extend(self._header_checks(config, shell))
        checks.append(self._shell_check(shell))
        checks.append(self._health_cache_check(client))
        checks.append(self._exposure_check(client))
        checks.append(self._unauth_boundary_check(client))
        checks.append(self._tls_check(config))
        checks.append(self._runtime_check())
        checks.extend(self._session_checks(config, client))
        return AgentResult(agent=self.name, started_at=started,
                           finished_at=now_iso(), checks=checks)

    # ---------- response headers ----------

    def _shell_check(self, shell) -> object:
        if shell.status == 200:
            return check("security.shell", "Application shell", "ok",
                         detail=f"HTTP 200; {len(shell.body)} bytes.")
        return check(
            "security.shell", "Application shell", "fail", "high",
            f"HTTP {shell.status} from /; security headers may belong to an "
            "error page.",
            remediation="Confirm the app is healthy before trusting security "
                        "results, then re-run the check.")

    def _header_checks(self, config, shell) -> list:
        csp = shell.header("content-security-policy")
        directives = _csp_directives(csp)
        missing = [name for name in ("default-src", "script-src", "object-src",
                                     "frame-ancestors")
                   if name not in directives]
        weak = []
        if "default-src" in directives and "'self'" not in directives["default-src"]:
            weak.append("default-src is not 'self'")
        if "script-src" in directives:
            if "'self'" not in directives["script-src"]:
                weak.append("script-src is not 'self'")
            if "'unsafe-inline'" in directives["script-src"]:
                weak.append("script-src allows 'unsafe-inline'")
        if "object-src" in directives and "'none'" not in directives["object-src"]:
            weak.append("object-src is not 'none'")
        if "frame-ancestors" in directives and \
                "'none'" not in directives["frame-ancestors"]:
            weak.append("frame-ancestors is not 'none'")
        if not csp:
            csp_check = check(
                "security.header.csp", "Content-Security-Policy", "fail",
                "high", "CSP header is missing.",
                remediation="Send a CSP with default-src 'self', script-src "
                            "'self', object-src 'none' and frame-ancestors 'none'.")
        elif missing or weak:
            csp_check = check(
                "security.header.csp", "Content-Security-Policy", "fail",
                "medium",
                "CSP is present but incomplete: " + "; ".join(missing + weak),
                evidence={"missing": missing, "weak": weak},
                remediation="Tighten the CSP directives; do not add unsafe "
                            "sources to make a page load.")
        else:
            csp_check = check(
                "security.header.csp", "Content-Security-Policy", "ok",
                detail="CSP contains the required directives.")

        xfo = shell.header("x-frame-options").lower()
        if xfo in ("deny", "sameorigin"):
            xfo_check = check("security.header.xfo", "Frame protection", "ok",
                              detail=f"X-Frame-Options: {xfo.upper()}")
        elif "'none'" in directives.get("frame-ancestors", ""):
            xfo_check = check(
                "security.header.xfo", "Frame protection", "ok",
                detail="Covered by CSP frame-ancestors 'none'.")
        else:
            xfo_check = check(
                "security.header.xfo", "Frame protection", "fail", "medium",
                "Neither X-Frame-Options nor CSP frame-ancestors is set.",
                remediation="Send X-Frame-Options: DENY and CSP frame-ancestors 'none'.")

        nosniff = shell.header("x-content-type-options").lower()
        nosniff_check = check(
            "security.header.nosniff", "MIME sniffing protection",
            "ok" if nosniff == "nosniff" else "fail",
            "medium" if nosniff != "nosniff" else "info",
            "X-Content-Type-Options: nosniff" if nosniff == "nosniff"
            else "X-Content-Type-Options is missing or not nosniff.",
            remediation="Send X-Content-Type-Options: nosniff.")

        referrer = shell.header("referrer-policy").lower()
        referrer_check = check(
            "security.header.referrer", "Referrer policy",
            "ok" if referrer else "fail", "low" if not referrer else "info",
            f"Referrer-Policy: {referrer}" if referrer
            else "Referrer-Policy header is missing.",
            remediation="Send Referrer-Policy: no-referrer.")
        if referrer == "unsafe-url":
            referrer_check = check(
                "security.header.referrer", "Referrer policy", "fail", "medium",
                "Referrer-Policy allows unsafe-url.",
                remediation="Use no-referrer or strict-origin-when-cross-origin.")

        permissions = shell.header("permissions-policy")
        permissions_check = check(
            "security.header.permissions", "Permissions policy",
            "ok" if permissions else "fail", "low" if not permissions else "info",
            "Permissions-Policy is present." if permissions
            else "Permissions-Policy header is missing.",
            remediation="Disable camera, microphone, geolocation and payment.")

        if config.target.is_https:
            hsts = shell.header("strict-transport-security").lower()
            match = re.search(r"max-age\s*=\s*(\d+)", hsts)
            max_age = int(match.group(1)) if match else 0
            if not hsts:
                hsts_check = check(
                    "security.header.hsts", "HSTS", "fail", "high",
                    "Strict-Transport-Security is missing on an HTTPS target.",
                    remediation="Send HSTS with a max-age of at least six months.")
            elif max_age < 15552000:
                hsts_check = check(
                    "security.header.hsts", "HSTS", "fail", "medium",
                    f"HSTS max-age is only {max_age} seconds.",
                    remediation="Raise HSTS max-age to at least 15552000 seconds.")
            else:
                hsts_check = check(
                    "security.header.hsts", "HSTS", "ok",
                    detail=f"HSTS max-age is {max_age} seconds.")
        else:
            hsts_check = check(
                "security.header.hsts", "HSTS", "skip", "info",
                "Only checked on an HTTPS target.")

        server = shell.header("server")
        banner = check(
            "security.server_banner", "Server banner", "ok",
            detail=f"Server header: {server}" if server
            else "No Server header disclosed.",
            evidence={"server": server[:120]})
        return [csp_check, xfo_check, nosniff_check, referrer_check,
                permissions_check, hsts_check, banner]

    def _health_cache_check(self, client) -> object:
        try:
            response = client.get("/healthz")
        except HttpError as exc:
            return check("security.health_cache", "Health cache policy", "fail",
                         "medium", sanitize(exc))
        cache = response.header("cache-control").lower()
        if response.status == 200 and "no-store" in cache:
            return check("security.health_cache", "Health cache policy", "ok",
                         detail="Health response is no-store.")
        return check(
            "security.health_cache", "Health cache policy", "fail", "low",
            f"/healthz returned {response.status}; Cache-Control: {cache or 'missing'}",
            remediation="Return 200 with Cache-Control: no-store from /healthz.")

    # ---------- exposure and auth boundaries ----------

    def _exposure_check(self, client) -> object:
        exposed, checked = [], []
        for path in EXPOSURE_PATHS:
            try:
                response = client.get(path)
            except HttpError:
                checked.append({"path": path, "status": "error"})
                continue
            checked.append({"path": path, "status": response.status})
            if response.status != 200:
                continue
            body = response.body[:4096]
            is_db = b"SQLite format 3" in body
            is_env = b"GEMINI_API_KEY" in body or b"OPENROUTER_API_KEY" in body
            is_html = b"<!doctype html" in body.lower() or b"<html" in body.lower()
            if is_db or is_env or not is_html:
                exposed.append({"path": path, "kind": "database" if is_db
                                else ("env" if is_env else "file")})
        if exposed:
            return check(
                "security.exposure", "Sensitive file exposure", "fail", "critical",
                "Sensitive files are readable over HTTP: " +
                ", ".join(item["path"] for item in exposed),
                evidence={"exposed": exposed, "checked": checked},
                remediation="Serve only the SPA and /static; keep data, .env and "
                            ".git outside every web root.")
        return check("security.exposure", "Sensitive file exposure", "ok",
                     detail=f"{len(checked)} sensitive paths denied.",
                     evidence={"checked": checked})

    def _unauth_boundary_check(self, client) -> object:
        results = []
        failed = []
        for path in UNAUTH_ENDPOINTS:
            try:
                response = client.get(path)
            except HttpError as exc:
                results.append({"path": path, "status": "error"})
                failed.append(f"{path}: {sanitize(exc, limit=120)}")
                continue
            results.append({"path": path, "status": response.status})
            if response.status == 200:
                failed.append(f"{path}: HTTP 200 without a session")
            elif response.status not in (401, 403, 404):
                failed.append(f"{path}: unexpected HTTP {response.status}")
        if failed:
            return check(
                "security.auth_boundary", "Unauthenticated API boundary", "fail",
                "critical", "; ".join(failed),
                evidence={"results": results},
                remediation="Require a valid session on every /api route except "
                            "auth state, login, setup and invite registration.")
        return check("security.auth_boundary", "Unauthenticated API boundary",
                     "ok", detail="Protected API routes deny anonymous requests.",
                     evidence={"results": results})

    # ---------- TLS / runtime ----------

    def _tls_check(self, config) -> object:
        if not config.target.is_https:
            return check("security.tls", "TLS certificate", "skip", "info",
                         "Target is HTTP (local development); TLS is not tested.")
        info = tls_certificate_info(config.target.base_url,
                                    timeout=config.target.timeout_seconds)
        if not info.get("ok"):
            return check(
                "security.tls", "TLS certificate", "fail", "high",
                f"TLS check failed: {info.get('error', 'unknown error')}",
                remediation="Fix the certificate chain or hostname before "
                            "accepting real users.")
        days = int(info.get("days_left", 0))
        detail = (f"Certificate expires in {days} days "
                  f"({info.get('not_after')}); {info.get('protocol')}.")
        if days <= 0:
            return check("security.tls", "TLS certificate", "fail", "critical",
                         detail, evidence=info,
                         remediation="Renew the certificate immediately.")
        if days <= config.thresholds.tls_warn_days:
            return check("security.tls", "TLS certificate", "fail", "high",
                         detail, evidence=info,
                         remediation="Renew the certificate before it expires.")
        return check("security.tls", "TLS certificate", "ok", detail=detail,
                     evidence=info)

    def _runtime_check(self) -> object:
        version = ".".join(str(part) for part in sys.version_info[:3])
        if sys.version_info < (3, 11):
            return check(
                "security.runtime", "Python runtime", "fail", "medium",
                f"Python {version} is below the supported 3.11+ runtime.",
                remediation="Run the service on Python 3.11 or 3.12.")
        return check("security.runtime", "Python runtime", "ok",
                     detail=f"Python {version}.")

    # ---------- authenticated checks ----------

    def _session_checks(self, config, client) -> list:
        if not config.monitor_configured:
            return [
                check("security.monitor_login", "Monitor account", "skip",
                      detail="RH_OPS_MONITOR_USER/PASSWORD are not configured."),
                check("security.session_cookie", "Session cookie flags", "skip",
                      detail="Requires a monitor account."),
                check("security.csrf", "CSRF enforcement", "skip",
                      detail="Requires a monitor account."),
                check("security.role_boundary", "Role boundary", "skip",
                      detail="Requires a monitor account."),
            ]

        try:
            login = client.post_json("/api/auth/login", {
                "username": config.monitor_user,
                "password": config.monitor_password,
            })
        except HttpError as exc:
            return [
                check("security.monitor_login", "Monitor account", "fail",
                      "high", f"Monitor login failed: {sanitize(exc)}",
                      remediation="Check the dedicated monitor account and "
                                  "network path."),
                check("security.session_cookie", "Session cookie flags", "skip",
                      detail="Monitor login failed."),
                check("security.csrf", "CSRF enforcement", "skip",
                      detail="Monitor login failed."),
                check("security.role_boundary", "Role boundary", "skip",
                      detail="Monitor login failed."),
            ]

        if login.status == 401:
            login_check = check(
                "security.monitor_login", "Monitor account", "fail", "high",
                "Monitor login was rejected.",
                remediation="Create a dedicated researcher monitor account; do "
                            "not use the administrator account.")
            return [login_check,
                    check("security.session_cookie", "Session cookie flags",
                          "skip", detail="Monitor login failed."),
                    check("security.csrf", "CSRF enforcement", "skip",
                          detail="Monitor login failed."),
                    check("security.role_boundary", "Role boundary", "skip",
                          detail="Monitor login failed.")]
        if login.status == 429:
            return [
                check("security.monitor_login", "Monitor account", "fail",
                      "medium", "Monitor login is throttled (HTTP 429).",
                      remediation="Wait for the login window to clear; the "
                                  "monitor should not probe the throttle."),
                check("security.session_cookie", "Session cookie flags", "skip",
                      detail="Monitor login throttled."),
                check("security.csrf", "CSRF enforcement", "skip",
                      detail="Monitor login throttled."),
                check("security.role_boundary", "Role boundary", "skip",
                      detail="Monitor login throttled."),
            ]
        if login.status != 200:
            return [
                check("security.monitor_login", "Monitor account", "fail",
                      "medium", f"Monitor login returned HTTP {login.status}.",
                      remediation="Check the monitor account and auth endpoint."),
                check("security.session_cookie", "Session cookie flags", "skip",
                      detail="Monitor login failed."),
                check("security.csrf", "CSRF enforcement", "skip",
                      detail="Monitor login failed."),
                check("security.role_boundary", "Role boundary", "skip",
                      detail="Monitor login failed."),
            ]

        login_check = check("security.monitor_login", "Monitor account", "ok",
                            detail="Monitor login succeeded.")
        session_line = _cookie_line(login.set_cookies, "rh_session")
        cookie_check = self._cookie_check(session_line, config)
        # Check the role boundary while the session is still live, then run the
        # CSRF canary last because its valid-token step revokes the session.
        login_user = None
        payload = _json_or_none(login)
        if isinstance(payload, dict) and isinstance(payload.get("user"), dict):
            login_user = payload["user"]
        role_check = self._role_check(client, login_user)
        csrf_check = self._csrf_check(client)
        return [login_check, cookie_check, role_check, csrf_check]

    def _cookie_check(self, line: str, config) -> object:
        if not line:
            return check(
                "security.session_cookie", "Session cookie flags", "fail",
                "high", "Login did not set the rh_session cookie.",
                remediation="Check the session cookie on the login response.")
        lowered = line.lower()
        httponly = "httponly" in lowered
        match = re.search(r"samesite\s*=\s*([^;\s]+)", lowered)
        samesite_value = match.group(1) if match else ""
        samesite = bool(samesite_value)
        secure = "secure" in lowered
        problems = []
        severity = "info"
        if not httponly:
            problems.append("HttpOnly missing")
            severity = "high"
        if not samesite:
            problems.append("SameSite missing")
            severity = "high" if severity == "high" else "medium"
        elif samesite_value == "none" and not secure:
            problems.append("SameSite=None requires Secure")
            severity = "high"
        elif samesite_value not in ("lax", "strict", "none"):
            problems.append(f"SameSite value '{samesite_value}' is invalid")
            severity = "high" if severity == "high" else "medium"
        if config.target.is_https and not secure:
            problems.append("Secure missing on HTTPS")
            severity = "high"
        if problems:
            return check(
                "security.session_cookie", "Session cookie flags", "fail",
                severity, "; ".join(problems),
                evidence={"httponly": httponly, "samesite": samesite,
                          "secure": secure, "https": config.target.is_https},
                remediation="Set HttpOnly, SameSite=Lax and Secure on HTTPS.")
        return check(
            "security.session_cookie", "Session cookie flags", "ok",
            detail="Session cookie is HttpOnly, SameSite and Secure where required.",
            evidence={"httponly": True, "samesite": True, "secure": secure})

    def _csrf_check(self, client) -> object:
        csrf = client.csrf_token
        if not csrf:
            return check(
                "security.csrf", "CSRF enforcement", "fail", "high",
                "The rh_csrf cookie was not issued on login.",
                remediation="Issue the double-submit CSRF cookie on login.")
        try:
            missing = client.post_json("/api/auth/logout", {})
        except HttpError as exc:
            return check("security.csrf", "CSRF enforcement", "fail", "medium",
                         sanitize(exc))
        if missing.status == 200:
            return check(
                "security.csrf", "CSRF enforcement", "fail", "critical",
                "Logout was accepted without X-CSRF-Token.",
                remediation="Enforce the double-submit token before any state "
                            "change; reload the page and re-test.")
        if missing.status != 403:
            return check(
                "security.csrf", "CSRF enforcement", "fail", "medium",
                f"Missing-token logout returned HTTP {missing.status}, not 403.",
                remediation="Return 403 when the CSRF token is missing.")
        try:
            valid = client.post_json("/api/auth/logout", {},
                                     headers={"X-CSRF-Token": csrf})
        except HttpError as exc:
            return check("security.csrf", "CSRF enforcement", "fail", "medium",
                         sanitize(exc))
        if valid.status != 200:
            return check(
                "security.csrf", "CSRF enforcement", "fail", "medium",
                f"Valid-token logout returned HTTP {valid.status}.",
                remediation="Accept the matching double-submit token.")
        return check("security.csrf", "CSRF enforcement", "ok",
                     detail="Missing token is rejected; matching token is accepted.")

    def _role_check(self, client, login_user: dict | None) -> object:
        user = login_user
        if not isinstance(user, dict):
            try:
                user = _json_or_none(client.get("/api/auth/me"))
            except HttpError as exc:
                return check("security.role_boundary", "Role boundary", "skip",
                             detail=f"Could not read the monitor identity: "
                                    f"{sanitize(exc)}")
        if isinstance(user, dict) and user.get("is_admin"):
            return check(
                "security.role_boundary", "Role boundary", "skip", "info",
                "Monitor account is an administrator; role isolation not tested. "
                "Use a dedicated researcher account.",
                remediation="Create a researcher monitor account.")
        try:
            response = client.get("/api/admin/users")
        except HttpError as exc:
            return check("security.role_boundary", "Role boundary", "fail",
                         "medium", sanitize(exc))
        if response.status == 200:
            return check(
                "security.role_boundary", "Role boundary", "fail", "critical",
                "A researcher session can read the admin user list.",
                remediation="Require the admin role on every /api/admin route.")
        if response.status in (401, 403, 404):
            return check("security.role_boundary", "Role boundary", "ok",
                         detail=f"Admin route denied to the monitor account "
                                f"(HTTP {response.status}).")
        return check("security.role_boundary", "Role boundary", "fail", "medium",
                     f"Admin route returned unexpected HTTP {response.status}.")
