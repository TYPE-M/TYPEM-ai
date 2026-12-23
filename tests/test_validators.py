import pytest

from app import validators
from app.schemas import QuestionRequest

MAJOR = {"id": "ios", "name": "iOS", "description": "Apple 기기의 앱을 만듭니다."}
ANSWERS = [
    {"majorName": "iOS", "text": "나는 작은 부분까지 매끄럽게 다듬는 것이 좋다.", "answer": 5},
    {"majorName": "게임 개발", "text": "나는 새로운 놀이 규칙을 만드는 것이 좋다.", "answer": 2},
]
QUESTION = QuestionRequest.model_validate(
    {"major": MAJOR, "answers": ANSWERS, "askedTexts": ["나는 휴대폰을 자주 살펴보는 편이다."]}
)


@pytest.mark.parametrize(
    "text",
    [
        "나는 손에 쥐는 물건을 직접 써 보는 것이 좋다.",
        "나는 생활에 필요한 도구를 만들어 보고 싶다.",
        "나는 설명서를 꼼꼼히 읽는 편이다.",
        "나는 다시 발견하는 재미가 있는 놀이가 즐겁다.",
        "나는 새로운 기계에 관심이 많다.",
        "나는 어려운 일도 끝까지 해낼 수 있다.",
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
        "나는 application을 만드는 것이 좋다.",
        "나는 物件을 만드는 것이 좋다.",
        "나는 게임 개발을 해 보고 싶다.",
        "나는 알고리즘을 짜는 것이 좋다.",
        "나는 바보 같은 장난을 치는 것이 좋다.",
        "나는 휴대폰을 자주 살펴보는 편이다.",
        "나는 휴대폰을 자주, 살펴보는 편이다.",
        "나는 작은 부분까지 매끄럽게 다듬는 것이 좋다.",
    ],
)
def test_bad_questions(text):
    with pytest.raises(validators.InvalidTextError):
        validators.question(text, QUESTION)
