import logging

import pytest

from app import generator
from app.ai.base import AIError, AIQuotaExceededError

GOOD_QUESTION = "나는 버튼을 눌렀을 때 화면이 바뀌는 것을 보면 즐겁다."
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
    ],
)
def test_invalid_input_is_422_without_echo(client, ai, question_body, change):
    response = client.post("/v1/questions", json=question_body | change)
    assert response.status_code == 422
    assert response.json() == {"code": "INVALID_INPUT"}
    assert ai.prompts == []


@pytest.mark.parametrize("error", [AIError("timeout"), AIQuotaExceededError("quota exceeded")])
def test_ai_failure_is_503_without_retry(client, ai, question_body, error):
    ai.results = [error]
    response = client.post("/v1/questions", json=question_body)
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
