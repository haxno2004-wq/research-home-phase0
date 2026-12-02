"""Backup/restore tool tests — temp databases only, never the live data."""

import importlib.util
import json
import os
import sqlite3
import stat
import tarfile
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
_spec = importlib.util.spec_from_file_location(
    "deploy_backup", ROOT / "deploy" / "backup.py")
backup = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(backup)


@pytest.fixture()
def hub(tmp_path):
    db = tmp_path / "research_hub.db"
    con = sqlite3.connect(db)
    try:
        with con:
            con.execute("CREATE TABLE papers (id TEXT PRIMARY KEY, title TEXT)")
            con.execute("INSERT INTO papers VALUES ('p1', 'A real paper')")
    finally:
        con.close()
    documents = tmp_path / "documents"
    documents.mkdir()
    (documents / "upload-one.pdf").write_bytes(b"%PDF-1.4 test")
    return {
        "db": db,
        "documents": documents,
        "backups": tmp_path / "backups",
        "tmp": tmp_path,
    }


def _create(hub, **kwargs):
    return backup.create_backup(
        db_path=hub["db"], documents=hub["documents"],
        backup_dir=hub["backups"], **kwargs)


def test_backup_contains_only_database_documents_and_manifest(hub):
    (hub["tmp"] / ".env").write_text("SECRET=do-not-copy", encoding="utf-8")
    (hub["tmp"] / "logs").mkdir()
    (hub["tmp"] / "logs" / "app.log").write_text("log", encoding="utf-8")

    result = _create(hub)
    archive = Path(result["archive"])

    assert archive.is_file()
    assert result["documents"] == 1
    with tarfile.open(archive, "r:gz") as tar:
        names = set(tar.getnames())
    assert names == {
        "research_hub.db",
        "manifest.json",
        "documents/upload-one.pdf",
    }


@pytest.mark.skipif(os.name == "nt", reason="POSIX permission bits")
def test_archive_and_backup_directory_are_private(hub):
    result = _create(hub)
    assert stat.S_IMODE(Path(result["archive"]).stat().st_mode) == 0o600
    assert stat.S_IMODE(hub["backups"].stat().st_mode) == 0o700


def test_verify_reports_real_counts_and_digests(hub):
    archive = Path(_create(hub)["archive"])
    manifest = backup.verify_archive(archive)

    assert manifest["format"] == 1
    assert manifest["database"]["quick_check"] == "ok"
    assert manifest["counts"] == {
        "documents": 1,
        "document_bytes": len(b"%PDF-1.4 test"),
    }
    assert manifest["documents"][0]["name"] == "upload-one.pdf"


def test_restore_round_trips_database_and_document(hub):
    archive = Path(_create(hub)["archive"])
    target = hub["tmp"] / "restore"

    manifest = backup.restore_archive(archive, target)

    assert manifest["counts"]["documents"] == 1
    con = sqlite3.connect(target / "research_hub.db")
    try:
        row = con.execute("SELECT title FROM papers WHERE id = 'p1'").fetchone()
    finally:
        con.close()
    assert row == ("A real paper",)
    assert (target / "documents" / "upload-one.pdf").read_bytes() == \
        b"%PDF-1.4 test"
    assert (target / "manifest.json").is_file()


def test_restore_refuses_a_non_empty_target_without_force(hub):
    archive = Path(_create(hub)["archive"])
    target = hub["tmp"] / "restore"
    target.mkdir()
    (target / "keep.txt").write_text("do not overwrite", encoding="utf-8")

    with pytest.raises(backup.BackupError, match="not empty"):
        backup.restore_archive(archive, target)

    backup.restore_archive(archive, target, force=True)
    assert (target / "keep.txt").read_text(encoding="utf-8") == "do not overwrite"
    assert (target / "research_hub.db").is_file()


def test_verify_rejects_a_non_archive(hub):
    bad = hub["tmp"] / "bad.tar.gz"
    bad.write_bytes(b"this is not a tar archive")
    with pytest.raises(backup.BackupError, match="not a valid backup archive"):
        backup.verify_archive(bad)


def test_unsafe_document_names_are_rejected():
    for name in ("../escape", "/absolute", "a/../../b", "a\\b", ""):
        with pytest.raises(backup.BackupError):
            backup._safe_rel_name(name)


def test_prune_keeps_newest_and_never_touches_sentinel_backups(hub):
    directory = hub["tmp"] / "prune"
    directory.mkdir()
    for day in range(1, 4):
        (directory / f"haxno-backup-2026010{day}T000000000000Z.tar.gz").write_bytes(
            b"x")
    (directory / "research_hub_20260101T000000000000Z.db").write_bytes(b"db")

    removed = backup.prune_backups(directory, keep=2)

    assert len(removed) == 1
    assert Path(removed[0]).name == "haxno-backup-20260101T000000000000Z.tar.gz"
    assert (directory / "research_hub_20260101T000000000000Z.db").is_file()
    assert len(list(directory.glob("haxno-backup-*.tar.gz"))) == 2


def test_copy_to_copies_the_verified_archive(hub):
    destination = hub["tmp"] / "offsite"
    result = _create(hub, copy_to=destination)

    copied = Path(result["copy"])
    assert copied.is_file()
    assert copied.read_bytes() == Path(result["archive"]).read_bytes()


def test_cli_backup_json_output(hub, capsys):
    code = backup.main([
        "backup",
        "--db", str(hub["db"]),
        "--documents", str(hub["documents"]),
        "--backup-dir", str(hub["backups"]),
        "--json",
    ])

    assert code == 0
    payload = json.loads(capsys.readouterr().out)
    assert Path(payload["archive"]).is_file()
    assert payload["documents"] == 1


def test_cli_reports_a_missing_database(tmp_path, capsys):
    code = backup.main([
        "backup",
        "--db", str(tmp_path / "missing.db"),
        "--documents", str(tmp_path / "documents"),
        "--backup-dir", str(tmp_path / "backups"),
    ])

    assert code == 2
    assert "database not found" in capsys.readouterr().err
