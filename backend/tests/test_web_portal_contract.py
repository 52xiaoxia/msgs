from pathlib import Path


def test_web_portal_contract_has_three_roles() -> None:
    content = Path("contracts/web_portal_api.md").read_text(encoding="utf-8")
    assert "SUPER_ADMIN" in content
    assert "ADMIN" in content
    assert "USER" in content


def test_web_portal_contract_has_export_endpoints() -> None:
    content = Path("contracts/web_portal_api.md").read_text(encoding="utf-8")
    assert "/api/web/export/report" in content
    assert "/api/web/export/photos" in content
    assert "/api/web/settings" in content
    assert "/api/ai/tasks" in content
    assert "/api/alerts" in content
    assert "/api/web/users/{id}/reset-password" in content
    assert "/api/web/users/{id}" in content
