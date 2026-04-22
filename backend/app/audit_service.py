"""审计日志服务：记录关键操作，支持导出。"""

from __future__ import annotations

import sqlite3
from dataclasses import dataclass
from datetime import datetime


@dataclass
class AuditEvent:
    id: int
    action: str
    operator: str
    target: str
    created_at: str


def init_audit_table(conn: sqlite3.Connection) -> None:
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS audit_log (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            action TEXT NOT NULL,
            operator TEXT NOT NULL,
            target TEXT NOT NULL,
            detail TEXT,
            created_at TEXT NOT NULL
        )
        """
    )
    conn.commit()


def log_event(
    conn: sqlite3.Connection,
    *,
    action: str,
    operator: str,
    target: str,
    detail: str = "",
) -> int:
    created_at = datetime.utcnow().strftime("%Y-%m-%d %H:%M:%S")
    cursor = conn.execute(
        "INSERT INTO audit_log(action, operator, target, detail, created_at) VALUES (?, ?, ?, ?, ?)",
        (action, operator, target, detail, created_at),
    )
    conn.commit()
    return int(cursor.lastrowid)


def list_events(conn: sqlite3.Connection, limit: int = 100) -> list[AuditEvent]:
    rows = conn.execute(
        "SELECT id, action, operator, target, created_at FROM audit_log ORDER BY id DESC LIMIT ?",
        (limit,),
    ).fetchall()
    return [AuditEvent(id=r[0], action=r[1], operator=r[2], target=r[3], created_at=r[4]) for r in rows]
