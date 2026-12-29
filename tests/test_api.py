import logging

import pytest

from app import generator
from app.ai.base import AIError, AIQuotaExceededError
from app.clues import CLUES
from app.prompts import ENDINGS
from app.validators import QUESTION_ENDING

GOOD_QUESTION = "나는 버튼을 눌렀을 때 화면이 바뀌는 것을 보면 즐겁다."
GOOD_REASON = "화면을 꾸미는 일이 좋다고 답했어요. 그래서 프론트엔드가 잘 어울려요."
UNAVAILABLE = {"code": "AI_UNAVAILABLE"}


def test_health_does_not_need_key_or_ai(client, ai):
    del client.headers["X-API-Key"]
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}
    assert ai.prompts == []


def test_question_success(client, ai, question_body):
    ai.results = [GOOD_QUESTION]
    response = client.post("/v1/questions", json=question_body)
    assert response.status_code == 200
    assert response.json() == {"text": GOOD_QUESTION}


def test_question_accepts_no_answers(client, ai, question_body):
    ai.results = [GOOD_QUESTION]
    question_body.update(answers=[], askedTexts=[])
    assert client.post("/v1/questions", json=question_body).status_code == 200


def test_null_major_name_is_described_as_personality_question(client, ai, question_body):
    ai.results = [GOOD_QUESTION]
    client.post("/v1/questions", json=question_body)
    assert "성향 문항" in ai.prompts[0].user


def test_question_compares_with_rival_major(client, ai, question_body, rival_major):
    ai.results = [GOOD_QUESTION, GOOD_QUESTION]
    client.post("/v1/questions", json=question_body)
    client.post("/v1/questions", json=question_body | {"rivalMajor": rival_major})
    without, compared = ai.prompts
    assert "비슷한 전공" not in without.system + without.user
    assert "비슷한 전공" in compared.system
    assert rival_major["description"] in compared.user


def test_question_uses_clues_of_its_major_only(client, ai, question_body):
    ai.results = [GOOD_QUESTION]
    client.post("/v1/questions", json=question_body)
    prompt = ai.prompts[0]
    own = CLUES["frontend"]
    assert any(clue in prompt.system for clue in (*own.makes, *own.does))
    assert all(clue in prompt.user for clue in (*own.makes, *own.things, *own.does))
    assert not any(clue in prompt.user for clue in CLUES["ios"].makes)


def test_question_ending_differs_from_recent_questions(client, ai, question_body):
    question_body["askedTexts"] = ["나는 그림을 그리는 것이 좋다.", "나는 일찍 자는 편이다."]
    question_body["answers"] = []
    ai.results = [GOOD_QUESTION] * 20
    for _ in range(20):
        client.post("/v1/questions", json=question_body)
    systems = [prompt.system for prompt in ai.prompts]
    assert not any("~하는 것이 좋다." in s or "~해 보는 편이다." in s for s in systems)
    assert all(sum(ending in s for ending in ENDINGS) == 2 for s in systems)


@pytest.mark.parametrize("ending", ENDINGS)
def test_endings_pass_validation(ending):
    assert QUESTION_ENDING.search(ending)


def test_unknown_major_is_made_from_description(client, ai, question_body):
    ai.results = [GOOD_QUESTION]
    question_body["major"].update(id="cooking", name="요리", description="음식을 만듭니다.")
    assert client.post("/v1/questions", json=question_body).status_code == 200
    prompt = ai.prompts[0]
    assert "이번 문항의 단서" not in prompt.system
    assert "전공 단서" not in prompt.user
    assert "음식을 만듭니다." in prompt.user


@pytest.mark.parametrize(
    ("major_id", "rival_id"),
    [("ios", "flutter"), ("flutter", "mobile-app"), ("devops", "cloud"), ("cloud", "network")],
)
def test_rival_clues_are_given_to_avoid(client, ai, question_body, major_id, rival_id):
    def major(id_):
        return {"id": id_, "name": CLUES[id_].name, "description": "설명"}

    ai.results = [GOOD_QUESTION]
    question_body |= {"major": major(major_id), "rivalMajor": major(rival_id)}
    client.post("/v1/questions", json=question_body)
    prompt = ai.prompts[0]
    focus = prompt.system.split("이번 문항의 단서: ")[1].splitlines()[0].removesuffix(" 만들기")
    assert focus in (*CLUES[major_id].makes, *CLUES[major_id].does)
    assert "비슷한 전공 단서" in prompt.user
    assert all(clue in prompt.user for clue in CLUES[rival_id].does)


def test_question_does_not_contain_rival_major_name(client, ai, question_body, rival_major):
    ai.results = ["나는 디자인을 해 보고 싶다.", GOOD_QUESTION]
    response = client.post("/v1/questions", json=question_body | {"rivalMajor": rival_major})
    assert response.json() == {"text": GOOD_QUESTION}
    assert "전공 이름을 쓰면 안 됨" in ai.prompts[1].user


def test_rival_major_can_be_null(client, ai, question_body):
    ai.results = [GOOD_QUESTION]
    response = client.post("/v1/questions", json=question_body | {"rivalMajor": None})
    assert response.status_code == 200


