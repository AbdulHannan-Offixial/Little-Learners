"""Lesson format v2: each new rule has one valid example and a rejection for each invalid case."""
import copy

import pytest
from pydantic import ValidationError

from app.config import Settings
from app.schemas.lesson import Lesson


def lesson(block: dict) -> dict:
    return {
        "title": "V2 sample",
        "subject": "Social Science",
        "emoji": "🌟",
        "blocks": [block],
    }


def accept(block: dict) -> Lesson:
    return Lesson.model_validate(lesson(block))


def reject(block: dict, match: str) -> None:
    with pytest.raises(ValidationError, match=match):
        Lesson.model_validate(lesson(block))


# ---------------------------------------------------------------- truefalse
def test_truefalse_valid():
    block = accept(
        {
            "type": "truefalse",
            "hint": "Read carefully",
            "statements": [
                {"text": "The sun is a star.", "answer": True, "explanation": "It shines."},
            ],
        }
    )
    assert block.blocks[0].type == "truefalse"
    assert block.blocks[0].hint == "Read carefully"


def test_truefalse_rejects_zero_statements():
    reject({"type": "truefalse", "statements": []}, "statements")


def test_truefalse_rejects_six_statements():
    statements = [
        {"text": f"Line {i} is true enough.", "answer": i % 2 == 0, "explanation": "Because."}
        for i in range(6)
    ]
    reject({"type": "truefalse", "statements": statements}, "statements")


# ---------------------------------------------------------------- match emoji + hint
def test_match_pair_emoji_optional_and_hint():
    parsed = accept(
        {
            "type": "match",
            "hint": "Match the pairs",
            "prompt": "Match them",
            "pairs": [
                {"left": "Cat", "right": "Meow", "emoji": "🐱"},
                {"left": "Dog", "right": "Woof"},
            ],
        }
    )
    pairs = parsed.blocks[0].pairs
    assert pairs[0].emoji == "🐱"
    assert pairs[1].emoji is None
    assert parsed.blocks[0].hint == "Match the pairs"


def test_quiz_counting_numberline_hint_optional():
    quiz = accept(
        {
            "type": "quiz",
            "hint": "Think first",
            "question": "How many?",
            "options": ["One", "Two"],
            "answer": 1,
            "explanation": "Two is right.",
        }
    )
    counting = accept(
        {"type": "counting", "hint": "Tap them", "emoji": "🍎", "count": 3, "prompt": "Count the apples"}
    )
    numberline = accept(
        {
            "type": "numberline",
            "hint": "Look at the line",
            "prompt": "Jump to four",
            "min": 0,
            "max": 6,
            "start": 0,
            "target": 4,
        }
    )
    assert quiz.blocks[0].hint == "Think first"
    assert counting.blocks[0].hint == "Tap them"
    assert numberline.blocks[0].hint == "Look at the line"


# ---------------------------------------------------------------- sort
def _sort(**overrides) -> dict:
    block = {
        "type": "sort",
        "prompt": "Sort the animals",
        "buckets": [
            {"name": "Pets", "emoji": "🐶"},
            {"name": "Wild", "emoji": "🦁"},
        ],
        "items": [
            {"text": "Cat", "emoji": "🐱", "bucket": 0},
            {"text": "Lion", "emoji": None, "bucket": 1},
            {"text": "Dog", "bucket": 0},
        ],
    }
    block.update(overrides)
    return block


def test_sort_valid():
    parsed = accept(_sort())
    assert parsed.blocks[0].type == "sort"
    assert parsed.blocks[0].items[1].emoji is None


def test_sort_rejects_one_bucket():
    reject(_sort(buckets=[{"name": "Pets", "emoji": "🐶"}]), "buckets")


def test_sort_rejects_four_buckets():
    buckets = [{"name": f"B{i}", "emoji": "📦"} for i in range(4)]
    items = [{"text": f"Item {i}", "bucket": 0} for i in range(3)]
    reject(_sort(buckets=buckets, items=items), "buckets")


def test_sort_rejects_two_items():
    reject(
        _sort(items=[{"text": "Cat", "bucket": 0}, {"text": "Lion", "bucket": 1}]),
        "items",
    )


def test_sort_rejects_bucket_name_over_30():
    reject(_sort(buckets=[{"name": "P" * 31, "emoji": "🐶"}, {"name": "Wild", "emoji": "🦁"}]), "name")


def test_sort_rejects_bucket_index_out_of_range():
    reject(
        _sort(
            items=[
                {"text": "Cat", "bucket": 0},
                {"text": "Lion", "bucket": 5},
                {"text": "Dog", "bucket": 0},
            ]
        ),
        "bucket index",
    )


