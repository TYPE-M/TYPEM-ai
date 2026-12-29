"""AI가 만든 문장을 검사한다. 어긋나면 어긴 규칙을 담아 InvalidTextError를 던진다."""

import re
from difflib import SequenceMatcher

from app.schemas import Answer, QuestionRequest, ReasonRequest

MAX_QUESTION_LENGTH = 80
MAX_REASON_LENGTH = 300
SIMILAR_RATIO = 0.9

# 한글, 숫자, 기본 문장 부호만 허용한다. 영어, 한자, 일본어, 이모지는 걸러진다.
KOREAN_TEXT = re.compile(r"[가-힣0-9 .,!?~·%()/'\"‘’“”\-]+")

# 1~5로 답할 수 있는 끝맺음. "싫다", "않다"는 점수의 방향이 뒤집히므로 넣지 않는다.
QUESTION_ENDING = re.compile(
    r"(좋다|좋아한다|싶다|편이다|즐겁다|즐긴다|재미있다|재밌다|흥미롭다|신난다|설렌다|뿌듯하다"
    r"|궁금하다|끌린다|기쁘다|만족스럽다|보람차다|느낀다|잘된다"
    r"|(관심|흥미|호기심|보람|자신|자신감)[이을]? ?(많다|있다|크다|간다|생긴다)|[가-힣] 수 있다)\.$"
)
# "~좋고 ~싶다"처럼 두 가지를 묻는 문장.
TWO_QUESTIONS = re.compile(
    r"(좋고|좋으며|좋지만|좋아하고|좋아하며|싶고|싶으며|싶지만|편이고|편이며|편이지만"
    r"|즐겁고|즐거우며|즐겁지만|즐기고|즐기며|재미있고|재미있으며|많고|많으며)[ ,]"
)
# "~하는 것을 좋다"처럼 조사가 틀린 문장.
WRONG_PARTICLE = re.compile(
    r"[을를] (좋다|싶다|즐겁다|재미있다|재밌다|흥미롭다|뿌듯하다|궁금하다)\.$"
)
# 성격이나 일하는 방식을 말할 때 쓰는 낱말.
# 문장이 이 낱말만으로 되어 있으면 어떤 전공인지 알 수 없다.
# 정상 문항을 막지 않도록, 다른 낱말이 하나라도 있으면 통과시킨다.
VAGUE_WORD = re.compile(
    r"(일|것|수|때|답|점|내|더|잘|한|두|그|왜|할|하는|하고|하며|해|해서|하면|한다)"
    r"(이|을|를|은|는|도|에|의|만|부터|까지|마다)?"
    r"|(혼자|함께|같이|친구|사람|여럿|여러|서로|다른|의견|역할|협업|생각|이야기|나누|나눠|나눈|맞추|맞춰"
    r"|꼼꼼|차분|끈기|꾸준|성실|끝까지|포기|노력|집중|몰입|열심|최선|천천히|차근차근|빈틈없|정확"
    r"|공부|학습|배우|배운|배워|연습|반복|복습|외우|계획|목표|도전|시도|경험|규칙|순서|방법|과정"
    r"|맡은|맡아|주어진|정해진|정하|정해|줄이|줄여|지키|지켜|끝내|끝낸|마치|마무리|완성|해내|해낼"
    r"|문제|원인|이유|해결|찾|고치|고쳐|생기|생겼|생긴|어려운|어려워|복잡|새로운|새롭|작은|부분|세밀"
    r"|다듬|만들|만드|만든|직접|스스로|하나|단계|조용|시간|오래|오랫동안|깊이|계속|무언가|무엇"
    r"|않고|않는|없이|있는|있다|보는|보고|보면|알아보|알아내|알아가|좋|싶|편이|즐겁|즐긴|재미|재밌|흥미"
    r"|신난|설렌|뿌듯|궁금|끌린|기쁘|만족|보람|느낀|느끼|잘된|자신|관심|호기심)[가-힣]*"
)
HARD_WORDS = re.compile(
    r"서버|데이터베이스|알고리즘|프로그래밍|프레임워크|클라우드|네트워크|인공지능|백엔드|프론트엔드"
    r"|프런트엔드|데브옵스|머신러닝|기계 ?학습|딥러닝|배포|취약점|인터페이스|컴파일|디버깅"
    r"|라이브러리|플러터|사물 ?인터넷|로보틱스|소스 ?코드|아키텍처|인프라|해킹|암호화"
)
# (?<![가-힣])는 "투자해", "감성적"처럼 다른 낱말의 일부를 잘못 거르지 않게 한다.
BAD_WORDS = re.compile(
    r"씨발|병신|지랄|존나|좆|개새끼|음란|야동"
    r"|(?<![가-힣])(시발|새끼|섹스|자살|자해|살인|마약|도박|음주|담배|멍청|바보|죽여|죽어"
    # "컴퓨터가 꺼져도"는 욕설이 아니다.
    r"|꺼져(?!도|서| 있))"
)
GUARANTEES = re.compile(
    r"합격|취업|취직|연봉|보장|장담|틀림없|무조건|반드시|성공할|(?<![가-힣])성적|100%"
)
QUOTED = re.compile(r"‘[^’]*’|“[^”]*”|'[^']*'|\"[^\"]*\"")
SENTENCE = re.compile(r"[^.!]+[.!]+")
POLITE_ENDING = re.compile(r"(요|니다)[.!]+$")

