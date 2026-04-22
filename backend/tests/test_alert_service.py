import importlib
import sqlite3
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
alert = importlib.import_module("app.alert_service")


def test_create_list_and_mark_read() -> None:
    conn = sqlite3.connect(":memory:")
    try:
        alert.init_alert_table(conn)
        a = alert.create_alert(conn, level="HIGH", content="risk")
        assert a.id > 0

        rows = alert.list_alerts(conn, unread_only=True, limit=10)
        assert len(rows) == 1
        assert rows[0].is_read == 0

        alert.mark_read(conn, a.id)
        rows2 = alert.list_alerts(conn, unread_only=True, limit=10)
        assert len(rows2) == 0
    finally:
        conn.close()
