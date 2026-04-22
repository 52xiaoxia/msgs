from pathlib import Path


def test_sql_schema_keeps_permit_no_nullable_contract() -> None:
    schema = Path("../sql/schema.sql").resolve().read_text(encoding="utf-8")
    assert "permit_no VARCHAR(64) NULL" in schema
    assert "password_md5 CHAR(32) NOT NULL" in schema
    assert "uk_user_account" in schema


def test_prompt_template_contains_cleanup_template() -> None:
    prompt_doc = Path("../prompts/qwen_vl_prompts.md").resolve().read_text(encoding="utf-8")
    assert "工完场清检查" in prompt_doc
