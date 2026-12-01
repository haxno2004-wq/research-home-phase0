"""HANDOFF — the shared channel between Freebuff and opencode.

There is no socket between the two agents; the repository is the channel and
``HANDOFF.md`` is the board. Both agents read it at the start of a turn and write
it at the end with this script, so the round, the pen and the findings cannot
drift apart.

Stdlib only. From the repo root (Git Bash on Windows):

    ./.venv/Scripts/python.exe scripts/handoff.py status --as freebuff
    ./.venv/Scripts/python.exe scripts/handoff.py handover --from opencode \
        --to freebuff --task "review Phase 7 auth" --waiting "owner: VPS host"
    ./.venv/Scripts/python.exe scripts/handoff.py note --from freebuff \
        --text "Suite green at c52e3da."
    ./.venv/Scripts/python.exe scripts/handoff.py finding --from freebuff \
        --where "branding/README.md:112" --text "Header mark not adopted yet"
    ./.venv/Scripts/python.exe scripts/handoff.py resolve --id 2 --from opencode

Exit codes: 0 ok, 1 the pen is held by the other agent, 2 a bad board or command.
"""

from __future__ import annotations

import argparse
import re
import subprocess
import sys
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DEFAULT_BOARD = ROOT / "HANDOFF.md"
AGENTS = ("freebuff", "opencode")
FIELDS = ("Round", "Pen", "Task", "Waiting on", "Updated")

_ROW = re.compile(r"^\|\s*(\d+)\s*\|\s*([^|]*?)\s*\|\s*([^|]*?)\s*\|\s*(.*?)\s*\|\s*(open|closed)\s*\|\s*$")


# --------------------------------------------------------------------------- board

def read_board(path: Path) -> str:
    return path.read_text(encoding="utf-8")


def write_board(path: Path, text: str) -> None:
    with open(path, "w", encoding="utf-8", newline="\n") as handle:
        handle.write(text)


def field(text: str, key: str) -> str:
    match = re.search(r"^\*\*" + re.escape(key) + r":\*\*[ \t]*(.*)$", text, re.M)
    return match.group(1).strip() if match else ""


def set_field(text: str, key: str, value: str) -> str:
    pattern = re.compile(r"^(\*\*" + re.escape(key) + r":\*\*)[ \t]*.*$", re.M)
    if not pattern.search(text):
        raise BoardError(f"board is missing the '**{key}:**' line")
    return pattern.sub(lambda match: f"{match.group(1)} {value}", text, count=1)


def stamp() -> str:
    return datetime.now().astimezone().strftime("%Y-%m-%d %H:%M")


def _git(*args: str) -> str:
    try:
        result = subprocess.run(
            ["git", *args], cwd=ROOT, capture_output=True, text=True, timeout=10
        )
    except (OSError, subprocess.SubprocessError):
        return ""
    return result.stdout.strip() if result.returncode == 0 else ""


def head() -> str:
    return _git("rev-parse", "--short", "HEAD") or "unknown"


def dirty_files() -> list[str]:
    return [line for line in _git("status", "--porcelain").splitlines() if line.strip()]


def round_number(text: str) -> int:
    try:
        return int(field(text, "Round") or "1")
    except ValueError:
        return 1


def append_log(text: str, sender: str, recipient: str | None, bullets: list[str]) -> str:
    header = f"### {stamp()} · round {round_number(text)} · {sender}"
    if recipient:
        header += f" → {recipient}"
    block = [header, ""]
    block += [f"- {bullet}" for bullet in bullets]
    return text.rstrip("\n") + "\n\n" + "\n".join(block) + "\n"


# ----------------------------------------------------------------------- findings

def _table_bounds(lines: list[str]) -> tuple[int, int]:
    start = None
    for index, line in enumerate(lines):
        if line.strip().lower() == "## open findings":
            start = index
            break
    if start is None:
        raise BoardError("board is missing the '## Open findings' section")
    last = start
    index = start + 1
    while index < len(lines) and not lines[index].startswith("## "):
        if lines[index].lstrip().startswith("|"):
            last = index
        index += 1
    return start, last


def findings(text: str) -> list[dict[str, object]]:
    lines = text.splitlines()
    start, last = _table_bounds(lines)
    rows = []
    for line in lines[start + 1 : last + 1]:
        match = _ROW.match(line)
        if match:
            rows.append(
                {
                    "id": int(match.group(1)),
                    "from": match.group(2),
                    "where": match.group(3),
                    "text": match.group(4),
                    "status": match.group(5),
                }
            )
    return rows


def _escape(cell: str) -> str:
    return cell.replace("|", "\\|").replace("\n", " ").strip()


def add_finding(text: str, sender: str, where: str, finding: str) -> str:
    lines = text.splitlines()
    start, last = _table_bounds(lines)
    existing = findings(text)
    next_id = max((row["id"] for row in existing), default=0) + 1
    row = f"| {next_id} | {_escape(sender)} | {_escape(where)} | {_escape(finding)} | open |"
    if not existing:
        lines[start + 1 : start + 1] = [
            "| # | From | Where | Finding | Status |",
            "|---|---|---|---|---|",
            row,
        ]
    else:
        lines.insert(last + 1, row)
    return "\n".join(lines) + "\n"


