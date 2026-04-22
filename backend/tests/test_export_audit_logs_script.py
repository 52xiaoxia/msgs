import importlib.util
import sqlite3
import sys
from pathlib import Path

MODULE_PATH = Path(__file__).resolve().parents[1] / "scripts" / "export_audit_logs.py"
spec = importlib.util.spec_from_file_location("export_audit_logs", MODULE_PATH)
module = importlib.util.module_from_spec(spec)
assert spec and spec.loader
sys.modules[spec.name] = module
spec.loader.exec_module(module)

export_audit_logs = module.export_audit_logs


def test_export_audit_logs(tmp_path: Path) -> None:
    db = tmp_path / "audit.db"
    conn = sqlite3.connect(db)
    conn.execute(
        "CREATE TABLE audit_log (id INTEGER PRIMARY KEY AUTOINCREMENT, action TEXT, operator TEXT, target TEXT, detail TEXT, created_at TEXT)"
    )
    conn.execute(
        "INSERT INTO audit_log(action, operator, target, detail, created_at) VALUES ('CREATE_USER','SUPER_ADMIN','user:1','ADMIN','2026-03-31 09:00:00')"
    )
    conn.commit()
    conn.close()

    out = tmp_path / "audit.csv"
    export_audit_logs(str(db), str(out), 100)
    content = out.read_text(encoding="utf-8-sig")
    assert "CREATE_USER" in content