def test_reason_success(client, ai, reason_body):
    ai.results = [GOOD_REASON]
    response = client.post("/v1/reasons", json=reason_body)
    assert response.status_code == 200
    assert response.json() == {"reason": GOOD_REASON}


def test_reason_uses_only_high_answers_of_top_major_and_personality(client, ai, reason_body):
    ai.results = [GOOD_REASON]
    reason_body["answers"] += [
        {"majorName": "프론트엔드", "text": "낮은 점수 문항", "answer": 3},
        {"majorName": "백엔드", "text": "다른 전공 문항", "answer": 5},
    ]
    client.post("/v1/reasons", json=reason_body)
    user = ai.prompts[0].user
    assert "꾸미는 일" in user and "여러 친구와" in user
    assert "낮은 점수 문항" not in user and "다른 전공 문항" not in user


def test_reason_without_high_answer_does_not_call_ai(client, ai, reason_body):
    reason_body["answers"][0]["answer"] = 3  # 성향 문항만 4점 이상이다.
    response = client.post("/v1/reasons", json=reason_body)
    assert response.status_code == 503
    assert response.json() == UNAVAILABLE
    assert ai.prompts == []


@pytest.mark.parametrize("key", [None, "", "wrong", "한글".encode()])
@pytest.mark.parametrize("path", ["/v1/questions", "/v1/reasons"])
def test_wrong_key_is_401(client, ai, question_body, path, key):
    del client.headers["X-API-Key"]
    headers = {} if key is None else {"X-API-Key": key}
    response = client.post(path, json=question_body, headers=headers)
    assert response.status_code == 401
    assert response.json() == {"code": "UNAUTHORIZED"}
    assert ai.prompts == []


@pytest.mark.parametrize(
    "change",
    [
        {"major": None},
        {"answers": [{"majorName": "프론트엔드", "text": "문항", "answer": 0}]},
        {"answers": [{"majorName": "프론트엔드", "text": "문항", "answer": 6}]},
        {"answers": [{"majorName": "프론트엔드", "text": "문항", "answer": "5"}]},
        {"answers": [{"majorName": "프론트엔드", "text": " ", "answer": 5}]},
        {"answers": [{"text": "문항", "answer": 5}]},
        {"askedTexts": ["가" * 256]},
        {"askedTexts": ["문항"] * 51},
        {"studentName": "홍길동"},
        {"rivalMajor": {"id": "uiux", "name": "디자인"}},
    ],
)
def test_invalid_input_is_422_without_echo(client, ai, question_body, change):
    response = client.post("/v1/questions", json=question_body | change)
    assert response.status_code == 422
    assert response.json() == {"code": "INVALID_INPUT"}
    assert ai.prompts == []


def test_reason_needs_answers(client, reason_body):
    assert client.post("/v1/reasons", json=reason_body | {"answers": []}).status_code == 422


@pytest.mark.parametrize("error", [AIError("timeout"), AIQuotaExceededError("quota exceeded")])
@pytest.mark.parametrize("path", ["/v1/questions", "/v1/reasons"])
def test_ai_failure_is_503_without_retry(client, ai, question_body, reason_body, path, error):
    ai.results = [error]
    body = question_body if path == "/v1/questions" else reason_body
    response = client.post(path, json=body)
    assert response.status_code == 503
    assert response.json() == UNAVAILABLE
    assert len(ai.prompts) == 1


def test_bad_text_is_generated_once_more(client, ai, question_body):
    ai.results = ["Do you like it?", GOOD_QUESTION]
    response = client.post("/v1/questions", json=question_body)
    assert response.json() == {"text": GOOD_QUESTION}
    assert "규칙에 어긋났습니다" in ai.prompts[1].user


def test_two_bad_texts_are_503(client, ai, question_body):
    ai.results = ["나는 이걸 좋아할까?", "", GOOD_QUESTION]
    response = client.post("/v1/questions", json=question_body)
    assert response.status_code == 503
    assert response.json() == UNAVAILABLE
    assert len(ai.prompts) == 2


def test_time_limit_covers_both_attempts(client, ai, question_body, monkeypatch):
    # 한 번은 제한 안에 끝나지만 두 번을 합치면 넘는다.
    monkeypatch.setattr(generator.generate, "__defaults__", (0.3,))
    ai.delay = 0.2
    ai.results = ["", GOOD_QUESTION]
    response = client.post("/v1/questions", json=question_body)
    assert response.status_code == 503
    assert response.json() == UNAVAILABLE
    assert len(ai.prompts) == 2


def test_time_limit_is_under_six_seconds():
    assert generator.TIME_LIMIT_SECONDS < 6


def test_logs_do_not_contain_answers_or_ai_text(client, ai, question_body, caplog):
    caplog.set_level(logging.DEBUG)
    ai.results = ["이상한 원문", "이상한 원문"]
    client.post("/v1/questions", json=question_body)
    assert "문장 검사 실패" in caplog.text
    for secret in ("이상한 원문", "꾸미는 일", "test-server-key"):
        assert secret not in caplog.text
