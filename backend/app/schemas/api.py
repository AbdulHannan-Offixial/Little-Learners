"""
Request and response shapes for the HTTP API (see shared/API_CONTRACT.md).

The frontend sends LessonRequest and receives EITHER a Lesson (lesson.py)
OR a Refusal. Both come back with HTTP 200, because the frontend treats
4xx/5xx as a generic "server error".
"""
from __future__ import annotations

from typing import Annotated, Literal

from pydantic import BaseModel, Field

from app.schemas.lesson import Subject


class LessonRequest(BaseModel):
    topic: Annotated[str, Field(max_length=200)] = ""
    subject: Subject | None = None


class Refusal(BaseModel):
    refused: Literal[True] = True
    message: str
    suggestions: list[str] = []
