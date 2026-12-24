"""요청과 응답의 형식."""

from typing import Annotated

from pydantic import BaseModel, ConfigDict, Field, StringConstraints
from pydantic.alias_generators import to_camel

Name = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=50)]
Text = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=255)]
Description = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=500)]

MAX_ITEMS = 50


class RequestModel(BaseModel):
    # 이름이나 학번 같은 값이 섞여 들어오지 않도록 정해진 필드만 받는다.
    model_config = ConfigDict(extra="forbid", alias_generator=to_camel)


class Major(RequestModel):
    id: Name
    name: Name
    description: Description


class Answer(RequestModel):
    # null이면 전공이 없는 성향 문항이다.
    major_name: Name | None
    text: Text
    answer: Annotated[int, Field(strict=True, ge=1, le=5)]


class QuestionRequest(RequestModel):
    major: Major
    answers: Annotated[list[Answer], Field(max_length=MAX_ITEMS)]
    asked_texts: Annotated[list[Text], Field(max_length=MAX_ITEMS)]
    # 점수가 비슷해서 구분해야 하는 전공. 없으면 major만 보고 문항을 만든다.
    rival_major: Major | None = None


class ReasonRequest(RequestModel):
    major: Major
    answers: Annotated[list[Answer], Field(min_length=1, max_length=MAX_ITEMS)]


class QuestionResponse(BaseModel):
    text: str


class ReasonResponse(BaseModel):
    reason: str


class ErrorResponse(BaseModel):
    code: str
