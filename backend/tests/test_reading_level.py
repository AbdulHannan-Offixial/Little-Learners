"""Focused unit tests for app.verification.reading_level.

Cases already covered in test_verification.py are not repeated here
(cat/apple/etc. syllable table, academic >10, empty list, crude threshold).
"""
from app.verification.reading_level import count_syllables, reading_level


# ---------------------------------------------------------------- count_syllables
def test_count_syllables_banana_and_government():
    assert count_syllables("banana") == 3
    # Linguistically "government" is usually 3 (gov-ern-ment); the heuristic agrees.
    assert count_syllables("government") == 3


def test_count_syllables_empty_string_is_zero():
    assert count_syllables("") == 0


def test_count_syllables_strips_punctuation():
    assert count_syllables("cat!") == 1
    assert count_syllables("apple,") == 2


# ----------------------------------------------------------------- reading_level
def test_simple_child_text_grade_at_or_below_three():
    texts = [
        "The cat sat on a mat. A dog ran to me. We like the sun.",
    ]
    report = reading_level(texts, max_grade=5.0)
    assert report.words > 0 and report.sentences > 0
    assert report.grade <= 3


def test_empty_strings_do_not_crash():
    report = reading_level([""], max_grade=5.0)
    assert report.grade == 0.0
    assert report.words == 0
    assert report.sentences == 0
    assert report.ok is True

    report2 = reading_level(["", "   "], max_grade=5.0)
    assert report2.grade == 0.0 and report2.ok is True


def test_max_grade_ok_just_above_and_not_ok_just_below():
    texts = ["Birds can fly high up."]
    base = reading_level(texts, max_grade=100.0)
    assert base.words > 0
    grade = base.grade
    assert reading_level(texts, max_grade=grade + 0.01).ok is True
    assert reading_level(texts, max_grade=grade - 0.01).ok is False


def test_max_grade_equal_to_reported_grade_should_be_ok():
    texts = ["Birds can fly high up."]
    grade = reading_level(texts, max_grade=100.0).grade
    assert reading_level(texts, max_grade=grade).ok is True


def test_punctuation_only_text_does_not_divide_by_zero():
    report = reading_level(["... !!!", "???"], max_grade=5.0)
    assert report.grade == 0.0
    assert report.words == 0
    assert report.sentences == 0
    assert report.ok is True
