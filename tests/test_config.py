import pytest
from pydantic import ValidationError

from app.config import Settings


def test_missing_setting_does_not_print_secrets(monkeypatch):
    for name in ("CLOUDFLARE_ACCOUNT_ID", "CLOUDFLARE_MODEL", "AI_SERVER_KEY"):
        monkeypatch.delenv(name, raising=False)
    monkeypatch.setenv("CLOUDFLARE_API_TOKEN", "very-secret")
    with pytest.raises(ValidationError) as raised:
        Settings(_env_file=None)
    assert "very-secret" not in str(raised.value)


def test_empty_server_key_is_rejected():
    with pytest.raises(ValidationError):
        Settings(
            _env_file=None,
            cloudflare_account_id="a",
            cloudflare_api_token="t",
            cloudflare_model="m",
            ai_server_key="",
        )
