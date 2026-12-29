import pytest

from app import validators
from app.clues import CLUES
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
        "나는 컴퓨터가 꺼져도 자료가 남는 까닭이 궁금하다.",
    ],
)
def test_good_questions(text):
    assert validators.question(text, QUESTION) == text


@pytest.mark.parametrize(
    "text",
    [
        "나는 혼자 공부하는 것이 좋다.",
        "나는 친구들과 함께 의견을 나누는 것이 좋다.",
        "나는 맡은 일을 꼼꼼하게 끝내는 편이다.",
        "나는 어려운 일도 끝까지 해낼 수 있다.",
        "나는 작은 부분까지 다듬는 것이 좋다.",
        "나는 반복되는 일을 줄이는 것이 좋다.",
        "나는 규칙을 정하는 것이 좋다.",
        "나는 문제가 생겼을 때 원인을 끝까지 찾아내는 것이 좋다.",
        "나는 복잡한 문제를 하나씩 해결하며 답을 찾아가는 것이 즐겁다.",
    ],
)
def test_personality_only_questions_are_rejected(text):
    with pytest.raises(validators.InvalidTextError, match="성격만"):
        validators.question(text, QUESTION)


@pytest.mark.parametrize(
    "text",
    [
        "나는 친구와 함께 할 새 게임을 만들어 보고 싶다.",
        "나는 로봇이 멈춘 원인을 끝까지 찾아내는 것이 좋다.",
        "나는 혼자 앱 화면을 꼼꼼하게 그리는 것이 재미있다.",
        "나는 정해진 시간 안에 앱을 완성하면 뿌듯하다.",
        "나는 공유기를 직접 고쳐 보고 싶다.",
    ],
)
def test_personality_words_are_allowed_with_major_clue(text):
    assert validators.question(text, QUESTION) == text


# 전공마다 사람이 직접 쓴 예시. 새 규칙이 정상 문항을 막지 않는지 확인한다.
SAMPLES = {
    "frontend": (
        "나는 우리 반을 소개하는 홈페이지를 꾸며 보고 싶다.",
        "나는 마우스를 올리면 그림이 커지는 사이트를 만드는 것이 재미있다.",
    ),
    "backend": (
        "나는 회원 정보와 주문 기록이 정확하게 저장되도록 만드는 것이 좋다.",
        "나는 게임을 껐다 켜도 점수가 어떻게 남아 있는지 궁금하다.",
    ),
    "devops": (
        "나는 새로 고친 앱이 사용자에게 자동으로 전달되게 만드는 것이 좋다.",
        "나는 앱이 멈추면 바로 알림이 울리게 만들어 보고 싶다.",
    ),
    "ios": (
        "나는 아이폰과 애플 워치에서 쓰는 앱을 직접 만들어 보고 싶다.",
        "나는 아이폰 앱이 부드럽게 열리도록 다듬는 것이 재미있다.",
    ),
    "uiux": (
        "나는 할머니도 쉽게 쓰는 앱 화면을 종이에 그려 보고 싶다.",
        "나는 사람들이 앱을 쓰다가 어디에서 헤매는지 살펴보는 편이다.",
    ),
    "game": (
        "나는 내가 만든 캐릭터가 나오는 게임을 만들어 보고 싶다.",
        "나는 게임 지도 어디에 함정을 둘지 정하는 것이 재미있다.",
    ),
    "flutter": (
        "나는 앱 하나를 갤럭시와 아이폰에서 똑같이 보이게 만드는 것이 좋다.",
        "나는 버튼과 사진 칸을 블록처럼 쌓아 앱 화면을 만들어 보고 싶다.",
    ),
    "ai": (
        "나는 컴퓨터가 강아지와 고양이 사진을 구별하게 가르쳐 보고 싶다.",
        "나는 챗봇이 엉뚱하게 대답하면 왜 그런지 궁금하다.",
    ),
    "iot": (
        "나는 흙이 마르면 휴대폰으로 알려 주는 화분을 만들어 보고 싶다.",
        "나는 작은 전구와 전선을 이어 불을 켜는 것이 재미있다.",
    ),
    "security": (
        "나는 남의 계정을 훔치려는 사람을 막아 보고 싶다.",
        "나는 수상한 링크가 어디로 이어지는지 조사하는 것이 재미있다.",
    ),
    "mobile-app": (
        "나는 버스가 언제 오는지 알려 주는 휴대폰 앱을 만들어 보고 싶다.",
        "나는 걸어온 길을 지도에 그려 주는 앱을 만드는 것이 재미있다.",
    ),
    "robotics": (
        "나는 바닥의 선을 따라가는 로봇을 만들어 보고 싶다.",
        "나는 바퀴와 팔을 끼워 로봇을 조립하는 것이 재미있다.",
    ),
    "network": (
        "나는 교실 컴퓨터를 모두 인터넷 선으로 이어 보고 싶다.",
        "나는 와이파이가 잘 터지도록 공유기 자리를 정하는 것이 재미있다.",
    ),
    "cloud": (
        "나는 콘서트 예매에 사람이 몰려도 버티는 사이트를 만들어 보고 싶다.",
        "나는 사람이 많을 때만 컴퓨터를 더 빌려 쓰는 방법이 궁금하다.",
    ),
}


@pytest.mark.parametrize(
    ("major_id", "text"), [(id_, text) for id_, texts in SAMPLES.items() for text in texts]
)
def test_samples_of_every_major_pass(major_id, text):
    major = {"id": major_id, "name": CLUES[major_id].name, "description": "설명"}
    request = QuestionRequest.model_validate({"major": major, "answers": [], "askedTexts": []})
    assert validators.question(text, request) == text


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
