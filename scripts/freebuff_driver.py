"""Drive the interactive Freebuff CLI from the relay.

Freebuff 0.2.38 has no initial-prompt flag and no JSON mode. It is a terminal UI.
This driver starts the real CLI, waits for its input prompt, sends one task as a
single line, watches Freebuff's own ``chat-messages.json`` for a completed
assistant turn, and confirms that ``run-state.json`` did not end in an error.

It does not bypass authentication, invent a result, or claim work that did not
happen. A turn only counts when the CLI records a completion time and its run
state is not an error; a signed-out, interrupted, failed or timed-out run returns
a non-zero status. The screen is never scanned for generic words like
"rate limit", because the agent's own review text can contain them.

Usage:
    python scripts/freebuff_driver.py --prompt-file .handoff/task.txt
    python scripts/freebuff_driver.py --prompt "Reply with exactly: OK" --cwd .
"""

from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import signal
import subprocess
import sys
import tempfile
import threading
import time
from pathlib import Path

DEFAULT_READY_TIMEOUT = 120
DEFAULT_TIMEOUT = 3600
MAX_SCREEN_BYTES = 2 * 1024 * 1024
SCREEN_TAIL = 2500
RUN_STATE_NAME = "run-state.json"
INTERRUPTED_MARKER = "[response interrupted]"

READY_MARKERS = ("Enter a coding task", "Add to the current task")
LOGIN_MARKERS = (
    "Press ENTER to login",
    "not signed in",
    "No authentication token",
)

CSI_RE = re.compile(r"\x1b\[[0-?]*[ -/]*[@-~]")
OSC_RE = re.compile(r"\x1b\][^\x07]*(?:\x07|\x1b\\)")
OTHER_ESCAPE_RE = re.compile(r"\x1b[()][A-Za-z0-9]?")


class DriverError(RuntimeError):
    """A failure that should be reported as a failed Freebuff run."""


def clean_screen(data: bytes | str) -> str:
    """Strip terminal control sequences so the screen can be searched safely."""
    text = data.decode("utf-8", "replace") if isinstance(data, bytes) else data
    text = OSC_RE.sub("", text)
    text = CSI_RE.sub("", text)
    text = OTHER_ESCAPE_RE.sub("", text)
    text = text.replace("\x00", "").replace("\r", "\n")
    return text


def normalize_prompt(prompt: str) -> str:
    """The TUI submits on Enter, so the task is sent as one line."""
    return " ".join(prompt.split())


def _message_texts(message: object) -> list[str]:
    """Every text field a message carries, including reasoning blocks."""
    if not isinstance(message, dict):
        return []
    texts: list[str] = []
    content = message.get("content")
    if isinstance(content, str):
        texts.append(content)
    for block in message.get("blocks") or []:
        if isinstance(block, dict) and isinstance(block.get("content"), str):
            texts.append(block["content"])
    return texts


def message_interrupted(message: object) -> bool:
    """The CLI marks a turn it had to abandon with this literal marker."""
    return any(INTERRUPTED_MARKER in text for text in _message_texts(message))


def run_state_error(state: object) -> str | None:
    """The CLI's own error text, if its run state ended with one.

    A completed turn writes ``output.type == "lastMessage"``. An abandoned
    session writes ``output.type == "error"`` (observed message: "The session
    ended before this response completed"). Reading this is safer than scanning
    the screen, because the agent's own reasoning can quote words like
    "rate limit" while reviewing code.
    """
    if not isinstance(state, dict):
        return None
    output = state.get("output")
    if not isinstance(output, dict) or output.get("type") != "error":
        return None
    message = output.get("message")
    if isinstance(message, str) and message.strip():
        return message.strip()
    return "Freebuff reported an error"


def completion_problem(reply: dict[str, object], state: object) -> str | None:
    """Why a completed-looking turn cannot be trusted, or None if it is real."""
    if reply.get("interrupted"):
        return run_state_error(state) or "response was interrupted before it finished"
    if not reply.get("completion"):
        return run_state_error(state) or "no completion time was recorded"
    return None


