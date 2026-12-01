"""Command-line interface for the HAXNO Ops Desk.

Examples (from the project root, inside the venv):

    python -m ops check                 # run agents that are due
    python -m ops check --force         # run every enabled agent now
    python -m ops check --agent security --json
    python -m ops loop                  # long-running scheduler
    python -m ops status
    python -m ops incidents --status active
    python -m ops ack 4 --note "looking into it"
    python -m ops resolve 4 --note "restarted the service"
    python -m ops report
    python -m ops notify-test
    python -m ops config --json

Exit codes: 0 healthy/idle/locked, 1 warning or critical, 2 error or invalid
configuration.  Nothing here edits code, schema or research data.
"""
from __future__ import annotations

import argparse
import json
import sqlite3
import sys
from pathlib import Path

from ops import __version__
from ops.config import ConfigError, OpsConfig, load_config
from ops.models import sanitize
from ops.notify import Notifier
from ops.report import write_report
from ops.runner import AGENT_ORDER, Runner
from ops.store import OpsStore

INCIDENT_FILTERS = ("active", "open", "acknowledged", "resolved", "all")


def _print_json(value) -> None:
    # ASCII escapes keep --json machine-readable even in a Windows console
    # whose active code page cannot represent the detail text.
    print(json.dumps(value, indent=2, ensure_ascii=True, default=str))


def _load(args) -> OpsConfig:
    return load_config(args.config)


def _store(config: OpsConfig) -> OpsStore:
    store = OpsStore(config.db_path)
    store.init()
    return store


def _check_exit_code(status: str) -> int:
    if status == "error":
        return 2
    if status in ("warn", "critical"):
        return 1
    return 0


def _cmd_check(args, config: OpsConfig) -> int:
    result = Runner(config).run_once(
        force=args.force, only=args.agent, trigger="cli")
    if args.json:
        _print_json(result)
        return _check_exit_code(result.get("status", "error"))

    status = result.get("status", "error")
    if status == "locked":
        print("Ops Desk: another run is already active; nothing to do.")
        return 0
    if status == "idle":
        print("Ops Desk: no agent is due; use --force to run one now.")
        return 0
    if status == "error":
        print(f"Ops Desk: ERROR - {result.get('detail', 'run failed')}")
        return 2

    print(f"Ops Desk: {status.upper()} (run {result.get('run_id')})")
    for agent in result.get("agents", []):
        problems = sum(1 for check in agent.get("checks", [])
                       if check.get("status") in ("warn", "fail"))
        error = agent.get("error") or ""
        suffix = f" | {problems} problem(s)" if problems else ""
        if error:
            suffix += f" | error: {error[:160]}"
        print(f"  {agent['agent']:<11} {agent['status']:<8} "
              f"{len(agent.get('checks', [])):>2} checks{suffix}")

    decisions = result.get("decisions", {})
    print(f"  incidents    opened={decisions.get('opened', 0)} "
          f"updated={decisions.get('updated', 0)} "
          f"resolved={decisions.get('resolved', 0)} "
          f"notified={decisions.get('notified', 0)} "
          f"ai={decisions.get('ai_used', 0)}")
    if decisions.get("notification_failed"):
        print(f"  notification failures: {decisions['notification_failed']}")

    seen = set()
    for agent in result.get("agents", []):
        for check in agent.get("checks", []):
            if check.get("status") not in ("warn", "fail"):
                continue
            key = (check.get("key"), check.get("detail"))
            if key in seen:
                continue
            seen.add(key)
            print(f"  [{check.get('severity', '?').upper()}] "
                  f"{check.get('title', check.get('key'))}: "
                  f"{sanitize(check.get('detail', ''), limit=300)}")
    report = result.get("report") or {}
    if report.get("markdown"):
        print(f"  report       {report['markdown']}")
    return _check_exit_code(status)


