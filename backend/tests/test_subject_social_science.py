"""Sync-day: frontend subject Science becomes Social Science."""
import pytest
from pydantic import ValidationError

from app.config import DATA_TO_FRONTEND_SUBJECT, SUBJECT_TO_DATA
from app.interfaces import Chunk
from app.pipeline.extractive import build_extractive_lesson
from app.schemas.lesson import Lesson


def test_lesson_accepts_social_science_and_rejects_science():
    data = {
        "title": "Rivers",
        "subject": "Social Science",
        "emoji": "🌍",
        "blocks": [{"type": "story", "emoji": "🌊", "text": "A river flows to the sea."}],
    }
    assert Lesson.model_validate(data).subject == "Social Science"

    data["subject"] = "Science"
    with pytest.raises(ValidationError):
        Lesson.model_validate(data)


def test_subject_to_data_maps_social_science_for_retrieval_filter():
    assert SUBJECT_TO_DATA["Social Science"] == "Social Science"
    assert "Science" not in SUBJECT_TO_DATA


def test_extractive_infers_social_science_and_computer_from_chunks():
    text = (
        "Rivers carry fresh water downhill. Fish live in many rivers. "
        "People use rivers for travel and farming. Birds nest near quiet rivers."
    )
    social = build_extractive_lesson(
        "rivers",
        None,
        [Chunk(text=text, source="wiki", score=0.9, subject="Social Science")],
    )
    assert social is not None
    assert social["subject"] == "Social Science"

    computer = build_extractive_lesson(
        "rivers",
        None,
        [Chunk(text=text, source="wiki", score=0.9, subject="Computer Science")],
    )
    assert computer is not None
    assert computer["subject"] == "Computer"
    assert DATA_TO_FRONTEND_SUBJECT["Computer Science"] == "Computer"
    assert DATA_TO_FRONTEND_SUBJECT["Social Science"] == "Social Science"
