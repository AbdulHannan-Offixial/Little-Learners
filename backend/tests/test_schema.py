"""
Tests for the lesson schema. Run from the backend/ folder with:  pytest -v

Part 1: every sample lesson from Abdullah must be VALID.
Part 2: deliberately broken lessons must be REJECTED.
"""
import copy
import json
from pathlib import Path

import pytest
from pydantic import ValidationError

from app.schemas.lesson import Lesson

SAMPLES_DIR = Path(__file__).resolve().parents[2] / "shared" / "samples"
SAMPLE_FILES = sorted(SAMPLES_DIR.glob("*.json"))


def load(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def first_block(lesson: dict, block_type: str) -> dict:
    return next(b for b in lesson["blocks"] if b["type"] == block_type)


# ------------------------------------------------------------- part 1
def test_samples_exist():
    assert SAMPLE_FILES, f"No sample lessons found in {SAMPLES_DIR}"


@pytest.mark.parametrize("path", SAMPLE_FILES, ids=lambda p: p.stem)
def test_sample_is_valid(path):
    Lesson.model_validate(load(path))


# ------------------------------------------------------------- part 2
@pytest.fixture
def good() -> dict:
    return copy.deepcopy(load(SAMPLES_DIR / "counting-to-five.json"))


def test_quiz_answer_out_of_range(good):
    first_block(good, "quiz")["answer"] = 7
    with pytest.raises(ValidationError):
        Lesson.model_validate(good)


def test_quiz_duplicate_options(good):
    first_block(good, "quiz")["options"] = ["4", "4", "6"]
    with pytest.raises(ValidationError):
        Lesson.model_validate(good)


def test_numberline_target_outside_range(good):
    first_block(good, "numberline")["target"] = 99
    with pytest.raises(ValidationError):
        Lesson.model_validate(good)


def test_unknown_block_type(good):
    good["blocks"].append({"type": "video", "url": "x"})
    with pytest.raises(ValidationError):
        Lesson.model_validate(good)


def test_extra_field_rejected(good):
    good["difficulty"] = "hard"
    with pytest.raises(ValidationError):
        Lesson.model_validate(good)


def test_wrong_subject(good):
    good["subject"] = "History"
    with pytest.raises(ValidationError):
        Lesson.model_validate(good)


def test_empty_blocks(good):
    good["blocks"] = []
    with pytest.raises(ValidationError):
        Lesson.model_validate(good)


def test_match_duplicate_pairs():
    lesson = load(SAMPLES_DIR / "rhyming-words.json")
    first_block(lesson, "match")["pairs"][1]["left"] = "Cat"
    with pytest.raises(ValidationError):
        Lesson.model_validate(lesson)
