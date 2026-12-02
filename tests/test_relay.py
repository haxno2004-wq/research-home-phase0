"""The relay must never claim work that did not happen: limits and missing
launchers have to move the pen, and a clean exit has to be reported as clean."""

import importlib.util
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
_spec = importlib.util.spec_from_file_location("relay", ROOT / "scripts" / "relay.py")
relay = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(relay)

BOARD = """# HANDOFF — test board

**Round:** 3
**Pen:** opencode
**Task:** implement the widget
**Waiting on:** nothing
**Updated:** 2026-12-01 10:00

## Open findings

| # | From | Where | Finding | Status |
|---|---|---|---|---|
| 1 | freebuff | a.py:1 | first problem | open |

## Log

### 2026-12-01 10:00 · round 3 · freebuff → opencode

- handed over
"""


def _setup(tmp_path, pen="opencode", updated=None, waiting=None, task=None):
    """A temp board with a fresh timestamp, so only the stall tests look stale."""
    board = tmp_path / "HANDOFF.md"
    text = relay.handoff.set_field(BOARD, "Updated", updated or relay.handoff.stamp())
    text = relay.handoff.set_field(text, "Pen", pen)
    if waiting is not None:
        text = relay.handoff.set_field(text, "Waiting on", waiting)
    if task is not None:
        text = relay.handoff.set_field(text, "Task", task)
    board.write_text(text, encoding="utf-8")
    return board, tmp_path / ".handoff"


def _fake(tmp_path, name, body):
    """A stand-in CLI: same process contract as opencode, no quota involved."""
    path = tmp_path / name
    path.write_text(f"import sys\n{body}\n", encoding="utf-8")
    return f'"{sys.executable}" "{path}"'


def test_classify_separates_limits_from_plain_failures():
    assert relay.classify(1, "", "Error: usage limit reached")[0] == "limit"
    assert relay.classify(1, "HTTP 429 Too Many Requests", "")[0] == "limit"
    assert relay.classify(0, "", "quota exhausted for this account")[0] == "limit"
    assert relay.classify(1, "", "Traceback: KeyError")[0] == "error"
    assert relay.classify(0, "done", "")[0] == "ok"


def test_classify_treats_an_incompatible_binary_as_unavailable_despite_exit_zero():
    # This is what npx prints on the target machine for opencode.exe.
    verdict, detail = relay.classify(
        0, "", "This version of ...\\opencode.exe is not compatible with the version of Windows"
    )
    assert verdict == "unavailable"
    assert "not compatible" in detail


def test_classify_treats_an_expired_freebuff_login_as_unavailable():
    verdict, detail = relay.classify(
        3, "", "freebuff: Freebuff CLI is not signed in; run `freebuff login`"
    )
    assert verdict == "unavailable"
    assert "not signed in" in detail


def test_a_clean_run_moves_the_pen_to_the_reviewer(tmp_path, capsys):
    board, state = _setup(tmp_path)
    code = relay.main(["--board", str(board), "--state-dir", str(state), "--cooldown", "0",
                      "--launcher", "opencode=" + _fake(tmp_path, "ok.py", "print('did the work')")])
    assert code == relay.EXIT_IDLE
    text = board.read_text(encoding="utf-8")
    assert relay.handoff.field(text, "Pen") == "freebuff"
    assert relay.handoff.field(text, "Round") == "4"
    assert "review round 3" in relay.handoff.field(text, "Task")
    assert "returned 0" in text


def test_a_limit_finding_and_failover_to_the_other_agent(tmp_path, capsys):
    board, state = _setup(tmp_path)
    limit = _fake(tmp_path, "limit.py", "print('Error: usage limit reached'); sys.exit(1)")
    code = relay.main(["--board", str(board), "--state-dir", str(state), "--cooldown", "0",
                       "--launcher", "opencode=" + limit])
    assert code == relay.EXIT_FAILOVER
    text = board.read_text(encoding="utf-8")
    assert relay.handoff.field(text, "Pen") == "freebuff"
    assert "quota exhausted" in relay.handoff.field(text, "Waiting on")
    open_rows = [row for row in relay.handoff.findings(text) if row["status"] == "open"]
    assert any("hit its limit" in str(row["text"]) for row in open_rows)


def test_an_unavailable_worker_parks_the_pen_and_is_recorded(tmp_path):
    board, state = _setup(tmp_path)
    missing = _fake(tmp_path, "gone.py", "print('ignored')")
    missing = missing.replace(tmp_path.joinpath("gone.py").name, "definitely-not-here.exe")
    code = relay.main(["--board", str(board), "--state-dir", str(state), "--cooldown", "0",
                       "--launcher", "opencode=" + missing])
    assert code == relay.EXIT_HUMAN
    text = board.read_text(encoding="utf-8")
    assert relay.handoff.field(text, "Pen") == "freebuff"
    assert "cannot be started" in text


