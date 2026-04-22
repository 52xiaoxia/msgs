from __future__ import annotations

from dataclasses import dataclass
from enum import Enum


class Role(str, Enum):
    SUPER_ADMIN = "SUPER_ADMIN"
    ADMIN = "ADMIN"
    USER = "USER"


@dataclass
class SessionUser:
    user_id: int
    role: Role
    team_id: int | None = None


def can_manage_users(user: SessionUser) -> bool:
    return user.role == Role.SUPER_ADMIN


def can_edit_permit(user: SessionUser, permit_team_id: int) -> bool:
    if user.role == Role.SUPER_ADMIN:
        return True
    if user.role == Role.ADMIN and user.team_id == permit_team_id:
        return True
    return False


def can_view_ongoing_companywide(user: SessionUser) -> bool:
    # 三种角色都允许查看全公司“进行中”作业
    return user.role in {Role.SUPER_ADMIN, Role.ADMIN, Role.USER}


def permit_visible_for_user(user: SessionUser, permit_status: str, permit_team_id: int) -> bool:
    """网页端权限过滤：

    - SUPER_ADMIN: 查看全部。
    - ADMIN: 仅查看本班组全部状态数据。
    - USER: 仅查看全公司进行中的作业。
    """
    if user.role == Role.SUPER_ADMIN:
        return True
    if user.role == Role.ADMIN:
        return user.team_id == permit_team_id
    return permit_status == "IN_PROGRESS"
