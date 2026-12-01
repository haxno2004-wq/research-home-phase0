"""Configuration loading and validation for the Ops Desk.

Secrets are read from the environment (or the git-ignored ``.env`` loaded by
``core.config``); they are never stored in JSON, reports or logs.  The default
target is the local Research Hub on loopback, and the default notification
channel is a local append-only log file, so nothing leaves the machine until an
operator explicitly configures an external channel.
"""
from __future__ import annotations

import json
import os
import re
from dataclasses import dataclass, field
from pathlib import Path
from urllib.parse import urlsplit

from core.config import DATA_DIR, LOGS_DIR, ROOT, load_env
from ops.models import SEVERITY_ORDER

load_env()

DEFAULT_CONFIG_PATH = ROOT / "ops" / "config.json"
DEFAULT_AGENTS = {
    "sentinel": 300,
    "flow": 300,
    "security": 3600,
    "data_guard": 900,
}
NTFY_TOPIC_RE = re.compile(r"^[A-Za-z0-9_-]{1,64}$")
TELEGRAM_TOKEN_RE = re.compile(r"^[0-9]+:[A-Za-z0-9_-]+$")
TELEGRAM_CHAT_RE = re.compile(r"^-?[0-9]+$")


class ConfigError(ValueError):
    """Raised for an unsafe or incomplete Ops Desk configuration."""


@dataclass(frozen=True)
class TargetConfig:
    name: str
    base_url: str
    allowed_hosts: tuple[str, ...]
    timeout_seconds: float = 10.0

    @property
    def origin(self) -> tuple[str, str, int]:
        parts = urlsplit(self.base_url)
        port = parts.port or (443 if parts.scheme == "https" else 80)
        return parts.scheme, (parts.hostname or "").lower(), port

    @property
    def health_url(self) -> str:
        return self.base_url.rstrip("/") + "/healthz"

    @property
    def is_https(self) -> bool:
        return urlsplit(self.base_url).scheme == "https"

    @property
    def host(self) -> str:
        return (urlsplit(self.base_url).hostname or "").lower()


@dataclass(frozen=True)
class AgentSettings:
    enabled: bool = True
    interval_seconds: int = 300


@dataclass(frozen=True)
class Thresholds:
    latency_ms: int = 1500
    disk_free_mb: int = 500
    backup_max_age_hours: float = 48.0
    tls_warn_days: int = 21
    log_error_threshold: int = 3
    resolve_after_ok: int = 2


@dataclass(frozen=True)
class NotificationSettings:
    channel: str = "log"
    min_severity: str = "high"
    renotify_hours: int = 6
    digest_hour_utc: int = 9
    ntfy_topic: str = ""
    telegram_bot_token: str = field(default="", repr=False)
    telegram_chat_id: str = field(default="", repr=False)
    webhook_url: str = field(default="", repr=False)


@dataclass(frozen=True)
class AISettings:
    enabled: bool = False
    max_per_hour: int = 4


@dataclass(frozen=True)
class OpsConfig:
    target: TargetConfig
    agents: dict[str, AgentSettings]
    thresholds: Thresholds
    notifications: NotificationSettings
    ai: AISettings
    db_path: Path
    report_dir: Path
    log_path: Path
    research_db: Path
    sentinel_db: Path
    backup_dir: Path
    app_log: Path
    allow_restart: bool = False
    restart_cmd: tuple[str, ...] = ()
    monitor_user: str = ""
    monitor_password: str = field(default="", repr=False)

    @property
    def monitor_configured(self) -> bool:
        return bool(self.monitor_user and self.monitor_password)

    def public_dict(self) -> dict:
        return {
            "target": self.target.name,
            "base_url": self.target.base_url,
            "allowed_hosts": list(self.target.allowed_hosts),
            "agents": {name: {"enabled": s.enabled,
                              "interval_seconds": s.interval_seconds}
                       for name, s in self.agents.items()},
            "thresholds": {
                "latency_ms": self.thresholds.latency_ms,
                "disk_free_mb": self.thresholds.disk_free_mb,
                "backup_max_age_hours": self.thresholds.backup_max_age_hours,
                "tls_warn_days": self.thresholds.tls_warn_days,
                "log_error_threshold": self.thresholds.log_error_threshold,
                "resolve_after_ok": self.thresholds.resolve_after_ok,
            },
            "notifications": {
                "channel": self.notifications.channel,
                "min_severity": self.notifications.min_severity,
                "renotify_hours": self.notifications.renotify_hours,
                "digest_hour_utc": self.notifications.digest_hour_utc,
                "ntfy_configured": bool(self.notifications.ntfy_topic),
                "telegram_configured": bool(
                    self.notifications.telegram_bot_token
                    and self.notifications.telegram_chat_id),
                "webhook_configured": bool(self.notifications.webhook_url),
            },
            "ai_triage": {"enabled": self.ai.enabled,
                          "max_per_hour": self.ai.max_per_hour},
            "monitor_account_configured": self.monitor_configured,
            "allow_restart": self.allow_restart,
            "restart_configured": bool(self.restart_cmd),
            "paths": {
                "ops_db": self.db_path.name,
                "report_dir": self.report_dir.name,
                "log": self.log_path.name,
                "research_db": self.research_db.name,
                "sentinel_db": self.sentinel_db.name,
                "backup_dir": self.backup_dir.name,
                "app_log": self.app_log.name,
            },
        }


