import pytest

from app import validators
from app.prompts import reason_evidence
from app.schemas import QuestionRequest, ReasonRequest

MAJOR = {"id": "ios", "name": "iOS", "description": "Apple 기기의 앱을 만듭니다."}
ANSWERS = [
    {"majorName": "iOS", "text": "나는 작은 부분까지 매끄럽게 다듬는 것이 좋다.", "answer": 5},
    {"majorName": "게임 개발", "text": "나는 새로운 놀이 규칙을 만드는 것이 좋다.", "answer": 2},
]
QUESTION = QuestionRequest.model_validate(
    {"major": MAJOR, "answers": ANSWERS, "askedTexts": ["나는 휴대폰을 자주 살펴보는 편이다."]}
)
REASON = ReasonRequest.model_validate({"major": MAJOR, "answers": ANSWERS})


def check_reason(text: str) -> str:
    return validators.reason(text, REASON, reason_evidence(REASON))


@pytest.mark.parametrize(
    "text",
    [
        "나는 손에 쥐는 물건을 직접 써 보는 것이 좋다.",
        "나는 생활에 필요한 도구를 만들어 보고 싶다.",
        "나는 설명서를 꼼꼼히 읽는 편이다.",
        "나는 다시 발견하는 재미가 있는 놀이가 즐겁다.",
        "나는 새로운 기계에 관심이 많다.",
        "나는 어려운 일도 끝까지 해낼 수 있다.",
        "나는 컴퓨터가 꺼져도 자료가 남는 까닭이 궁금하다.",
    ],
)
def test_good_questions(text):
    assert validators.question(text, QUESTION) == text


def test_question_is_cleaned():
    raw = ' "나는 물건을 직접 써 보는 것이 좋다"\n'
    assert validators.question(raw, QUESTION) == "나는 물건을 직접 써 보는 것이 좋다."


@pytest.mark.parametrize(
    "text",
    [
        "",
        "물건을 직접 써 보는 것이 좋다.",
        "나는 물건을 직접 써 보는 것이 좋을까?",
        "나는 물건을 직접 써 보는 것이 싫다.",
        "나는 어제 물건을 직접 써 봤다.",
        "나는 물건을 " + "아주 " * 30 + "자주 써 보는 것이 좋다.",
        "나는 물건을 쓰는 것이 좋다. 나는 만드는 것도 좋다.",
        "나는 물건을 쓰는 것이 좋고 직접 만드는 것도 좋다.",
        "나는 물건을 직접 써 보는 것을 좋다.",
        "나는 application을 만드는 것이 좋다.",
        "나는 物件을 만드는 것이 좋다.",
        "나는 게임 개발을 해 보고 싶다.",
        "나는 알고리즘을 짜는 것이 좋다.",
        "나는 바보 같은 장난을 치는 것이 좋다.",
        "나는 꺼져 버리라는 말을 하는 것이 좋다.",
        "나는 휴대폰을 자주 살펴보는 편이다.",
        "나는 휴대폰을 자주, 살펴보는 편이다.",
        "나는 작은 부분까지 매끄럽게 다듬는 것이 좋다.",
    ],
)
def test_bad_questions(text):
    with pytest.raises(validators.InvalidTextError):
        validators.question(text, QUESTION)


@pytest.mark.parametrize(
    "text",
    [
        "작은 부분까지 다듬는 것이 좋다고 답했어요. 그래서 iOS가 잘 어울려요.",
        "‘나는 작은 부분까지 매끄럽게 다듬는 것이 좋다.’에 높은 점수를 줬어요. iOS를 추천해요!",
        "작은 부분을 다듬는 감성적인 작업을 좋아하시네요. Apple 앱을 만드는 iOS와 잘 맞습니다.",
    ],
)
def test_good_reasons(text):
    assert check_reason(text) == text


@pytest.mark.parametrize(
    "text",
    [
        "",
        "작은 부분까지 다듬는 것이 좋다고 답했어요.",
        "작은 부분을 다듬어요. 좋아요. 잘 맞아요. 추천해요.",
        "작은 부분을 다듬는 것이 좋다. 그래서 iOS가 어울린다.",
        "작은 부분을 다듬는 것이 좋다고 답했어요. iOS를 고르면 취업이 잘 돼요.",
        "작은 부분을 다듬는 것이 좋다고 답했어요. 성적도 오를 거예요.",
        "작은 부분을 다듬는 것이 좋다고 답했어요. 게임 개발보다 iOS가 어울려요.",
        "작은 부분을 다듬는 것이 좋다고 답했어요. 정말 perfect한 전공이에요.",
        "운동을 잘한다고 답했어요. 그래서 iOS가 어울려요.",
        "작은 부분을 다듬는 것이 좋다고 답했어요. " + "정말 " * 100 + "어울려요.",
        "작은 부분을 다듬는 것이 좋다고 답했어요. 그래서 iOS가",
    ],
)
def test_bad_reasons(text):
    with pytest.raises(validators.InvalidTextError):
        check_reason(text)
