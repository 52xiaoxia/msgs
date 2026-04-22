import importlib
import sqlite3
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

user_service = importlib.import_module("app.user_service")


def test_create_list_and_update_user() -> None:
    conn = sqlite3.connect(":memory:")
    try:
        user_service.init_user_table(conn)
        user_id = user_service.create_user(
            conn,
            account="admin1",
            password="admin123",
            mobile="13800138000",
            name="张三",
            role="ADMIN",
            team_id=1,
        )
        assert user_id > 0

        users = user_service.list_users(conn)
        assert len(users) == 1
        assert users[0].account == "admin1"
        assert users[0].role == "ADMIN"
        assert users[0].status == "ACTIVE"
        assert users[0].created_at

        user_service.update_user_role(conn, user_id, "USER")
        users2 = user_service.list_users(conn)
        assert users2[0].role == "USER"
        authed = user_service.authenticate_user(conn, "admin1", "admin123")
        assert authed is not None
        assert authed.account == "admin1"
        assert user_service.authenticate_user(conn, "admin1", "badpass") is None

        row = conn.execute(
            "SELECT password_md5, mobile_md5, name_md5 FROM user WHERE id=?", (user_id,)
        ).fetchone()
        assert all(len(x) == 32 for x in row)
    finally:
        conn.close()


def test_update_user_and_password_reset() -> None:
    conn = sqlite3.connect(":memory:")
    try:
        user_service.init_user_table(conn)
        user_id = user_service.create_user(
            conn,
            account="worker01",
            password="worker123",
            mobile="13800138001",
            name="李四",
            role="USER",
            team_id=2,
        )
        user_service.update_user(conn, user_id, role="ADMIN", team_id=9, status="DISABLED")
        rows = user_service.list_users(conn, role="ADMIN", status="DISABLED", keyword="worker", limit=10, offset=0)
        assert len(rows) == 1
        assert rows[0].team_id == 9
        assert user_service.authenticate_user(conn, "worker01", "worker123") is None

        user_service.reset_password(conn, user_id, "newpass9")
        user_service.update_user(conn, user_id, role="ADMIN", team_id=9, status="ACTIVE")
        assert user_service.authenticate_user(conn, "worker01", "worker123") is None
        assert user_service.authenticate_user(conn, "worker01", "newpass9") is not None
    finally:
        conn.close()


def test_reject_invalid_account_or_role() -> None:
    conn = sqlite3.connect(":memory:")
    try:
        user_service.init_user_table(conn)
        try:
            user_service.create_user(
                conn,
                account="bad';drop table user;--",
                password="admin123",
                mobile="13800138000",
                name="张三",
                role="ADMIN",
                team_id=1,
            )
            assert False, "should reject invalid account"
        except ValueError:
            pass

        try:
            user_service.update_user_role(conn, 1, "ADMIN';--")
            assert False, "should reject invalid role"
        except ValueError:
            pass
        try:
            user_service.update_user(conn, 1, role="ADMIN", team_id=1, status="UNKNOWN")
            assert False, "should reject invalid status"
        except ValueError:
            pass
        try:
            user_service.reset_password(conn, 1, "123")
            assert False, "should reject short password"
        except ValueError:
            pass
    finally:
        conn.close()
