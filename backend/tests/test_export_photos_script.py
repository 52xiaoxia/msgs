import importlib.util
import sqlite3
import sys
import zipfile
from pathlib import Path

MODULE_PATH = Path(__file__).resolve().parents[1] / "scripts" / "export_photos_by_range.py"
spec = importlib.util.spec_from_file_location("export_photos_by_range", MODULE_PATH)
module = importlib.util.module_from_spec(spec)
assert spec and spec.loader
sys.modules[spec.name] = module
spec.loader.exec_module(module)

query_photo_paths = module.query_photo_paths
export_zip = module.export_zip


def test_query_and_export_zip(tmp_path: Path) -> None:
    db = tmp_path / "work_safety.db"
    conn = sqlite3.connect(db)
    conn.execute(
        """
        CREATE TABLE photo_record (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            file_path TEXT NOT NULL,
            created_at TEXT NOT NULL
        )
        """
    )

    p1 = tmp_path / "a.jpg"
    p1.write_bytes(b"fake-image-a")
    p2 = tmp_path / "b.jpg"
    p2.write_bytes(b"fake-image-b")

    conn.executemany(
        "INSERT INTO photo_record(file_path, created_at) VALUES (?, ?)",
        [
            (str(p1), "2026-03-02 10:00:00"),
            (str(p2), "2026-03-03 10:00:00"),
        ],
    )
    conn.commit()
    conn.close()

    paths = query_photo_paths(str(db), "2026-03-01 00:00:00", "2026-03-31 23:59:59")
    assert len(paths) == 2

    out_zip = tmp_path / "photos.zip"
    export_zip(paths, str(out_zip))
    assert out_zip.exists()

    with zipfile.ZipFile(out_zip, "r") as zf:
        assert set(zf.namelist()) == {"a.jpg", "b.jpg"}
