"""AI 分析任务队列（sqlite 原型）。"""

from __future__ import annotations

import sqlite3
from dataclasses import dataclass
from datetime import datetime


@dataclass
class AITask:
    id: int
    photo_id: int
    file_path: str
    phase: str
    status: str
    created_at: str


def init_task_table(conn: sqlite3.Connection) -> None:
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS ai_task (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            photo_id INTEGER NOT NULL,
            file_path TEXT NOT NULL,
            phase TEXT NOT NULL,
            status TEXT NOT NULL,
            created_at TEXT NOT NULL
        )
        """
    )
    conn.commit()


def enqueue_task(conn: sqlite3.Connection, *, photo_id: int, file_path: str, phase: str) -> AITask:
    created_at = datetime.utcnow().strftime("%Y-%m-%d %H:%M:%S")
    cursor = conn.execute(
        "INSERT INTO ai_task(photo_id, file_path, phase, status, created_at) VALUES (?, ?, ?, 'PENDING', ?)",
        (photo_id, file_path, phase, created_at),
    )
    conn.commit()
    return AITask(int(cursor.lastrowid), photo_id, file_path, phase, "PENDING", created_at)


def pick_pending_task(conn: sqlite3.Connection) -> AITask | None:
    row = conn.execute(
        "SELECT id, photo_id, file_path, phase, status, created_at FROM ai_task WHERE status='PENDING' ORDER BY id LIMIT 1"
    ).fetchone()
    if not row:
        return None
    return AITask(id=row[0], photo_id=row[1], file_path=row[2], phase=row[3], status=row[4], created_at=row[5])


def mark_done(conn: sqlite3.Connection, task_id: int) -> None:
    conn.execute("UPDATE ai_task SET status='DONE' WHERE id=?", (task_id,))
    conn.commit()


def list_tasks(conn: sqlite3.Connection, limit: int = 100) -> list[AITask]:
    rows = conn.execute(
        "SELECT id, photo_id, file_path, phase, status, created_at FROM ai_task ORDER BY id DESC LIMIT ?",
        (limit,),
    ).fetchall()
    return [AITask(id=r[0], photo_id=r[1], file_path=r[2], phase=r[3], status=r[4], created_at=r[5]) for r in rows]
