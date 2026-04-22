from pathlib import Path


def test_api_contract_contains_permit_lifecycle_endpoints() -> None:
    main_py = Path("app/main.py").read_text(encoding="utf-8")
    assert '"/api/permits"' in main_py
    assert '"/api/permits/{permit_id}/permit-no"' in main_py
    assert '"/api/permits/{permit_id}/start"' in main_py
    assert '"/api/permits/{permit_id}/finish"' in main_py
    assert '"/api/permits/{permit_id}/confirm"' in main_py


def test_api_contract_contains_summary_endpoint() -> None:
    main_py = Path("app/main.py").read_text(encoding="utf-8")
    assert '"/api/reports/summary"' in main_py
    assert '"/api/web/ongoing"' in main_py
    assert '"/api/web/permits"' in main_py
    assert '"/api/web/export/report"' in main_py
    assert '"/api/web/export/photos"' in main_py
    assert '"/api/web/users"' in main_py
    assert '"/api/web/users/{user_id}/role"' in main_py
    assert '"/api/web/users/{user_id}"' in main_py
    assert '"/api/web/users/{user_id}/reset-password"' in main_py
    assert '"/api/web/audit-logs"' in main_py
    assert '"/api/auth/login"' in main_py
    assert '"/api/auth/me"' in main_py
    assert '"/api/photos/upload"' in main_py
    assert '"/api/photos"' in main_py
    assert '"/api/ai/analyze-photo"' in main_py
    assert '"/api/ai/reports"' in main_py
    assert '"/api/web/settings"' in main_py
    assert '"/api/ai/tasks"' in main_py
    assert '"/api/ai/tasks/process-one"' in main_py
    assert '"/api/alerts"' in main_py
    assert '"/api/alerts/{alert_id}/read"' in main_py
