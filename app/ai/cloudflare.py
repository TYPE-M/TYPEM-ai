"""Cloudflare Workers AI 호출.

주소와 형식: https://developers.cloudflare.com/workers-ai/configuration/open-ai-compatibility/
에러 코드: https://developers.cloudflare.com/workers-ai/platform/errors/
"""

import httpx

from app.ai.base import AIError, AIQuotaExceededError, Completion, Prompt

BASE_URL = "https://api.cloudflare.com/client/v4/accounts"
# 문서에는 3036으로 나오지만 실제로는 4006이 온다.
QUOTA_EXCEEDED_CODES = {3036, 4006}

# 답하기 전에 추론하는 모델. 추론은 느리고 출력 토큰을 많이 써서 끈다.
REASONING_MODELS = {
    "@cf/google/gemma-4-26b-a4b-it",
    "@cf/zai-org/glm-4.7-flash",
}


class CloudflareClient:
    def __init__(self, http: httpx.AsyncClient, account_id: str, api_token: str, model: str):
        self._http = http
        self._url = f"{BASE_URL}/{account_id}/ai/v1/chat/completions"
        self._headers = {"Authorization": f"Bearer {api_token}"}
        self._model = model

    async def complete(self, prompt: Prompt) -> Completion:
        try:
            response = await self._http.post(
                self._url, headers=self._headers, json=self._body(prompt)
            )
        except httpx.TimeoutException:
            raise AIError("timeout") from None
        except httpx.HTTPError as error:
            raise AIError(type(error).__name__) from None

        data = _json(response)
        if response.status_code != 200:
            codes = _error_codes(data)
            if QUOTA_EXCEEDED_CODES.intersection(codes):
                raise AIQuotaExceededError("quota exceeded")
            raise AIError(f"status={response.status_code} codes={codes}")
        return _completion(data)

    def _body(self, prompt: Prompt) -> dict:
        body = {
            "model": self._model,
            "messages": [
                {"role": "system", "content": prompt.system},
                {"role": "user", "content": prompt.user},
            ],
            "temperature": prompt.temperature,
        }
        # 모델마다 토큰 제한 필드 이름이 다르다. (각 모델 문서의 입력 스키마)
        if self._model in REASONING_MODELS:
            body["max_completion_tokens"] = prompt.max_tokens
            body["chat_template_kwargs"] = {"enable_thinking": False}
        else:
            body["max_tokens"] = prompt.max_tokens
        return body


def _json(response: httpx.Response) -> object:
    try:
        return response.json()
    except ValueError:
        return None


def _error_codes(data: object) -> list[int]:
    errors = data.get("errors") if isinstance(data, dict) else None
    if not isinstance(errors, list):
        return []
    codes = [error.get("code") for error in errors if isinstance(error, dict)]
    return [code for code in codes if isinstance(code, int)]


def _completion(data: object) -> Completion:
    try:
        text = data["choices"][0]["message"]["content"] or ""
        usage = data.get("usage") or {}
        completion = Completion(
            text=text,
            input_tokens=usage.get("prompt_tokens") or 0,
            output_tokens=usage.get("completion_tokens") or 0,
        )
    except AttributeError, IndexError, KeyError, TypeError:
        raise AIError("unexpected response format") from None
    if not isinstance(text, str):
        raise AIError("unexpected response format")
    return completion
