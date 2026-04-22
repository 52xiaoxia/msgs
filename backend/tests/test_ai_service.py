import importlib
import sqlite3
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
ai = importlib.import_module("app.ai_service")


def test_analyze_photo_rules() -> None:
    level, text, sug = ai.analyze_photo("/tmp/nohelmet_1.jpg", "PROCESS")
    assert level == "HIGH"
    assert "高风险" in text

    level2, _, _ = ai.analyze_photo("/tmp/normal.jpg", "CLEANUP")
    assert level2 == "LOW"

    level3, text3, _ = ai.analyze_photo_with_settings(
        "/tmp/normal.jpg",
        "PROCESS",
        ai_mode="cloud",
        qwen_api_base="",
        qwen_api_key="",
        qwen_model="qwen-vl-max",
    )
    assert level3 == "MEDIUM"
    assert "云端模式已开启但配置不完整" in text3


def test_save_and_list_ai_report() -> None:
    conn = sqlite3.connect(":memory:")
    try:
        ai.init_ai_table(conn)
        rec = ai.save_ai_report(
            conn,
            photo_id=1,
            risk_level="MEDIUM",
            report_text="test",
            suggestion="check",
        )
        assert rec.id > 0
        rows = ai.list_ai_reports(conn, photo_id=1, limit=10)
        assert len(rows) == 1
        assert rows[0].risk_level == "MEDIUM"
    finally:
        conn.close()
