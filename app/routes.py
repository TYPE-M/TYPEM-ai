from typing import Annotated

from fastapi import APIRouter, Depends, Request, Security

from app import prompts, validators
from app.ai.base import AIClient
from app.auth import api_key_docs
from app.generator import generate
from app.schemas import (
    ErrorResponse,
    QuestionRequest,
    QuestionResponse,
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
