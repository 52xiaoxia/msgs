import importlib.util
import sys
from pathlib import Path

MODULE_PATH = Path(__file__).resolve().parents[1] / "app" / "rbac.py"
spec = importlib.util.spec_from_file_location("rbac", MODULE_PATH)
module = importlib.util.module_from_spec(spec)
assert spec and spec.loader
sys.modules[spec.name] = module
spec.loader.exec_module(module)

Role = module.Role
SessionUser = module.SessionUser
can_manage_users = module.can_manage_users
can_edit_permit = module.can_edit_permit
permit_visible_for_user = module.permit_visible_for_user


def test_super_admin_permissions() -> None:
    user = SessionUser(user_id=1, role=Role.SUPER_ADMIN)
    assert can_manage_users(user)
    assert can_edit_permit(user, permit_team_id=999)
    assert permit_visible_for_user(user, "CLOSED", permit_team_id=2)


def test_admin_permissions() -> None:
    user = SessionUser(user_id=2, role=Role.ADMIN, team_id=10)
    assert not can_manage_users(user)
    assert can_edit_permit(user, permit_team_id=10)
    assert not can_edit_permit(user, permit_team_id=11)
    assert permit_visible_for_user(user, "CLOSED", permit_team_id=10)
    assert not permit_visible_for_user(user, "IN_PROGRESS", permit_team_id=11)


def test_user_permissions() -> None:
    user = SessionUser(user_id=3, role=Role.USER)
    assert not can_manage_users(user)
    assert not can_edit_permit(user, permit_team_id=10)
    assert permit_visible_for_user(user, "IN_PROGRESS", permit_team_id=10)
    assert not permit_visible_for_user(user, "CLOSED", permit_team_id=10)
