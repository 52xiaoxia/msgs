import importlib
import sys
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

module = importlib.import_module("app.web_portal_service")
rbac_module = importlib.import_module("app.rbac")

PermitItem = module.PermitItem
query_ongoing_companywide = module.query_ongoing_companywide
query_permits_for_user = module.query_permits_for_user
can_export = module.can_export
Role = rbac_module.Role
SessionUser = rbac_module.SessionUser


def test_query_ongoing_companywide() -> None:
    permits = [
        PermitItem("A", 1, "IN_PROGRESS", datetime(2026, 3, 30, 8, 0, 0)),
        PermitItem("B", 2, "CLOSED", datetime(2026, 3, 29, 9, 0, 0)),
    ]
    result = query_ongoing_companywide(permits)
    assert len(result) == 1
    assert result[0].permit_no == "A"


def test_query_permits_for_admin_and_user() -> None:
    permits = [
        PermitItem("A", 1, "IN_PROGRESS", datetime(2026, 3, 30, 8, 0, 0)),
        PermitItem("B", 1, "CLOSED", datetime(2026, 3, 29, 9, 0, 0)),
        PermitItem("C", 2, "IN_PROGRESS", datetime(2026, 3, 30, 10, 0, 0)),
    ]
    admin = SessionUser(user_id=2, role=Role.ADMIN, team_id=1)
    user = SessionUser(user_id=3, role=Role.USER)

    admin_result = query_permits_for_user(admin, permits)
    assert {p.permit_no for p in admin_result} == {"A", "B"}

    user_result = query_permits_for_user(user, permits)
    assert {p.permit_no for p in user_result} == {"A", "C"}


def test_can_export() -> None:
    assert can_export(SessionUser(1, Role.SUPER_ADMIN))
    assert can_export(SessionUser(2, Role.ADMIN, team_id=1))
    assert not can_export(SessionUser(3, Role.USER))
