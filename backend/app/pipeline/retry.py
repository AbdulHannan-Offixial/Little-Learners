"""
Generate a lesson and, if the model's answer is not a valid lesson, ask again with the problem
explained. Network problems (LLMError) are NOT retried: they fail fast.
"""
import logging
from collections.abc import Callable

from app.config import Settings
from app.llm.base import LLMClient
from app.pipeline.stages import extract_json, lesson_texts, sanitize_lesson_dict
from app.schemas.api import LessonRequest
from app.schemas.lesson import Lesson
from app.verification.reading_level import reading_level
from app.verification.schema_check import LessonInvalid, validate_lesson_dict

logger = logging.getLogger("lessons.retry")


class GenerationFailed(Exception):
    """No valid lesson after all attempts."""


def generate_valid_lesson(
    llm: LLMClient,
    system_builder: Callable[[str | None], tuple[str, str]],
    settings: Settings,
    req: LessonRequest,
) -> tuple[Lesson, int]:
    """Return (lesson, attempts_used). `system_builder(feedback)` returns (system, user)."""
    attempts = settings.max_retries + 1
    feedback: str | None = None

    for attempt in range(1, attempts + 1):
        system, user = system_builder(feedback)
        raw = llm.generate(system, user)  # LLMError propagates on purpose
        try:
            data = extract_json(raw)
            data = sanitize_lesson_dict(data, req.subject)
            lesson = validate_lesson_dict(data)
            if settings.reading_level_strict:
                report = reading_level(lesson_texts(lesson), settings.max_reading_grade)
                if not report.ok:
                    raise LessonInvalid(
                        f"reading level too high (grade {report.grade:.1f}); "
                        "use shorter sentences and simpler words"
                    )
            return lesson, attempt
        except LessonInvalid as problem:
            feedback = str(problem)
            logger.warning("attempt %d/%d rejected: %s", attempt, attempts, feedback)

    raise GenerationFailed(f"No valid lesson after {attempts} attempts. Last problem: {feedback}")