def test_sort_rejects_empty_bucket():
    reject(
        _sort(
            items=[
                {"text": "Cat", "bucket": 0},
                {"text": "Dog", "bucket": 0},
                {"text": "Fish", "bucket": 0},
            ]
        ),
        "every bucket",
    )


def test_sort_rejects_duplicate_bucket_names():
    reject(
        _sort(buckets=[{"name": "Pets", "emoji": "🐶"}, {"name": "pets", "emoji": "🦁"}]),
        "bucket names",
    )


def test_sort_rejects_duplicate_item_texts():
    reject(
        _sort(
            items=[
                {"text": "Cat", "bucket": 0},
                {"text": "cat", "bucket": 1},
                {"text": "Dog", "bucket": 0},
            ]
        ),
        "item texts",
    )


# ---------------------------------------------------------------- order
def _order(steps=None):
    return {
        "type": "order",
        "prompt": "Put the steps in order",
        "steps": steps
        or [
            {"text": "Plant the seed", "emoji": "🌱"},
            {"text": "Water the soil"},
            {"text": "Watch it grow", "emoji": "🌿"},
        ],
    }


def test_order_valid():
    assert accept(_order()).blocks[0].steps[1].emoji is None


def test_order_rejects_two_steps():
    reject(_order([{"text": "One"}, {"text": "Two"}]), "steps")


def test_order_rejects_seven_steps():
    reject(_order([{"text": f"Step {i}"} for i in range(7)]), "steps")


def test_order_rejects_duplicate_texts():
    reject(
        _order([{"text": "Plant"}, {"text": "plant"}, {"text": "Grow"}]),
        "steps must",
    )


# ---------------------------------------------------------------- tap
def _tap(items=None):
    return {
        "type": "tap",
        "prompt": "Tap the right one",
        "items": items
        or [
            {"emoji": "🐱", "label": "Cat", "correct": False},
            {"emoji": "🐶", "label": "Dog", "correct": True},
            {"emoji": "🐦", "label": "Bird", "correct": False},
        ],
    }


def test_tap_valid():
    assert accept(_tap()).blocks[0].items[1].correct is True


def test_tap_rejects_two_items():
    reject(
        _tap(
            [
                {"emoji": "🐱", "label": "Cat", "correct": False},
                {"emoji": "🐶", "label": "Dog", "correct": True},
            ]
        ),
        "items",
    )


def test_tap_rejects_nine_items():
    items = [{"emoji": "⭐", "label": f"Item {i}", "correct": i == 0} for i in range(9)]
    reject(_tap(items), "items")


def test_tap_rejects_zero_correct():
    reject(
        _tap(
            [
                {"emoji": "🐱", "label": "Cat", "correct": False},
                {"emoji": "🐶", "label": "Dog", "correct": False},
                {"emoji": "🐦", "label": "Bird", "correct": False},
            ]
        ),
        "exactly one",
    )


def test_tap_rejects_two_correct():
    reject(
        _tap(
            [
                {"emoji": "🐱", "label": "Cat", "correct": True},
                {"emoji": "🐶", "label": "Dog", "correct": True},
                {"emoji": "🐦", "label": "Bird", "correct": False},
            ]
        ),
        "exactly one",
    )


def test_tap_rejects_duplicate_labels():
    reject(
        _tap(
            [
                {"emoji": "🐱", "label": "Cat", "correct": True},
                {"emoji": "🐶", "label": "Cat", "correct": False},
                {"emoji": "🐦", "label": "Bird", "correct": False},
            ]
        ),
        "labels",
    )


# ---------------------------------------------------------------- sentence
def test_sentence_valid_keeps_display_form():
    parsed = accept(
        {"type": "sentence", "prompt": "Build the sentence", "words": ["Birds", "fly", "in", "the", "sky."]}
    )
    assert parsed.blocks[0].words == ["Birds", "fly", "in", "the", "sky."]


def test_sentence_rejects_repeated_the():
    reject(
        {"type": "sentence", "prompt": "Build it", "words": ["The", "cat", "sat", "on", "the", "mat"]},
        "unique",
    )


def test_sentence_rejects_word_with_space():
    reject(
        {"type": "sentence", "prompt": "Build it", "words": ["Birds fly", "in", "the", "sky."]},
        "spaces",
    )


def test_sentence_rejects_two_words():
    reject({"type": "sentence", "prompt": "Build it", "words": ["Birds", "fly"]}, "words")


def test_sentence_rejects_eleven_words():
    reject(
        {"type": "sentence", "prompt": "Build it", "words": [f"w{i}" for i in range(11)]},
        "words",
    )


