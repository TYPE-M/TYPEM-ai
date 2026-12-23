"""AI 제공자가 지켜야 하는 형식. 다른 AI로 바꿀 때는 AIClient를 새로 구현한다."""

from dataclasses import dataclass
from typing import Protocol


@dataclass(frozen=True)
class Prompt:
    system: str
    user: str
    max_tokens: int
    temperature: float


@dataclass(frozen=True)
class Completion:
    text: str
    input_tokens: int = 0
    output_tokens: int = 0


class AIError(Exception):
    """AI를 쓸 수 없다. 메시지는 로그에 남으므로 키나 응답 원문을 넣지 않는다."""


class AIQuotaExceededError(AIError):
    """무료 사용량을 모두 썼다."""


class AIClient(Protocol):
    async def complete(self, prompt: Prompt) -> Completion: ...
