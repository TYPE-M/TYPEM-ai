from typing import Annotated

from fastapi import APIRouter, Depends, Request, Security

from app import prompts, validators
from app.ai.base import AIClient
from app.auth import api_key_docs
from app.generator import AIUnavailableError, generate
from app.schemas import (
    ErrorResponse,
    QuestionRequest,
    QuestionResponse,
    ReasonRequest,
    ReasonResponse,
)

router = APIRouter(
    prefix="/v1",
    dependencies=[Security(api_key_docs)],
    responses={status: {"model": ErrorResponse} for status in (401, 422, 503)},
)


def get_ai(request: Request) -> AIClient:
    return request.app.state.ai


AI = Annotated[AIClient, Depends(get_ai)]


@router.post("/questions")
async def create_question(body: QuestionRequest, ai: AI) -> QuestionResponse:
    """전공 하나에 대한 새 문항을 1개 만든다."""
    text = await generate(ai, prompts.question(body), lambda text: validators.question(text, body))
    return QuestionResponse(text=text)


@router.post("/reasons")
async def create_reason(body: ReasonRequest, ai: AI) -> ReasonResponse:
    """1위 전공의 추천 이유를 만든다."""
    evidence = prompts.reason_evidence(body)
    if not any(answer.major_name == body.major.name for answer in evidence):
        # 근거가 없는데 AI를 부르면 이유를 지어낼 수 있다. Spring 서버의 기본 문구를 쓰게 한다.
        raise AIUnavailableError
    text = await generate(
        ai,
        prompts.reason(body, evidence),
        lambda text: validators.reason(text, body, evidence),
    )
    return ReasonResponse(reason=text)
