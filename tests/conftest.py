import asyncio

import pytest
from fastapi.testclient import TestClient

from app.ai.base import Completion, Prompt
from app.config import Settings
from app.main import create_app

SERVER_KEY = "test-server-key"


class FakeAI:
    """정해 둔 결과를 차례로 돌려준다. 결과가 예외면 던진다."""

    def __init__(self):
        self.results: list[str | Exception] = []
        self.prompts: list[Prompt] = []
        self.delay = 0.0

    async def complete(self, prompt: Prompt) -> Completion:
        self.prompts.append(prompt)
        await asyncio.sleep(self.delay)
        result = self.results.pop(0)
        if isinstance(result, Exception):
            raise result
        return Completion(text=result)


@pytest.fixture
def ai() -> FakeAI:
    return FakeAI()


@pytest.fixture
def client(ai):
    settings = Settings(
        _env_file=None,
        cloudflare_account_id="account",
        cloudflare_api_token="token",
        cloudflare_model="model",
        ai_server_key=SERVER_KEY,
    )
    app = create_app(settings)
    with TestClient(app, headers={"X-API-Key": SERVER_KEY}) as client:
        app.state.ai = ai
        yield client


@pytest.fixture
def question_body() -> dict:
    return {
        "major": {"id": "frontend", "name": "프론트엔드", "description": "웹 화면을 만듭니다."},
        "answers": [
            {"majorName": "프론트엔드", "text": "나는 화면을 꾸미는 일이 좋다.", "answer": 5},
            {"majorName": None, "text": "나는 여러 친구와 함께 만드는 것이 좋다.", "answer": 4},
        ],
        "askedTexts": ["나는 화면을 꾸미는 일이 좋다."],
    }


@pytest.fixture
def rival_major() -> dict:
    return {"id": "uiux", "name": "디자인", "description": "쓰기 편한 화면을 설계합니다."}


@pytest.fixture
def reason_body(question_body) -> dict:
    return {key: value for key, value in question_body.items() if key != "askedTexts"}
