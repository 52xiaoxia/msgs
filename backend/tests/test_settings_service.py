import importlib
import sqlite3
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
settings = importlib.import_module("app.settings_service")


def test_get_and_update_settings() -> None:
    conn = sqlite3.connect(":memory:")
    try:
        s = settings.get_settings(conn)
        assert s.ai_mode == "local"

        settings.update_settings(
            conn,
            ai_mode="cloud",
            qwen_api_base="https://dashscope.aliyuncs.com/mock",
            qwen_api_key="abc",
            qwen_model="qwen-vl-max",
        )
        s2 = settings.get_settings(conn)
        assert s2.ai_mode == "cloud"
        assert s2.qwen_api_base.startswith("https://")
    finally:
        conn.close()
