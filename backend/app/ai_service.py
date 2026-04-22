"""本地 AI 分析服务原型（可替换为真实 Qwen-VL HTTP 调用）。"""

from __future__ import annotations

import sqlite3
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from urllib import request
import json


@dataclass
class AIReport:
    id: int
    photo_id: int
    risk_level: str
    report_text: str
    suggestion: str
    created_at: str


def init_ai_table(conn: sqlite3.Connection) -> None:
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS ai_report (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            photo_id INTEGER NOT NULL,
            risk_level TEXT NOT NULL,
            report_text TEXT NOT NULL,
            suggestion TEXT NOT NULL,
            created_at TEXT NOT NULL
        )
        """
    )
    conn.commit()


def analyze_photo(file_path: str, phase: str) -> tuple[str, str, str]:
    """基于文件名/阶段做原型分析，后续可替换为真实模型调用。"""
    name = Path(file_path).name.lower()
    if "unsafe" in name or "nohelmet" in name:
        return (
            "HIGH",
            "检测到疑似未佩戴防护或存在高风险动作。",
            "立即停止作业，补齐安全防护后复工。",
        )
    if phase == "CLEANUP":
        return (
            "LOW",
            "现场基本整洁，未见明显遗留物。",
            "建议二次复核边角区域。",
        )
    return (
        "MEDIUM",
        "画面存在一般风险因素，建议监管复核。",
        "请确认安全带挂点、工具摆放与临边防护。",
    )


def analyze_photo_with_settings(
    file_path: str,
    phase: str,
    *,
    ai_mode: str,
    qwen_api_base: str,
    qwen_api_key: str,
    qwen_model: str,
) -> tuple[str, str, str]:
    if ai_mode != "cloud":
        return analyze_photo(file_path, phase)

    if not qwen_api_base or not qwen_api_key:
        return ("MEDIUM", "云端模式已开启但配置不完整，已回退本地规则分析。", "请补齐云端地址与 API Key。")

    try:
        payload = json.dumps(
            {"model": qwen_model, "image_path": file_path, "phase": phase},
            ensure_ascii=False,
        ).encode("utf-8")
        req = request.Request(
            url=qwen_api_base.rstrip("/") + "/analyze",
            data=payload,
            headers={"Content-Type": "application/json", "Authorization": f"Bearer {qwen_api_key}"},
            method="POST",
        )
        with request.urlopen(req, timeout=5) as resp:
            data = json.loads(resp.read().decode("utf-8"))
        return (
            data.get("risk_level", "MEDIUM"),
            data.get("report_text", "云端分析完成。"),
            data.get("suggestion", "请根据云端建议整改。"),
        )
    except Exception:
        return ("MEDIUM", "云端分析调用失败，已回退本地规则分析。", "请检查云端接口可达性和密钥配置。")


def save_ai_report(
    conn: sqlite3.Connection,
    *,
    photo_id: int,
    risk_level: str,
    report_text: str,
    suggestion: str,
) -> AIReport:
    created_at = datetime.utcnow().strftime("%Y-%m-%d %H:%M:%S")
    cursor = conn.execute(
        "INSERT INTO ai_report(photo_id, risk_level, report_text, suggestion, created_at) VALUES (?, ?, ?, ?, ?)",
        (photo_id, risk_level, report_text, suggestion, created_at),
    )
    conn.commit()
    rid = int(cursor.lastrowid)
    return AIReport(rid, photo_id, risk_level, report_text, suggestion, created_at)


def list_ai_reports(conn: sqlite3.Connection, photo_id: int | None = None, limit: int = 100) -> list[AIReport]:
    if photo_id is None:
        rows = conn.execute(
            "SELECT id, photo_id, risk_level, report_text, suggestion, created_at FROM ai_report ORDER BY id DESC LIMIT ?",
            (limit,),
        ).fetchall()
    else:
        rows = conn.execute(
            "SELECT id, photo_id, risk_level, report_text, suggestion, created_at FROM ai_report WHERE photo_id=? ORDER BY id DESC LIMIT ?",
            (photo_id, limit),
        ).fetchall()
    return [AIReport(id=r[0], photo_id=r[1], risk_level=r[2], report_text=r[3], suggestion=r[4], created_at=r[5]) for r in rows]
