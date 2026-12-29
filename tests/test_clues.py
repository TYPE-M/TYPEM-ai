from itertools import combinations

import pytest

from app import clues
from app.clues import CLUES
from app.validators import HARD_WORDS, KOREAN_TEXT

# TYPEM-server의 V2__insert_majors.sql에 있는 전공
MAJORS = {
    "frontend": "프론트엔드",
    "backend": "백엔드",
    "devops": "DevOps",
    "ios": "iOS",
    "uiux": "UI/UX",
    "game": "게임 개발",
    "flutter": "플러터",
    "ai": "AI",
    "iot": "IoT",
    "security": "사이버 보안",
    "mobile-app": "모바일 앱 개발",
    "robotics": "모바일 로보틱스",
    "network": "IT 네트워크 시스템",
    "cloud": "클라우드 컴퓨팅",
}


def test_every_major_has_clues():
    assert {major_id: item.name for major_id, item in CLUES.items()} == MAJORS
    for item in CLUES.values():
        assert all(3 <= len(set(group)) <= 5 for group in (item.makes, item.things, item.does))


@pytest.mark.parametrize("major_id", MAJORS)
def test_clues_use_easy_korean_without_major_name(major_id):
    item = CLUES[major_id]
    for text in (*item.makes, *item.things, *item.does):
        assert KOREAN_TEXT.fullmatch(text)
        assert not HARD_WORDS.search(text)
        assert item.name not in text


@pytest.mark.parametrize(
    "group", [("ios", "flutter", "mobile-app"), ("devops", "cloud", "network")]
)
def test_similar_majors_do_not_share_clues(group):
    for a, b in combinations(group, 2):
        for left in (*CLUES[a].makes, *CLUES[a].does):
            for right in (*CLUES[b].makes, *CLUES[b].does):
                shared = clues._words(left) & clues._words(right)
                assert len(shared) <= 2, (left, right)


def test_find_by_id_or_name():
    assert clues.find("ios", "아무 이름") is CLUES["ios"]
    assert clues.find("42", "ios") is CLUES["ios"]
    assert clues.find("42", "사이버보안") is CLUES["security"]
    assert clues.find("42", "요리") is None


@pytest.mark.parametrize("major_id", MAJORS)
def test_used_clues_are_not_picked_again(major_id):
    asked = []
    for _ in range(4):
        clue = clues.pick(CLUES[major_id], asked)
        assert clue not in asked
        asked.append(clue)
