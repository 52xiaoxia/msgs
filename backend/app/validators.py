"""输入校验器（防注入/防越权）。"""

from __future__ import annotations

import re

ROLE_ALLOWLIST = {"SUPER_ADMIN", "ADMIN", "USER"}
ACCOUNT_PATTERN = re.compile(r"^[a-zA-Z0-9_]{4,32}$")


def ensure_role(role: str) -> str:
    if role not in ROLE_ALLOWLIST:
        raise ValueError("invalid role")
    return role


def ensure_account(account: str) -> str:
    if not ACCOUNT_PATTERN.fullmatch(account):
        raise ValueError("invalid account format")
    return account
