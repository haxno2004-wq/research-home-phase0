"""RELAY — automatic failover between Freebuff and opencode.

`HANDOFF.md` says whose turn it is; this driver makes the turn *happen* without
the owner retyping it. Every cycle it reads the board, tries the assigned
worker, classifies the outcome, and moves the pen when that worker cannot
continue:

    ok           the worker ran and returned 0        -> pen goes to the reviewer
    limit        quota / rate limit / 429 / credits   -> pen goes to the other agent
    unavailable  launcher missing or incompatible     -> pen goes to the other agent
    error        anything else                        -> recorded, pen kept, retried

Nothing is invented: a launcher that cannot start is reported as unavailable,
never retried silently, and never recorded as work done.

Stdlib only. From the repo root (Git Bash on Windows):

    ./.venv/Scripts/python.exe scripts/relay.py status        # what would run now
    ./.venv/Scripts/python.exe scripts/relay.py --once        # one cycle
    ./.venv/Scripts/python.exe scripts/relay.py --loop --interval 900
    ./.venv/Scripts/python.exe scripts/relay.py --once --launcher "opencode=<cmd>"
    ./.venv/Scripts/python.exe scripts/relay.py --once --stall-minutes 90

Exit codes: 0 nothing to do / work returned clean, 2 bad board or command,
3 a human is needed (the pen is on Freebuff, or the worker is unavailable),
4 failover: a worker hit its limit and the pen moved to the other agent.
"""

from __future__ import annotations

import argparse
import importlib.util
import json
import os
import shlex
import shutil
import subprocess
import sys
import tempfile
import time
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DEFAULT_BOARD = ROOT / "HANDOFF.md"
DEFAULT_STATE_DIR = ROOT / ".handoff"
AGENTS = ("freebuff", "opencode")

EXIT_IDLE = 0
EXIT_ERROR = 2
EXIT_HUMAN = 3
EXIT_FAILOVER = 4

# Output markers, most specific first. A launcher that reports any of these did
# not do the work, whatever its exit code claims.
UNAVAILABLE_MARKERS = (
    "not compatible with the version of windows",
    "is not recognized as an internal or external command",
    "command not found",
    "no such file or directory",
    "cannot find the file",
    "not found on path",
    "not signed in",
    "enoent",
)
LIMIT_MARKERS = (
    "usage limit",
    "rate limit",
    "ratelimit",
    "rate_limit",
    "quota",
    "limit reached",
    "too many requests",
    "insufficient_quota",
    "insufficient credits",
    "out of credits",
    "credit balance",
    "overloaded",
    "capacity exceeded",
    "429",
    "402",
)

PROMPT = """You are {agent}, the working agent in {root}.
Read AGENTS.md first, then run:
  ./.venv/Scripts/python.exe scripts/handoff.py status --as {agent}
Task for this round, from HANDOFF.md: {task}
Hard rules: stdlib only, zero cost, loopback only, loopback dev server on 127.0.0.1,
never invent data. Never read local databases, `data/`, credentials, manuscripts,
uploads or extracted text. Commit before handing over — uncommitted work is invisible.
When the task is done, or if you cannot start, hand the pen back:
  ./.venv/Scripts/python.exe scripts/handoff.py handover --from {agent} --to {other} --task "<real next step>"
"""


