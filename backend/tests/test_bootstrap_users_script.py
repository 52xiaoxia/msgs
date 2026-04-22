import importlib.util
import sqlite3
import subprocess
import sys
from pathlib import Path


def test_bootstrap_users_script(tmp_path: Path) -> None:
    db_path = tmp_path / "users.db"
    script = Path(__file__).resolve().parents[1] / "scripts" / "bootstrap_users.py"
    result = subprocess.run(
        [sys.executable, str(script), "--db", str(db_path)],
        check=True,
        capture_output=True,
        text=True,
    )
    assert "users initialized" in result.stdout

    conn = sqlite3.connect(db_path)
    try:
        rows = conn.execute("SELECT account, role FROM user ORDER BY id").fetchall()
        assert [r[0] for r in rows] == ["superadmin", "admin_team1", "user_view"]
    finally:
        conn.close()
