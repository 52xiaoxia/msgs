import importlib.util
import sqlite3
import sys
from pathlib import Path

MODULE_PATH = Path(__file__).resolve().parents[1] / "scripts" / "query_permits_by_role.py"
spec = importlib.util.spec_from_file_location("query_permits_by_role", MODULE_PATH)
module = importlib.util.module_from_spec(spec)
assert spec and spec.loader
sys.modules[spec.name] = module
spec.loader.exec_module(module)

query = module.query


def test_query_by_role(tmp_path: Path) -> None:
    db = tmp_path / "work_safety.db"
    conn = sqlite3.connect(db)
    conn.execute(
        """
        CREATE TABLE work_permit (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            permit_no TEXT,
            team_id INTEGER,
            status TEXT,
            start_time TEXT
        )
        """
    )
    conn.executemany(
        "INSERT INTO work_permit(permit_no, team_id, status, start_time) VALUES (?, ?, ?, ?)",
        [
            ("A", 1, "IN_PROGRESS", "2026-03-30 08:00:00"),
            ("B", 1, "CLOSED", "2026-03-29 08:00:00"),
            ("C", 2, "IN_PROGRESS", "2026-03-30 09:00:00"),
        ],
    )
    conn.commit()
    conn.close()

    result_user = query(str(db), "USER", None, None, None)
    assert {x["permit_no"] for x in result_user} == {"A", "C"}

    result_admin = query(str(db), "ADMIN", 1, None, None)
    assert {x["permit_no"] for x in result_admin} == {"A", "B"}

    try:
        query(str(db), "USER' OR 1=1 --", None, None, None)
        assert False, "should reject invalid role"
    except ValueError:
        pass