def _load_handoff():
    """Import the board writer so both tools share one implementation."""
    path = ROOT / "scripts" / "handoff.py"
    spec = importlib.util.spec_from_file_location("handoff", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


handoff = _load_handoff()


# ------------------------------------------------------------------------- utils

def stamp() -> str:
    return time.strftime("%Y-%m-%d %H:%M:%S")


def minutes_since(moment: str) -> float | None:
    """Age of a board timestamp in minutes; None when it cannot be parsed."""
    try:
        then = datetime.strptime((moment or "").strip(), "%Y-%m-%d %H:%M")
    except ValueError:
        return None
    return (datetime.now() - then).total_seconds() / 60.0


def _safe_console() -> None:
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(errors="replace")
        except (AttributeError, ValueError):
            pass


class Relay:
    """One state directory: the pause switch, the attempt memory, the log."""

    def __init__(self, board: Path, state_dir: Path) -> None:
        self.board = board
        self.dir = state_dir
        self.pause = state_dir / "PAUSE"
        self.state_path = state_dir / "state.json"
        self.log_path = state_dir / "relay.log"
        self.wake_path = state_dir / "NEXT_PROMPT.txt"

    # -- plumbing ----------------------------------------------------------
    def ensure_dir(self) -> None:
        self.dir.mkdir(parents=True, exist_ok=True)

    def log(self, message: str) -> None:
        self.ensure_dir()
        line = f"{stamp()}  {message}\n"
        try:
            if self.log_path.exists() and self.log_path.stat().st_size > 512 * 1024:
                keep = self.log_path.read_text(encoding="utf-8", errors="replace")[-262144:]
                self.log_path.write_text(keep, encoding="utf-8")
            with open(self.log_path, "a", encoding="utf-8") as handle:
                handle.write(line)
        except OSError:
            pass

    def paused(self) -> bool:
        return self.pause.exists()

    def state(self) -> dict:
        try:
            return json.loads(self.state_path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return {}

    def save_state(self, data: dict) -> None:
        self.ensure_dir()
        try:
            self.state_path.write_text(
                json.dumps(data, indent=2, sort_keys=True) + "\n", encoding="utf-8"
            )
        except OSError:
            pass

    # -- board -------------------------------------------------------------
    def board_state(self) -> dict:
        text = handoff.read_board(self.board)
        pen = (handoff.field(text, "Pen") or "none").strip().lower()
        return {
            "round": handoff.round_number(text),
            "pen": pen,
            "task": handoff.field(text, "Task"),
            "waiting": handoff.field(text, "Waiting on"),
            "updated": handoff.field(text, "Updated"),
            "text": text,
        }

    def note(self, sender: str, lines: list[str]) -> None:
        text = handoff.read_board(self.board)
        text = handoff.set_field(text, "Updated", handoff.stamp())
        text = handoff.append_log(text, sender, None, lines)
        handoff.write_board(self.board, text)

    def finding(self, sender: str, where: str, text: str) -> int:
        board = handoff.read_board(self.board)
        board = handoff.set_field(board, "Updated", handoff.stamp())
        board = handoff.add_finding(board, sender, where, text)
        handoff.write_board(self.board, board)
        rows = handoff.findings(handoff.read_board(self.board))
        return max((int(row["id"]) for row in rows), default=0)

    def handover(self, sender: str, to: str, task: str, waiting: str | None, note: str) -> int:
        text = handoff.read_board(self.board)
        nxt = handoff.round_number(text) + 1
        text = handoff.set_field(text, "Round", str(nxt))
        text = handoff.set_field(text, "Pen", to)
        text = handoff.set_field(text, "Task", task)
        if waiting is not None:
            text = handoff.set_field(text, "Waiting on", waiting)
        text = handoff.set_field(text, "Updated", handoff.stamp())
        text = handoff.append_log(
            text, sender, to, [f"HEAD `{handoff.head()}`", note, f"Task for {to}: {task}"]
        )
        handoff.write_board(self.board, text)
        return nxt

    def wake_card(self, round_number: int, agent: str, task: str, why: str) -> str:
        body = (
            f"# Wake card — round {round_number}\n\n"
            f"**Agent needed:** {agent}\n"
            f"**Task:** {task}\n"
            f"**Why:** {why}\n\n"
            "The relay is not starting this worker automatically. Open the agent and paste:\n\n"
            f"    resume HAXNO relay round {round_number} — read HANDOFF.md, "
            f"run scripts/handoff.py status --as {agent}, then do the task.\n"
        )
        self.ensure_dir()
        try:
            self.wake_path.write_text(body, encoding="utf-8")
        except OSError:
            pass
        return body


# --------------------------------------------------------------------- classify

def classify(returncode: int, stdout: str, stderr: str) -> tuple[str, str]:
    """Decide what a launcher run actually did, and quote the evidence for it."""
    haystack = f"{stdout}\n{stderr}"
    low = haystack.lower()
    for marker in UNAVAILABLE_MARKERS:
        if marker in low:
            return "unavailable", _snippet(haystack, marker)
    if returncode != 0:
        for marker in LIMIT_MARKERS:
            if marker in low:
                return "limit", _snippet(haystack, marker)
        return "error", _snippet(haystack, "") or f"exit {returncode}"
    for marker in LIMIT_MARKERS:
        if marker in low:
            return "limit", _snippet(haystack, marker)
    return "ok", _snippet(haystack, "") or "exit 0"


def _snippet(haystack: str, marker: str) -> str:
    lines = [line.strip() for line in haystack.splitlines() if line.strip()]
    if marker:
        for line in lines:
            if marker in line.lower():
                return line[:300]
    return lines[-1][:300] if lines else ""


REVIEW_PREFIXES = ("review", "re-review", "verify", "audit")


def owner_blocked(state: dict) -> bool:
    """True when the *current task* needs the owner, not just the phase.

    A deployment round can be waiting on owner inputs while a review of the
    deployment templates is perfectly runnable. Treating every mention of
    "owner" as a stop parked those reviews forever, so a task that *starts*
    with a review verb is allowed through. The verb must be the first word: a
    deployment task that merely mentions "verify" in a later clause still needs
    the missing host, domain and keys, so it stays parked.
    """
    waiting = (state.get("waiting") or "").lower()
    task = (state.get("task") or "").strip().lower()
    if "owner" not in waiting:
        return False
    first = task.split(None, 1)[0].rstrip(":,-") if task else ""
    return first not in REVIEW_PREFIXES


# --------------------------------------------------------------------- launcher

def _resolve_exe(head: str) -> str | None:
    """Resolve like cmd.exe does: PATHEXT first, so a global `opencode` resolves
    to opencode.cmd and not to the extensionless bash shim beside it, which
    subprocess cannot execute."""
    if os.name == "nt" and not os.path.splitext(head)[1]:
        for suffix in (".exe", ".cmd", ".bat", ".com"):
            found = shutil.which(head + suffix)
            if found:
                return found
    return shutil.which(head)


def split_launcher(template: str) -> list[str]:
    parts = shlex.split(template)
    if not parts:
        raise ValueError("empty launcher")
    parts[0] = _resolve_exe(parts[0]) or parts[0]
    return parts


def dispatch(template: str, prompt: str, timeout: int) -> tuple[int, str, str]:
    """Run one launcher.

    ``{prompt}`` is substituted directly. ``{prompt_file}`` is replaced with a
    UTF-8 temp file, which avoids Windows command-line length and quoting
    problems for an interactive driver such as Freebuff's.
    """
    prompt_file: str | None = None
    try:
        if "{prompt_file}" in template:
            fd, path = tempfile.mkstemp(prefix="relay-prompt-", suffix=".txt")
            with os.fdopen(fd, "w", encoding="utf-8", newline="\n") as handle:
                handle.write(prompt)
            prompt_file = path

        argv = split_launcher(template)
        if prompt_file is not None:
            argv = [part.replace("{prompt_file}", prompt_file) for part in argv]
        if any("{prompt}" in part for part in argv):
            argv = [part.replace("{prompt}", prompt) for part in argv]
        elif prompt_file is None:
            argv.append(prompt)

        env = dict(os.environ, PYTHONIOENCODING="utf-8", PYTHONUTF8="1")
        try:
            result = subprocess.run(
                argv,
                cwd=str(ROOT),
                stdin=subprocess.DEVNULL,
                capture_output=True,
                text=True,
                errors="replace",
                timeout=timeout,
                env=env,
            )
        except subprocess.TimeoutExpired:
            return 124, "", f"relay: launcher timed out after {timeout}s"
        except OSError as exc:
            return 127, "", f"relay: {exc}"
        return result.returncode, result.stdout, result.stderr
    finally:
        if prompt_file:
            try:
                os.unlink(prompt_file)
            except OSError:
                pass


# ------------------------------------------------------------------------ cycle

def fingerprint(state: dict) -> str:
    return f"{state['round']}:{state['task']}"


def load_launchers(args: argparse.Namespace, relay: Relay) -> dict[str, str]:
    launchers = {"opencode": "opencode run {prompt}"}
    config = relay.dir / "relay.json"
    try:
        data = json.loads(config.read_text(encoding="utf-8"))
        for agent, template in (data.get("launchers") or {}).items():
            if isinstance(template, str) and template.strip():
                launchers[agent] = template
    except (OSError, ValueError, AttributeError):
        pass
    for item in args.launcher or []:
        if "=" not in item:
            raise ValueError(f"--launcher needs agent=command, got {item!r}")
        agent, template = item.split("=", 1)
        launchers[agent.strip().lower()] = template.strip()
    return launchers


def cycle(args: argparse.Namespace) -> int:
    relay = Relay(args.board, args.state_dir)
    state = relay.board_state()

    if relay.paused():
        relay.log("paused (.handoff/PAUSE exists); no action")
        print("relay: paused — remove .handoff/PAUSE to resume")
        return EXIT_IDLE

    pen = state["pen"]
    round_number = state["round"]
    task = state["task"] or "(no task on the board)"
    print(f"relay: round {round_number}, pen {pen}, task: {task}")

    if pen not in AGENTS:
        relay.log(f"round {round_number}: pen is {pen!r}; nothing to dispatch")
        print("relay: no worker holds the pen — the owner picks the next task")
        return EXIT_IDLE

    other = "freebuff" if pen == "opencode" else "opencode"
    launchers = load_launchers(args, relay)

    # A round that needs the owner is parked for whichever worker holds the pen.
    # A review task may still run, because reviewing owner-blocked templates does
    # not need the missing inputs; its verb must be the task's first word.
    if owner_blocked(state):
        why = f"{pen} has the pen; the round is parked on the owner, so no dispatch."
        if args.dry_run:
            print(f"relay: {why}")
            return EXIT_IDLE
        card = relay.wake_card(round_number, pen, task, why)
        relay.log(f"round {round_number}: wake card written for {pen} (owner parked)")
        print(card)
        return EXIT_HUMAN

    # A desktop Freebuff chat may have no CLI configured. In that case leave a
    # wake card, or pass a stalled turn to OpenCode. When a Freebuff CLI is
    # configured, continue through the same bounded dispatch path as OpenCode.
    if pen == "freebuff":
        quiet = minutes_since(state["updated"])
        freebuff_launcher = launchers.get("freebuff") or ""
        try:
            freebuff_usable = bool(freebuff_launcher) and bool(
                _resolve_exe(split_launcher(freebuff_launcher)[0])
            )
        except (ValueError, IndexError):
            freebuff_usable = False

        if not freebuff_usable:
            stalled = (
                bool(args.stall_minutes)
                and quiet is not None
                and quiet >= args.stall_minutes
            )
            fallback = launchers.get("opencode") or ""
            try:
                usable = bool(fallback) and bool(_resolve_exe(split_launcher(fallback)[0]))
            except (ValueError, IndexError):
                usable = False
            if usable and relay.state().get("last") == "unavailable":
                usable = False  # already proven unable to start on this machine; do not bounce

            if stalled and usable:
                finding_id = relay.finding(
                    "freebuff", "HANDOFF.md (relay)",
                    f"freebuff went quiet on round {round_number} ({int(quiet)} min, "
                    f"{state['updated']}) without handing over — likely a hit limit or a crash.",
                )
                relay.handover(
                    "freebuff", "opencode", task,
                    f"relay takeover — freebuff silent {int(quiet)} min on round {round_number}",
                    f"Relay: freebuff stalled {int(quiet)} min (finding {finding_id}); pen → opencode. "
                    "Run `git status` first: freebuff may have stopped mid-change.",
                )
                print(f"relay: freebuff silent {int(quiet)} min — pen → opencode (finding {finding_id})")
                return EXIT_FAILOVER

            why = "Freebuff has the pen and no CLI."
            if stalled:
                why = (
                    f"freebuff has been silent {int(quiet)} min and opencode has no working "
                    "launcher on this machine, so there is no fallback to take over."
                )
                relay.log(f"round {round_number}: freebuff stalled, no usable fallback")
            card = relay.wake_card(round_number, "freebuff", task, why)
            relay.log(f"round {round_number}: wake card written for freebuff")
            print(card)
            return EXIT_HUMAN

    launcher = launchers.get(pen)
    if not launcher:
        note = f"No launcher configured for {pen}."
        relay.log(f"round {round_number}: {note}")
        if not args.dry_run:
            relay.note(pen, [f"Relay: {note} Configure `.handoff/relay.json` or pass --launcher."])
            relay.handover(
                pen, other, task,
                f"owner — worker {pen} has no launcher; relay parked round {round_number}",
                f"Relay could not start {pen}: {note}",
            )
        print(f"relay: {note} Pen parked on {other}.")
        return EXIT_HUMAN

    memory = relay.state()
    fp = fingerprint(state)
    attempts = int(memory.get("attempts", 0)) if memory.get("fingerprint") == fp else 0
    waited = time.time() - float(memory.get("last_at", 0) or 0)
    if attempts and waited < args.cooldown:
        relay.log(f"round {round_number}: cooling down ({int(args.cooldown - waited)}s left)")
        print(f"relay: cooling down, {int(args.cooldown - waited)}s left on this task")
        return EXIT_IDLE
    if attempts >= args.max_attempts:
        note = f"{pen} failed {attempts} times on round {round_number}."
        relay.log(f"round {round_number}: {note} parking the pen")
        if not args.dry_run:
            relay.finding("freebuff", "HANDOFF.md (relay)", f"{note} See .handoff/relay.log.")
            relay.handover(
                pen, other, task,
                f"owner — {pen} keeps failing on round {round_number}; see .handoff/relay.log",
                f"Relay gave up after {attempts} attempts: {memory.get('detail') or 'no detail'}",
            )
        print(f"relay: {note} Pen parked on {other}.")
        return EXIT_HUMAN

    prompt = PROMPT.format(agent=pen, other=other, root=ROOT, task=task)
    if args.dry_run:
        print(f"relay: would run `{launcher}` with a {len(prompt)}-char prompt")
        return EXIT_IDLE

    print(f"relay: launching {pen} (attempt {attempts + 1}/{args.max_attempts})")
    relay.log(f"round {round_number}: launch {pen}, attempt {attempts + 1}")
    code, out, err = dispatch(launcher, prompt, args.timeout)
    verdict, detail = classify(code, out, err)
    relay.log(f"round {round_number}: {verdict} (exit {code}) {detail}")

    relay.save_state(
        {
            "fingerprint": fp,
            "attempts": attempts + 1,
            "last_at": time.time(),
            "last": verdict,
            "detail": detail,
        }
    )

    if verdict == "ok":
        after = relay.board_state()
        if (after["round"], after["pen"], after["task"]) != (
            state["round"], state["pen"], state["task"]
        ):
            relay.log(
                f"round {round_number}: {pen} updated the board itself "
                f"(now round {after['round']}, pen {after['pen']}); leaving that handover intact"
            )
            print("relay: worker updated the board; leaving its handover intact")
            return EXIT_IDLE
        relay.note(pen, [f"Relay ran {pen} (exit 0): {detail}"])
        relay.handover(
            pen, other, f"review round {round_number}: {task}",
            state["waiting"] or "nothing",
            f"Relay dispatched {pen}; it returned 0. Reviewer: verify before trusting it.",
        )
        print(f"relay: {pen} returned clean; pen → {other} for review")
        return EXIT_IDLE

    if verdict == "limit":
        finding_id = relay.finding(
            pen, "HANDOFF.md (relay)",
            f"{pen} hit its limit on round {round_number}: {detail}",
        )
        relay.handover(
            pen, other, task,
            f"owner — {pen} quota exhausted (finding {finding_id}); retry when it resets",
            f"Relay: {pen} hit its limit ({detail}).",
        )
        print(f"relay: {pen} is rate-limited — pen → {other} (finding {finding_id})")
        return EXIT_FAILOVER

    if verdict == "unavailable":
        finding_id = relay.finding(
            pen, "scripts/relay.py (launcher)",
            f"{pen} cannot be started on this machine: {detail}",
        )
        relay.handover(
            pen, other, task,
            f"owner — {pen} has no working launcher (finding {finding_id})",
            "Relay: " + pen + " unavailable (" + detail + "). Repair the launcher, "
            "then move the pen back:",
        )
        print(f"relay: {pen} cannot start — pen → {other} (finding {finding_id})")
        return EXIT_HUMAN

    relay.note(pen, [f"Relay run of {pen} failed (exit {code}): {detail}"])
    print(f"relay: {pen} failed (exit {code}); pen stays, will retry")
    return EXIT_ERROR


def show_status(args: argparse.Namespace) -> int:
    relay = Relay(args.board, args.state_dir)
    state = relay.board_state()
    memory = relay.state()
    print(f"RELAY · board {args.board.name}")
    print(f"Round:    {state['round']}")
    print(f"Pen:      {state['pen']}")
    print(f"Task:     {state['task'] or '-'}")
    print(f"Waiting:  {state['waiting'] or '-'}")
    print(f"Paused:   {'yes' if relay.paused() else 'no'}")
    print(f"Attempts: {memory.get('attempts', 0)} on {memory.get('fingerprint', '-')}"
          f" ({memory.get('last', '-')})")
    launchers = load_launchers(args, relay)
    for agent in AGENTS:
        template = launchers.get(agent)
        head = template.split()[0] if template else "-"
        reachable = _resolve_exe(head) if template else None
        status = "launcher ready" if reachable else ("no launcher" if not template else "launcher missing")
        print(f"  {agent:<9} {status:<16} {template or '-'}")
    return EXIT_IDLE


def main(argv: list[str] | None = None) -> int:
    _safe_console()
    parser = argparse.ArgumentParser(
        prog="relay", description="Automatic failover driver for the Freebuff/opencode board."
    )
    parser.add_argument("--board", type=Path, default=DEFAULT_BOARD)
    parser.add_argument("--state-dir", type=Path, default=DEFAULT_STATE_DIR)
    parser.add_argument("--once", action="store_true", help="run one cycle (default)")
    parser.add_argument("--loop", action="store_true", help="keep running cycles")
    parser.add_argument("--interval", type=int, default=900, help="seconds between cycles")
    parser.add_argument("--cycles", type=int, default=0, help="stop after N cycles (0 = forever)")
    parser.add_argument("--launcher", action="append", default=[], metavar="AGENT=CMD")
    parser.add_argument("--timeout", type=int, default=3600, help="per-launch seconds")
    parser.add_argument("--cooldown", type=int, default=600, help="seconds before retrying a task")
    parser.add_argument(
        "--stall-minutes", type=int, default=90,
        help="take over when the pen holder has been silent this long (0 disables)",
    )
    parser.add_argument("--max-attempts", type=int, default=3)
    parser.add_argument("--dry-run", action="store_true")
    sub = parser.add_subparsers(dest="command")
    sub.add_parser("status", help="print the board, known launchers and attempt memory")

    args = parser.parse_args(argv)
    if getattr(args, "command", None) == "status":
        return show_status(args)
    if not args.loop:
        return cycle(args)

    done = 0
    try:
        while True:
            cycle(args)
            done += 1
            if args.cycles and done >= args.cycles:
                return EXIT_IDLE
            time.sleep(max(5, args.interval))
    except KeyboardInterrupt:
        print("relay: stopped")
        return EXIT_IDLE


if __name__ == "__main__":
    sys.exit(main())
