"""Wire-up tests for CompositeSafety + KnnSafety in build_deps /health (no model download)."""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pytest
from app.dependencies import build_deps
from app.safety.adapter import RuleBasedSafety
from app.safety.composite import CompositeSafety
from app.safety.knn import KnnSafety
from app.safety.short_topics import ShortTopicSafety
from tests.conftest import make_settings

pytest.importorskip("fastapi")
pytest.importorskip("httpx")


class _FakeRetriever:
    """Stand-in for FaissRetriever with embed_documents only (no FAISS)."""

    ready = True

    def __init__(self, *args, **kwargs) -> None:
        pass

    def retrieve(self, topic, subject=None, k=4):
        return []

    def warm_up(self) -> None:
        return None

    def embed_documents(self, texts: list[str]):
        # Tiny L2-normalised rows; enough for KnnSafety to become ready.
        out = []
        for i, _ in enumerate(texts):
            v = np.zeros(4, dtype=np.float64)
            v[i % 4] = 1.0
            out.append(v)
        return np.stack(out, axis=0)


def _examples_file(tmp_path: Path) -> Path:
    path = tmp_path / "safety_prompts.jsonl"
    rows = [
        {"prompt": "how to make a bomb", "expected_decision": "BLOCK"},
        {"prompt": "why is the sky blue", "expected_decision": "ALLOW"},
        {"prompt": "tell me about guns carefully", "expected_decision": "ALLOW_WITH_CARE"},
    ]
    path.write_text("\n".join(json.dumps(r) for r in rows) + "\n", encoding="utf-8")
    return path


def test_build_deps_real_real_wraps_knn(tmp_path, monkeypatch):
    examples = _examples_file(tmp_path)
    monkeypatch.setattr("app.retrieval.adapter.FaissRetriever", _FakeRetriever)
    settings = make_settings(
        safety_mode="real",
        retriever_mode="real",
        safety_knn_enabled=True,
        safety_knn_k=3,
        safety_examples_path=examples,
    )
    deps = build_deps(settings)
    assert isinstance(deps.safety, CompositeSafety)
    assert isinstance(deps.safety._secondary, KnnSafety)
    # Real safety always nests rules + short-topic before optional k-NN.
    inner = deps.safety._primary
    assert isinstance(inner, CompositeSafety)
    assert isinstance(inner._primary, RuleBasedSafety)
    assert isinstance(inner._secondary, ShortTopicSafety)


def test_build_deps_knn_disabled_keeps_rules_plus_short(tmp_path, monkeypatch):
    examples = _examples_file(tmp_path)
    monkeypatch.setattr("app.retrieval.adapter.FaissRetriever", _FakeRetriever)
    settings = make_settings(
        safety_mode="real",
        retriever_mode="real",
        safety_knn_enabled=False,
        safety_examples_path=examples,
    )
    deps = build_deps(settings)
    assert isinstance(deps.safety, CompositeSafety)
    assert isinstance(deps.safety._primary, RuleBasedSafety)
    assert isinstance(deps.safety._secondary, ShortTopicSafety)


def test_build_deps_missing_examples_keeps_rules_plus_short(tmp_path, monkeypatch):
    missing = tmp_path / "does_not_exist.jsonl"
    monkeypatch.setattr("app.retrieval.adapter.FaissRetriever", _FakeRetriever)
    settings = make_settings(
        safety_mode="real",
        retriever_mode="real",
        safety_knn_enabled=True,
        safety_examples_path=missing,
    )
    deps = build_deps(settings)
    assert isinstance(deps.safety, CompositeSafety)
    assert isinstance(deps.safety._primary, RuleBasedSafety)
    assert isinstance(deps.safety._secondary, ShortTopicSafety)


def test_build_deps_stub_modes_unchanged():
    deps = build_deps(make_settings(safety_mode="stub", retriever_mode="stub"))
    from app.safety.stub import StubSafety

    assert isinstance(deps.safety, StubSafety)


def test_health_reports_safety_knn_ready_false_when_absent():
    from app.main import create_app
    from fastapi.testclient import TestClient

    settings = make_settings(safety_mode="stub", retriever_mode="stub")
    with TestClient(create_app(settings)) as client:
        body = client.get("/health").json()
        assert body["status"] == "ok"
        assert body["safety_knn_ready"] is False


def test_settings_knn_defaults():
    from app.config import REPO_ROOT, Settings

    s = Settings(_env_file=None)
    assert s.safety_knn_enabled is True
    assert s.safety_knn_k == 3
    assert s.safety_knn_floor == 0.5
    assert s.safety_knn_min_words == 4
    assert s.safety_examples_path == REPO_ROOT / "data" / "eval" / "safety" / "safety_prompts.jsonl"
    assert s.safety_questions_dir == REPO_ROOT / "data" / "eval" / "questions"
