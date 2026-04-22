"""按月份导出作业统计 CSV（可被 Excel 打开）。

依赖：仅 Python 标准库。
"""

from __future__ import annotations

import argparse
import csv
import sqlite3
from dataclasses import dataclass
from pathlib import Path


@dataclass
class ReportRow:
    month: str
    total_permits: int
    closed_permits: int
    in_progress_permits: int
    abnormal_permits: int


def query_monthly_stats(db_path: str, month: str) -> ReportRow:
    conn = sqlite3.connect(db_path)
    try:
        cursor = conn.cursor()
        cursor.execute(
            """
            SELECT
              COUNT(*) AS total,
              SUM(CASE WHEN status='CLOSED' THEN 1 ELSE 0 END) AS closed,
              SUM(CASE WHEN status='IN_PROGRESS' THEN 1 ELSE 0 END) AS in_progress,
              SUM(CASE WHEN status='ABNORMAL' THEN 1 ELSE 0 END) AS abnormal
            FROM work_permit
            WHERE strftime('%Y-%m', created_at) = ?
            """,
            (month,),
        )
        total, closed, in_progress, abnormal = cursor.fetchone()
        return ReportRow(
            month=month,
            total_permits=total or 0,
            closed_permits=closed or 0,
            in_progress_permits=in_progress or 0,
            abnormal_permits=abnormal or 0,
        )
    finally:
        conn.close()


def export_csv(row: ReportRow, output_path: str) -> Path:
    out = Path(output_path)
    out.parent.mkdir(parents=True, exist_ok=True)
    with out.open("w", newline="", encoding="utf-8-sig") as f:
        writer = csv.writer(f)
        writer.writerow(["月份", "作业票总数", "已闭环", "进行中", "异常"])
        writer.writerow(
            [
                row.month,
                row.total_permits,
                row.closed_permits,
                row.in_progress_permits,
                row.abnormal_permits,
            ]
        )
    return out


def main() -> None:
    parser = argparse.ArgumentParser(description="导出月度作业统计 CSV")
    parser.add_argument("--db", required=True, help="sqlite 数据库路径")
    parser.add_argument("--month", required=True, help="月份，格式 YYYY-MM")
    parser.add_argument("--out", required=True, help="CSV 输出路径")
    args = parser.parse_args()

    row = query_monthly_stats(args.db, args.month)
    path = export_csv(row, args.out)
    print(f"Report generated: {path}")


if __name__ == "__main__":
    main()
