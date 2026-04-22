"""告警服务：保存并查询风险告警。"""

from __future__ import annotations

import sqlite3
from dataclasses import dataclass
from datetime import datetime


@dataclass
class Alert:
    id: int
    level: str
    content: str
    is_read: int
    created_at: str


def init_alert_table(conn: sqlite3.Connection) -> None:
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS alert_message (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            level TEXT NOT NULL,
            content TEXT NOT NULL,
            is_read INTEGER NOT NULL DEFAULT 0,
            created_at TEXT NOT NULL
        )
        """
    )
    conn.commit()


def create_alert(conn: sqlite3.Connection, *, level: str, content: str) -> Alert:
    created_at = datetime.utcnow().strftime("%Y-%m-%d %H:%M:%S")
    cursor = conn.execute(
        "INSERT INTO alert_message(level, content, is_read, created_at) VALUES (?, ?, 0, ?)",
        (level, content, created_at),
    )
    conn.commit()
    return Alert(id=int(cursor.lastrowid), level=level, content=content, is_read=0, created_at=created_at)


def list_alerts(conn: sqlite3.Connection, unread_only: bool = False, limit: int = 100) -> list[Alert]:
    if unread_only:
        rows = conn.execute(
            "SELECT id, level, content, is_read, created_at FROM alert_message WHERE is_read=0 ORDER BY id DESC LIMIT ?",
            (limit,),
        ).fetchall()
    else:
        rows = conn.execute(
            "SELECT id, level, content, is_read, created_at FROM alert_message ORDER BY id DESC LIMIT ?",
            (limit,),
        ).fetchall()
    return [Alert(id=r[0], level=r[1], content=r[2], is_read=r[3], created_at=r[4]) for r in rows]


def mark_read(conn: sqlite3.Connection, alert_id: int) -> None:
    conn.execute("UPDATE alert_message SET is_read=1 WHERE id=?", (alert_id,))
    conn.commit()
