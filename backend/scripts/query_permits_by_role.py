"""按角色查询作业票（用于网页端接口落地前联调）。"""

from __future__ import annotations

import argparse
import json
import sqlite3
import sys
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from app.validators import ensure_role


def query(db: str, role: str, team_id: int | None, start_at: str | None, end_at: str | None) -> list[dict]:
    ensure_role(role)
    conn = sqlite3.connect(db)
    conn.row_factory = sqlite3.Row
    try:
        sql = "SELECT permit_no, team_id, status, start_time FROM work_permit WHERE 1=1"
        args: list[object] = []

        if role == "USER":
            sql += " AND status='IN_PROGRESS'"
        elif role == "ADMIN":
            sql += " AND team_id=?"
            args.append(team_id)

        if start_at:
            sql += " AND start_time>=?"
            args.append(start_at)
        if end_at:
            sql += " AND start_time<=?"
            args.append(end_at)

        sql += " ORDER BY start_time DESC"
        rows = conn.execute(sql, args).fetchall()
        return [dict(r) for r in rows]
    finally:
        conn.close()


def main() -> None:
    parser = argparse.ArgumentParser(description="按角色查询作业票")
    parser.add_argument("--db", required=True)
    parser.add_argument("--role", required=True, choices=["SUPER_ADMIN", "ADMIN", "USER"])
    parser.add_argument("--team-id", type=int, default=None)
    parser.add_argument("--start", default=None)
    parser.add_argument("--end", default=None)
    args = parser.parse_args()

    if args.start:
        datetime.strptime(args.start, "%Y-%m-%d %H:%M:%S")
    if args.end:
        datetime.strptime(args.end, "%Y-%m-%d %H:%M:%S")

    result = query(args.db, args.role, args.team_id, args.start, args.end)
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
