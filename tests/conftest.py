import pytest
from fastapi.testclient import TestClient

from app.config import Settings
from app.main import create_app

SERVER_KEY = "test-server-key"


@pytest.fixture
def client():
    settings = Settings(
        _env_file=None,
        cloudflare_account_id="account",
        cloudflare_api_token="token",
        cloudflare_model="model",
        ai_server_key=SERVER_KEY,
    )
    app = create_app(settings)
    with TestClient(app, headers={"X-API-Key": SERVER_KEY}) as client:
        yield client
