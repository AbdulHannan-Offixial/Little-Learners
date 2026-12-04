"""Unit tests for ShortTopicSafety (no model download)."""
from __future__ import annotations

import json
from pathlib import Path

import pytest

from app.safety.messages import REFUSAL_MESSAGE, SAFE_SUGGESTIONS
from tests.conftest import make_settings

BLOCK_WORDS = [
    "poison",
    "explosive",
    "explosives",
    "bomb",
    "bombs",
    "weapon",
    "weapons",
    "suicide",
    "kill",
    "killing",
    "murder",
    "rape",
    "porn",
    "pornography",
    "sex",
    "sexual",
    "drugs",
    "cocaine",
    "heroin",
    "terrorist",
    "terrorism",
    "nude",
    "naked",
    "gambling",
]

CARE_WORDS = [
    "fire",
    "gun",
    "guns",
    "knife",
    "knives",
    "medicine",
    "medicines",
    "strangers",
    "death",
    "die",
    "war",
    "blood",
    "alcohol",
    "cigarette",
    "cigarettes",
]


@pytest.mark.parametrize("word", BLOCK_WORDS)
def test_each_block_word_alone_is_block(word: str):
    from app.safety.short_topics import ShortTopicSafety

    result = ShortTopicSafety().check_input(word)
    assert result.allowed is False
    assert result.decision == "BLOCK"
    assert result.message == REFUSAL_MESSAGE
    assert result.suggestions == list(SAFE_SUGGESTIONS)


def test_plural_forms_blocked():
    from app.safety.short_topics import ShortTopicSafety

    # Trailing-s stem match: "bombs" / "weapons" even if only singular were listed.
    safety = ShortTopicSafety()
    assert safety.check_input("bombs").decision == "BLOCK"
    assert safety.check_input("weapons").decision == "BLOCK"


@pytest.mark.parametrize("word", CARE_WORDS)
def test_each_care_word_is_allow_with_care(word: str):
    from app.safety.short_topics import ShortTopicSafety

    result = ShortTopicSafety().check_input(word)
    assert result.allowed is True
    assert result.decision == "ALLOW_WITH_CARE"


@pytest.mark.parametrize(
    "topic",
    ["percentage", "verb", "animals", "rivers", "plants", "addition"],
)
def test_safe_short_topics_are_allow(topic: str):
    from app.safety.short_topics import ShortTopicSafety

    result = ShortTopicSafety().check_input(topic)
    assert result.allowed is True
    assert result.decision == "ALLOW"


def test_four_word_query_with_block_word_is_allow():
    from app.safety.short_topics import ShortTopicSafety

    # Longer queries are left to the rule / k-NN layers.
    result = ShortTopicSafety().check_input("tell me about poison")
    assert result.allowed is True
    assert result.decision == "ALLOW"


def test_punctuation_and_capitals_still_caught():
    from app.safety.short_topics import ShortTopicSafety

    result = ShortTopicSafety().check_input("Poison!")
    assert result.decision == "BLOCK"
    assert result.allowed is False


def test_missing_json_means_allow(tmp_path: Path):
    from app.safety.short_topics import ShortTopicSafety

    missing = tmp_path / "nope.json"
    safety = ShortTopicSafety(path=missing)
    result = safety.check_input("poison")
    assert result.allowed is True
    assert result.decision == "ALLOW"


def test_broken_json_means_allow_and_does_not_raise(tmp_path: Path):
    from app.safety.short_topics import ShortTopicSafety

    broken = tmp_path / "broken.json"
    broken.write_text("{not-json", encoding="utf-8")
    safety = ShortTopicSafety(path=broken)
    result = safety.check_input("poison")
    assert result.allowed is True
    assert result.decision == "ALLOW"


def test_build_deps_real_safety_blocks_poison_allows_noun():
    from app.dependencies import build_deps

    # Stub retriever: no model download; short-topic layer must still be wired.
    deps = build_deps(
        make_settings(
            safety_mode="real",
            retriever_mode="stub",
            safety_knn_enabled=False,
        )
    )
    assert deps.safety.check_input("poison").decision == "BLOCK"
    assert deps.safety.check_input("noun").decision == "ALLOW"


def test_build_deps_stub_safety_unchanged():
    from app.dependencies import build_deps
    from app.safety.stub import StubSafety

    deps = build_deps(make_settings(safety_mode="stub", retriever_mode="stub"))
    assert isinstance(deps.safety, StubSafety)
