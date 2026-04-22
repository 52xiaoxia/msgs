"""按时间范围导出照片 zip（标准库实现）。"""

from __future__ import annotations

import argparse
import sqlite3
import zipfile
from datetime import datetime
from pathlib import Path


def query_photo_paths(db_path: str, start_at: str, end_at: str) -> list[str]:
    conn = sqlite3.connect(db_path)
    try:
        cursor = conn.cursor()
        cursor.execute(
            """
            SELECT file_path
            FROM photo_record
            WHERE created_at >= ? AND created_at <= ?
            ORDER BY created_at ASC
            """,
            (start_at, end_at),
        )
        return [row[0] for row in cursor.fetchall()]
    finally:
        conn.close()


def export_zip(photo_paths: list[str], output_zip: str) -> Path:
    output = Path(output_zip)
    output.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(output, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        for p in photo_paths:
            path = Path(p)
            if path.exists() and path.is_file():
                zf.write(path, arcname=path.name)
    return output


def main() -> None:
    parser = argparse.ArgumentParser(description="按时间范围导出照片 zip")
    parser.add_argument("--db", required=True, help="sqlite 数据库路径")
    parser.add_argument("--start", required=True, help="开始时间，格式 YYYY-MM-DD HH:MM:SS")
    parser.add_argument("--end", required=True, help="结束时间，格式 YYYY-MM-DD HH:MM:SS")
    parser.add_argument("--out", required=True, help="zip 输出路径")
    args = parser.parse_args()

    # 仅做基础格式校验
    datetime.strptime(args.start, "%Y-%m-%d %H:%M:%S")
    datetime.strptime(args.end, "%Y-%m-%d %H:%M:%S")

    paths = query_photo_paths(args.db, args.start, args.end)
    out = export_zip(paths, args.out)
    print(f"Photos exported: {out}, count={len(paths)}")


if __name__ == "__main__":
    main()
