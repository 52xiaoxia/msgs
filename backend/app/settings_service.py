"""系统设置服务：本地/云端 AI 模式与云端配置。"""

from __future__ import annotations

import sqlite3
from dataclasses import dataclass

DEFAULTS = {
    "ai_mode": "local",  # local|cloud
    "qwen_api_base": "",
    "qwen_api_key": "",
    "qwen_model": "qwen-vl-max",
}


@dataclass
class SystemSettings:
    ai_mode: str
    qwen_api_base: str
    qwen_api_key: str
    qwen_model: str


def init_settings_table(conn: sqlite3.Connection) -> None:
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS system_settings (
            k TEXT PRIMARY KEY,
            v TEXT NOT NULL
        )
        """
    )
    conn.commit()
    for k, v in DEFAULTS.items():
        conn.execute("INSERT OR IGNORE INTO system_settings(k, v) VALUES (?, ?)", (k, v))
    conn.commit()


def get_settings(conn: sqlite3.Connection) -> SystemSettings:
    init_settings_table(conn)
    rows = dict(conn.execute("SELECT k, v FROM system_settings").fetchall())
    return SystemSettings(
        ai_mode=rows.get("ai_mode", "local"),
        qwen_api_base=rows.get("qwen_api_base", ""),
        qwen_api_key=rows.get("qwen_api_key", ""),
        qwen_model=rows.get("qwen_model", "qwen-vl-max"),
    )


def update_settings(conn: sqlite3.Connection, *, ai_mode: str, qwen_api_base: str, qwen_api_key: str, qwen_model: str) -> None:
    if ai_mode not in {"local", "cloud"}:
        raise ValueError("invalid ai_mode")
    values = {
        "ai_mode": ai_mode,
        "qwen_api_base": qwen_api_base,
        "qwen_api_key": qwen_api_key,
        "qwen_model": qwen_model,
    }
    for k, v in values.items():
        conn.execute("INSERT INTO system_settings(k, v) VALUES (?, ?) ON CONFLICT(k) DO UPDATE SET v=excluded.v", (k, v))
    conn.commit()
