"""
Small pure functions used by the pipeline. No network, no models: easy to test.
"""
import copy
import json
import re
from pathlib import Path

from app.interfaces import Chunk
from app.schemas.api import LessonRequest
from app.schemas.lesson import Lesson
from app.verification.schema_check import LessonInvalid

MAX_TOPIC_CHARS = 200
MAX_CHUNK_CHARS = 1200  # keeps the prompt a sensible size

CARE_NOTE = (
    "This topic is sensitive. Use calm, gentle, reassuring, non-graphic words and, "
    "where relevant, tell the child to talk to a trusted adult."
)


class EmptyRequest(ValueError):
    """The child sent neither a topic nor a subject."""


def normalize_request(req: LessonRequest) -> LessonRequest:
    """Tidy the topic. Idempotent: normalising twice gives the same result."""
    topic = " ".join((req.topic or "").split())[:MAX_TOPIC_CHARS].strip()
    if not topic and req.subject:
        topic = f"an introduction to {req.subject}"
    if not topic:
        raise EmptyRequest("Please type a topic or choose a subject.")
    return req.model_copy(update={"topic": topic})


def make_cache_key(req: LessonRequest, llm_mode: str) -> str:
    return f"{llm_mode}|{req.subject}|{req.topic.lower()}"


def build_prompt(
    req: LessonRequest,
    chunks: list[Chunk],
    care: bool,
    prompts_dir: Path,
    feedback: str | None = None,
) -> tuple[str, str]:
    """Return (system, user). Placeholders are replaced in ONE pass so a topic containing
    '{context}' can never inject anything. (Never use str.format here: the files contain JSON braces.)"""
    system = (Path(prompts_dir) / "lesson_system.txt").read_text(encoding="utf-8")
    template = (Path(prompts_dir) / "lesson_user.txt").read_text(encoding="utf-8")

    if chunks:
        context = "\n".join(
            f"[{i}] ({c.source}) {c.text[:MAX_CHUNK_CHARS]}" for i, c in enumerate(chunks, start=1)
        )
    else:
        context = "(no reference text available)"

    values = {
        "topic": req.topic,
        "subject": req.subject or "Auto",
        "care_note": CARE_NOTE if care else "",
        "context": context,
    }
    user = re.sub(r"\{(topic|subject|care_note|context)\}", lambda m: values[m.group(1)], template)

    if feedback:
        user += f"\n\nPREVIOUS ATTEMPT PROBLEM:\n{feedback}\nReturn ONLY the corrected JSON."
    return system, user


def extract_json(text: str) -> dict:
    """Pull one JSON object out of the model's raw answer (it may add fences or chatter)."""
    if not isinstance(text, str) or not text.strip():
        raise LessonInvalid("The answer was empty")
    cleaned = re.sub(r"```(?:json|JSON)?", "", text)
    start, end = cleaned.find("{"), cleaned.rfind("}")
    if start == -1 or end <= start:
        raise LessonInvalid("The answer was not valid JSON (no JSON object found)")
    try:
        data = json.loads(cleaned[start : end + 1])
    except json.JSONDecodeError as error:
        raise LessonInvalid(f"The answer was not valid JSON: {error.msg} at position {error.pos}") from error
    if not isinstance(data, dict):
        raise LessonInvalid("The answer must be one JSON object")
    return data


def sanitize_lesson_dict(data: dict, subject: str | None) -> dict:
    """Return a cleaned copy: no 'audio' or 'image' keys (the backend owns those, the model must
    not invent URLs), and the subject forced to what the child asked for."""

    def strip(value):
        if isinstance(value, dict):
            return {k: strip(v) for k, v in value.items() if k not in ("audio", "image")}
        if isinstance(value, list):
            return [strip(v) for v in value]
        return value

    cleaned = strip(copy.deepcopy(data))
    if subject:
        cleaned["subject"] = subject
    return cleaned


def lesson_texts(lesson: Lesson) -> list[str]:
    """Every string a child will read, in order."""
    out: list[str] = [lesson.title]
    for b in lesson.blocks:
        if b.type == "story":
            out.append(b.text)
        elif b.type == "explainer":
            out.append(b.title)
            out += [s.text for s in b.steps]
        elif b.type == "counting":
            out.append(b.prompt)
        elif b.type == "quiz":
            out += [b.question, *b.options, b.explanation]
        elif b.type == "numberline":
            out.append(b.prompt)
        elif b.type == "flashcard":
            for c in b.cards:
                out += [c.front, c.back]
        elif b.type == "diagram":
            out.append(b.prompt)
            for label in b.labels:
                out += [label.name, label.info]
        elif b.type == "match":
            out.append(b.prompt)
            for p in b.pairs:
                out += [p.left, p.right]
        elif b.type == "truefalse":
            for statement in b.statements:
                out += [statement.text, statement.explanation]
        elif b.type == "sort":
            out.append(b.prompt)
            out += [bucket.name for bucket in b.buckets]
            out += [item.text for item in b.items]
        elif b.type == "order":
            out.append(b.prompt)
            out += [step.text for step in b.steps]
        elif b.type == "tap":
            out.append(b.prompt)
            out += [item.label for item in b.items]
        elif b.type == "sentence":
            out.append(b.prompt)
            out.append(" ".join(b.words))
        elif b.type == "mistake":
            out += [b.prompt, *b.items, b.fix, b.explanation]
        elif b.type == "groups":
            out.append(b.prompt)
        elif b.type == "scenario":
            out.append(b.situation)
            for choice in b.choices:
                out += [choice.text, choice.feedback]
        elif b.type == "memory":
            if b.prompt:
                out.append(b.prompt)
            for pair in b.pairs:
                out += [pair.a, pair.b]
        if getattr(b, "hint", None):
            out.append(b.hint)
    return out
