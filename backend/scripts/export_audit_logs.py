"""导出审计日志 CSV。"""

from __future__ import annotations

import argparse
import csv
import sqlite3
from pathlib import Path


def export_audit_logs(db_path: str, out_csv: str, limit: int = 1000) -> Path:
    conn = sqlite3.connect(db_path)
    try:
        rows = conn.execute(
            "SELECT id, action, operator, target, detail, created_at FROM audit_log ORDER BY id DESC LIMIT ?",
            (limit,),
        ).fetchall()
    finally:
        conn.close()

    out = Path(out_csv)
    out.parent.mkdir(parents=True, exist_ok=True)
    with out.open("w", newline="", encoding="utf-8-sig") as f:
        w = csv.writer(f)
        w.writerow(["ID", "动作", "操作人", "目标", "明细", "时间"])
        w.writerows(rows)
    return out


def main() -> None:
    parser = argparse.ArgumentParser(description="导出审计日志")
    parser.add_argument("--db", required=True)
    parser.add_argument("--out", required=True)
    parser.add_argument("--limit", type=int, default=1000)
    args = parser.parse_args()

    out = export_audit_logs(args.db, args.out, args.limit)
    print(f"audit logs exported: {out}")


if __name__ == "__main__":
    main()