def _env(name: str, default: str = "") -> str:
    return os.environ.get(name, default).strip()


def _env_bool(name: str, default: bool) -> bool:
    raw = _env(name)
    if not raw:
        return default
    return raw.lower() in ("1", "true", "yes", "on")


def _env_int(name: str, default: int) -> int:
    raw = _env(name)
    if not raw:
        return default
    try:
        return int(raw)
    except ValueError as exc:
        raise ConfigError(f"{name} must be an integer") from exc


def _path(value, default: Path) -> Path:
    if value is None or value == "":
        return default
    path = Path(str(value)).expanduser()
    if not path.is_absolute():
        path = ROOT / path
    return path


def _load_json(path: Path | None) -> dict:
    target = path or DEFAULT_CONFIG_PATH
    if not target.exists():
        return {}
    try:
        data = json.loads(target.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        raise ConfigError(f"cannot read config {target.name}: {exc}") from exc
    if not isinstance(data, dict):
        raise ConfigError("config root must be a JSON object")
    return data


def _section(data: dict, name: str) -> dict:
    value = data.get(name, {})
    if not isinstance(value, dict):
        raise ConfigError(f"config section '{name}' must be an object")
    return value


def _target(data: dict) -> TargetConfig:
    section = _section(data, "target")
    base_url = _env("RH_OPS_BASE_URL") or str(
        section.get("base_url") or "http://127.0.0.1:8001")
    base_url = base_url.strip().rstrip("/")
    parts = urlsplit(base_url)
    if parts.scheme not in ("http", "https"):
        raise ConfigError("target base_url must start with http:// or https://")
    if parts.username or parts.password:
        raise ConfigError("target base_url must not contain credentials")
    if not parts.hostname:
        raise ConfigError("target base_url needs a hostname")
    try:
        parts.port
    except ValueError as exc:
        raise ConfigError("target base_url has an invalid port") from exc
    if parts.path not in ("", "/"):
        raise ConfigError("target base_url must be an origin without a path")
    if parts.query or parts.fragment:
        raise ConfigError("target base_url must not contain a query or fragment")
    host = parts.hostname.lower()
    raw_hosts = _env("RH_OPS_ALLOWED_HOSTS")
    if raw_hosts:
        allowed = [h.strip().lower().strip("[]") for h in raw_hosts.split(",")
                   if h.strip()]
    else:
        allowed = [str(h).strip().lower().strip("[]")
                   for h in section.get("allowed_hosts", []) if str(h).strip()]
    if not allowed:
        allowed = [host]
    if host not in allowed:
        raise ConfigError(
            f"target host '{host}' is not in allowed_hosts; refusing to monitor it")
    try:
        timeout = float(section.get("timeout_seconds", 10))
    except (TypeError, ValueError) as exc:
        raise ConfigError("target.timeout_seconds must be a number") from exc
    if not 1 <= timeout <= 60:
        raise ConfigError("target.timeout_seconds must be between 1 and 60")
    name = _env("RH_OPS_TARGET_NAME") or str(
        section.get("name") or "research-hub-local")
    if not re.fullmatch(r"[A-Za-z0-9_.-]{1,64}", name):
        raise ConfigError("target.name must be 1-64 letters, digits, ._-")
    return TargetConfig(name=name, base_url=base_url,
                        allowed_hosts=tuple(allowed),
                        timeout_seconds=timeout)


def _agents(data: dict) -> dict[str, AgentSettings]:
    section = _section(data, "agents")
    result: dict[str, AgentSettings] = {}
    for name, default_interval in DEFAULT_AGENTS.items():
        raw = section.get(name, {})
        if isinstance(raw, bool):
            raw = {"enabled": raw}
        if not isinstance(raw, dict):
            raise ConfigError(f"agents.{name} must be an object or boolean")
        enabled = bool(raw.get("enabled", True))
        try:
            interval = int(raw.get("interval_seconds", default_interval))
        except (TypeError, ValueError) as exc:
            raise ConfigError(
                f"agents.{name}.interval_seconds must be an integer") from exc
        if not 30 <= interval <= 86400:
            raise ConfigError(
                f"agents.{name}.interval_seconds must be 30-86400 seconds")
        result[name] = AgentSettings(enabled=enabled, interval_seconds=interval)
    return result


def _thresholds(data: dict) -> Thresholds:
    section = _section(data, "thresholds")

    def number(key: str, default, cast, low, high):
        try:
            value = cast(section.get(key, default))
        except (TypeError, ValueError) as exc:
            raise ConfigError(f"thresholds.{key} is invalid") from exc
        if not low <= value <= high:
            raise ConfigError(f"thresholds.{key} must be between {low} and {high}")
        return value

    return Thresholds(
        latency_ms=number("latency_ms", 1500, int, 100, 60000),
        disk_free_mb=number("disk_free_mb", 500, int, 50, 1000000),
        backup_max_age_hours=number("backup_max_age_hours", 48.0, float,
                                    1, 720),
        tls_warn_days=number("tls_warn_days", 21, int, 1, 180),
        log_error_threshold=number("log_error_threshold", 3, int, 1, 1000),
        resolve_after_ok=number("resolve_after_ok", 2, int, 1, 20),
    )


def _notifications(data: dict) -> NotificationSettings:
    section = _section(data, "notifications")
    channel = (_env("RH_OPS_NOTIFY") or str(section.get("channel") or "log")).lower()
    if channel not in ("log", "ntfy", "telegram", "webhook"):
        raise ConfigError("notifications.channel must be log, ntfy, telegram or webhook")
    min_severity = (_env("RH_OPS_MIN_SEVERITY")
                    or str(section.get("min_severity") or "high")).lower()
    if min_severity not in SEVERITY_ORDER:
        raise ConfigError("notifications.min_severity is invalid")
    try:
        renotify = int(section.get("renotify_hours", 6))
        digest_hour = int(section.get("digest_hour_utc", 9))
    except (TypeError, ValueError) as exc:
        raise ConfigError("notification hours must be integers") from exc
    if not 1 <= renotify <= 168:
        raise ConfigError("notifications.renotify_hours must be 1-168")
    if not -1 <= digest_hour <= 23:
        raise ConfigError("notifications.digest_hour_utc must be -1 (off) to 23")

    # Secrets are environment-only.  A config file may be committed or shared;
    # it must never contain a topic name, bot token, chat id or webhook URL.
    ntfy_topic = _env("RH_OPS_NTFY_TOPIC")
    telegram_token = _env("RH_OPS_TELEGRAM_BOT_TOKEN")
    telegram_chat = _env("RH_OPS_TELEGRAM_CHAT_ID")
    webhook_url = _env("RH_OPS_WEBHOOK_URL")

    if channel == "ntfy":
        if not NTFY_TOPIC_RE.fullmatch(ntfy_topic):
            raise ConfigError(
                "notifications.channel=ntfy needs RH_OPS_NTFY_TOPIC "
                "(1-64 letters, digits, _ or -)")
    elif channel == "telegram":
        if not TELEGRAM_TOKEN_RE.fullmatch(telegram_token):
            raise ConfigError(
                "notifications.channel=telegram needs a valid "
                "RH_OPS_TELEGRAM_BOT_TOKEN")
        if not TELEGRAM_CHAT_RE.fullmatch(telegram_chat):
            raise ConfigError(
                "notifications.channel=telegram needs RH_OPS_TELEGRAM_CHAT_ID")
    elif channel == "webhook":
        parts = urlsplit(webhook_url)
        if parts.scheme not in ("https", "http") or not parts.hostname:
            raise ConfigError(
                "notifications.channel=webhook needs RH_OPS_WEBHOOK_URL")
        if parts.username or parts.password:
            raise ConfigError("webhook URL must not contain credentials")
        if parts.scheme == "http" and parts.hostname not in (
                "127.0.0.1", "localhost", "::1"):
            raise ConfigError("webhook URL must use HTTPS unless it is loopback")

    return NotificationSettings(
        channel=channel, min_severity=min_severity,
        renotify_hours=renotify, digest_hour_utc=digest_hour,
        ntfy_topic=ntfy_topic, telegram_bot_token=telegram_token,
        telegram_chat_id=telegram_chat, webhook_url=webhook_url,
    )


def _ai(data: dict) -> AISettings:
    section = _section(data, "ai_triage")
    enabled = _env_bool("RH_OPS_AI_TRIAGE", bool(section.get("enabled", False)))
    try:
        max_per_hour = int(section.get("max_per_hour", 4))
    except (TypeError, ValueError) as exc:
        raise ConfigError("ai_triage.max_per_hour must be an integer") from exc
    if not 0 <= max_per_hour <= 60:
        raise ConfigError("ai_triage.max_per_hour must be 0-60")
    return AISettings(enabled=enabled, max_per_hour=max_per_hour)


def load_config(path: str | Path | None = None) -> OpsConfig:
    if path is not None and not Path(path).exists():
        raise ConfigError(f"config file not found: {Path(path).name}")
    data = _load_json(Path(path) if path else DEFAULT_CONFIG_PATH)
    target = _target(data)
    agents = _agents(data)
    thresholds = _thresholds(data)
    notifications = _notifications(data)
    ai = _ai(data)

    monitor_user = _env("RH_OPS_MONITOR_USER")
    monitor_password = _env("RH_OPS_MONITOR_PASSWORD")
    if bool(monitor_user) != bool(monitor_password):
        raise ConfigError(
            "set both RH_OPS_MONITOR_USER and RH_OPS_MONITOR_PASSWORD, or neither")

    allow_restart = _env_bool("RH_OPS_ALLOW_RESTART", False)
    restart_cmd: tuple[str, ...] = ()
    raw_restart = _env("RH_RESTART_CMD")
    if allow_restart:
        if not raw_restart:
            raise ConfigError(
                "RH_OPS_ALLOW_RESTART=1 requires RH_RESTART_CMD (JSON array)")
        from research_hub.sentinel import parse_restart_command
        try:
            parsed = parse_restart_command(raw_restart)
        except (ValueError, json.JSONDecodeError) as exc:
            raise ConfigError(f"RH_RESTART_CMD is invalid: {exc}") from exc
        if not parsed:
            raise ConfigError("RH_RESTART_CMD is empty")
        restart_cmd = tuple(parsed)

    return OpsConfig(
        target=target,
        agents=agents,
        thresholds=thresholds,
        notifications=notifications,
        ai=ai,
        db_path=_path(_env("RH_OPS_DB"), DATA_DIR / "ops.db"),
        report_dir=_path(_env("RH_OPS_REPORT_DIR"), DATA_DIR / "ops"),
        log_path=_path(_env("RH_OPS_LOG"), LOGS_DIR / "ops.log"),
        research_db=_path(_env("RH_RESEARCH_DB"), DATA_DIR / "research_hub.db"),
        sentinel_db=_path(_env("RH_SENTINEL_DB"), DATA_DIR / "sentinel.db"),
        backup_dir=_path(_env("RH_BACKUP_DIR"), DATA_DIR / "backups"),
        app_log=_path(_env("RH_APP_LOG"), LOGS_DIR / "research_hub.log"),
        allow_restart=allow_restart,
        restart_cmd=restart_cmd,
        monitor_user=monitor_user,
        monitor_password=monitor_password,
    )
