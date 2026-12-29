import pytest

from app import scenes
from app.validators import HARD_WORDS, KOREAN_TEXT

MAJOR_IDS = {
    "frontend", "backend", "devops", "ios", "uiux", "game", "flutter",
    "ai", "iot", "security", "mobile-app", "robotics", "network", "cloud",
}  # fmt: skip


def test_every_major_has_enough_scenes():
    assert scenes.SCENES.keys() == MAJOR_IDS
    assert all(len(set(items)) >= 6 for items in scenes.SCENES.values())


@pytest.mark.parametrize("scene", [s for items in scenes.SCENES.values() for s in items])
def test_scenes_use_easy_korean(scene):
    assert KOREAN_TEXT.fullmatch(scene)
    assert not HARD_WORDS.search(scene)


@pytest.mark.parametrize("major_id", sorted(MAJOR_IDS))
def test_used_scenes_are_not_picked_again(major_id):
    asked = []
    for _ in range(4):
        scene = scenes.pick(major_id, asked)
        assert scene not in asked
        asked.append(scene)


def test_unknown_major_has_no_scene():
    assert scenes.pick("unknown", []) is None
