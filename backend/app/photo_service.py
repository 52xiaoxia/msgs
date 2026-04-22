"""照片上传与查询服务（本地文件系统 + sqlite 索引）。"""

from __future__ import annotations

import base64
import re
import sqlite3
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path

SAFE_NAME = re.compile(r"^[a-zA-Z0-9._-]{1,128}$")


@dataclass
class PhotoRecord:
    id: int
    permit_id: int
    phase: str
    file_path: str
    created_at: str


def init_photo_table(conn: sqlite3.Connection) -> None:
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS photo_record (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            permit_id INTEGER NOT NULL,
            phase TEXT NOT NULL,
            file_path TEXT NOT NULL,
            created_at TEXT NOT NULL
        )
        """
    )
    conn.commit()


def _safe_filename(filename: str) -> str:
    if not SAFE_NAME.fullmatch(filename):
        raise ValueError("invalid filename")
    return filename


def save_photo_from_base64(
    conn: sqlite3.Connection,
    *,
    permit_id: int,
    phase: str,
    filename: str,
    content_base64: str,
    root_dir: str,
) -> PhotoRecord:
    _safe_filename(filename)
    if phase not in {"PROCESS", "CLEANUP"}:
        raise ValueError("invalid phase")

    raw = base64.b64decode(content_base64)
    day = datetime.utcnow().strftime("%Y%m%d")
    out_dir = Path(root_dir) / day
    out_dir.mkdir(parents=True, exist_ok=True)
    out = out_dir / filename
    out.write_bytes(raw)

    created_at = datetime.utcnow().strftime("%Y-%m-%d %H:%M:%S")
    cursor = conn.execute(
        "INSERT INTO photo_record(permit_id, phase, file_path, created_at) VALUES (?, ?, ?, ?)",
        (permit_id, phase, str(out), created_at),
    )
    conn.commit()
    rid = int(cursor.lastrowid)
    return PhotoRecord(rid, permit_id, phase, str(out), created_at)


def list_photos(conn: sqlite3.Connection, permit_id: int | None = None, limit: int = 100) -> list[PhotoRecord]:
    if permit_id is None:
        rows = conn.execute(
            "SELECT id, permit_id, phase, file_path, created_at FROM photo_record ORDER BY id DESC LIMIT ?",
            (limit,),
        ).fetchall()
    else:
        rows = conn.execute(
            "SELECT id, permit_id, phase, file_path, created_at FROM photo_record WHERE permit_id=? ORDER BY id DESC LIMIT ?",
            (permit_id, limit),
        ).fetchall()
    return [PhotoRecord(id=r[0], permit_id=r[1], phase=r[2], file_path=r[3], created_at=r[4]) for r in rows]
