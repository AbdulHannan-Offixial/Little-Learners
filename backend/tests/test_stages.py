import json

import pytest
from app.interfaces import Chunk
from app.pipeline.stages import (
    EmptyRequest,
    build_prompt,
    extract_json,
    lesson_texts,
    make_cache_key,
    normalize_request,
    sanitize_lesson_dict,
)
from app.schemas.api import LessonRequest
from app.verification.schema_check import LessonInvalid

from tests.conftest import SAMPLES_DIR

PROMPTS_DIR = SAMPLES_DIR.parents[1] / "backend" / "prompts"


# ----------------------------------------------------------- normalize_request
def test_normalize_collapses_whitespace():
    assert normalize_request(LessonRequest(topic="  why   is the\n sky  blue ")).topic == "why is the sky blue"


def test_normalize_truncates_long_topics():
    assert len(normalize_request(LessonRequest(topic="a" * 500)).topic) == 200


def test_normalize_fills_topic_from_subject():
    req = normalize_request(LessonRequest(topic="", subject="Math"))
    assert req.topic == "an introduction to Math"


def test_normalize_rejects_empty_request():
    with pytest.raises(EmptyRequest):
        normalize_request(LessonRequest(topic="   ", subject=None))


def test_normalize_is_idempotent():
    once = normalize_request(LessonRequest(topic="  hello   world ", subject="English"))
    assert normalize_request(once) == once


def test_cache_key_depends_on_subject_mode_and_case():
    a = LessonRequest(topic="Rivers", subject="Geography")
    assert make_cache_key(a, "mock") == make_cache_key(LessonRequest(topic="rivers", subject="Geography"), "mock")
    assert make_cache_key(a, "mock") != make_cache_key(a, "vllm")
    assert make_cache_key(a, "mock") != make_cache_key(LessonRequest(topic="Rivers", subject=None), "mock")


# ----------------------------------------------------------------- extract_json
def test_extract_json_plain():
    assert extract_json('{"a": 1}') == {"a": 1}


def test_extract_json_with_code_fence():
    assert extract_json('```json\n{"a": 1}\n```') == {"a": 1}


def test_extract_json_with_chatter_around_it():
    assert extract_json('Sure! Here you go:\n{"a": {"b": 2}}\nHope that helps!') == {"a": {"b": 2}}


@pytest.mark.parametrize("bad", ["", "   ", "no json here", '{"a": ', "[1, 2, 3]"])
def test_extract_json_rejects_garbage(bad):
    with pytest.raises(LessonInvalid):
        extract_json(bad)


# ------------------------------------------------------------ sanitize_lesson_dict
def test_sanitize_removes_audio_and_image_everywhere():
    data = {
        "title": "t",
        "subject": "Math",
        "blocks": [
            {"type": "story", "text": "x", "audio": "http://evil/a.mp3"},
            {"type": "diagram", "image": "http://evil/i.png", "labels": [{"image": "x", "name": "n"}]},
        ],
    }
    cleaned = sanitize_lesson_dict(data, None)
    assert "audio" not in cleaned["blocks"][0]
    assert "image" not in cleaned["blocks"][1]
    assert "image" not in cleaned["blocks"][1]["labels"][0]
    assert "audio" in data["blocks"][0]  # the original is untouched


def test_sanitize_forces_the_requested_subject():
    assert sanitize_lesson_dict({"subject": "Social Science"}, "Math")["subject"] == "Math"
    assert sanitize_lesson_dict({"subject": "Social Science"}, None)["subject"] == "Social Science"


# ------------------------------------------------------------------ lesson_texts
def test_lesson_texts_cover_every_block_type(sample_lessons):
    for lesson in sample_lessons:
        texts = lesson_texts(lesson)
        assert texts and all(isinstance(t, str) and t for t in texts)
    quiz_lesson = next(l for l in sample_lessons if l.title == "Counting to Five")
    joined = " ".join(lesson_texts(quiz_lesson))
    assert "Tap each apple" in joined and "makes 5" in joined


def test_lesson_texts_includes_the_lesson_title(sample_lessons):
    # The frontend shows lesson.title to the child, so output safety must see it too.
    lesson = sample_lessons[0]
    texts = lesson_texts(lesson)
    assert lesson.title in texts
    assert texts[0] == lesson.title


# ------------------------------------------------------------------- build_prompt
def test_build_prompt_replaces_every_placeholder():
    chunks = [Chunk(text="A river is moving water.", source="Simple English Wikipedia: River")]
    system, user = build_prompt(LessonRequest(topic="rivers", subject="Geography"), chunks, False, PROMPTS_DIR)
    for placeholder in ("{topic}", "{subject}", "{care_note}", "{context}"):
        assert placeholder not in user
    assert "Topic: rivers" in user and "Subject: Geography" in user
    assert "[1] (Simple English Wikipedia: River) A river is moving water." in user
    assert "JSON" in system


def test_build_prompt_without_chunks_or_subject():
    _, user = build_prompt(LessonRequest(topic="rivers"), [], False, PROMPTS_DIR)
    assert "(no reference text available)" in user and "Subject: Auto" in user


def test_build_prompt_adds_care_note_only_when_asked():
    req = LessonRequest(topic="sad feelings")
    assert "sensitive" in build_prompt(req, [], True, PROMPTS_DIR)[1]
    assert "sensitive" not in build_prompt(req, [], False, PROMPTS_DIR)[1]


def test_build_prompt_appends_feedback():
    _, user = build_prompt(LessonRequest(topic="x"), [], False, PROMPTS_DIR, feedback="answer index 7 is outside")
    assert "PREVIOUS ATTEMPT PROBLEM" in user and "answer index 7 is outside" in user


def test_build_prompt_cannot_be_hijacked_by_placeholders_in_the_topic():
    chunks = [Chunk(text="SECRET CONTEXT", source="s")]
    _, user = build_prompt(LessonRequest(topic="{context}"), chunks, False, PROMPTS_DIR)
    assert "Topic: {context}" in user  # stayed literal; it was not expanded


def test_system_prompt_contains_a_valid_example_lesson():
    system = (PROMPTS_DIR / "lesson_system.txt").read_text(encoding="utf-8")
    example = system[system.index("EXAMPLE OF A GOOD LESSON") :].split("\n", 1)[1]
    from app.schemas.lesson import Lesson

    Lesson.model_validate(json.loads(example))
