"""
Lesson schema: the Python (Pydantic) version of frontend/src/types.ts.

Every lesson the model produces MUST pass through `Lesson.model_validate(...)`
before it is sent to the frontend. If validation fails, Pydantic raises a
ValidationError and the pipeline can retry or return an error.

If you change a block here, change frontend/src/types.ts too (and tell Abdullah).
"""
from __future__ import annotations

import string
from typing import Annotated, Literal

from pydantic import AfterValidator, BaseModel, ConfigDict, Field, model_validator

Subject = Literal["English", "Math", "Geography", "Social Science", "Computer"]


class Strict(BaseModel):
    """Base class: unknown fields are rejected, so typos from the LLM are caught."""

    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)


def _emoji_utf16_length(value: str) -> str:
    """Emoji max length matches JavaScript string.length (UTF-16 code units)."""
    if len(value) < 1:
        raise ValueError("String should have at least 1 character")
    utf16_units = len(value.encode("utf-16-le")) // 2
    if utf16_units > 16:
        raise ValueError("String should have at most 16 characters")
    return value


# Reusable constrained types
Emoji = Annotated[str, AfterValidator(_emoji_utf16_length)]
Text = Annotated[str, Field(min_length=1, max_length=600)]
ShortText = Annotated[str, Field(min_length=1, max_length=120)]
BucketName = Annotated[str, Field(min_length=1, max_length=30)]

AnimationName = Literal[
    "fade_in",
    "count_up",
    "number_line_hop",
    "flow_arrows",
    "highlight_words",
    "group_merge",
    "split_parts",
    "cycle_loop",
    "timeline",
]


def _fold(value: str) -> str:
    return value.casefold()


def _unique(values: list[str], message: str) -> None:
    folded = [_fold(v) for v in values]
    if len(set(folded)) != len(folded):
        raise ValueError(message)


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
    hint: ShortText | None = None
    title: ShortText
    animation: AnimationName = "fade_in"
    steps: Annotated[list[ExplainerStep], Field(min_length=1, max_length=8)]


class Counting(Strict):
    type: Literal["counting"]
    hint: ShortText | None = None
    emoji: Emoji
    count: Annotated[int, Field(ge=1, le=20)]
    prompt: ShortText


class Quiz(Strict):
    type: Literal["quiz"]
    hint: ShortText | None = None
    question: Text
    options: Annotated[list[ShortText], Field(min_length=2, max_length=4)]
    answer: Annotated[int, Field(ge=0)]
    explanation: Text

    @model_validator(mode="after")
    def check_answer(self) -> Quiz:
        if self.answer >= len(self.options):
            raise ValueError(f"answer index {self.answer} is outside the {len(self.options)} options")
        lowered = [o.lower() for o in self.options]
        if len(set(lowered)) != len(lowered):
            raise ValueError("quiz options must be different from each other")
        return self


class NumberLine(Strict):
    type: Literal["numberline"]
    hint: ShortText | None = None
    prompt: ShortText
    min: int
    max: int
    start: int
    target: int

    @model_validator(mode="after")
    def check_range(self) -> NumberLine:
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
    emoji: Emoji | None = None


class Match(Strict):
    type: Literal["match"]
    hint: ShortText | None = None
    prompt: ShortText
    pairs: Annotated[list[Pair], Field(min_length=2, max_length=6)]

    @model_validator(mode="after")
    def check_unique(self) -> Match:
        lefts = [p.left.lower() for p in self.pairs]
        rights = [p.right.lower() for p in self.pairs]
        if len(set(lefts)) != len(lefts) or len(set(rights)) != len(rights):
            raise ValueError("match pairs must all be different (the game needs one right answer)")
        return self


class TrueFalseStatement(Strict):
    text: Text
    answer: bool
    explanation: Text


class TrueFalse(Strict):
    type: Literal["truefalse"]
    hint: ShortText | None = None
    statements: Annotated[list[TrueFalseStatement], Field(min_length=1, max_length=5)]


class SortBucket(Strict):
    name: BucketName
    emoji: Emoji


class SortItem(Strict):
    text: ShortText
    emoji: Emoji | None = None
    bucket: Annotated[int, Field(ge=0)]


class Sort(Strict):
    type: Literal["sort"]
    hint: ShortText | None = None
    prompt: ShortText
    buckets: Annotated[list[SortBucket], Field(min_length=2, max_length=3)]
    items: Annotated[list[SortItem], Field(min_length=3, max_length=8)]

    @model_validator(mode="after")
    def check_buckets(self) -> Sort:
        _unique([b.name for b in self.buckets], "bucket names must be unique")
        _unique([item.text for item in self.items], "item texts must be unique")
        for item in self.items:
            if item.bucket >= len(self.buckets):
                raise ValueError(f"bucket index {item.bucket} is outside the {len(self.buckets)} buckets")
        used = {item.bucket for item in self.items}
        if len(used) != len(self.buckets):
            raise ValueError("every bucket must have at least one item")
        return self


