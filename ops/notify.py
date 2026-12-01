"""Notification adapters  -  local log by default, free external channels opt-in.

No provider is contacted unless the operator selects it and supplies the
required environment values.  Every attempt is also appended to a local JSONL
notification log, so a failed external send never loses the alert.  Message
text contains check names, counts and remediation guidance only  -  never
passwords, tokens, cookies, manuscript text or user records.
"""
from __future__ import annotations

import json
import urllib.error
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

from ops.config import NotificationSettings
from ops.models import SEVERITY_ORDER

PRIORITY = {"critical": 5, "high": 4, "medium": 3, "low": 2, "info": 1}
TAGS = {"critical": "rotating_light", "high": "warning",
        "medium": "mag", "low": "information_source", "info": "white_check_mark"}


class Notifier:
    def __init__(self, settings: NotificationSettings, log_path: Path):
        self.settings = settings
        self.log_path = Path(log_path).with_name("ops_notifications.log")

    @property
    def channel(self) -> str:
        return self.settings.channel

    def _append_log(self, title: str, message: str, severity: str,
                    incident_id: int | None, kind: str, status: str,
                    channel: str, detail: str = "") -> None:
        self.log_path.parent.mkdir(parents=True, exist_ok=True)
        record = {
            "at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
            "kind": kind,
            "severity": severity,
            "incident_id": incident_id,
            "channel": channel,
            "status": status,
            "title": title[:300],
            "message": message[:4000],
            "detail": detail[:500],
        }
        with self.log_path.open("a", encoding="utf-8") as handle:
            handle.write(json.dumps(record, ensure_ascii=False) + "\n")

    def send(self, title: str, message: str, severity: str,
             incident_id: int | None = None, kind: str = "incident",
             force: bool = False) -> dict:
        if severity not in SEVERITY_ORDER:
            severity = "info"
        if not force and SEVERITY_ORDER[severity] < SEVERITY_ORDER[
                self.settings.min_severity]:
            return {
                "channel": self.channel,
                "status": "skipped",
                "detail": f"below notification threshold "
                          f"({self.settings.min_severity})",
            }
        channel = self.channel
        if channel == "log":
            self._append_log(title, message, severity, incident_id, kind,
                             "logged", "log")
            return {"channel": "log", "status": "logged",
                    "detail": str(self.log_path.name)}

        try:
            if channel == "ntfy":
                self._send_ntfy(title, message, severity)
            elif channel == "telegram":
                self._send_telegram(title, message)
            elif channel == "webhook":
                self._send_webhook(title, message, severity, incident_id, kind)
            else:
                raise ValueError(f"unknown channel: {channel}")
        except (urllib.error.HTTPError, urllib.error.URLError,
                TimeoutError, OSError, ValueError) as exc:
            detail = (f"external send failed: {type(exc).__name__}"
                      + (f" HTTP {exc.code}" if isinstance(
                          exc, urllib.error.HTTPError) else ""))
            self._append_log(title, message, severity, incident_id, kind,
                             "failed", channel, detail)
            return {"channel": channel, "status": "failed",
                    "detail": f"{detail}; alert kept in the local log"}

        self._append_log(title, message, severity, incident_id, kind,
                         "sent", channel)
        return {"channel": channel, "status": "sent",
                "detail": f"sent via {channel}"}

    def _send_ntfy(self, title: str, message: str, severity: str) -> None:
        topic = self.settings.ntfy_topic
        if not topic:
            raise ValueError("ntfy topic is not configured")
        ascii_title = title.encode("ascii", errors="replace").decode("ascii")
        request = urllib.request.Request(
            f"https://ntfy.sh/{topic}",
            data=message.encode("utf-8"),
            headers={
                "Title": ascii_title[:120],
                "Priority": str(PRIORITY.get(severity, 3)),
                "Tags": TAGS.get(severity, "information_source"),
                "Content-Type": "text/plain; charset=utf-8",
                "User-Agent": "HAXNO-OpsDesk/0.1",
            },
            method="POST",
        )
        with urllib.request.urlopen(request, timeout=10) as response:
            response.read(1024)

    def _send_telegram(self, title: str, message: str) -> None:
        token = self.settings.telegram_bot_token
        chat_id = self.settings.telegram_chat_id
        if not token or not chat_id:
            raise ValueError("telegram is not configured")
        body = json.dumps({
            "chat_id": chat_id,
            "text": f"{title}\n\n{message}",
            "disable_web_page_preview": True,
        }).encode("utf-8")
        request = urllib.request.Request(
            f"https://api.telegram.org/bot{token}/sendMessage",
            data=body,
            headers={"Content-Type": "application/json",
                     "User-Agent": "HAXNO-OpsDesk/0.1"},
            method="POST",
        )
        with urllib.request.urlopen(request, timeout=10) as response:
            payload = json.loads(response.read(4096).decode("utf-8"))
        if not payload.get("ok"):
            raise ValueError("telegram rejected the message")

    def _send_webhook(self, title: str, message: str, severity: str,
                      incident_id: int | None, kind: str) -> None:
        url = self.settings.webhook_url
        if not url:
            raise ValueError("webhook URL is not configured")
        body = json.dumps({
            "source": "haxno-ops",
            "kind": kind,
            "severity": severity,
            "incident_id": incident_id,
            "title": title,
            "message": message,
        }).encode("utf-8")
        request = urllib.request.Request(
            url, data=body,
            headers={"Content-Type": "application/json",
                     "User-Agent": "HAXNO-OpsDesk/0.1"},
            method="POST")
        with urllib.request.urlopen(request, timeout=10) as response:
            response.read(1024)

    def send_test(self, confirm: bool = False) -> dict:
        if self.channel != "log" and not confirm:
            return {
                "channel": self.channel,
                "status": "dry-run",
                "detail": "external test not sent; pass --confirm to send it",
            }
        return self.send(
            "HAXNO Ops Desk test",
            "This is a test notification from the HAXNO Ops Desk. "
            "No research data is included.",
            "info", kind="test", force=True)