# 어떤 답변에나 나와서 근거로 볼 수 없는 낱말.
COMMON_WORDS = {"나는", "내가", "것이", "것을", "좋다", "싶다", "편이", "일이", "하는", "있는"}


class InvalidTextError(Exception):
    """메시지는 로그와 재생성 지시문에 쓰므로 AI가 만든 문장을 넣지 않는다."""


def question(raw: str, request: QuestionRequest) -> str:
    text = _clean(raw)
    if text.endswith("다"):
        text += "."
    _require(text.startswith("나는 "), '"나는"으로 시작해야 함')
    _require(len(text) <= MAX_QUESTION_LENGTH, f"{MAX_QUESTION_LENGTH}자 이하여야 함")
    _require(KOREAN_TEXT.fullmatch(text), "한글로만 써야 함")
    _require(not re.search(r"[.!?]", text[:-1]), "한 문장이어야 함")
    _require(QUESTION_ENDING.search(text), "1~5로 답할 수 있는 긍정 평서문이어야 함")
    _require(not WRONG_PARTICLE.search(text), '"~하는 것이 좋다"처럼 조사를 맞게 써야 함')
    _require(not TWO_QUESTIONS.search(text), "한 가지만 물어야 함")

    major_names = {request.major.name} | {a.major_name for a in request.answers if a.major_name}
    if request.rival_major:
        major_names.add(request.rival_major.name)
    _require(not any(_contains(text, name) for name in major_names), "전공 이름을 쓰면 안 됨")
    _require(not HARD_WORDS.search(text), "어려운 용어를 쓰면 안 됨")
    _require(
        not _is_vague(text),
        "성격만 묻지 말고 이 전공에서 만드는 것, 다루는 물건, 하는 일이 드러나야 함",
    )
    _require(not BAD_WORDS.search(text), "부적절한 표현을 쓰면 안 됨")

    asked = [*request.asked_texts, *(answer.text for answer in request.answers)]
    _require(not any(_is_same(text, other) for other in asked), "이미 낸 문항과 달라야 함")
    return text


def reason(raw: str, request: ReasonRequest, evidence: list[Answer]) -> str:
    text = _clean(raw)
    _require(len(text) <= MAX_REASON_LENGTH, f"{MAX_REASON_LENGTH}자 이하여야 함")

    # "iOS", "UI/UX"처럼 요청에 있던 영어는 허용한다.
    given = " ".join(
        [request.major.name, request.major.description, *(answer.text for answer in evidence)]
    )
    foreign = text.replace(request.major.name, "")
    for word in set(re.findall(r"[A-Za-z]+", given)):
        foreign = re.sub(rf"(?<![A-Za-z]){word}(?![A-Za-z])", "", foreign)
    _require(re.search(r"[가-힣]", text), "한국어로 써야 함")
    _require(not foreign.strip() or KOREAN_TEXT.fullmatch(foreign), "한글로만 써야 함")
    _require("?" not in text, "질문하지 않아야 함")

    # 인용한 문항 안의 마침표는 문장 끝으로 세지 않는다.
    unquoted = QUOTED.sub("인용", text)
    sentences = [sentence.strip() for sentence in SENTENCE.findall(unquoted)]
    _require(unquoted.endswith((".", "!")), "문장을 끝맺어야 함")
    _require(2 <= len(sentences) <= 3, "2~3문장이어야 함")
    _require(all(POLITE_ENDING.search(sentence) for sentence in sentences), "존댓말로 써야 함")

    _require(not GUARANTEES.search(text), "성적, 합격, 취업, 성공을 장담하면 안 됨")
    _require(not BAD_WORDS.search(text), "부적절한 표현을 쓰면 안 됨")

    own_removed = text.replace(request.major.name, "")
    others = {a.major_name for a in request.answers if a.major_name} - {request.major.name}
    _require(not any(_contains(own_removed, name) for name in others), "다른 전공을 말하면 안 됨")
    _require(_mentions(text, evidence), "받은 답변의 내용을 언급해야 함")
    return text


def _require(condition: object, rule: str) -> None:
    if not condition:
        raise InvalidTextError(rule)


def _clean(raw: str) -> str:
    text = re.sub(r"\s+", " ", raw).strip()
    if len(text) >= 2 and text[0] + text[-1] in ('""', "''", "“”", "‘’"):
        text = text[1:-1].strip()
    return text


def _compact(text: str) -> str:
    return re.sub(r"[\W_]+", "", text).lower()


def _contains(text: str, name: str) -> bool:
    return _compact(name) in _compact(text)


def _is_vague(text: str) -> bool:
    words = re.findall(r"[가-힣]+", text.removeprefix("나는 "))
    return all(VAGUE_WORD.fullmatch(word) for word in words)


def _is_same(text: str, other: str) -> bool:
    a, b = _compact(text), _compact(other)
    return a == b or SequenceMatcher(None, a, b).ratio() >= SIMILAR_RATIO


def _mentions(text: str, evidence: list[Answer]) -> bool:
    """근거로 준 답변의 낱말이 하나라도 나오는지 본다."""
    # 조사와 어미가 달라져도 찾을 수 있게 앞 두 글자만 비교한다.
    words = {word[:2] for a in evidence for word in re.findall(r"[가-힣]{2,}", a.text)}
    return any(word in text for word in words - COMMON_WORDS)