def test_a_freebuff_pen_only_leaves_a_wake_card(tmp_path, capsys):
    board, state = _setup(tmp_path, pen="freebuff")
    code = relay.main(["--board", str(board), "--state-dir", str(state)])
    assert code == relay.EXIT_HUMAN
    assert "Agent needed:** freebuff" in (state / "NEXT_PROMPT.txt").read_text(encoding="utf-8")
    assert relay.handoff.field(board.read_text(encoding="utf-8"), "Pen") == "freebuff"


def test_a_silent_freebuff_is_handed_over_to_opencode(tmp_path):
    # What a hit limit looks like from outside: the pen goes quiet mid-task.
    board, state = _setup(tmp_path, pen="freebuff", updated="2026-01-01 00:00")
    code = relay.main(["--board", str(board), "--state-dir", str(state), "--stall-minutes", "30",
                       "--launcher", "opencode=" + _fake(tmp_path, "ok.py", "print('ran')")])
    assert code == relay.EXIT_FAILOVER
    text = board.read_text(encoding="utf-8")
    assert relay.handoff.field(text, "Pen") == "opencode"
    assert "relay takeover" in relay.handoff.field(text, "Waiting on")
    assert "git status" in text


def test_a_silent_freebuff_stays_put_when_there_is_no_working_fallback(tmp_path, capsys):
    board, state = _setup(tmp_path, pen="freebuff", updated="2026-01-01 00:00")
    state.mkdir(parents=True, exist_ok=True)
    (state / "state.json").write_text('{"last": "unavailable"}', encoding="utf-8")
    code = relay.main(["--board", str(board), "--state-dir", str(state), "--stall-minutes", "30",
                       "--launcher", "opencode=" + _fake(tmp_path, "ok.py", "print('ran')")])
    assert code == relay.EXIT_HUMAN
    assert relay.handoff.field(board.read_text(encoding="utf-8"), "Pen") == "freebuff"
    assert "no fallback" in capsys.readouterr().out


def test_a_round_parked_on_the_owner_is_never_taken_over(tmp_path, capsys):
    board, state = _setup(tmp_path, pen="freebuff", updated="2026-01-01 00:00",
                         waiting="owner — VPS host, domain")
    code = relay.main(["--board", str(board), "--state-dir", str(state), "--stall-minutes", "30",
                       "--launcher", "opencode=" + _fake(tmp_path, "ok.py", "print('ran')")])
    assert code == relay.EXIT_HUMAN
    assert relay.handoff.field(board.read_text(encoding="utf-8"), "Pen") == "freebuff"
    assert "parked on the owner" in capsys.readouterr().out


def test_a_plain_failure_keeps_the_pen_for_a_retry(tmp_path):
    board, state = _setup(tmp_path)
    boom = _fake(tmp_path, "boom.py", "print('Traceback: KeyError'); sys.exit(1)")
    code = relay.main(["--board", str(board), "--state-dir", str(state), "--cooldown", "0",
                       "--launcher", "opencode=" + boom])
    assert code == relay.EXIT_ERROR
    text = board.read_text(encoding="utf-8")
    assert relay.handoff.field(text, "Pen") == "opencode"
    assert "'boom.py'" in text or "KeyError" in text


def test_the_cooldown_prevents_a_second_launch(tmp_path):
    board, state = _setup(tmp_path)
    ok = _fake(tmp_path, "count.py", "print('ran')")
    args = ["--board", str(board), "--state-dir", str(state), "--launcher", "opencode=" + ok]
    assert relay.main(args + ["--cooldown", "600"]) == relay.EXIT_IDLE
    board.write_text(relay.handoff.set_field(
        relay.handoff.set_field(BOARD, "Pen", "opencode"), "Round", "3"), encoding="utf-8")
    assert relay.main(args + ["--cooldown", "600"]) == relay.EXIT_IDLE
    log = (state / "relay.log").read_text(encoding="utf-8")
    assert "cooling down" in log


def test_the_pause_file_stops_everything(tmp_path, capsys):
    board, state = _setup(tmp_path)
    state.mkdir(parents=True, exist_ok=True)
    (state / "PAUSE").write_text("", encoding="utf-8")
    code = relay.main(["--board", str(board), "--state-dir", str(state),
                       "--launcher", "opencode=" + _fake(tmp_path, "ok.py", "print('ran')")])
    assert code == relay.EXIT_IDLE
    assert "paused" in capsys.readouterr().out
    assert relay.handoff.field(board.read_text(encoding="utf-8"), "Pen") == "opencode"