# ---------------------------------------------------------------- mistake
def _mistake(**overrides) -> dict:
    block = {
        "type": "mistake",
        "prompt": "Find the mistake",
        "items": ["Two plus two is four.", "The sky is green.", "Fish live in water."],
        "wrong": 1,
        "fix": "The sky is blue.",
        "explanation": "The sky looks blue on a clear day.",
    }
    block.update(overrides)
    return block


def test_mistake_valid():
    assert accept(_mistake()).blocks[0].wrong == 1


def test_mistake_rejects_two_items():
    reject(_mistake(items=["One line here.", "Two lines here."], wrong=0), "items")


def test_mistake_rejects_seven_items():
    reject(_mistake(items=[f"Line number {i} is here." for i in range(7)], wrong=0), "items")


def test_mistake_rejects_duplicate_items():
    reject(
        _mistake(items=["The sky is green.", "the sky is green.", "Fish live in water."], wrong=0),
        "items must",
    )


def test_mistake_rejects_wrong_index():
    reject(_mistake(wrong=9), "wrong")


def test_mistake_rejects_long_fix():
    reject(_mistake(fix="x" * 121), "fix")


# ---------------------------------------------------------------- groups
def _groups(**overrides) -> dict:
    block = {
        "type": "groups",
        "emoji": "🍎",
        "groups": 2,
        "per_group": 3,
        "prompt": "How many apples?",
        "choices": [4, 6, 8],
    }
    block.update(overrides)
    return block


def test_groups_valid():
    assert accept(_groups()).blocks[0].choices == [4, 6, 8]


def test_groups_rejects_zero_groups():
    reject(_groups(groups=0, choices=[0, 1, 2]), "groups")


def test_groups_rejects_six_groups():
    reject(_groups(groups=6, per_group=1, choices=[4, 6, 8]), "groups")


def test_groups_rejects_zero_per_group():
    reject(_groups(per_group=0, choices=[0, 1, 2]), "per_group")


def test_groups_rejects_seven_per_group():
    reject(_groups(per_group=7, choices=[10, 14, 20]), "per_group")


def test_groups_rejects_two_choices():
    reject(_groups(choices=[6, 8]), "choices")


def test_groups_rejects_duplicate_choices():
    reject(_groups(choices=[6, 6, 8]), "distinct")


def test_groups_rejects_missing_product():
    reject(_groups(choices=[1, 2, 3]), "product")


def test_groups_rejects_negative_choice():
    reject(_groups(choices=[-1, 6, 8]), "choices")


# ---------------------------------------------------------------- scenario
def _scenario(choices=None):
    return {
        "type": "scenario",
        "situation": "A friend drops their book.",
        "emoji": "📚",
        "choices": choices
        or [
            {"text": "Help pick it up", "good": True, "feedback": "That is kind."},
            {"text": "Walk away", "good": False, "feedback": "They may need help."},
        ],
    }


def test_scenario_valid_with_two_good():
    parsed = accept(
        _scenario(
            [
                {"text": "Help", "good": True, "feedback": "Kind."},
                {"text": "Ask a teacher", "good": True, "feedback": "Also kind."},
                {"text": "Laugh", "good": False, "feedback": "Not kind."},
            ]
        )
    )
    assert sum(c.good for c in parsed.blocks[0].choices) == 2


def test_scenario_rejects_one_choice():
    reject(_scenario([{"text": "Help", "good": True, "feedback": "Kind."}]), "choices")


def test_scenario_rejects_four_choices():
    reject(
        _scenario(
            [
                {"text": "A", "good": True, "feedback": "Yes."},
                {"text": "B", "good": False, "feedback": "No."},
                {"text": "C", "good": False, "feedback": "No."},
                {"text": "D", "good": False, "feedback": "No."},
            ]
        ),
        "choices",
    )


def test_scenario_rejects_no_good_choice():
    reject(
        _scenario(
            [
                {"text": "Walk away", "good": False, "feedback": "Not kind."},
                {"text": "Laugh", "good": False, "feedback": "Not kind."},
            ]
        ),
        "at least one",
    )


# ---------------------------------------------------------------- memory
def _memory(**overrides) -> dict:
    block = {
        "type": "memory",
        "prompt": "Find the pairs",
        "pairs": [
            {"a": "Cat", "b": "Meow"},
            {"a": "Dog", "b": "Woof"},
            {"a": "Cow", "b": "Moo"},
        ],
    }
    block.update(overrides)
    return block


def test_memory_prompt_optional():
    parsed = accept(_memory(prompt=None))
    assert parsed.blocks[0].prompt is None


