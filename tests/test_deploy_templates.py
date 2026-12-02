"""Deployment templates must stay honest, loopback-only and secret-free."""

from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DEPLOY = ROOT / "deploy"


def _read(relative: str) -> str:
    return (DEPLOY / relative).read_text(encoding="utf-8")


def _active_env(text: str):
    for raw in text.splitlines():
        line = raw.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        yield key.strip(), value.strip()


def test_required_templates_exist():
    for relative in (
        "Caddyfile",
        "README.md",
        "backup.py",
        "caddy.env.example",
        "haxno.env.example",
        "systemd/haxno-research-hub.service",
        "systemd/haxno-sentinel.service",
        "systemd/haxno-sentinel.timer",
        "systemd/haxno-backup.service",
        "systemd/haxno-backup.timer",
        "systemd/haxno-ops.service",
        "systemd/caddy-haxno.conf",
        "sudoers.haxno-sentinel.example",
    ):
        assert (DEPLOY / relative).is_file(), relative


def test_caddy_uses_a_placeholder_and_loopback_upstream():
    text = _read("Caddyfile")
    assert "{$RH_DOMAIN}" in text
    assert "reverse_proxy 127.0.0.1:8001" in text
    assert "0.0.0.0" not in text
    assert "tls internal" not in text
    assert "Strict-Transport-Security" in text


def test_app_unit_is_unprivileged_and_loopback_only():
    text = _read("systemd/haxno-research-hub.service")
    assert "User=haxno" in text
    assert "Group=haxno" in text
    assert "User=root" not in text
    assert "--host 127.0.0.1" in text
    assert "--port 8001" in text
    assert "EnvironmentFile=/opt/haxno-research-hub/.env" in text
    assert "NoNewPrivileges=true" in text
    assert "ProtectSystem=strict" in text
    assert "ReadWritePaths=/opt/haxno-research-hub/data " \
           "/opt/haxno-research-hub/logs" in text


def test_sentinel_and_backup_timers_are_installed_by_template():
    sentinel = _read("systemd/haxno-sentinel.timer")
    assert "OnUnitActiveSec=5min" in sentinel
    assert "Persistent=true" in sentinel

    backup = _read("systemd/haxno-backup.timer")
    assert "OnCalendar=*-*-* 02:30:00 UTC" in backup
    assert "Persistent=true" in backup

    service = _read("systemd/haxno-backup.service")
    assert "deploy/backup.py backup --keep 14" in service
    assert "NoNewPrivileges=true" in service


def test_sentinel_restart_is_opt_in_and_narrow():
    service = _read("systemd/haxno-sentinel.service")
    env = _read("haxno.env.example")
    sudoers = _read("sudoers.haxno-sentinel.example")

    assert not any(line.strip().startswith("RH_RESTART_CMD=")
                   for line in service.splitlines())
    active = dict(_active_env(env))
    assert "RH_RESTART_CMD" not in active
    assert "/usr/bin/systemctl restart haxno-research-hub.service" in sudoers
    assert "NOPASSWD" in sudoers


def test_env_template_has_no_secret_values_and_uses_real_names():
    env = _read("haxno.env.example")
    active = dict(_active_env(env))

    assert active["RH_TRUST_PROXY"] == "1"
    assert active["ALLOW_PAID_PROVIDERS"] == "false"
    assert active["OPENALEX_API_KEY"] == ""
    assert active["GEMINI_API_KEY"] == ""
    assert active["GROQ_API_KEY"] == ""
    assert active["OPENROUTER_API_KEY"] == ""
    assert active["RH_HEALTH_URL"] == "http://127.0.0.1:8001/healthz"
    assert active["RH_SENTINEL_DB"] == "data/sentinel.db"
    assert "DATABASE_URL" not in active
    assert "RH_OPS_MONITOR_PASSWORD" not in active


def test_caddy_env_uses_placeholders_only():
    env = _read("caddy.env.example")
    active = dict(_active_env(env))
    assert active["RH_DOMAIN"] == "<your-domain>"
    assert active["RH_ACME_EMAIL"] == "<admin-email>"
    assert "http://" not in env
    assert "https://" not in env


def test_runbook_states_that_nothing_was_deployed():
    text = " ".join(_read("README.md").split())
    assert "templates only, not executed" in text
    assert "Phase 9a is **not complete**" in text
    assert "Do not announce a public URL" in text
