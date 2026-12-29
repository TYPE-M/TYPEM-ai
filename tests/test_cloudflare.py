import asyncio
import json

import httpx
import pytest

from app.ai.base import AIError, AIQuotaExceededError, Completion, Prompt
from app.ai.cloudflare import CloudflareClient

PROMPT = Prompt(system="규칙", user="자료", max_tokens=100, temperature=0.5)
GEMMA = "@cf/google/gemma-4-26b-a4b-it"


def complete(handler, model="some-model") -> Completion:
    async def run():
        async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as http:
            return await CloudflareClient(http, "acc", "tok", model).complete(PROMPT)

    return asyncio.run(run())


def test_request_and_response():
    requests = []

    def handler(request):
        requests.append(request)
        return httpx.Response(
            200,
            json={
                "choices": [{"message": {"content": "문장"}}],
                "usage": {"prompt_tokens": 10, "completion_tokens": 3},
            },
        )

    assert complete(handler) == Completion("문장", 10, 3)
    request = requests[0]
    assert str(request.url) == (
        "https://api.cloudflare.com/client/v4/accounts/acc/ai/v1/chat/completions"
    )
    assert request.headers["Authorization"] == "Bearer tok"
    body = json.loads(request.content)
    assert body["model"] == "some-model"
    assert [message["role"] for message in body["messages"]] == ["system", "user"]
    assert body["max_tokens"] == 100


def test_reasoning_is_turned_off():
    bodies = []

    def handler(request):
        bodies.append(json.loads(request.content))
        return httpx.Response(200, json={"choices": [{"message": {"content": None}}]})

    assert complete(handler, GEMMA).text == ""
    assert bodies[0]["chat_template_kwargs"] == {"enable_thinking": False}
    assert bodies[0]["max_completion_tokens"] == 100


@pytest.mark.parametrize("code", [3036, 4006])
def test_quota_exceeded(code):
    def handler(request):
        return httpx.Response(429, json={"errors": [{"code": code, "message": "..."}]})

    with pytest.raises(AIQuotaExceededError):
        complete(handler)


@pytest.mark.parametrize(
    "response",
    [
        httpx.Response(429, json={"errors": [{"code": 3040}]}),
        httpx.Response(500, text="<html>"),
        httpx.Response(200, text="not json"),
        httpx.Response(200, json=[]),
        httpx.Response(200, json={"choices": []}),
        httpx.Response(200, json={"choices": [{"message": {"content": {"a": 1}}}]}),
    ],
)
def test_other_failures(response):
    with pytest.raises(AIError):
        complete(lambda request: response)


@pytest.mark.parametrize("error", [httpx.ReadTimeout("secret"), httpx.ConnectError("secret")])
def test_network_errors_do_not_leak_details(error):
    def handler(request):
        raise error

    with pytest.raises(AIError) as raised:
        complete(handler)
    assert "secret" not in str(raised.value)
