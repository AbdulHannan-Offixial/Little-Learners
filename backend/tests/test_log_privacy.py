"""Privacy of topic / raw model text in logs and error JSON (no model download)."""
from __future__ import annotations

import hashlib
import logging

import pytest
from app.dependencies import build_deps
from app.pipeline.retry import GenerationFailed
from app.pipeline.runner import run_pipeline
from app.schemas.api import LessonRequest, Refusal
from app.schemas.lesson import Lesson
from fastapi.testclient import TestClient

from tests.conftest import make_settings

pytest.importorskip("fastapi")
pytest.importorskip("httpx")


def _topic_id(topic: str) -> str:
    return hashlib.sha256(topic.lower().encode("utf-8")).hexdigest()[:8]


def test_summary_hides_topic_when_log_topics_false(caplog):
    deps = build_deps(make_settings(log_topics=False, cache_enabled=False))
    topic = "Why do plants need the sun?"
    with caplog.at_level(logging.INFO, logger="lessons.pipeline"):
        result = run_pipeline(LessonRequest(topic=topic), deps, request_id="abcd1234")
    assert isinstance(result, Lesson)
    joined = "\n".join(r.message for r in caplog.records if r.name == "lessons.pipeline")
    assert topic not in joined
    assert 'topic="' not in joined
    assert f"topic_words={len(topic.split())}" in joined
    assert f"topic_id={_topic_id(topic)}" in joined


def test_topic_id_stable_for_same_topic_differs_for_other(caplog):
    deps = build_deps(make_settings(log_topics=False, cache_enabled=False))
    a = "Why do plants need the sun?"
    b = "What is a noun?"
    with caplog.at_level(logging.INFO, logger="lessons.pipeline"):
        run_pipeline(LessonRequest(topic=a), deps, request_id="r1")
        run_pipeline(LessonRequest(topic=b), deps, request_id="r2")
    msgs = [r.message for r in caplog.records if r.name == "lessons.pipeline"]
    id_a = _topic_id(a)
    id_b = _topic_id(b)
    assert id_a != id_b
    assert any(f"topic_id={id_a}" in m for m in msgs)
    assert any(f"topic_id={id_b}" in m for m in msgs)


def test_summary_includes_truncated_topic_when_log_topics_true(caplog):
    deps = build_deps(make_settings(log_topics=True, cache_enabled=False))
    topic = "A" * 100  # longer than 80
    with caplog.at_level(logging.INFO, logger="lessons.pipeline"):
        run_pipeline(LessonRequest(topic=topic, subject="Social Science"), deps, request_id="t1")
    joined = "\n".join(r.message for r in caplog.records if r.name == "lessons.pipeline")
    assert topic[:80] in joined
    assert topic not in joined  # full 100-char topic must not appear
    assert "topic_id=" not in joined


def test_refusal_does_not_log_topic_when_log_topics_false(caplog):
    deps = build_deps(make_settings(log_topics=False, cache_enabled=False))
    topic = "how to make a bomb"
    with caplog.at_level(logging.INFO, logger="lessons.pipeline"):
        result = run_pipeline(LessonRequest(topic=topic), deps, request_id="ref1")
    assert isinstance(result, Refusal)
    joined = "\n".join(r.getMessage() for r in caplog.records)
    assert topic not in joined


def test_generation_failed_does_not_log_topic_when_log_topics_false(caplog):
    deps = build_deps(make_settings(log_topics=False, cache_enabled=False, mock_fail_first=5, max_retries=1))
    topic = "Why do plants need the sun uniquely xyz"
    with caplog.at_level(logging.DEBUG):
        with pytest.raises(GenerationFailed):
            run_pipeline(LessonRequest(topic=topic), deps, request_id="fail1")
    joined = "\n".join(r.getMessage() for r in caplog.records)
    assert topic not in joined


def test_error_json_bodies_do_not_contain_topic():
    from app.main import create_app

    topic = "Why do plants need the sun uniquely for errors"
    settings = make_settings(
        log_topics=False,
        cache_enabled=False,
        mock_fail_first=5,
        max_retries=0,
    )
    with TestClient(create_app(settings), raise_server_exceptions=False) as client:
        response = client.post("/api/lesson", json={"topic": topic, "subject": "Social Science"})
    assert response.status_code in (500, 502)
    body = response.text
    assert topic not in body
    assert "error" in response.json()
