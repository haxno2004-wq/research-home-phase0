"""Data-guard sub-agent  -  read-only database, backup and log checks.

This agent never writes to the research database.  It verifies that the
expected schema exists, SQLite foreign keys are consistent, obvious orphan rows
are absent, the newest backup opens cleanly, and recent application logs do not
show repeated tracebacks.  Only counts and table names are stored.
"""
from __future__ import annotations

import re
import sqlite3
from datetime import datetime, timezone
from pathlib import Path

from ops.agents.base import Agent, check
from ops.models import AgentResult, now_iso, sanitize

EXPECTED_TABLES = {
    "admin_audit", "api_usage", "authorship_declarations",
    "comparison_matrices", "comparison_rows", "document_texts",
    "document_versions", "documents", "followed_authors", "invites",
    "journal_recommendations", "literature_items", "login_attempts",
    "orcid_imports", "orcid_work_map", "paper_events", "paper_references",
    "paper_sources", "papers", "search_cache", "sessions", "similarity_runs",
    "submission_packs", "users",
}
ORPHAN_QUERIES = (
    ("documents", "high",
     "SELECT COUNT(*) FROM documents d LEFT JOIN users u ON u.id=d.user_id "
     "WHERE u.id IS NULL"),
    ("paper_events", "high",
     "SELECT COUNT(*) FROM paper_events e LEFT JOIN papers p ON p.id=e.paper_id "
     "WHERE p.id IS NULL"),
    ("sessions", "medium",
     "SELECT COUNT(*) FROM sessions s LEFT JOIN users u ON u.id=s.user_id "
     "WHERE u.id IS NULL"),
    ("document_versions", "medium",
     "SELECT COUNT(*) FROM document_versions v LEFT JOIN documents d "
     "ON d.id=v.document_id WHERE d.id IS NULL"),
)


def _connect(path: Path):
    return sqlite3.connect(
        f"file:{path.as_posix()}?mode=ro", uri=True, timeout=10)


