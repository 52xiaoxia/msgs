"""轻量签名令牌服务（HMAC-SHA256，无第三方依赖）。"""

from __future__ import annotations

import base64
import hashlib
import hmac
import json
import time

DEFAULT_SECRET = "work_safety_secret"


def _b64(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).decode().rstrip("=")


def _unb64(data: str) -> bytes:
    pad = "=" * (-len(data) % 4)
    return base64.urlsafe_b64decode((data + pad).encode())


def issue_token(payload: dict, secret: str = DEFAULT_SECRET, ttl_seconds: int = 3600) -> str:
    body = payload.copy()
    body["exp"] = int(time.time()) + ttl_seconds
    raw = json.dumps(body, separators=(",", ":"), ensure_ascii=False).encode()
    sig = hmac.new(secret.encode(), raw, hashlib.sha256).digest()
    return f"{_b64(raw)}.{_b64(sig)}"


def verify_token(token: str, secret: str = DEFAULT_SECRET) -> dict:
    try:
        body_b64, sig_b64 = token.split(".", 1)
    except ValueError as exc:
        raise ValueError("invalid token format") from exc

    raw = _unb64(body_b64)
    sig = _unb64(sig_b64)
    expected = hmac.new(secret.encode(), raw, hashlib.sha256).digest()
    if not hmac.compare_digest(sig, expected):
        raise ValueError("invalid token signature")

    payload = json.loads(raw.decode())
    if int(payload.get("exp", 0)) <= int(time.time()):
        raise ValueError("token expired")
    return payload