def extract_completed_reply(messages: object) -> dict[str, object] | None:
    """Return the last completed assistant turn, or None if there is not one yet."""
    if not isinstance(messages, list):
        return None
    for message in reversed(messages):
        if not isinstance(message, dict):
            continue
        if message.get("variant") != "ai" or message.get("isComplete") is not True:
            continue
        texts: list[str] = []
        tools: list[str] = []
        for block in message.get("blocks") or []:
            if not isinstance(block, dict):
                continue
            if block.get("type") == "text" and block.get("textType", "text") == "text":
                content = block.get("content")
                if isinstance(content, str) and content.strip():
                    texts.append(content.strip())
            elif block.get("type") == "tool":
                name = block.get("toolName")
                if isinstance(name, str) and name:
                    tools.append(name)
        content = message.get("content")
        if not texts and isinstance(content, str) and content.strip():
            texts.append(content.strip())
        return {
            "text": "\n\n".join(texts).strip(),
            "tools": tools,
            "completion": message.get("completionTime"),
            "interrupted": message_interrupted(message),
        }
    return None


def chat_root(config_dir: Path, cwd: Path) -> Path:
    return config_dir / "projects" / cwd.name / "chats"


def snapshot_chats(config_dir: Path, cwd: Path) -> set[str]:
    root = chat_root(config_dir, cwd)
    try:
        return {entry.name for entry in root.iterdir() if entry.is_dir()}
    except OSError:
        return set()


def newest_new_chat(config_dir: Path, cwd: Path, before: set[str]) -> Path | None:
    root = chat_root(config_dir, cwd)
    try:
        dirs = [entry for entry in root.iterdir() if entry.is_dir()]
    except OSError:
        return None
    fresh = [entry for entry in dirs if entry.name not in before]
    if not fresh:
        return None
    return max(fresh, key=lambda entry: entry.stat().st_mtime)


def read_json(path: Path) -> object | None:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None


def launcher_argv(cli: str | None = None) -> list[str]:
    """Resolve the real CLI without relying on a shell to parse a Windows path."""
    if cli:
        return [cli]
    found = shutil.which("freebuff")
    if not found:
        raise DriverError("freebuff CLI not found on PATH")
    path = Path(found)
    if os.name == "nt" and path.suffix.lower() in (".cmd", ".bat"):
        node = shutil.which("node")
        script = path.parent / "node_modules" / "freebuff" / "index.js"
        if node and script.exists():
            return [node, str(script)]
        comspec = os.environ.get("COMSPEC", "cmd.exe")
        return [comspec, "/d", "/s", "/c", found]
    return [found]


class Screen:
    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._data = bytearray()

    def append(self, chunk: bytes) -> None:
        with self._lock:
            self._data.extend(chunk)
            if len(self._data) > MAX_SCREEN_BYTES:
                del self._data[: len(self._data) - MAX_SCREEN_BYTES]

    def raw(self) -> bytes:
        with self._lock:
            return bytes(self._data)

    def text(self) -> str:
        return clean_screen(self.raw())

    def tail(self, limit: int = SCREEN_TAIL) -> str:
        return self.text()[-limit:]


