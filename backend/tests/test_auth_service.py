import importlib
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
auth = importlib.import_module("app.auth_service")


def test_issue_and_verify_token() -> None:
    token = auth.issue_token({"account": "admin1", "role": "ADMIN"}, ttl_seconds=60)
    payload = auth.verify_token(token)
    assert payload["account"] == "admin1"
    assert payload["role"] == "ADMIN"


def test_expired_token() -> None:
    token = auth.issue_token({"account": "admin1"}, ttl_seconds=1)
    time.sleep(1.1)
    try:
        auth.verify_token(token)
        assert False, "token should be expired"
    except ValueError:
        pass
