"""One-off hygiene script: removes rows that unit tests wrote to the live DB
before the temp-database fixture existed. Safe to re-run (no-op when clean)."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from core.database import connect  # noqa: E402

def main():
    con = connect()
    try:
        cur = con.cursor()
        cur.execute("DELETE FROM projects WHERE id='test_project'")
        cur.execute("DELETE FROM metrics_daily WHERE key LIKE 'test_%'")
        cur.execute("DELETE FROM task_runs WHERE task_name IN "
                    "('unit-test','unit-test-job','hub-test','api-smoke','bad-csv') "
                    "OR module_id='test_project'")
        cur.execute("DELETE FROM events WHERE message LIKE '%test%'")
        con.commit()
        projects = [r[0] for r in cur.execute("SELECT id FROM projects")]
        print("cleaned. remaining projects:", projects)
    finally:
        con.close()

if __name__ == "__main__":
    main()
