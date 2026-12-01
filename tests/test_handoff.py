"""The handoff board must stay machine-readable: the two agents rely on it."""

import importlib.util
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
_spec = importlib.util.spec_from_file_location("handoff", ROOT / "scripts" / "handoff.py")
handoff = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(handoff)

BOARD = """# HANDOFF — test board

**Round:** 1
**Pen:** opencode
**Task:** build the thing
**Waiting on:** nothing
**Updated:** 2026-12-01 10:00

## Open findings

| # | From | Where | Finding | Status |
|---|---|---|---|---|
| 1 | freebuff | a.py:1 | first problem | open |

## Log

### 2026-12-01 10:00 · round 1 · opencode → freebuff

- did a thing
"""


def _board(tmp_path):
    path = tmp_path / "HANDOFF.md"
    path.write_text(BOARD, encoding="utf-8")
    return path


def test_status_reports_pen_task_and_round(tmp_path, capsys):
    path = _board(tmp_path)
    code = handoff.main(["--board", str(path), "status", "--as", "opencode"])
    out = capsys.readouterr().out
    assert code == 0
    assert "round 1" in out
    assert "opencode" in out
    assert "build the thing" in out
    assert "[1] a.py:1" in out


def test_status_blocks_the_agent_without_the_pen(tmp_path, capsys):
    path = _board(tmp_path)
    code = handoff.main(["--board", str(path), "status", "--as", "freebuff"])
    out = capsys.readouterr().out
    assert code == 1
    assert "PEN HELD BY OPENCODE" in out


def test_status_is_free_when_nobody_holds_the_pen(tmp_path):
    path = _board(tmp_path)
    text = handoff.set_field(BOARD, "Pen", "none")
    path.write_text(text, encoding="utf-8")
    assert handoff.main(["--board", str(path), "status", "--as", "freebuff"]) == 0


def test_handover_moves_the_pen_bumps_the_round_and_keeps_history(tmp_path):
    path = _board(tmp_path)
    code = handoff.main(
        [
            "--board", str(path), "handover",
            "--from", "opencode", "--to", "freebuff",
            "--task", "review it", "--waiting", "owner: domain",
            "--note", "first pass done",
        ]
    )
    text = path.read_text(encoding="utf-8")
    assert code == 0
    assert handoff.field(text, "Pen") == "freebuff"
    assert handoff.field(text, "Round") == "2"
    assert handoff.field(text, "Task") == "review it"
    assert handoff.field(text, "Waiting on") == "owner: domain"
    assert "opencode → freebuff" in text
    assert "first pass done" in text
    assert "did a thing" in text


def test_finding_adds_a_row_and_resolve_closes_it(tmp_path):
    path = _board(tmp_path)
    assert handoff.main(
        ["--board", str(path), "finding", "--from", "freebuff", "--where", "x.py:3", "--text", "boom | bang"]
    ) == 0
    text = path.read_text(encoding="utf-8")
    assert "| 2 | freebuff | x.py:3 | boom \\| bang | open |" in text

    assert handoff.main(["--board", str(path), "resolve", "--id", "2", "--from", "opencode"]) == 0
    text = path.read_text(encoding="utf-8")
    assert "| 2 | freebuff | x.py:3 | boom \\| bang | closed |" in text
    assert handoff.field(text, "Pen") == "opencode"


def test_note_appends_without_rewriting_the_board(tmp_path):
    path = _board(tmp_path)
    assert handoff.main(["--board", str(path), "note", "--from", "freebuff", "--text", "suite green"]) == 0
    text = path.read_text(encoding="utf-8")
    assert "suite green" in text
    assert text.count("## Log") == 1
    assert handoff.field(text, "Task") == "build the thing"


def test_resolve_of_a_missing_finding_is_an_error(tmp_path, capsys):
    path = _board(tmp_path)
    code = handoff.main(["--board", str(path), "resolve", "--id", "99", "--from", "freebuff"])
    assert code == 2
    assert "no open finding with id 99" in capsys.readouterr().err
    assert path.read_text(encoding="utf-8") == BOARD