def test_memory_rejects_two_pairs():
    reject(_memory(pairs=[{"a": "Cat", "b": "Meow"}, {"a": "Dog", "b": "Woof"}]), "pairs")


def test_memory_rejects_seven_pairs():
    reject(
        _memory(pairs=[{"a": f"A{i}", "b": f"B{i}"} for i in range(7)]),
        "pairs",
    )


def test_memory_rejects_shared_value():
    reject(
        _memory(
            pairs=[
                {"a": "Cat", "b": "Meow"},
                {"a": "meow", "b": "Sound"},
                {"a": "Dog", "b": "Woof"},
            ]
        ),
        "unique",
    )


# ---------------------------------------------------------------- explainer animation
def test_explainer_animation_defaults_to_fade_in():
    parsed = accept(
        {
            "type": "explainer",
            "title": "How plants grow",
            "steps": [{"emoji": "🌱", "text": "A seed starts to grow."}],
        }
    )
    assert parsed.blocks[0].animation == "fade_in"


def test_explainer_accepts_each_animation_name():
    names = [
        "fade_in",
        "count_up",
        "number_line_hop",
        "flow_arrows",
        "highlight_words",
        "group_merge",
        "split_parts",
        "cycle_loop",
        "timeline",
    ]
    for name in names:
        parsed = accept(
            {
                "type": "explainer",
                "title": "How plants grow",
                "animation": name,
                "steps": [{"emoji": "🌱", "text": "A seed starts to grow."}],
            }
        )
        assert parsed.blocks[0].animation == name


def test_explainer_rejects_unknown_animation():
    reject(
        {
            "type": "explainer",
            "title": "How plants grow",
            "animation": "spin_wildly",
            "steps": [{"emoji": "🌱", "text": "A seed starts to grow."}],
        },
        "animation",
    )


def test_explainer_still_limits_steps():
    reject(
        {
            "type": "explainer",
            "title": "Too many",
            "steps": [{"emoji": "🌱", "text": f"Step {i} is here."} for i in range(9)],
        },
        "steps",
    )


# ---------------------------------------------------------------- hint length
def test_hint_over_120_rejected():
    reject(_tap() | {"hint": "h" * 121}, "hint")


# ---------------------------------------------------------------- enabled blocks
def test_enabled_blocks_default_is_v1_set():
    from app.config import is_block_enabled

    settings = Settings(_env_file=None)
    assert settings.enabled_blocks == (
        "story,explainer,counting,quiz,numberline,flashcard,diagram,match"
    )
    assert is_block_enabled(settings, "quiz") is True
    assert is_block_enabled(settings, "truefalse") is False


def test_enabled_blocks_from_comma_list():
    from app.config import is_block_enabled

    settings = Settings(_env_file=None, enabled_blocks=" story, tap ,memory ")
    assert is_block_enabled(settings, "story") is True
    assert is_block_enabled(settings, "tap") is True
    assert is_block_enabled(settings, "memory") is True
    assert is_block_enabled(settings, "quiz") is False


def test_existing_sample_shape_still_valid():
    # A v1 lesson with no new fields must still pass.
    data = {
        "title": "Counting to Five",
        "subject": "Math",
        "emoji": "🔢",
        "blocks": [
            {"type": "story", "emoji": "🍎", "text": "Mia picked some apples from the tree."},
            {"type": "quiz", "question": "How many?", "options": ["4", "5"], "answer": 1, "explanation": "Five."},
        ],
    }
    parsed = Lesson.model_validate(copy.deepcopy(data))
    assert parsed.blocks[1].hint is None


# ---------------------------------------------------------------- emoji UTF-16 length (JS string.length)
def _story_emoji(emoji: str) -> dict:
    return {"type": "story", "emoji": emoji, "text": "A short friendly story line."}


def test_emoji_accepts_eight_owls_sixteen_utf16_units():
    parsed = accept(_story_emoji("\U0001F989" * 8))
    assert parsed.blocks[0].emoji == "\U0001F989" * 8


def test_emoji_rejects_seventeen_utf16_units():
    reject(_story_emoji("\U0001F989" * 8 + "x"), "16")


def test_emoji_accepts_single_emoji():
    assert accept(_story_emoji("\U0001F989")).blocks[0].emoji == "\U0001F989"


def test_emoji_accepts_family_zwj_eleven_utf16_units():
    family = "\U0001F468\u200D\U0001F469\u200D\U0001F467\u200D\U0001F466"
    assert accept(_story_emoji(family)).blocks[0].emoji == family


def test_emoji_rejects_empty_string():
    reject(_story_emoji(""), "1")
