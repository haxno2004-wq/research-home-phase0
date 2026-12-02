"""Pure-function tests for the Freebuff TUI driver.

The real driver is exercised manually against the signed-in CLI; these tests
pin the parsing and path rules without spending Freebuff hours or requiring a
network login in CI.
"""

import importlib.util
import json
import os
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
_spec = importlib.util.spec_from_file_location(
    "freebuff_driver", ROOT / "scripts" / "freebuff_driver.py"
)
driver = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(driver)


def test_clean_screen_removes_csi_and_osc_sequences():
    raw = b"\x1b[?25l\x1b]0;title\x07hello\x1b[2J world\r\n"
    assert driver.clean_screen(raw) == "hello world\n\n"


def test_normalize_prompt_collapses_multiline_tasks_to_one_submittable_line():
    assert driver.normalize_prompt("  one\n\ntwo\tthree  ") == "one two three"


def test_extract_completed_reply_ignores_incomplete_turns():
    messages = [
        {"variant": "user", "content": "do it"},
        {"variant": "ai", "isComplete": False, "blocks": [{"type": "text", "content": "thinking"}]},
        {
            "variant": "ai",
            "isComplete": True,
            "completionTime": "12s",
            "blocks": [
                {"type": "text", "content": "done", "textType": "text"},
                {"type": "tool", "toolName": "write_file"},
            ],
        },
    ]
    reply = driver.extract_completed_reply(messages)
    assert reply == {"text": "done", "tools": ["write_file"], "completion": "12s"}


def test_extract_completed_reply_accepts_a_completed_turn_with_no_final_text():
    reply = driver.extract_completed_reply(
        [{"variant": "ai", "isComplete": True, "blocks": [{"type": "tool", "toolName": "run_terminal_command"}]}]
    )
    assert reply is not None
    assert reply["text"] == ""
    assert reply["tools"] == ["run_terminal_command"]


def test_newest_new_chat_ignores_old_directories(tmp_path):
    root = tmp_path / "projects" / "demo" / "chats"
    old = root / "old"
    new = root / "new"
    old.mkdir(parents=True)
    new.mkdir()
    os.utime(old, (1, 1))
    os.utime(new, (2, 2))
    assert driver.snapshot_chats(tmp_path, tmp_path / "demo") == {"old", "new"}
    assert driver.newest_new_chat(tmp_path, tmp_path / "demo", {"old"}) == new


def test_chat_root_uses_the_project_folder_name(tmp_path):
    assert driver.chat_root(tmp_path, Path("C:/work/demo")) == (
        tmp_path / "projects" / "demo" / "chats"
    )


def test_launcher_argv_accepts_an_explicit_cli():
    assert driver.launcher_argv("C:/tools/freebuff.exe") == ["C:/tools/freebuff.exe"]


def test_read_json_rejects_bad_files(tmp_path):
    path = tmp_path / "chat-messages.json"
    path.write_text("{not json", encoding="utf-8")
    assert driver.read_json(path) is None
    path.write_text(json.dumps([{"ok": True}]), encoding="utf-8")
    assert driver.read_json(path) == [{"ok": True}]
