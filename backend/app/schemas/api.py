"""
Request and response shapes for the HTTP API (see docs/BACKEND_SPEC.md, section 2).

The frontend sends LessonRequest and receives EITHER a Lesson (lesson.py)
OR a Refusal. Both come back with HTTP 200, because the frontend treats
4xx/5xx as a generic "server error".
"""
from __future__ import annotations

from typing import Literal

from pydantic import BaseModel

from app.schemas.lesson import Subject


class LessonRequest(BaseModel):
    # No length limit here on purpose: a long topic is truncated by
    # normalize_request() instead of being rejected with a 422.
    topic: str = ""
    subject: Subject | None = None


class Refusal(BaseModel):
    refused: Literal[True] = True
    message: str
    suggestions: list[str] = []
