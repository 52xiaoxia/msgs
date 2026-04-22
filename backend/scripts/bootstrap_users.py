"""初始化网页端三类账号（超级管理员/管理员/普通用户）。"""

from __future__ import annotations

import argparse
import sqlite3
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.user_service import create_user, init_user_table, list_users


def main() -> None:
    parser = argparse.ArgumentParser(description="初始化用户")
    parser.add_argument("--db", required=True)
    args = parser.parse_args()

    conn = sqlite3.connect(args.db)
    try:
        init_user_table(conn)
        create_user(
            conn,
            account="superadmin",
            password="superadmin123",
            mobile="13800000000",
            name="超级管理员",
            role="SUPER_ADMIN",
            team_id=None,
        )
        create_user(
            conn,
            account="admin_team1",
            password="admin123",
            mobile="13800000001",
            name="班组管理员",
            role="ADMIN",
            team_id=1,
        )
        create_user(
            conn,
            account="user_view",
            password="user123",
            mobile="13800000002",
            name="普通用户",
            role="USER",
            team_id=None,
        )
        print(f"users initialized: {len(list_users(conn))}")
    finally:
        conn.close()


if __name__ == "__main__":
    main()
