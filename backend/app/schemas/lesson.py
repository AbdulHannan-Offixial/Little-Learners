"""
Lesson schema: the Python (Pydantic) version of frontend/src/types.ts.

Every lesson the model produces MUST pass through `Lesson.model_validate(...)`
before it is sent to the frontend. If validation fails, Pydantic raises a
ValidationError and the pipeline can retry or return an error.

If you change a block here, change frontend/src/types.ts too (and tell Abdullah).
"""
from __future__ import annotations

from typing import Annotated, Literal, Union

from pydantic import BaseModel, ConfigDict, Field, model_validator

Subject = Literal["English", "Math", "Geography", "Science", "Computer"]


class Strict(BaseModel):
    """Base class: unknown fields are rejected, so typos from the LLM are caught."""

    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)


# Reusable constrained types
Emoji = Annotated[str, Field(min_length=1, max_length=16)]
Text = Annotated[str, Field(min_length=1, max_length=600)]
ShortText = Annotated[str, Field(min_length=1, max_length=120)]


# ---------------------------------------------------------------- blocks
class Story(Strict):
    type: Literal["story"]
    emoji: Emoji
    text: Text
    audio: str | None = None  # URL added later by the TTS stage


class ExplainerStep(Strict):
    emoji: Emoji
    text: Text


class Explainer(Strict):
    type: Literal["explainer"]
    title: ShortText
    steps: Annotated[list[ExplainerStep], Field(min_length=1, max_length=8)]


class Counting(Strict):
    type: Literal["counting"]
    emoji: Emoji
    count: Annotated[int, Field(ge=1, le=20)]
    prompt: ShortText


class Quiz(Strict):
    type: Literal["quiz"]
    question: Text
    options: Annotated[list[ShortText], Field(min_length=2, max_length=4)]
    answer: Annotated[int, Field(ge=0)]
    explanation: Text

    @model_validator(mode="after")
    def check_answer(self) -> "Quiz":
        if self.answer >= len(self.options):
            raise ValueError(f"answer index {self.answer} is outside the {len(self.options)} options")
        lowered = [o.lower() for o in self.options]
        if len(set(lowered)) != len(lowered):
            raise ValueError("quiz options must be different from each other")
        return self


class NumberLine(Strict):
    type: Literal["numberline"]
    prompt: ShortText
    min: int
    max: int
    start: int
    target: int

    @model_validator(mode="after")
    def check_range(self) -> "NumberLine":
        if self.min >= self.max:
            raise ValueError("min must be smaller than max")
        if self.max - self.min > 20:
            raise ValueError("number line can show at most 21 numbers")
        for name in ("start", "target"):
            if not self.min <= getattr(self, name) <= self.max:
                raise ValueError(f"{name} must be between min and max")
        return self


class Card(Strict):
    emoji: Emoji | None = None
    front: ShortText
    back: ShortText


class Flashcard(Strict):
    type: Literal["flashcard"]
    cards: Annotated[list[Card], Field(min_length=1, max_length=10)]


class DiagramLabel(Strict):
    x: Annotated[float, Field(ge=0, le=100)]  # percent of the picture width
    y: Annotated[float, Field(ge=0, le=100)]  # percent of the picture height
    name: ShortText
    info: Text


class Diagram(Strict):
    type: Literal["diagram"]
    prompt: ShortText
    emoji: Emoji
    image: str | None = None
    labels: Annotated[list[DiagramLabel], Field(min_length=1, max_length=8)]


class Pair(Strict):
    left: ShortText
    right: ShortText


class Match(Strict):
    type: Literal["match"]
    prompt: ShortText
    pairs: Annotated[list[Pair], Field(min_length=2, max_length=6)]

    @model_validator(mode="after")
    def check_unique(self) -> "Match":
        lefts = [p.left.lower() for p in self.pairs]
        rights = [p.right.lower() for p in self.pairs]
        if len(set(lefts)) != len(lefts) or len(set(rights)) != len(rights):
            raise ValueError("match pairs must all be different (the game needs one right answer)")
        return self


# One block is exactly one of these; Pydantic reads the "type" field to choose.
Block = Annotated[
    Union[Story, Explainer, Counting, Quiz, NumberLine, Flashcard, Diagram, Match],
    Field(discriminator="type"),
]


# ---------------------------------------------------------------- lesson
class Lesson(Strict):
    title: ShortText
    subject: Subject
    emoji: Emoji
    blocks: Annotated[list[Block], Field(min_length=1, max_length=12)]
