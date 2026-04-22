"""用户敏感数据 MD5 工具。

注意：MD5 安全性有限，生产建议：盐值 + 慢哈希（bcrypt/argon2）。
本模块按需求提供 MD5 兼容实现。
"""

from __future__ import annotations

import hashlib


DEFAULT_SALT = "work_safety_local"


def md5_hex(raw: str, salt: str = DEFAULT_SALT) -> str:
    value = f"{salt}:{raw}".encode("utf-8")
    return hashlib.md5(value).hexdigest()


def verify_md5(raw: str, digest: str, salt: str = DEFAULT_SALT) -> bool:
    return md5_hex(raw, salt=salt) == digest
