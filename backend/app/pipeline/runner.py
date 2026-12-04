"""
The whole lesson pipeline in ONE function. The HTTP layer only turns its result into JSON.

  normalize -> cache -> safety(input) -> retrieve -> prompt -> LLM (+retry, validate)
  -> reading level -> claim check -> safety(output) -> cache -> Lesson

When llm_mode=retrieval, the LLM step is replaced by build_extractive_lesson (no model call).
"""
import hashlib
import logging
import time

from app.dependencies import PipelineDeps
from app.pipeline.extractive import build_extractive_lesson
from app.pipeline.retry import GenerationFailed, generate_valid_lesson
from app.pipeline.stages import (
    build_prompt,
    lesson_texts,
    make_cache_key,
    normalize_request,
    sanitize_lesson_dict,
)
from app.safety.messages import REFUSAL_MESSAGE, SAFE_SUGGESTIONS
from app.schemas.api import LessonRequest, Refusal
from app.schemas.lesson import Lesson
from app.verification.reading_level import reading_level
from app.verification.schema_check import validate_lesson_dict

logger = logging.getLogger("lessons.pipeline")

EXTRACTIVE_REFUSAL_MESSAGE = (
    "I don't have a lesson about that yet, but I can teach you about these!"
)
EXTRACTIVE_SUGGESTIONS = [
    "What is a noun?",
    "What is a verb?",
    "What is addition?",
    "What is a government?",
    "What is a computer network?",
]


def _refusal(safety_result) -> Refusal:
    return Refusal(
        message=safety_result.message or REFUSAL_MESSAGE,
        suggestions=safety_result.suggestions or list(SAFE_SUGGESTIONS),
    )


def run_pipeline(req: LessonRequest, deps: PipelineDeps, request_id: str = "-") -> Lesson | Refusal:
    started = time.perf_counter()
    settings = deps.settings
    req = normalize_request(req)  # raises EmptyRequest when there is nothing to teach

    def summary(**fields) -> None:
        ms = int((time.perf_counter() - started) * 1000)
        extra = " ".join(f"{k}={v}" for k, v in fields.items())
        if settings.log_topics:
            topic_part = f'topic="{req.topic[:80]}"'
        else:
            words = len(req.topic.split())
            topic_id = hashlib.sha256(req.topic.lower().encode("utf-8")).hexdigest()[:8]
            topic_part = f"topic_words={words} topic_id={topic_id}"
        logger.info(
            "req=%s subject=%s %s %s ms=%d",
            request_id,
            req.subject,
            topic_part,
            extra,
            ms,
        )

    # 1. cache
    key = make_cache_key(req, settings.llm_mode)
    if deps.cache is not None:
        cached = deps.cache.get(key)
        if cached is not None:
            summary(cache_hit=True)
            return cached

    # 2. safety on the child's request (the LLM is never called for a blocked request)
    safety = deps.safety.check_input(req.topic)
    if not safety.allowed:
        summary(cache_hit=False, safety=safety.decision, outcome="refused_input")
        return _refusal(safety)

    # 3. reference text (a retrieval problem must never break a lesson)
    try:
        chunks = deps.retriever.retrieve(req.topic, req.subject, settings.retrieval_k)
    except Exception:
        logger.exception("retrieval failed; continuing without reference text")
        chunks = []

    # 4. generate + validate
    if settings.llm_mode == "retrieval":
        raw = build_extractive_lesson(req.topic, req.subject, chunks)
        if raw is None:
            # No usable passages: friendly refusal, never cached, never call the LLM.
            summary(cache_hit=False, safety=safety.decision, chunks=len(chunks), outcome="refused_no_passages")
            return Refusal(message=EXTRACTIVE_REFUSAL_MESSAGE, suggestions=list(EXTRACTIVE_SUGGESTIONS))
        lesson = validate_lesson_dict(sanitize_lesson_dict(raw, req.subject))
        attempts = 1
    else:
        care = safety.decision == "ALLOW_WITH_CARE"

        def system_builder(feedback: str | None) -> tuple[str, str]:
            return build_prompt(req, chunks, care, settings.prompts_dir, feedback)

        lesson, attempts = generate_valid_lesson(deps.llm, system_builder, settings, req)

    # 5. checks on the finished lesson
    texts = lesson_texts(lesson)
    report = reading_level(texts, settings.max_reading_grade)
    if not report.ok:
        logger.warning("req=%s reading level grade %.1f is above %.1f", request_id, report.grade, settings.max_reading_grade)

    claims = deps.claim_checker.check(lesson, chunks)
    if claims.status == "fail":
        raise GenerationFailed(f"Claim check failed: {'; '.join(claims.notes)}")

    out = deps.safety.check_output(" ".join(texts))
    if not out.allowed:
        summary(cache_hit=False, safety=safety.decision, outcome="refused_output")
        return _refusal(out)

    # 6. remember and return
    if deps.cache is not None:
        deps.cache.set(key, lesson)
    summary(
        cache_hit=False,
        safety=safety.decision,
        chunks=len(chunks),
        attempts=attempts,
        grade=f"{report.grade:.1f}",
        claims=claims.status,
    )
    return lesson