class DataGuardAgent(Agent):
    name = "data_guard"

    def run(self, config) -> AgentResult:
        started = now_iso()
        checks = []
        path = Path(config.research_db)
        if not path.exists():
            return AgentResult(
                agent=self.name, started_at=started, finished_at=now_iso(),
                checks=[check(
                    "data_guard.database", "Research database", "fail",
                    "critical", f"Database file {path.name} does not exist.",
                    remediation="Restore the research database before serving "
                                "users.")])
        try:
            con = _connect(path)
            try:
                tables = {row[0] for row in con.execute(
                    "SELECT name FROM sqlite_master WHERE type='table'")}
                missing = sorted(EXPECTED_TABLES - tables)
                if missing:
                    checks.append(check(
                        "data_guard.schema", "Database schema", "fail", "high",
                        f"{len(missing)} expected tables are missing: " +
                        ", ".join(missing[:8]),
                        evidence={"missing": missing},
                        remediation="Run the additive schema migration and "
                                    "restart the app."))
                else:
                    checks.append(check(
                        "data_guard.schema", "Database schema", "ok",
                        detail=f"All {len(EXPECTED_TABLES)} expected tables exist."))

                fk_rows = con.execute("PRAGMA foreign_key_check").fetchall()
                if fk_rows:
                    tables_involved = sorted({row[0] for row in fk_rows})[:8]
                    checks.append(check(
                        "data_guard.foreign_keys", "Foreign-key integrity",
                        "fail", "high",
                        f"{len(fk_rows)} foreign-key violations in: " +
                        ", ".join(tables_involved),
                        evidence={"violations": len(fk_rows),
                                  "tables": tables_involved},
                        remediation="Inspect the affected rows; restore from a "
                                    "verified backup if they are widespread."))
                else:
                    checks.append(check(
                        "data_guard.foreign_keys", "Foreign-key integrity", "ok",
                        detail="PRAGMA foreign_key_check returned no rows."))

                orphan_counts = {}
                for table, severity, query in ORPHAN_QUERIES:
                    if table not in tables:
                        continue
                    count = int(con.execute(query).fetchone()[0])
                    if count:
                        orphan_counts[table] = count
                if orphan_counts:
                    checks.append(check(
                        "data_guard.orphans", "Orphan rows", "fail",
                        "high" if any(table in ("documents", "paper_events")
                                      for table in orphan_counts) else "medium",
                        "Orphan rows found: " + ", ".join(
                            f"{table}={count}"
                            for table, count in sorted(orphan_counts.items())),
                        evidence={"counts": orphan_counts},
                        remediation="Do not delete blindly; inspect the orphan "
                                    "rows and restore from backup if needed."))
                else:
                    checks.append(check(
                        "data_guard.orphans", "Orphan rows", "ok",
                        detail="No orphan documents, events, sessions or versions."))
            finally:
                con.close()
        except sqlite3.Error as exc:
            checks.append(check(
                "data_guard.database", "Research database", "fail", "critical",
                sanitize(exc, path),
                remediation="Inspect the database file and restore the latest "
                            "verified backup if it is corrupt."))

        checks.append(self._backup_check(config))
        checks.append(self._log_check(config))
        return AgentResult(agent=self.name, started_at=started,
                           finished_at=now_iso(), checks=checks)

    def _backup_check(self, config) -> object:
        directory = Path(config.backup_dir)
        files = sorted(directory.glob("research_hub_*.db"),
                       key=lambda p: p.stat().st_mtime, reverse=True) \
            if directory.exists() else []
        if not files:
            return check(
                "data_guard.backup", "Verified backup", "fail", "high",
                "No verified research database backup was found.",
                remediation="Create one with `python -m research_hub.sentinel "
                            "backup` and confirm it opens.")
        latest = files[0]
        age_hours = round(
            (datetime.now(timezone.utc).timestamp() - latest.stat().st_mtime)
            / 3600, 1)
        if age_hours > config.thresholds.backup_max_age_hours:
            return check(
                "data_guard.backup", "Verified backup", "fail", "high",
                f"Newest backup is {age_hours} h old (limit "
                f"{config.thresholds.backup_max_age_hours} h).",
                evidence={"file": latest.name, "age_hours": age_hours},
                remediation="Fix the backup schedule and verify a restore.")
        try:
            con = _connect(latest)
            try:
                result = con.execute("PRAGMA quick_check").fetchone()
                detail = result[0] if result else "no result"
            finally:
                con.close()
        except sqlite3.Error as exc:
            return check(
                "data_guard.backup", "Verified backup", "fail", "critical",
                f"Newest backup cannot be opened: {sanitize(exc, latest)}",
                evidence={"file": latest.name},
                remediation="Discard the corrupt backup and create a new one.")
        if detail != "ok":
            return check(
                "data_guard.backup", "Verified backup", "fail", "critical",
                f"Newest backup failed quick_check: {detail}",
                evidence={"file": latest.name},
                remediation="Create a fresh backup and test a restore.")
        return check(
            "data_guard.backup", "Verified backup", "ok",
            detail=f"{latest.name} is {age_hours} h old and opens cleanly.",
            evidence={"file": latest.name, "age_hours": age_hours})

    def _log_check(self, config) -> object:
        path = Path(config.app_log)
        if not path.exists():
            return check(
                "data_guard.logs", "Application log", "skip",
                detail=f"{path.name} is not present yet.")
        try:
            with path.open("rb") as handle:
                handle.seek(0, 2)
                size = handle.tell()
                handle.seek(max(0, size - 131072))
                text = handle.read().decode("utf-8", errors="replace")
        except OSError as exc:
            return check("data_guard.logs", "Application log", "fail", "medium",
                         sanitize(exc, path))
        tracebacks = text.count("Traceback (most recent call last):")
        errors = len(re.findall(r"\bERROR\b", text))
        if tracebacks >= config.thresholds.log_error_threshold:
            return check(
                "data_guard.logs", "Application log", "fail", "high",
                f"{tracebacks} tracebacks in the recent log tail "
                f"(threshold {config.thresholds.log_error_threshold}); "
                f"{errors} ERROR markers.",
                evidence={"tracebacks": tracebacks, "errors": errors},
                remediation="Read the sanitized traceback signatures in the log; "
                            "fix the recurring failure, do not clear the log.")
        return check(
            "data_guard.logs", "Application log", "ok",
            detail=f"{tracebacks} tracebacks and {errors} ERROR markers in the "
                   f"recent tail (threshold {config.thresholds.log_error_threshold}).",
            evidence={"tracebacks": tracebacks, "errors": errors})