def _cmd_loop(args, config: OpsConfig) -> int:
    print(f"Ops Desk loop - target {config.target.name} ({config.target.base_url})")
    print("Cadences: " + ", ".join(
        f"{name}={settings.interval_seconds}s"
        for name, settings in config.agents.items() if settings.enabled))
    print(f"Notifications: {config.notifications.channel} "
          f"(min severity {config.notifications.min_severity})")
    print("Press Ctrl+C to stop. Safe actions are limited to Sentinel.")
    return Runner(config).loop(tick_seconds=args.tick)


def _cmd_status(args, config: OpsConfig) -> int:
    if not Path(config.db_path).exists():
        print("No Ops Desk state yet. Run: python -m ops check")
        return 0
    store = _store(config)
    run = store.latest_run()
    agents = store.agent_runs(run["id"]) if run else store.recent_agent_runs(8)
    counts = store.active_counts()
    payload = {
        "target": config.target.name,
        "run": run,
        "agents": agents,
        "active_counts": counts,
        "recent_notifications": store.recent_notifications(8),
    }
    if args.json:
        _print_json(payload)
        return 0
    if run:
        print(f"Last run #{run['id']}: {run['status'].upper()} | "
              f"{run['started_at']} -> {run.get('finished_at') or 'running'}")
        print(f"Summary: {run.get('summary', '')}")
    else:
        print("No run has completed yet.")
    for agent in agents:
        print(f"  {agent.get('agent'):<11} {agent.get('status'):<8} "
              f"{agent.get('checks', 0):>2} checks"
              + (f" | error: {agent['error'][:160]}" if agent.get("error") else ""))
    active = ", ".join(f"{name}={count}"
                       for name, count in counts.items() if count) or "none"
    print(f"Active incidents: {active}")
    return 0


def _cmd_incidents(args, config: OpsConfig) -> int:
    store = _store(config)
    incidents = store.list_incidents(args.status, limit=args.limit)
    if args.json:
        _print_json(incidents)
        return 0
    if not incidents:
        print(f"No incidents ({args.status}).")
        return 0
    for incident in incidents:
        print(f"#{incident['id']:<4} {incident['severity'].upper():<8} "
              f"{incident['status']:<12} {incident['agent']:<11} "
              f"{incident['title']}")
        print(f"      seen {incident['first_seen']} -> {incident['last_seen']} "
              f" |  {incident['occurrences']}x")
        if incident.get("detail"):
            print(f"      {sanitize(incident['detail'], limit=300)}")
        if incident.get("remediation"):
            print(f"      next: {sanitize(incident['remediation'], limit=300)}")
    return 0


def _cmd_set_status(args, config: OpsConfig, status: str) -> int:
    store = _store(config)
    try:
        incident = store.set_incident_status(
            args.id, status, actor="cli", note=args.note or "")
    except KeyError:
        print(f"Incident #{args.id} does not exist.")
        return 2
    print(f"Incident #{incident['id']} is now {incident['status']}: "
          f"{incident['title']}")
    return 0


def _cmd_report(args, config: OpsConfig) -> int:
    store = _store(config)
    result = write_report(store, config)
    print(f"Report written: {Path(config.report_dir) / result['json']}")
    print(f"Report written: {Path(config.report_dir) / result['markdown']}")
    return 0


def _cmd_notify_test(args, config: OpsConfig) -> int:
    notifier = Notifier(config.notifications, config.log_path)
    result = notifier.send_test(confirm=args.confirm)
    print(f"Notification channel: {result.get('channel')}")
    print(f"Status: {result.get('status')}")
    if result.get("detail"):
        print(f"Detail: {result['detail']}")
    return 0 if result.get("status") in ("sent", "logged", "dry-run") else 2


def _cmd_prune(args, config: OpsConfig) -> int:
    store = _store(config)
    print("Pruned operational rows:")
    for table, count in store.prune(days=args.days).items():
        print(f"  {table}: {count}")
    return 0