class Session:
    def __init__(self, argv: list[str], cwd: Path, transcript: Path | None) -> None:
        self.argv = argv
        self.cwd = cwd
        self.transcript = transcript
        self.screen = Screen()
        self._log_handle = None
        if transcript:
            transcript.parent.mkdir(parents=True, exist_ok=True)
            self._log_handle = transcript.open("w", encoding="utf-8", errors="replace")
        env = {
            **os.environ,
            "PYTHONIOENCODING": "utf-8",
            "PYTHONUTF8": "1",
            "TERM": "xterm-256color",
            "COLUMNS": "120",
            "LINES": "40",
        }
        kwargs: dict[str, object] = {
            "cwd": str(cwd),
            "stdin": subprocess.PIPE,
            "stdout": subprocess.PIPE,
            "stderr": subprocess.STDOUT,
            "bufsize": 0,
            "env": env,
        }
        if os.name == "nt":
            kwargs["creationflags"] = getattr(subprocess, "CREATE_NO_WINDOW", 0)
        else:
            kwargs["start_new_session"] = True
        self.proc = subprocess.Popen(argv, **kwargs)  # type: ignore[arg-type]
        self._reader = threading.Thread(target=self._read, daemon=True)
        self._reader.start()

    def _read(self) -> None:
        assert self.proc.stdout is not None
        while True:
            chunk = self.proc.stdout.read(4096)
            if not chunk:
                break
            self.screen.append(chunk)
            if self._log_handle:
                try:
                    self._log_handle.write(chunk.decode("utf-8", "replace"))
                    self._log_handle.flush()
                except (OSError, ValueError):
                    pass

    def write(self, text: str) -> None:
        if self.proc.stdin is None:
            raise DriverError("Freebuff stdin is closed")
        try:
            self.proc.stdin.write(text.encode("utf-8"))
            self.proc.stdin.flush()
        except OSError as exc:
            raise DriverError(f"could not write to Freebuff: {exc}") from exc

    def wait_ready(self, timeout: int) -> None:
        deadline = time.time() + timeout
        while time.time() < deadline:
            text = self.screen.text()
            if any(marker in text for marker in READY_MARKERS):
                return
            if any(marker in text for marker in LOGIN_MARKERS):
                raise DriverError("Freebuff CLI is not signed in; run `freebuff login`")
            if self.proc.poll() is not None:
                raise DriverError(
                    "Freebuff exited before its input prompt: " + self.screen.tail(800)
                )
            time.sleep(0.25)
        raise DriverError(f"Freebuff did not reach its input prompt in {timeout}s")

    def send_prompt(self, prompt: str) -> None:
        line = normalize_prompt(prompt)
        if not line:
            raise DriverError("empty prompt")
        for start in range(0, len(line), 512):
            self.write(line[start : start + 512])
            time.sleep(0.01)
        self.write("\r")

    def wait_complete(
        self, config_dir: Path, cwd: Path, before: set[str], timeout: int
    ) -> dict[str, object]:
        deadline = time.time() + timeout
        chat_dir: Path | None = None
        while time.time() < deadline:
            text = self.screen.text()
            if any(marker in text for marker in LOGIN_MARKERS):
                raise DriverError("Freebuff CLI is not signed in; run `freebuff login`")
            if chat_dir is None:
                chat_dir = newest_new_chat(config_dir, cwd, before)
            state = read_json(chat_dir / RUN_STATE_NAME) if chat_dir is not None else None
            if chat_dir is not None:
                reply = extract_completed_reply(read_json(chat_dir / "chat-messages.json"))
                if reply is not None:
                    problem = completion_problem(reply, state)
                    if problem:
                        raise DriverError(f"Freebuff did not finish: {problem}")
                    return reply
            if self.proc.poll() is not None:
                error = run_state_error(state)
                if error:
                    raise DriverError(f"Freebuff session ended: {error}")
                raise DriverError(
                    "Freebuff exited before completing the task: " + self.screen.tail(1200)
                )
            time.sleep(1)
        state = read_json(chat_dir / RUN_STATE_NAME) if chat_dir is not None else None
        error = run_state_error(state)
        suffix = f" ({error})" if error else ""
        raise DriverError(f"Freebuff did not complete the task in {timeout}s{suffix}")

    def close(self) -> None:
        try:
            if self.proc.poll() is None:
                try:
                    self.write("/quit\r")
                except DriverError:
                    pass
                try:
                    self.proc.wait(timeout=5)
                except subprocess.TimeoutExpired:
                    pass
        finally:
            self.kill()
            if self._log_handle:
                try:
                    self._log_handle.close()
                except OSError:
                    pass

    def kill(self) -> None:
        if self.proc.poll() is not None:
            return
        try:
            if os.name == "nt":
                subprocess.run(
                    ["taskkill", "/PID", str(self.proc.pid), "/T", "/F"],
                    capture_output=True,
                    timeout=15,
                )
            else:
                os.killpg(os.getpgid(self.proc.pid), signal.SIGTERM)
        except (OSError, subprocess.SubprocessError):
            pass
        try:
            self.proc.wait(timeout=5)
        except subprocess.TimeoutExpired:
            try:
                self.proc.kill()
            except OSError:
                pass


