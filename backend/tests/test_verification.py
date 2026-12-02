import copy
import json

import pytest
from app.interfaces import Chunk
from app.pipeline.stages import lesson_texts
from app.verification.claim_check import ClaimReport, StubClaimChecker
from app.verification.reading_level import count_syllables, reading_level
from app.verification.schema_check import LessonInvalid, validate_lesson_dict

from tests.conftest import SAMPLES_DIR


def good() -> dict:
    return json.loads((SAMPLES_DIR / "counting-to-five.json").read_text(encoding="utf-8"))


# ------------------------------------------------------------------ schema_check
def test_valid_lesson_passes():
    assert validate_lesson_dict(good()).title == "Counting to Five"


def test_error_message_is_short_and_names_the_field():
    data = copy.deepcopy(good())
    next(b for b in data["blocks"] if b["type"] == "quiz")["answer"] = 7
    with pytest.raises(LessonInvalid) as info:
        validate_lesson_dict(data)
    message = str(info.value)
    assert "answer" in message and "outside" in message
    assert len(message) < 400


def test_many_errors_are_summarised():
    data = copy.deepcopy(good())
    data["subject"] = "History"
    data["title"] = ""
    data["emoji"] = ""
    for block in data["blocks"]:
        block["type"] = "nonsense"
    with pytest.raises(LessonInvalid) as info:
        validate_lesson_dict(data)
    assert "more problems" in str(info.value) or len(str(info.value).split(";")) <= 6


def test_non_dict_is_rejected():
    with pytest.raises(LessonInvalid):
        validate_lesson_dict([1, 2, 3])  # type: ignore[arg-type]


# ----------------------------------------------------------------- reading_level
@pytest.mark.parametrize(
    ("word", "expected"),
    [("cat", 1), ("apple", 2), ("sunlight", 2), ("computer", 3), ("make", 1), ("the", 1), ("table", 2), ("I", 1)],
)
def test_syllable_counts(word, expected):
    assert count_syllables(word) == expected


def test_syllables_of_a_non_word_is_zero():
    assert count_syllables("123") == 0


def test_sample_lessons_are_easy_enough(sample_lessons):
    for lesson in sample_lessons:
        report = reading_level(lesson_texts(lesson), max_grade=5.0)
        assert report.ok, f"{lesson.title} scored grade {report.grade}"
        assert report.words > 0 and report.sentences > 0


def test_academic_text_is_too_hard():
    hard = [
        "Photosynthesis is the biochemical process through which chlorophyll-containing organisms "
        "convert electromagnetic radiation into chemical energy, synthesizing carbohydrates "
        "from atmospheric carbon dioxide and absorbed groundwater."
    ]
    report = reading_level(hard, max_grade=5.0)
    assert report.ok is False and report.grade > 10


def test_empty_text_is_ok():
    report = reading_level([], max_grade=5.0)
    assert report.ok and report.grade == 0.0


def test_threshold_is_respected():
    texts = ["The cat sat on the mat."]
    assert reading_level(texts, max_grade=5.0).ok
    assert not reading_level(texts, max_grade=-10).ok


# ------------------------------------------------------------------- claim_check
def test_stub_claim_checker_is_honest_about_not_checking(sample_lessons):
    report = StubClaimChecker().check(sample_lessons[0], [Chunk(text="t", source="s")])
    assert isinstance(report, ClaimReport)
    assert report.status == "unverified"
