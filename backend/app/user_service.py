"""用户管理服务（sqlite 版本，便于本地联调）。"""

from __future__ import annotations

import sqlite3
from dataclasses import dataclass
from datetime import datetime

from .security import md5_hex
from .validators import ensure_account, ensure_role


@dataclass
class UserRecord:
    id: int
    account: str
    role: str
    team_id: int | None
    status: str
    created_at: str


def init_user_table(conn: sqlite3.Connection) -> None:
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS user (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            account TEXT UNIQUE NOT NULL,
            name_md5 TEXT,
            mobile_md5 TEXT,
            password_md5 TEXT NOT NULL,
            role TEXT NOT NULL,
            team_id INTEGER,
            status TEXT NOT NULL DEFAULT 'ACTIVE',
            created_at TEXT NOT NULL DEFAULT '',
            updated_at TEXT NOT NULL DEFAULT ''
        )
        """
    )
    existing_cols = {row[1] for row in conn.execute("PRAGMA table_info(user)").fetchall()}
    if "status" not in existing_cols:
        conn.execute("ALTER TABLE user ADD COLUMN status TEXT NOT NULL DEFAULT 'ACTIVE'")
    if "created_at" not in existing_cols:
        conn.execute("ALTER TABLE user ADD COLUMN created_at TEXT NOT NULL DEFAULT ''")
    if "updated_at" not in existing_cols:
        conn.execute("ALTER TABLE user ADD COLUMN updated_at TEXT NOT NULL DEFAULT ''")
    conn.commit()


def create_user(
    conn: sqlite3.Connection,
    *,
    account: str,
    password: str,
    mobile: str,
    name: str,
    role: str,
    team_id: int | None,
) -> int:
    ensure_account(account)
    ensure_role(role)
    now = datetime.utcnow().strftime("%Y-%m-%d %H:%M:%S")
    cursor = conn.execute(
        """
        INSERT INTO user(account, name_md5, mobile_md5, password_md5, role, team_id, status, created_at, updated_at)
        VALUES (?, ?, ?, ?, ?, ?, 'ACTIVE', ?, ?)
        """,
        (
            account,
            md5_hex(name),
            md5_hex(mobile),
            md5_hex(password),
            role,
            team_id,
            now,
            now,
        ),
    )
    conn.commit()
    return int(cursor.lastrowid)


def list_users(
    conn: sqlite3.Connection,
    *,
    role: str | None = None,
    status: str | None = None,
    keyword: str | None = None,
    limit: int = 100,
    offset: int = 0,
) -> list[UserRecord]:
    sql = "SELECT id, account, role, team_id, status, created_at FROM user WHERE 1=1"
    params: list[object] = []
    if role:
        ensure_role(role)
        sql += " AND role=?"
        params.append(role)
    if status:
        if status not in {"ACTIVE", "DISABLED"}:
            raise ValueError("invalid status")
        sql += " AND status=?"
        params.append(status)
    if keyword:
        sql += " AND account LIKE ?"
        params.append(f"%{keyword}%")
    sql += " ORDER BY id LIMIT ? OFFSET ?"
    params.extend([min(max(limit, 1), 500), max(offset, 0)])
    rows = conn.execute(sql, tuple(params)).fetchall()
    return [UserRecord(id=r[0], account=r[1], role=r[2], team_id=r[3], status=r[4], created_at=r[5]) for r in rows]


def get_user_by_id(conn: sqlite3.Connection, user_id: int) -> UserRecord | None:
    row = conn.execute("SELECT id, account, role, team_id, status, created_at FROM user WHERE id=?", (user_id,)).fetchone()
    if not row:
        return None
    return UserRecord(id=row[0], account=row[1], role=row[2], team_id=row[3], status=row[4], created_at=row[5])


def update_user_role(conn: sqlite3.Connection, user_id: int, role: str) -> None:
    ensure_role(role)
    now = datetime.utcnow().strftime("%Y-%m-%d %H:%M:%S")
    conn.execute("UPDATE user SET role=?, updated_at=? WHERE id=?", (role, now, user_id))
    conn.commit()


def update_user(conn: sqlite3.Connection, user_id: int, *, role: str, team_id: int | None, status: str) -> None:
    ensure_role(role)
    if status not in {"ACTIVE", "DISABLED"}:
        raise ValueError("invalid status")
    now = datetime.utcnow().strftime("%Y-%m-%d %H:%M:%S")
    conn.execute(
        "UPDATE user SET role=?, team_id=?, status=?, updated_at=? WHERE id=?",
        (role, team_id, status, now, user_id),
    )
    conn.commit()


def reset_password(conn: sqlite3.Connection, user_id: int, new_password: str) -> None:
    if len(new_password) < 6:
        raise ValueError("password too short")
    now = datetime.utcnow().strftime("%Y-%m-%d %H:%M:%S")
    conn.execute(
        "UPDATE user SET password_md5=?, updated_at=? WHERE id=?",
        (md5_hex(new_password), now, user_id),
    )
    conn.commit()


def authenticate_user(conn: sqlite3.Connection, account: str, password: str) -> UserRecord | None:
    ensure_account(account)
    row = conn.execute("SELECT id, account, role, team_id, password_md5, status, created_at FROM user WHERE account=?", (account,)).fetchone()
    if not row:
        return None
    if row[5] != "ACTIVE":
        return None
    if md5_hex(password) != row[4]:
        return None
    return UserRecord(id=row[0], account=row[1], role=row[2], team_id=row[3], status=row[5], created_at=row[6])
