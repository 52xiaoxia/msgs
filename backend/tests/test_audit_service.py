import importlib
import sqlite3
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
audit_service = importlib.import_module("app.audit_service")


def test_log_and_list_events() -> None:
    conn = sqlite3.connect(":memory:")
    try:
        audit_service.init_audit_table(conn)
        audit_service.log_event(conn, action="CREATE_USER", operator="SUPER_ADMIN", target="user:1")
        audit_service.log_event(conn, action="UPDATE_ROLE", operator="SUPER_ADMIN", target="user:2")
        events = audit_service.list_events(conn, limit=10)
        assert len(events) == 2
        assert events[0].action in {"UPDATE_ROLE", "CREATE_USER"}
    finally:
        conn.close()
