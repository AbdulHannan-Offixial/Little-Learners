"""
Schema check: is this dictionary a valid Lesson?

The error text is kept SHORT and readable because, on a retry, it is sent back to the model
so it can fix its own mistake.
"""
from pydantic import ValidationError

from app.schemas.lesson import Lesson


class LessonInvalid(Exception):
    """The model's answer was not a valid lesson. The message says why, in plain words."""


def validate_lesson_dict(data: dict) -> Lesson:
    if not isinstance(data, dict):
        raise LessonInvalid("The answer must be one JSON object")
    try:
        return Lesson.model_validate(data)
    except ValidationError as error:
        errors = error.errors()
        parts = []
        for item in errors[:5]:
            where = ".".join(str(p) for p in item["loc"]) or "lesson"
            message = str(item["msg"]).removeprefix("Value error, ")
            parts.append(f"{where}: {message}")
        if len(errors) > 5:
            parts.append(f"(+{len(errors) - 5} more problems)")
        raise LessonInvalid("; ".join(parts)) from error
