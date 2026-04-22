"""网页端权限与查询服务（纯 Python，可被 FastAPI 路由层复用）。"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from typing import Iterable

from .rbac import Role, SessionUser, permit_visible_for_user


@dataclass
class PermitItem:
    permit_no: str
    team_id: int
    status: str
    start_time: datetime | None


def query_ongoing_companywide(permits: Iterable[PermitItem]) -> list[PermitItem]:
    return [p for p in permits if p.status == "IN_PROGRESS"]


def query_permits_for_user(
    user: SessionUser,
    permits: Iterable[PermitItem],
    start_at: datetime | None = None,
    end_at: datetime | None = None,
) -> list[PermitItem]:
    result: list[PermitItem] = []
    for p in permits:
        if not permit_visible_for_user(user, p.status, p.team_id):
            continue
        if start_at and p.start_time and p.start_time < start_at:
            continue
        if end_at and p.start_time and p.start_time > end_at:
            continue
        result.append(p)
    return result


def can_export(user: SessionUser) -> bool:
    return user.role in {Role.SUPER_ADMIN, Role.ADMIN}