def test_dry_run_writes_nothing(tmp_path):
    board, state = _setup(tmp_path)
    before = board.read_text(encoding="utf-8")
    code = relay.main(["--board", str(board), "--state-dir", str(state), "--dry-run",
                       "--launcher", "opencode=" + _fake(tmp_path, "ok.py", "print('ran')")])
    assert code == relay.EXIT_IDLE
    assert board.read_text(encoding="utf-8") == before


def test_a_review_can_run_while_the_phase_waits_on_the_owner(tmp_path):
    board, state = _setup(
        tmp_path, pen="freebuff", waiting="owner — VPS host, domain",
        task="Review Phase 9a deployment templates",
    )
    fake = _fake(tmp_path, "review.py", "print('reviewed the templates')")
    code = relay.main(["--board", str(board), "--state-dir", str(state), "--cooldown", "0",
                       "--launcher", "freebuff=" + fake])
    assert code == relay.EXIT_IDLE
    text = board.read_text(encoding="utf-8")
    assert relay.handoff.field(text, "Pen") == "opencode"
    assert "review round 3" in relay.handoff.field(text, "Task")
    assert "reviewed the templates" in (state / "relay.log").read_text(encoding="utf-8")


def test_a_deployment_task_that_only_mentions_verify_stays_parked(tmp_path, capsys):
    # The verb has to be the task's first word. This real round-8 task mentions
    # systemd-analyze verify but still needs the owner's VPS, domain and keys.
    board, state = _setup(
        tmp_path, pen="opencode", waiting="owner — VPS host, domain",
        task="Phase 9a deployment: collect owner inputs, then run caddy validate + systemd-analyze verify",
    )
    fake = _fake(tmp_path, "deploy.py", "print('deployed without the owner inputs')")
    code = relay.main(["--board", str(board), "--state-dir", str(state), "--cooldown", "0",
                       "--launcher", "opencode=" + fake])
    assert code == relay.EXIT_HUMAN
    assert relay.handoff.field(board.read_text(encoding="utf-8"), "Pen") == "opencode"
    assert "parked on the owner" in capsys.readouterr().out
    assert "deployed without the owner inputs" not in (state / "relay.log").read_text(encoding="utf-8")


def test_owner_blocked_requires_a_review_verb_as_the_first_word():
    def blocked(task):
        return relay.owner_blocked({"waiting": "owner — inputs", "task": task})

    assert not blocked("Review the deployment templates")
    assert not blocked("re-review the backup restore")
    assert not blocked("verify the Caddy config")
    assert not blocked("audit the systemd units")
    assert blocked("Phase 9a deployment: verify the Caddy config")
    assert not relay.owner_blocked({"waiting": "nothing", "task": "Review the templates"})


def test_prompt_file_placeholder_is_written_then_removed(tmp_path):
    script = tmp_path / "read_prompt.py"
    script.write_text(
        "import pathlib, sys\n"
        "path = pathlib.Path(sys.argv[1])\n"
        "print(path.read_text(encoding='utf-8'))\n"
        "print('PROMPT_PATH=' + str(path))\n",
        encoding="utf-8",
    )
    template = f'"{sys.executable}" "{script}" {{prompt_file}}'
    code, out, err = relay.dispatch(template, "line one\nline two", 30)
    assert code == 0
    assert err == ""
    assert "line one\nline two" in out
    path = Path(out.split("PROMPT_PATH=", 1)[1].strip().splitlines()[0])
    assert not path.exists()


def test_a_worker_handover_is_not_advanced_twice(tmp_path):
    board, state = _setup(tmp_path)
    handoff_script = ROOT / "scripts" / "handoff.py"
    body = (
        "import subprocess, sys\n"
        f"subprocess.run([sys.executable, {str(handoff_script)!r}, '--board', sys.argv[1], "
        "'handover', '--from', 'opencode', '--to', 'freebuff', "
        "'--task', 'worker-chosen task', '--note', 'worker did it'])\n"
    )
    fake = _fake(tmp_path, "handover.py", body) + f' "{board}"'
    code = relay.main(["--board", str(board), "--state-dir", str(state), "--cooldown", "0",
                       "--launcher", "opencode=" + fake])
    assert code == relay.EXIT_IDLE
    text = board.read_text(encoding="utf-8")
    assert relay.handoff.field(text, "Round") == "4"
    assert relay.handoff.field(text, "Pen") == "freebuff"
    assert relay.handoff.field(text, "Task") == "worker-chosen task"
    assert "leaving that handover intact" in (state / "relay.log").read_text(encoding="utf-8")
