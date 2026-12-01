"""Flow sub-agent  -  a synthetic, non-mutating user journey.

It loads the SPA shell and static assets, checks the public auth state, then
(only when a dedicated monitor account is configured) signs in, reads the
read-only summary/papers/sentinel endpoints, exercises CSRF-protected logout and
confirms the session is revoked.  It never creates, edits or deletes research
data.
"""
from __future__ import annotations

from ops.agents.base import Agent, check
from ops.http import HttpClient, HttpError, ScopeError
from ops.models import AgentResult, now_iso, sanitize


def _latency(ms: int, limit: int) -> tuple[bool, str]:
    return ms <= limit, f"{ms} ms (budget {limit} ms)"


def _json_or_none(response):
    try:
        return response.json()
    except ValueError:
        return None


class FlowAgent(Agent):
    name = "flow"

    def run(self, config) -> AgentResult:
        started = now_iso()
        checks = []
        client = HttpClient(
            config.target.base_url, config.target.allowed_hosts,
            timeout=config.target.timeout_seconds)
        limit = config.thresholds.latency_ms

        # ---- public shell ----
        try:
            health = client.get("/healthz")
        except (HttpError, ScopeError) as exc:
            checks.append(check(
                "flow.health", "Health endpoint", "fail", "critical",
                sanitize(exc),
                remediation="Start the service and verify /healthz."))
            health = None
        if health is not None:
            payload = _json_or_none(health)
            good = (health.status == 200 and isinstance(payload, dict)
                    and payload.get("status") == "ok")
            fast, latency = _latency(health.elapsed_ms, limit)
            if not good:
                checks.append(check(
                    "flow.health", "Health endpoint", "fail", "critical",
                    f"HTTP {health.status}; status={payload.get('status') if isinstance(payload, dict) else 'invalid JSON'}",
                    evidence={"http": health.status},
                    remediation="Check the service log and database; /healthz "
                                "must return 200 with status ok."))
            elif not fast:
                checks.append(check(
                    "flow.health", "Health endpoint", "warn", "medium",
                    f"Healthy but slow: {latency}.",
                    evidence={"http": health.status, "latency_ms": health.elapsed_ms},
                    remediation="Inspect database/disk latency."))
            else:
                checks.append(check(
                    "flow.health", "Health endpoint", "ok",
                    detail=f"HTTP 200, status ok, {latency}."))

        try:
            shell = client.get("/")
        except (HttpError, ScopeError) as exc:
            checks.append(check("flow.shell", "SPA shell", "fail", "high",
                                sanitize(exc)))
            shell = None
        if shell is not None:
            text = shell.text(200_000)
            fast, latency = _latency(shell.elapsed_ms, limit)
            looks_like_shell = ("appShell" in text
                                or "HAXNO Research Hub" in text)
            if shell.status != 200 or not looks_like_shell:
                checks.append(check(
                    "flow.shell", "SPA shell", "fail", "high",
                    f"HTTP {shell.status}; expected HTML shell markers.",
                    evidence={"http": shell.status,
                              "content_type": shell.header("content-type")},
                    remediation="Serve the SPA index with HTTP 200."))
            elif not fast:
                checks.append(check(
                    "flow.shell", "SPA shell", "warn", "medium",
                    f"Shell served but slow: {latency}.",
                    evidence={"latency_ms": shell.elapsed_ms},
                    remediation="Cache static assets and inspect server load."))
            else:
                checks.append(check("flow.shell", "SPA shell", "ok",
                                    detail=f"HTTP 200; {latency}."))

        for name, path, kind in (
                ("flow.static_app", "/static/app.js", "javascript"),
                ("flow.static_css", "/static/style.css", "css")):
            try:
                asset = client.get(path)
            except (HttpError, ScopeError) as exc:
                checks.append(check(name, f"Static {kind}", "fail", "medium",
                                    sanitize(exc)))
                continue
            if asset.status != 200 or len(asset.body) < 1000:
                checks.append(check(
                    name, f"Static {kind}", "fail", "medium",
                    f"HTTP {asset.status}; {len(asset.body)} bytes.",
                    remediation="Verify the static mount and asset build."))
            else:
                checks.append(check(
                    name, f"Static {kind}", "ok",
                    detail=f"HTTP 200; {len(asset.body)} bytes; "
                           f"{asset.elapsed_ms} ms."))

        try:
            state = client.get("/api/auth/state")
        except (HttpError, ScopeError) as exc:
            checks.append(check("flow.auth_state", "Public auth state",
                                "fail", "high", sanitize(exc)))
            state = None
        if state is not None:
            payload = _json_or_none(state)
            if state.status != 200 or not isinstance(payload, dict):
                checks.append(check(
                    "flow.auth_state", "Public auth state", "fail", "high",
                    f"HTTP {state.status}; expected a JSON object."))
            elif payload.get("setup_required"):
                checks.append(check(
                    "flow.auth_state", "Public auth state", "fail", "critical",
                    "First-run setup is still open; anyone who reaches the app "
                    "could claim the administrator account.",
                    evidence={"setup_required": True},
                    remediation="Create the administrator account, then keep the "
                                "setup endpoint unavailable."))
            else:
                checks.append(check(
                    "flow.auth_state", "Public auth state", "ok",
                    detail=f"setup_required=false; authenticated="
                           f"{payload.get('authenticated')}."))

        # ---- authenticated journey ----
        checks.extend(self._authenticated(config, client, limit))
        return AgentResult(agent=self.name, started_at=started,
                           finished_at=now_iso(), checks=checks)

    def _authenticated(self, config, client, limit: int) -> list:
        keys = ("flow.login", "flow.session", "flow.summary", "flow.papers",
                "flow.sentinel", "flow.logout")
        if not config.monitor_configured:
            return [check(key, "Authenticated journey", "skip",
                          detail="RH_OPS_MONITOR_USER/PASSWORD are not configured.")
                    for key in keys]

        try:
            login = client.post_json("/api/auth/login", {
                "username": config.monitor_user,
                "password": config.monitor_password,
            })
        except HttpError as exc:
            return [check("flow.login", "Monitor login", "fail", "high",
                          sanitize(exc),
                          remediation="Verify the monitor account and service.")
                    ] + [check(key, "Authenticated journey", "skip",
                               detail="Monitor login failed.")
                         for key in keys[1:]]

        if login.status != 200:
            severity = "medium" if login.status == 429 else "high"
            return [check("flow.login", "Monitor login", "fail", severity,
                          f"HTTP {login.status}.",
                          remediation="Create a researcher monitor account; never "
                                      "use the administrator for monitoring.")
                    ] + [check(key, "Authenticated journey", "skip",
                               detail="Monitor login failed.")
                         for key in keys[1:]]

        fast, latency = _latency(login.elapsed_ms, limit)
        checks = [check("flow.login", "Monitor login", "ok",
                        detail=f"HTTP 200; {latency}.")
                  if fast else check("flow.login", "Monitor login", "warn",
                                     "medium", f"Login slow: {latency}.")]

        try:
            me = client.get("/api/auth/me")
            payload = _json_or_none(me)
            if (me.status != 200 or not isinstance(payload, dict)
                    or payload.get("username") != config.monitor_user):
                checks.append(check(
                    "flow.session", "Authenticated session", "fail", "high",
                    f"/api/auth/me returned HTTP {me.status} or a different user.",
                    remediation="Check the session cookie and monitor account."))
            else:
                checks.append(check("flow.session", "Authenticated session", "ok",
                                    detail=f"Signed in as the monitor account; "
                                           f"{me.elapsed_ms} ms."))
        except HttpError as exc:
            checks.append(check("flow.session", "Authenticated session", "fail",
                                "high", sanitize(exc)))

        try:
            summary = client.get("/api/summary")
            payload = _json_or_none(summary)
            if (summary.status != 200 or not isinstance(payload, dict)
                    or "total_papers" not in payload):
                checks.append(check(
                    "flow.summary", "Workspace summary", "fail", "high",
                    f"HTTP {summary.status}; missing total_papers.",
                    remediation="Check the summary query and session scoping."))
            else:
                fast, latency = _latency(summary.elapsed_ms, limit)
                checks.append(check(
                    "flow.summary", "Workspace summary",
                    "ok" if fast else "warn",
                    "info" if fast else "medium",
                    f"HTTP 200; total_papers present; {latency}."))
        except HttpError as exc:
            checks.append(check("flow.summary", "Workspace summary", "fail",
                                "high", sanitize(exc)))

        try:
            papers = client.get("/api/papers")
            payload = _json_or_none(papers)
            if papers.status != 200 or not isinstance(payload, list):
                checks.append(check(
                    "flow.papers", "Paper list", "fail", "high",
                    f"HTTP {papers.status}; expected a JSON list.",
                    remediation="Check the papers endpoint and session scoping."))
            else:
                fast, latency = _latency(papers.elapsed_ms, limit)
                checks.append(check(
                    "flow.papers", "Paper list",
                    "ok" if fast else "warn",
                    "info" if fast else "medium",
                    f"HTTP 200; {len(payload)} records returned; {latency}."))
        except HttpError as exc:
            checks.append(check("flow.papers", "Paper list", "fail", "high",
                                sanitize(exc)))

        try:
            sentinel = client.get("/api/sentinel/status")
            payload = _json_or_none(sentinel)
            if (sentinel.status != 200 or not isinstance(payload, dict)
                    or "watchdog_configured" not in payload):
                checks.append(check(
                    "flow.sentinel", "Watchdog status", "fail", "medium",
                    f"HTTP {sentinel.status}; unexpected payload.",
                    remediation="Check the read-only sentinel status route."))
            else:
                checks.append(check(
                    "flow.sentinel", "Watchdog status", "ok",
                    detail=f"HTTP 200; watchdog_configured="
                           f"{payload.get('watchdog_configured')}."))
        except HttpError as exc:
            checks.append(check("flow.sentinel", "Watchdog status", "fail",
                                "medium", sanitize(exc)))

        csrf = client.csrf_token
        if not csrf:
            checks.append(check(
                "flow.logout", "CSRF-protected logout", "fail", "high",
                "The rh_csrf cookie was not issued.",
                remediation="Issue the double-submit CSRF cookie."))
            return checks
        try:
            logout = client.post_json("/api/auth/logout", {},
                                      headers={"X-CSRF-Token": csrf})
            after = client.get("/api/auth/me")
            if logout.status != 200:
                checks.append(check(
                    "flow.logout", "CSRF-protected logout", "fail", "high",
                    f"Logout returned HTTP {logout.status}.",
                    remediation="Accept the matching double-submit token."))
            elif after.status != 401:
                checks.append(check(
                    "flow.logout", "CSRF-protected logout", "fail", "high",
                    f"Session still active after logout (HTTP {after.status}).",
                    remediation="Revoke the session on logout."))
            else:
                checks.append(check(
                    "flow.logout", "CSRF-protected logout", "ok",
                    detail="Logout accepted and the session is revoked."))
        except HttpError as exc:
            checks.append(check("flow.logout", "CSRF-protected logout", "fail",
                                "high", sanitize(exc)))
        return checks
