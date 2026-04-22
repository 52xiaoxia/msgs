import base64
import importlib
import sqlite3
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
photo_service = importlib.import_module("app.photo_service")


def test_save_and_list_photo(tmp_path: Path) -> None:
    conn = sqlite3.connect(":memory:")
    try:
        photo_service.init_photo_table(conn)
        content = base64.b64encode(b"fakeimg").decode()
        rec = photo_service.save_photo_from_base64(
            conn,
            permit_id=1,
            phase="PROCESS",
            filename="test1.jpg",
            content_base64=content,
            root_dir=str(tmp_path),
        )
        assert Path(rec.file_path).exists()

        rows = photo_service.list_photos(conn, permit_id=1, limit=10)
        assert len(rows) == 1
        assert rows[0].phase == "PROCESS"
    finally:
        conn.close()


def test_reject_bad_filename() -> None:
    conn = sqlite3.connect(":memory:")
    try:
        photo_service.init_photo_table(conn)
        content = base64.b64encode(b"fakeimg").decode()
        try:
            photo_service.save_photo_from_base64(
                conn,
                permit_id=1,
                phase="PROCESS",
                filename="../../evil.jpg",
                content_base64=content,
                root_dir=".",
            )
            assert False, "should reject bad filename"
        except ValueError:
            pass
    finally:
        conn.close()
