import importlib.util
import sys
from pathlib import Path

MODULE_PATH = Path(__file__).resolve().parents[1] / "app" / "security.py"
spec = importlib.util.spec_from_file_location("security", MODULE_PATH)
module = importlib.util.module_from_spec(spec)
assert spec and spec.loader
sys.modules[spec.name] = module
spec.loader.exec_module(module)

md5_hex = module.md5_hex
verify_md5 = module.verify_md5


def test_md5_hex_stable() -> None:
    digest1 = md5_hex("13800138000")
    digest2 = md5_hex("13800138000")
    assert digest1 == digest2
    assert len(digest1) == 32


def test_verify_md5() -> None:
    digest = md5_hex("admin123")
    assert verify_md5("admin123", digest)
    assert not verify_md5("admin124", digest)
