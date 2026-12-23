"""AI로 문장을 만들고 검사한다. 규칙에 어긋나면 한 번만 다시 만든다."""

import asyncio
import dataclasses
import logging
from collections.abc import Callable

from app.ai.base import AIClient, AIError, Prompt
from app.validators import InvalidTextError

logger = logging.getLogger(__name__)

MAX_ATTEMPTS = 2
# 응답을 돌려주는 시간까지 합쳐 6초를 넘지 않도록 조금 짧게 잡는다.
TIME_LIMIT_SECONDS = 5.8


class AIUnavailableError(Exception):
    """쓸 수 있는 문장을 만들지 못했다. 503으로 응답한다."""


async def generate(
    ai: AIClient,
    prompt: Prompt,
    validate: Callable[[str], str],
    time_limit: float = TIME_LIMIT_SECONDS,
) -> str:
    """validate는 다듬은 문장을 돌려주거나 InvalidTextError를 던진다."""
    try:
        async with asyncio.timeout(time_limit):
            return await _generate(ai, prompt, validate)
    except TimeoutError:
        logger.warning("AI 실패: 전체 시간 초과")
    except AIError as error:
        logger.warning("AI 실패: %s", error)
    raise AIUnavailableError


async def _generate(ai: AIClient, prompt: Prompt, validate: Callable[[str], str]) -> str:
    current = prompt
    for attempt in range(1, MAX_ATTEMPTS + 1):
        completion = await ai.complete(current)
        try:
            return validate(completion.text)
        except InvalidTextError as error:
            # 문장은 남기지 않고 어긴 규칙만 남긴다.
            logger.info("문장 검사 실패 (%d/%d): %s", attempt, MAX_ATTEMPTS, error)
            current = dataclasses.replace(
                prompt,
                user=f"{prompt.user}\n\n방금 만든 문장은 규칙에 어긋났습니다: {error}. "
                "규칙을 모두 지켜 새로 쓰세요.",
            )
    raise AIError("규칙에 맞는 문장을 만들지 못함")