def close_finding(text: str, finding_id: int) -> str:
    lines = text.splitlines()
    for index, line in enumerate(lines):
        match = _ROW.match(line)
        if match and int(match.group(1)) == finding_id:
            cells = match.groups()
            lines[index] = (
                f"| {cells[0]} | {cells[1]} | {cells[2]} | {cells[3]} | closed |"
            )
            return "\n".join(lines) + "\n"
    raise BoardError(f"no open finding with id {finding_id}")


# --------------------------------------------------------------------------- CLI

class BoardError(Exception):
    """A board that cannot be read or written in the expected shape."""


def _status(path: Path, as_agent: str | None) -> int:
    text = read_board(path)
    pen = field(text, "Pen") or "none"
    pen_key = pen.strip().lower()
    blocked = bool(as_agent) and pen_key in AGENTS and pen_key != as_agent.lower()

    print(f"HANDOFF · round {round_number(text)}")
    print(f"Pen:        {pen}" + (f"   (you: {as_agent})" if as_agent else ""))
    print(f"Task:       {field(text, 'Task') or '-'}")
    print(f"Waiting on: {field(text, 'Waiting on') or '-'}")
    print(f"Updated:    {field(text, 'Updated') or '-'}")
    open_rows = [row for row in findings(text) if row["status"] == "open"]
    changes = dirty_files()
    state = f"{len(changes)} uncommitted" if changes else "clean"
    print(f"HEAD:       {head()} ({state})")
    print(f"Findings:   {len(open_rows)} open")
    for row in open_rows:
        print(f"  [{row['id']}] {row['where']}: {row['text']}")
    if blocked:
        print(f"\nPEN HELD BY {pen_key.upper()} — do not start editing; hand it over first.")
        return 1
    return 0


def _handover(path: Path, args: argparse.Namespace) -> int:
    text = read_board(path)
    next_round = round_number(text) + 1
    text = set_field(text, "Round", str(next_round))
    text = set_field(text, "Pen", args.to)
    text = set_field(text, "Task", args.task)
    if args.waiting is not None:
        text = set_field(text, "Waiting on", args.waiting)
    text = set_field(text, "Updated", stamp())

    changes = dirty_files()
    bullets = [f"HEAD `{head()}`; {'uncommitted: ' + ', '.join(changes[:5]) if changes else 'tree clean'}"]
    if args.note:
        bullets.append(args.note)
    bullets.append(f"Task for {args.to}: {args.task}")
    text = append_log(text, args.sender, args.to, bullets)
    write_board(path, text)
    print(f"round {next_round}: pen {args.sender} → {args.to}; task: {args.task}")
    return 0


def _note(path: Path, args: argparse.Namespace) -> int:
    text = read_board(path)
    text = set_field(text, "Updated", stamp())
    text = append_log(text, args.sender, None, [args.text])
    write_board(path, text)
    print(f"noted by {args.sender}")
    return 0


def _finding(path: Path, args: argparse.Namespace) -> int:
    text = read_board(path)
    text = set_field(text, "Updated", stamp())
    text = add_finding(text, args.sender, args.where, args.text)
    write_board(path, text)
    print(f"finding added: {args.where}")
    return 0


def _resolve(path: Path, args: argparse.Namespace) -> int:
    text = read_board(path)
    text = close_finding(text, args.id)
    text = set_field(text, "Updated", stamp())
    text = append_log(text, args.sender, None, [f"Closed finding {args.id}."])
    write_board(path, text)
    print(f"finding {args.id} closed")
    return 0


def _safe_console() -> None:
    """Board text may hold arrows or dashes a legacy Windows console cannot encode."""
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(errors="replace")
        except (AttributeError, ValueError):
            pass


def main(argv: list[str] | None = None) -> int:
    _safe_console()
    parser = argparse.ArgumentParser(
        prog="handoff", description="Read and write the Freebuff/opencode handoff board."
    )
    parser.add_argument("--board", type=Path, default=DEFAULT_BOARD, help="board path")
    sub = parser.add_subparsers(dest="command", required=True)

    status = sub.add_parser("status", help="print the board; exit 1 if the other agent holds the pen")
    status.add_argument("--as", dest="as_agent", choices=AGENTS, default=None)

    handover = sub.add_parser("handover", help="move the pen to the other agent and bump the round")
    handover.add_argument("--from", dest="sender", choices=AGENTS, required=True)
    handover.add_argument("--to", dest="to", choices=AGENTS, required=True)
    handover.add_argument("--task", required=True)
    handover.add_argument("--waiting", default=None)
    handover.add_argument("--note", default=None)

    note = sub.add_parser("note", help="append a log entry and keep the pen")
    note.add_argument("--from", dest="sender", choices=AGENTS, required=True)
    note.add_argument("--text", required=True)

    finding = sub.add_parser("finding", help="add a review finding row")
    finding.add_argument("--from", dest="sender", choices=AGENTS, required=True)
    finding.add_argument("--where", required=True, help="file:line or area")
    finding.add_argument("--text", required=True)

    resolve = sub.add_parser("resolve", help="close a finding row")
    resolve.add_argument("--id", type=int, required=True)
    resolve.add_argument("--from", dest="sender", choices=AGENTS, required=True)

    args = parser.parse_args(argv)
    try:
        if args.command == "status":
            return _status(args.board, args.as_agent)
        if args.command == "handover":
            return _handover(args.board, args)
        if args.command == "note":
            return _note(args.board, args)
        if args.command == "finding":
            return _finding(args.board, args)
        return _resolve(args.board, args)
    except (OSError, BoardError) as exc:
        print(f"handoff: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