def _cmd_config(args, config: OpsConfig) -> int:
    payload = config.public_dict()
    if args.json:
        _print_json(payload)
    else:
        print(f"Ops Desk {__version__} - sanitized configuration")
        print(json.dumps(payload, indent=2, ensure_ascii=True))
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="python -m ops",
        description="HAXNO Ops Desk  -  defensive, zero-cost monitoring. "
                    "Only Sentinel may perform safe self-heal actions.")
    parser.add_argument("--config", help="path to ops/config.json")
    parser.add_argument("--version", action="version",
                        version=f"HAXNO Ops Desk {__version__}")
    sub = parser.add_subparsers(dest="command", required=True)

    check = sub.add_parser("check", help="run the agents that are due")
    check.add_argument("--force", action="store_true",
                       help="run every enabled agent now")
    check.add_argument("--due", action="store_true",
                       help="explicit alias for the default due run")
    check.add_argument("--agent", action="append", choices=list(AGENT_ORDER),
                       help="run only this agent (repeatable; forces a run)")
    check.add_argument("--json", action="store_true", help="machine-readable output")
    check.set_defaults(func=_cmd_check)

    loop = sub.add_parser("loop", help="run the scheduler until stopped")
    loop.add_argument("--tick", type=int, default=30,
                      help="seconds between due checks (10-300, default 30)")
    loop.set_defaults(func=_cmd_loop)

    status = sub.add_parser("status", help="show the latest run and agents")
    status.add_argument("--json", action="store_true")
    status.set_defaults(func=_cmd_status)

    incidents = sub.add_parser("incidents", help="list incidents")
    incidents.add_argument("--status", choices=INCIDENT_FILTERS,
                           default="active")
    incidents.add_argument("--limit", type=int, default=50)
    incidents.add_argument("--json", action="store_true")
    incidents.set_defaults(func=_cmd_incidents)

    ack = sub.add_parser("ack", help="acknowledge an incident")
    ack.add_argument("id", type=int)
    ack.add_argument("--note", default="")
    ack.set_defaults(func=lambda args, config: _cmd_set_status(
        args, config, "acknowledged"))

    resolve = sub.add_parser("resolve", help="mark an incident resolved")
    resolve.add_argument("id", type=int)
    resolve.add_argument("--note", default="")
    resolve.set_defaults(func=lambda args, config: _cmd_set_status(
        args, config, "resolved"))

    report = sub.add_parser("report", help="write the latest JSON/Markdown report")
    report.set_defaults(func=_cmd_report)

    notify_test = sub.add_parser(
        "notify-test", help="test the configured notification channel")
    notify_test.add_argument("--confirm", action="store_true",
                             help="actually send to an external channel")
    notify_test.set_defaults(func=_cmd_notify_test)

    prune = sub.add_parser("prune", help="delete old operational rows")
    prune.add_argument("--days", type=int, default=30)
    prune.set_defaults(func=_cmd_prune)

    config_cmd = sub.add_parser("config", help="show the sanitized configuration")
    config_cmd.add_argument("--json", action="store_true")
    config_cmd.set_defaults(func=_cmd_config)
    return parser


def main(argv: list[str] | None = None) -> int:
    # A scheduled task may run with a legacy Windows code page.  Never let an
    # unsupported glyph in a check message crash the monitor.
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(errors="replace")
        except (AttributeError, ValueError):
            pass
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        config = _load(args)
    except ConfigError as exc:
        print(f"Ops Desk configuration error: {exc}", file=sys.stderr)
        return 2
    try:
        return args.func(args, config)
    except ConfigError as exc:
        print(f"Ops Desk configuration error: {exc}", file=sys.stderr)
        return 2
    except (OSError, sqlite3.Error) as exc:
        print(f"Ops Desk storage error: "
              f"{sanitize(exc, config.db_path, config.report_dir, config.log_path)}",
              file=sys.stderr)
        return 2
    except KeyboardInterrupt:
        print("Ops Desk stopped.")
        return 0


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())
