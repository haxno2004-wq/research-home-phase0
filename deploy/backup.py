"""Consistent local backups for HAXNO Research Hub (stdlib only).

The archive contains:

- ``research_hub.db`` — a SQLite snapshot taken with ``Connection.backup()``,
  so it is consistent even while the app is running;
- ``documents/`` — every uploaded file stored under ``data/documents/``;
- ``manifest.json`` — sizes and SHA-256 digests for the database and every
  document, plus a ``PRAGMA quick_check`` result.

It deliberately excludes ``.env``, logs, caches, outputs, the Ops database and
the Sentinel database. It never talks to a network service, never assumes a
cloud provider and never deletes a backup unless pruning is requested.

Examples (run from the project root, Linux or Windows):

    python deploy/backup.py backup --keep 14
    python deploy/backup.py verify --archive data/backups/haxno-backup-....tar.gz
    python deploy/backup.py restore --archive ... --target /tmp/haxno-restore

Exit codes: 0 ok, 2 error.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import shutil
import sqlite3
import sys
import tarfile
import tempfile
from datetime import datetime, timezone
from pathlib import Path, PurePosixPath

FORMAT = 1
ARCHIVE_PREFIX = "haxno-backup-"
ARCHIVE_SUFFIX = ".tar.gz"
DB_MEMBER = "research_hub.db"
MANIFEST_MEMBER = "manifest.json"
DOCS_PREFIX = "documents/"


class BackupError(RuntimeError):
    """The backup could not be created, verified or restored safely."""


def _now() -> datetime:
    return datetime.now(timezone.utc)


def _stamp() -> str:
    return _now().strftime("%Y%m%dT%H%M%S%fZ")


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _quick_check(path: Path) -> str:
    """Return ``ok`` or the first SQLite integrity complaint."""
    if not path.is_file():
        raise BackupError(f"database not found: {path}")
    con = sqlite3.connect(str(path), timeout=30)
    try:
        row = con.execute("PRAGMA quick_check").fetchone()
    finally:
        con.close()
    return str(row[0]) if row and row[0] else "no result"


def _snapshot_db(source: Path, destination: Path) -> None:
    if not source.is_file():
        raise BackupError(f"database not found: {source}")
    src = sqlite3.connect(str(source), timeout=30)
    dst = sqlite3.connect(str(destination))
    failed = False
    try:
        with dst:
            src.backup(dst)
    except Exception:
        failed = True
        raise
    finally:
        src.close()
        dst.close()
        if failed:
            destination.unlink(missing_ok=True)
    result = _quick_check(destination)
    if result != "ok":
        destination.unlink(missing_ok=True)
        raise BackupError(f"database snapshot failed quick_check: {result}")


def _safe_rel_name(name: str) -> str:
    if not name or name.startswith("/") or "\\" in name:
        raise BackupError(f"unsafe document name: {name!r}")
    parts = PurePosixPath(name).parts
    if not parts or any(part in ("", ".", "..") for part in parts):
        raise BackupError(f"unsafe document name: {name!r}")
    return PurePosixPath(*parts).as_posix()


def _document_entries(documents: Path) -> list[dict]:
    if not documents.exists():
        return []
    if not documents.is_dir():
        raise BackupError(f"documents path is not a directory: {documents}")
    entries = []
    for path in sorted(documents.rglob("*")):
        if path.is_symlink():
            raise BackupError(f"refusing to back up a symlink: {path}")
        if path.is_dir():
            continue
        if not path.is_file():
            raise BackupError(f"refusing to back up a non-file: {path}")
        rel = _safe_rel_name(path.relative_to(documents).as_posix())
        entries.append({
            "name": rel,
            "size": path.stat().st_size,
            "sha256": _sha256(path),
        })
    return entries


def _add_file(tar: tarfile.TarFile, path: Path, arcname: str) -> None:
    info = tar.gettarinfo(str(path), arcname=arcname)
    info.uid = 0
    info.gid = 0
    info.uname = ""
    info.gname = ""
    info.mode = 0o600
    with path.open("rb") as handle:
        tar.addfile(info, handle)


def _archive_names(manifest: dict) -> set[str]:
    database = manifest.get("database")
    if not isinstance(database, dict) or not database.get("sha256"):
        raise BackupError("manifest has no database digest")
    documents = manifest.get("documents")
    if not isinstance(documents, list):
        raise BackupError("manifest has no document list")
    names = {DB_MEMBER, MANIFEST_MEMBER}
    seen = set()
    for entry in documents:
        if not isinstance(entry, dict):
            raise BackupError("manifest document entry is not an object")
        name = _safe_rel_name(str(entry.get("name") or ""))
        if name in seen:
            raise BackupError(f"duplicate document in manifest: {name}")
        seen.add(name)
        if not isinstance(entry.get("size"), int) or entry["size"] < 0:
            raise BackupError(f"invalid size for document: {name}")
        digest = str(entry.get("sha256") or "")
        if len(digest) != 64 or any(c not in "0123456789abcdef" for c in digest):
            raise BackupError(f"invalid SHA-256 for document: {name}")
        names.add(DOCS_PREFIX + name)
    return names


def _validate_manifest(manifest: object) -> dict:
    if not isinstance(manifest, dict):
        raise BackupError("manifest is not a JSON object")
    if manifest.get("format") != FORMAT:
        raise BackupError(f"unsupported backup format: {manifest.get('format')!r}")
    database = manifest.get("database")
    if not isinstance(database, dict):
        raise BackupError("manifest has no database section")
    if database.get("name") != DB_MEMBER:
        raise BackupError("manifest database name is not research_hub.db")
    if not isinstance(database.get("size"), int) or database["size"] < 0:
        raise BackupError("manifest database size is invalid")
    digest = str(database.get("sha256") or "")
    if len(digest) != 64 or any(c not in "0123456789abcdef" for c in digest):
        raise BackupError("manifest database SHA-256 is invalid")
    if database.get("quick_check") != "ok":
        raise BackupError("manifest does not record a successful quick_check")
    _archive_names(manifest)
    return manifest


def create_backup(db_path: str | Path = "data/research_hub.db",
                  documents: str | Path = "data/documents",
                  backup_dir: str | Path = "data/backups",
                  keep: int = 14,
                  copy_to: str | Path | None = None) -> dict:
    """Create, verify and optionally copy one archive. Returns a summary."""
    if keep < 1:
        raise BackupError("--keep must be at least 1; old backups are never deleted silently")
    source = Path(db_path)
    docs = Path(documents)
    target = Path(backup_dir)
    target.mkdir(parents=True, exist_ok=True)
    try:
        target.chmod(0o700)
    except OSError:
        pass

    with tempfile.TemporaryDirectory(prefix="haxno-backup-") as temp:
        temp_dir = Path(temp)
        snapshot = temp_dir / DB_MEMBER
        _snapshot_db(source, snapshot)
        entries = _document_entries(docs)
        manifest = {
            "format": FORMAT,
            "created_at": _now().isoformat(),
            "database": {
                "name": DB_MEMBER,
                "size": snapshot.stat().st_size,
                "sha256": _sha256(snapshot),
                "quick_check": "ok",
            },
            "documents": entries,
            "counts": {
                "documents": len(entries),
                "document_bytes": sum(entry["size"] for entry in entries),
            },
        }
        manifest_path = temp_dir / MANIFEST_MEMBER
        manifest_path.write_text(
            json.dumps(manifest, indent=2, sort_keys=True) + "\n",
            encoding="utf-8")

        archive = target / f"{ARCHIVE_PREFIX}{_stamp()}{ARCHIVE_SUFFIX}"
        try:
            with tarfile.open(archive, "w:gz") as tar:
                _add_file(tar, snapshot, DB_MEMBER)
                for entry in entries:
                    _add_file(tar, docs / entry["name"],
                              DOCS_PREFIX + entry["name"])
                _add_file(tar, manifest_path, MANIFEST_MEMBER)
        except Exception:
            archive.unlink(missing_ok=True)
            raise

    # Archives contain uploaded documents, so never rely on the caller's umask.
    try:
        archive.chmod(0o600)
    except OSError:
        pass

    verify_archive(archive)
    copied = None
    if copy_to:
        destination_dir = Path(copy_to)
        destination_dir.mkdir(parents=True, exist_ok=True)
        copied = destination_dir / archive.name
        if copied.resolve() == archive.resolve():
            raise BackupError("--copy-to must not be the same directory as the archive")
        shutil.copy2(archive, copied)
        if _sha256(copied) != _sha256(archive):
            raise BackupError(f"offsite copy did not match the archive: {copied}")

    pruned = prune_backups(target, keep)
    return {
        "archive": str(archive),
        "created_at": manifest["created_at"],
        "database_bytes": manifest["database"]["size"],
        "documents": manifest["counts"]["documents"],
        "document_bytes": manifest["counts"]["document_bytes"],
        "copy": str(copied) if copied else None,
        "pruned": pruned,
    }


def verify_archive(archive: str | Path) -> dict:
    """Verify every digest, the member list and the SQLite snapshot."""
    path = Path(archive)
    if not path.is_file():
        raise BackupError(f"archive not found: {path}")
    try:
        with tarfile.open(path, "r:gz") as tar:
            members = tar.getmembers()
            names = [member.name for member in members]
            if len(names) != len(set(names)):
                raise BackupError("archive contains duplicate member names")
            if any(not member.isfile() for member in members):
                raise BackupError("archive contains a non-file member")
            if DB_MEMBER not in names or MANIFEST_MEMBER not in names:
                raise BackupError("archive is missing the database or manifest")
            manifest_file = tar.extractfile(MANIFEST_MEMBER)
            if manifest_file is None:
                raise BackupError("archive manifest cannot be read")
            manifest = _validate_manifest(
                json.loads(manifest_file.read().decode("utf-8")))
            expected = _archive_names(manifest)
            if set(names) != expected:
                raise BackupError("archive members do not match the manifest")

            with tempfile.TemporaryDirectory(prefix="haxno-verify-") as temp:
                database_path = Path(temp) / DB_MEMBER
                source = tar.extractfile(DB_MEMBER)
                if source is None:
                    raise BackupError("archive database cannot be read")
                with source, database_path.open("wb") as destination:
                    shutil.copyfileobj(source, destination)
                if _sha256(database_path) != manifest["database"]["sha256"]:
                    raise BackupError("database digest does not match the manifest")
                result = _quick_check(database_path)
                if result != "ok":
                    raise BackupError(f"database quick_check failed: {result}")

            for entry in manifest["documents"]:
                member = DOCS_PREFIX + entry["name"]
                source = tar.extractfile(member)
                if source is None:
                    raise BackupError(f"document cannot be read: {entry['name']}")
                digest = hashlib.sha256()
                size = 0
                with source:
                    for chunk in iter(lambda: source.read(1024 * 1024), b""):
                        digest.update(chunk)
                        size += len(chunk)
                if size != entry["size"]:
                    raise BackupError(f"document size mismatch: {entry['name']}")
                if digest.hexdigest() != entry["sha256"]:
                    raise BackupError(f"document digest mismatch: {entry['name']}")
    except BackupError:
        raise
    except (OSError, tarfile.TarError, json.JSONDecodeError, UnicodeDecodeError) as exc:
        raise BackupError(f"not a valid backup archive: {exc}") from exc
    return manifest


def restore_archive(archive: str | Path, target: str | Path,
                    force: bool = False) -> dict:
    """Restore an archive into an empty directory (or ``--force``)."""
    manifest = verify_archive(archive)
    destination = Path(target)
    if destination.exists() and not destination.is_dir():
        raise BackupError(f"restore target is not a directory: {destination}")
    if destination.resolve() == Path.cwd().resolve():
        raise BackupError("refusing to restore into the current working directory")
    if destination.exists() and any(destination.iterdir()) and not force:
        raise BackupError("restore target is not empty; pass --force to overwrite")
    destination.mkdir(parents=True, exist_ok=True)

    with tarfile.open(archive, "r:gz") as tar:
        for member in tar.getmembers():
            if member.name == DB_MEMBER:
                relative = PurePosixPath(DB_MEMBER)
            elif member.name == MANIFEST_MEMBER:
                relative = PurePosixPath(MANIFEST_MEMBER)
            elif member.name.startswith(DOCS_PREFIX):
                relative = PurePosixPath(
                    DOCS_PREFIX, _safe_rel_name(member.name[len(DOCS_PREFIX):]))
            else:
                raise BackupError(f"unexpected archive member: {member.name}")
            output = destination.joinpath(*relative.parts)
            output.parent.mkdir(parents=True, exist_ok=True)
            source = tar.extractfile(member)
            if source is None:
                raise BackupError(f"cannot read archive member: {member.name}")
            with source, output.open("wb") as handle:
                shutil.copyfileobj(source, handle)

    restored_db = destination / DB_MEMBER
    if _sha256(restored_db) != manifest["database"]["sha256"]:
        raise BackupError("restored database digest does not match the manifest")
    result = _quick_check(restored_db)
    if result != "ok":
        raise BackupError(f"restored database quick_check failed: {result}")
    for entry in manifest["documents"]:
        restored = destination.joinpath(
            *PurePosixPath(DOCS_PREFIX, entry["name"]).parts)
        if not restored.is_file():
            raise BackupError(f"restored document is missing: {entry['name']}")
        if restored.stat().st_size != entry["size"]:
            raise BackupError(f"restored document size mismatch: {entry['name']}")
        if _sha256(restored) != entry["sha256"]:
            raise BackupError(f"restored document digest mismatch: {entry['name']}")
    return manifest


def prune_backups(backup_dir: str | Path, keep: int) -> list[str]:
    """Delete only old ``haxno-backup-*.tar.gz`` archives, newest kept."""
    if keep < 1:
        raise BackupError("keep must be at least 1")
    directory = Path(backup_dir)
    if not directory.exists():
        return []
    archives = sorted(
        directory.glob(f"{ARCHIVE_PREFIX}*{ARCHIVE_SUFFIX}"),
        key=lambda path: path.name, reverse=True)
    removed = []
    for old in archives[keep:]:
        old.unlink()
        removed.append(str(old))
    return removed


def _summary(manifest: dict) -> str:
    counts = manifest.get("counts") or {}
    return (f"{manifest.get('created_at', 'unknown time')} · "
            f"database {manifest['database']['size']} bytes · "
            f"{counts.get('documents', 0)} documents / "
            f"{counts.get('document_bytes', 0)} bytes")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Create, verify or restore a HAXNO Research Hub backup.")
    sub = parser.add_subparsers(dest="command", required=True)

    backup_parser = sub.add_parser("backup", help="create one verified archive")
    backup_parser.add_argument("--db", default="data/research_hub.db")
    backup_parser.add_argument("--documents", default="data/documents")
    backup_parser.add_argument("--backup-dir", default="data/backups")
    backup_parser.add_argument("--keep", type=int, default=14,
                               help="number of archives to keep (default 14)")
    backup_parser.add_argument("--copy-to", default=None,
                               help="mounted directory for an offsite copy")
    backup_parser.add_argument("--json", action="store_true")

    verify_parser = sub.add_parser("verify", help="verify an archive")
    verify_parser.add_argument("--archive", required=True)
    verify_parser.add_argument("--json", action="store_true")

    restore_parser = sub.add_parser("restore", help="restore into a directory")
    restore_parser.add_argument("--archive", required=True)
    restore_parser.add_argument("--target", required=True)
    restore_parser.add_argument("--force", action="store_true")
    restore_parser.add_argument("--json", action="store_true")

    args = parser.parse_args(argv)
    try:
        if args.command == "backup":
            result = create_backup(
                db_path=args.db, documents=args.documents,
                backup_dir=args.backup_dir, keep=args.keep,
                copy_to=args.copy_to)
            if args.json:
                print(json.dumps(result, indent=2, sort_keys=True))
            else:
                print(f"backup: {result['archive']}")
                print(f"  {result['documents']} documents, "
                      f"{result['document_bytes']} bytes")
                if result["copy"]:
                    print(f"  offsite copy: {result['copy']}")
                for old in result["pruned"]:
                    print(f"  pruned: {old}")
            return 0
        if args.command == "verify":
            manifest = verify_archive(args.archive)
            if args.json:
                print(json.dumps(manifest, indent=2, sort_keys=True))
            else:
                print(f"verified: {args.archive}")
                print(f"  {_summary(manifest)}")
            return 0
        manifest = restore_archive(
            args.archive, args.target, force=args.force)
        if args.json:
            print(json.dumps(manifest, indent=2, sort_keys=True))
        else:
            print(f"restored: {args.target}")
            print(f"  {_summary(manifest)}")
            print("  stop the service before replacing live data; "
                  "this command only writes files")
        return 0
    except BackupError as exc:
        print(f"backup: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