def _config_dir() -> Path:
    override = os.environ.get("FREEBUFF_CONFIG_DIR")
    if override:
        return Path(override).expanduser()
    return Path.home() / ".config" / "manicode"


def run(args: argparse.Namespace) -> int:
    cwd = Path(args.cwd).resolve()
    if not cwd.is_dir():
        print(f"freebuff: working directory does not exist: {cwd}", file=sys.stderr)
        return 2
    if args.prompt_file:
        try:
            prompt = Path(args.prompt_file).read_text(encoding="utf-8")
        except OSError as exc:
            print(f"freebuff: cannot read prompt file: {exc}", file=sys.stderr)
            return 2
    else:
        prompt = args.prompt or ""
    if not normalize_prompt(prompt):
        print("freebuff: empty prompt", file=sys.stderr)
        return 2

    config_dir = _config_dir()
    before = snapshot_chats(config_dir, cwd)
    transcript = Path(args.transcript) if args.transcript else None
    argv = launcher_argv(args.cli) + ["--cwd", str(cwd)]
    if args.trust_agents:
        argv.append("--trust-agents")

    session: Session | None = None
    started = time.time()
    try:
        session = Session(argv, cwd, transcript)
        session.wait_ready(args.ready_timeout)
        session.send_prompt(prompt)
        reply = session.wait_complete(config_dir, cwd, before, args.timeout)
        elapsed = int(time.time() - started)
        text = str(reply.get("text") or "").strip()
        tools = reply.get("tools") or []
        print(
            f"freebuff: completed in {elapsed}s; "
            f"{len(tools)} tool call(s); completion {reply.get('completion') or 'unknown'}"
        )
        if text:
            print("freebuff: final: " + text[:2000].replace("\n", " "))
        else:
            print("freebuff: completed with no final text")
        return 0
    except DriverError as exc:
        print(f"freebuff: {exc}", file=sys.stderr)
        if session is not None:
            tail = session.screen.tail()
            if tail:
                print("freebuff: screen tail:", file=sys.stderr)
                print(tail, file=sys.stderr)
        return 3 if "not signed in" in str(exc).lower() else 1
    finally:
        if session is not None:
            session.close()


def main(argv: list[str] | None = None) -> int:
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(errors="replace")
        except (AttributeError, ValueError):
            pass
    parser = argparse.ArgumentParser(
        prog="freebuff-driver",
        description="Drive the interactive Freebuff CLI with one task and wait for its own completion log.",
    )
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--prompt", help="task text")
    source.add_argument("--prompt-file", help="UTF-8 file containing the task text")
    parser.add_argument("--cwd", default=".", help="project folder (default: current directory)")
    parser.add_argument("--timeout", type=int, default=DEFAULT_TIMEOUT)
    parser.add_argument("--ready-timeout", type=int, default=DEFAULT_READY_TIMEOUT)
    parser.add_argument("--transcript", help="write the raw terminal transcript here")
    parser.add_argument("--cli", help="override the freebuff executable (for testing)")
    parser.add_argument(
        "--trust-agents",
        action=argparse.BooleanOptionalAction,
        default=True,
        help="pass --trust-agents to the CLI (default: yes)",
    )
    args = parser.parse_args(argv)
    return run(args)


if __name__ == "__main__":
    sys.exit(main())