class OrderStep(Strict):
    text: ShortText
    emoji: Emoji | None = None


class Order(Strict):
    type: Literal["order"]
    hint: ShortText | None = None
    prompt: ShortText
    steps: Annotated[list[OrderStep], Field(min_length=3, max_length=6)]

    @model_validator(mode="after")
    def check_steps(self) -> Order:
        _unique([step.text for step in self.steps], "steps must have different texts")
        return self


class TapItem(Strict):
    emoji: Emoji
    label: ShortText
    correct: bool


class Tap(Strict):
    type: Literal["tap"]
    hint: ShortText | None = None
    prompt: ShortText
    items: Annotated[list[TapItem], Field(min_length=3, max_length=8)]

    @model_validator(mode="after")
    def check_items(self) -> Tap:
        if sum(item.correct for item in self.items) != 1:
            raise ValueError("exactly one item must have correct true")
        _unique([item.label for item in self.items], "labels must be unique")
        return self


class Sentence(Strict):
    type: Literal["sentence"]
    hint: ShortText | None = None
    prompt: ShortText
    words: Annotated[list[ShortText], Field(min_length=3, max_length=10)]

    @model_validator(mode="after")
    def check_words(self) -> Sentence:
        for word in self.words:
            if " " in word:
                raise ValueError("a word may not contain spaces")
        keys = ["".join(ch for ch in word.casefold() if ch not in string.punctuation) for word in self.words]
        if len(set(keys)) != len(keys):
            raise ValueError("words must be unique after ignoring case and punctuation")
        return self


class Mistake(Strict):
    type: Literal["mistake"]
    hint: ShortText | None = None
    prompt: ShortText
    items: Annotated[list[ShortText], Field(min_length=3, max_length=6)]
    wrong: Annotated[int, Field(ge=0)]
    fix: ShortText
    explanation: Text

    @model_validator(mode="after")
    def check_wrong(self) -> Mistake:
        _unique(self.items, "items must be unique")
        if self.wrong >= len(self.items):
            raise ValueError(f"wrong index {self.wrong} is outside the {len(self.items)} items")
        return self


class Groups(Strict):
    type: Literal["groups"]
    hint: ShortText | None = None
    emoji: Emoji
    groups: Annotated[int, Field(ge=1, le=5)]
    per_group: Annotated[int, Field(ge=1, le=6)]
    prompt: ShortText
    choices: Annotated[list[Annotated[int, Field(ge=0)]], Field(min_length=3, max_length=3)]

    @model_validator(mode="after")
    def check_choices(self) -> Groups:
        if len(set(self.choices)) != len(self.choices):
            raise ValueError("choices must be distinct")
        product = self.groups * self.per_group
        if product not in self.choices:
            raise ValueError("choices must include the product of groups and per_group")
        return self


class ScenarioChoice(Strict):
    text: ShortText
    good: bool
    feedback: Text


class Scenario(Strict):
    type: Literal["scenario"]
    hint: ShortText | None = None
    situation: Text
    emoji: Emoji
    choices: Annotated[list[ScenarioChoice], Field(min_length=2, max_length=3)]

    @model_validator(mode="after")
    def check_good(self) -> Scenario:
        if not any(choice.good for choice in self.choices):
            raise ValueError("at least one choice must have good true")
        return self


class MemoryPair(Strict):
    a: ShortText
    b: ShortText


class Memory(Strict):
    type: Literal["memory"]
    hint: ShortText | None = None
    prompt: ShortText | None = None
    pairs: Annotated[list[MemoryPair], Field(min_length=3, max_length=6)]

    @model_validator(mode="after")
    def check_unique_values(self) -> Memory:
        values = [pair.a for pair in self.pairs] + [pair.b for pair in self.pairs]
        _unique(values, "pair values must be unique")
        return self


# One block is exactly one of these; Pydantic reads the "type" field to choose.
Block = Annotated[
    Story
    | Explainer
    | Counting
    | Quiz
    | NumberLine
    | Flashcard
    | Diagram
    | Match
    | TrueFalse
    | Sort
    | Order
    | Tap
    | Sentence
    | Mistake
    | Groups
    | Scenario
    | Memory,
    Field(discriminator="type"),
]


# ---------------------------------------------------------------- lesson
class Lesson(Strict):
    title: ShortText
    subject: Subject
    emoji: Emoji
    blocks: Annotated[list[Block], Field(min_length=1, max_length=12)]
