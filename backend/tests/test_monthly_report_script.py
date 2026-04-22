import sqlite3
import importlib.util
import sys
from pathlib import Path

MODULE_PATH = Path(__file__).resolve().parents[1] / "scripts" / "generate_monthly_report.py"
spec = importlib.util.spec_from_file_location("generate_monthly_report", MODULE_PATH)
module = importlib.util.module_from_spec(spec)
assert spec and spec.loader
sys.modules[spec.name] = module
spec.loader.exec_module(module)

export_csv = module.export_csv
query_monthly_stats = module.query_monthly_stats


def test_query_and_export_monthly_report(tmp_path: Path) -> None:
    db = tmp_path / "work_safety.db"
    conn = sqlite3.connect(db)
    conn.execute(
        """
        CREATE TABLE work_permit (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            status TEXT NOT NULL,
            created_at TEXT NOT NULL
        )
        """
    )
    conn.executemany(
        "INSERT INTO work_permit(status, created_at) VALUES (?, ?)",
        [
            ("CLOSED", "2026-03-02 10:00:00"),
            ("IN_PROGRESS", "2026-03-03 10:00:00"),
            ("ABNORMAL", "2026-03-04 10:00:00"),
            ("CLOSED", "2026-02-01 10:00:00"),
        ],
    )
    conn.commit()
    conn.close()

    row = query_monthly_stats(str(db), "2026-03")
    assert row.total_permits == 3
    assert row.closed_permits == 1
    assert row.in_progress_permits == 1
    assert row.abnormal_permits == 1

    out = tmp_path / "report.csv"
    export_csv(row, str(out))
    assert out.exists()
    content = out.read_text(encoding="utf-8-sig")
    assert "2026-03" in content
