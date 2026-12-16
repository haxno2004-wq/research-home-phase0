#!/usr/bin/env python3
"""Run the real verification commands and record their results.

The Command Center never executes arbitrary commands. Test and build results
appear there only after this script has actually run them and written the
outcome to the ``ops_checks`` ledger.

Usage:
    python scripts/record_check.py                 # all checks
    python scripts/record_check.py --only pytest   # one check

Exit code is 0 only when every selected check passed.
"""

from __future__ import annotations

import argparse
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from research_hub import orchestration  # noqa: E402


def _tail(output: str) -> str:
    lines = [line.strip() for line in (output or "").splitlines() if line.strip()]
    return lines[-1] if lines else ""


def run_check(name: str, command: list[str], display: str, *,
              timeout: int, actor: str, commit: str) -> dict:
    print(f"\n[{name}] {display}")
    started = time.monotonic()
    try:
        proc = subprocess.run(command, cwd=ROOT, capture_output=True, text=True,
                              timeout=timeout, shell=False)
        output = ((proc.stdout or "") + (proc.stderr or "")).strip()
        status = "pass" if proc.returncode == 0 else "fail"
        summary = _tail(output) or ("passed" if status == "pass" else "failed")
        returncode = proc.returncode
    except FileNotFoundError as exc:
        output = str(exc)
        status = "error"
        summary = f"command unavailable: {exc}"
        returncode = None
    except subprocess.TimeoutExpired:
        output = f"timed out after {timeout}s"
        status = "error"
        summary = f"timed out after {timeout}s"
        returncode = None
    duration = int((time.monotonic() - started) * 1000)

    print(f"  {status.upper()} · {summary} · {duration} ms")
    orchestration.record_check(
        name, status, summary, duration_ms=duration, command=display,
        output=output, actor=actor, commit_sha=commit)
    return {"name": name, "status": status, "summary": summary,
            "duration_ms": duration, "returncode": returncode}


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--only", action="append",
                        choices=("pytest", "js", "validate", "compile"),
                        help="run only the named check (repeatable)")
    parser.add_argument("--actor", default="record-check",
                        help="actor recorded in the ops ledger")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    selected = set(args.only or ("pytest", "js", "validate", "compile"))
    commit = orchestration.commit_sha()
    results: list[dict] = []

    if "pytest" in selected:
        results.append(run_check(
            "pytest",
            [sys.executable, "-m", "pytest",
             "tests/test_research_hub.py", "tests/test_command_center.py",
             "tests/test_owner_portal.py", "tests/test_home_shell.py",
             "tests/test_signin_page.py", "-q"],
            "python -m pytest tests/test_research_hub.py "
            "tests/test_command_center.py tests/test_owner_portal.py "
            "tests/test_home_shell.py tests/test_signin_page.py -q",
            timeout=900, actor=args.actor, commit=commit))

    if "js" in selected:
        for name, file_name in (("js-syntax-app", "app.js"),
                                ("js-syntax-command-center", "command-center.js"),
                                ("js-syntax-owner-admin", "owner-admin.js"),
                                ("js-syntax-signin", "signin.js")):
            results.append(run_check(
                name, ["node", "--check", f"research_hub/static/{file_name}"],
                f"node --check research_hub/static/{file_name}",
                timeout=60, actor=args.actor, commit=commit))

    if "validate" in selected:
        results.append(run_check(
            "handoff-validate",
            [sys.executable, "scripts/agent_handoff.py", "validate"],
            "python scripts/agent_handoff.py validate",
            timeout=60, actor=args.actor, commit=commit))

    if "compile" in selected:
        results.append(run_check(
            "py-compile",
            [sys.executable, "-m", "compileall", "-q", "research_hub", "scripts"],
            "python -m compileall -q research_hub scripts",
            timeout=180, actor=args.actor, commit=commit))

    failed = [item for item in results if item["status"] != "pass"]
    print("\n" + "=" * 60)
    print(f"{len(results) - len(failed)} passed · {len(failed)} failed/error")
    for item in results:
        print(f"  {item['status']:<5} {item['name']:<28} {item['summary'][:70]}")
    print("=" * 60)
    return 0 if not failed else 1


if __name__ == "__main__":
    raise SystemExit(main())
