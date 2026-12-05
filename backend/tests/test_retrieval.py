import os

import pytest
from app.config import REPO_ROOT, SUBJECT_TO_DATA
from app.interfaces import Chunk
from app.retrieval.adapter import FaissRetriever
from app.retrieval.stub import StubRetriever


def test_chunk_subject_defaults_to_none_and_old_constructor_works():
    chunk = Chunk(text="t", source="s", url="u", score=0.5)
    assert chunk.subject is None
    assert chunk.text == "t" and chunk.source == "s" and chunk.url == "u" and chunk.score == 0.5


def test_stub_returns_chunks_about_the_topic():
    chunks = StubRetriever().retrieve("volcanoes", "Geography", k=4)
    assert chunks and all(isinstance(c, Chunk) for c in chunks)
    assert "volcanoes" in chunks[0].text.lower()


def test_stub_respects_k():
    assert len(StubRetriever().retrieve("rivers", k=1)) == 1


def test_faiss_retriever_with_missing_index_returns_nothing(tmp_path):
    retriever = FaissRetriever(tmp_path, "Qwen/Qwen3-Embedding-0.6B", SUBJECT_TO_DATA)
    assert retriever.retrieve("rivers", "Geography") == []
    assert retriever.ready is False


def test_faiss_retriever_blank_topic_returns_nothing(tmp_path):
    retriever = FaissRetriever(tmp_path, "m", SUBJECT_TO_DATA)
    assert retriever.retrieve("   ") == []


def test_faiss_retries_load_only_after_cooldown(tmp_path, monkeypatch):
    """Failed loads must not stick forever: retry after RETRY_AFTER_S, then stop once ready."""
    clock = {"now": 1_000.0}
    monkeypatch.setattr("app.retrieval.adapter.time.monotonic", lambda: clock["now"])

    retriever = FaissRetriever(tmp_path, "fake-model", SUBJECT_TO_DATA)
    attempts = {"n": 0}
    record = {
        "text": "A river is moving water.",
        "title": "River",
        "source": "simple_wikipedia",
        "source_url": "",
        "subject": "Geography",
    }

    class _Vec:
        def astype(self, _dtype):
            return self

    class _Model:
        def encode(self, _texts, **_kwargs):
            return _Vec()

    class _Index:
        def search(self, _query, _k):
            return [[0.99]], [[0]]

    def fake_load():
        attempts["n"] += 1
        if attempts["n"] == 1:
            raise RuntimeError("transient load failure")
        retriever._model = _Model()
        retriever._index = _Index()
        retriever._records = [record]

    monkeypatch.setattr(retriever, "_load", fake_load)

    # a) first failure -> []; a second call inside the cooldown must not re-load
    assert retriever.retrieve("rivers", "Geography") == []
    assert retriever.ready is False
    assert attempts["n"] == 1
    clock["now"] += FaissRetriever.RETRY_AFTER_S - 1
    assert retriever.retrieve("rivers", "Geography") == []
    assert attempts["n"] == 1

    # b) after the cooldown, retry; success -> passages and ready
    clock["now"] += 1
    chunks = retriever.retrieve("rivers", "Geography")
    assert attempts["n"] == 2
    assert retriever.ready is True
    assert len(chunks) == 1 and "river" in chunks[0].text.lower()

    # c) once loaded successfully, never load again
    clock["now"] += FaissRetriever.RETRY_AFTER_S * 10
    again = retriever.retrieve("rivers", "Geography")
    assert attempts["n"] == 2
    assert again == chunks


def _fake_ready_retriever(tmp_path, monkeypatch, scores, records, **kwargs) -> FaissRetriever:
    """Wire a FaissRetriever that never touches faiss / sentence_transformers."""
    retriever = FaissRetriever(tmp_path, "fake-model", SUBJECT_TO_DATA, **kwargs)

    class _Vec:
        def astype(self, _dtype):
            return self

    class _Model:
        def encode(self, _texts, **_kwargs):
            return _Vec()

    class _Index:
        def search(self, _query, _k):
            n = min(_k, len(scores))
            return [scores[:n]], [list(range(n))]

    def fake_load():
        retriever._model = _Model()
        retriever._index = _Index()
        retriever._records = records

    monkeypatch.setattr(retriever, "_load", fake_load)
    return retriever


def test_faiss_min_score_keeps_only_high_enough_chunks(tmp_path, monkeypatch):
    records = [
        {"text": "strong match about rivers", "title": "River", "source": "simple_wikipedia", "source_url": "", "subject": "Geography"},
        {"text": "borderline match about rivers", "title": "Stream", "source": "simple_wikipedia", "source_url": "", "subject": "Geography"},
        {"text": "weak match about rivers", "title": "Water", "source": "simple_wikipedia", "source_url": "", "subject": "Geography"},
    ]
    retriever = _fake_ready_retriever(
        tmp_path, monkeypatch, scores=[0.50, 0.45, 0.40], records=records, min_score=0.45
    )
    chunks = retriever.retrieve("rivers", "Geography", k=4)
    assert [c.score for c in chunks] == [0.50, 0.45]
    assert all(c.score >= 0.45 for c in chunks)


def test_faiss_fills_chunk_subject_from_metadata(tmp_path, monkeypatch):
    records = [
        {
            "text": "strong match about rivers",
            "title": "River",
            "source": "simple_wikipedia",
            "source_url": "",
            "subject": "Mathematics",
        },
        {
            "text": "another match about rivers",
            "title": "Stream",
            "source": "simple_wikipedia",
            "source_url": "",
            "subject": "Geography",
        },
    ]
    retriever = _fake_ready_retriever(
        tmp_path, monkeypatch, scores=[0.9, 0.8], records=records, min_score=0.0
    )
    chunks = retriever.retrieve("rivers", subject=None, k=2)
    assert [c.subject for c in chunks] == ["Mathematics", "Geography"]


def test_faiss_min_score_returns_empty_when_all_below(tmp_path, monkeypatch):
    records = [
        {"text": "weak a", "title": "A", "source": "simple_wikipedia", "source_url": "", "subject": "Geography"},
        {"text": "weak b", "title": "B", "source": "simple_wikipedia", "source_url": "", "subject": "Geography"},
    ]
    retriever = _fake_ready_retriever(
        tmp_path, monkeypatch, scores=[0.44, 0.30], records=records, min_score=0.45
    )
    assert retriever.retrieve("rivers", "Geography", k=4) == []


def test_faiss_default_min_score_drops_nothing(tmp_path, monkeypatch):
    records = [
        {"text": "a", "title": "A", "source": "simple_wikipedia", "source_url": "", "subject": "Geography"},
        {"text": "b", "title": "B", "source": "simple_wikipedia", "source_url": "", "subject": "Geography"},
    ]
    # No min_score kwarg: old behaviour — keep every subject-matched hit up to k.
    retriever = _fake_ready_retriever(tmp_path, monkeypatch, scores=[0.40, 0.10], records=records)
    chunks = retriever.retrieve("rivers", "Geography", k=4)
    assert [c.score for c in chunks] == [0.40, 0.10]


def test_embed_documents_uses_search_lock_and_returns_normalised_2d(tmp_path, monkeypatch):
    import numpy as np

    retriever = FaissRetriever(tmp_path, "fake-model", SUBJECT_TO_DATA)
    held = {"during_encode": False}

    class _Model:
        def encode(self, texts, **kwargs):
            assert kwargs.get("normalize_embeddings") is True
            assert "prompt_name" not in kwargs
            # Search lock must already be held by embed_documents.
            held["during_encode"] = not retriever._search_lock.acquire(blocking=False)
            if not held["during_encode"]:
                retriever._search_lock.release()
            raw = np.asarray([[3.0, 4.0]] * len(texts), dtype=np.float64)
            # Caller asked for normalised output; fake model returns raw — adapter may
            # rely on normalize_embeddings=True, so we return already-normalised rows.
            norms = np.linalg.norm(raw, axis=1, keepdims=True)
            return raw / norms

    def fake_load():
        retriever._model = _Model()
        retriever._index = object()
        retriever._records = []

    monkeypatch.setattr(retriever, "_load", fake_load)
    out = retriever.embed_documents(["hello", "world"])
    assert held["during_encode"] is True
    assert getattr(out, "ndim", None) == 2
    assert out.shape[0] == 2
    norms = np.linalg.norm(np.asarray(out, dtype=np.float64), axis=1)
    assert np.allclose(norms, 1.0)


def test_embed_documents_raises_when_load_failed(tmp_path, monkeypatch):
    retriever = FaissRetriever(tmp_path, "fake-model", SUBJECT_TO_DATA)

    def boom():
        raise FileNotFoundError("no index")

    monkeypatch.setattr(retriever, "_load", boom)
    with pytest.raises(RuntimeError):
        retriever.embed_documents(["hello"])
    assert retriever.ready is False


# This test loads the real 0.6B model (a large download the first time), so it only runs when you
# ask for it:   set RUN_REAL_RETRIEVAL=1   (Windows: $env:RUN_REAL_RETRIEVAL="1")
@pytest.mark.skipif(os.environ.get("RUN_REAL_RETRIEVAL") != "1", reason="set RUN_REAL_RETRIEVAL=1 to run")
def test_real_index_returns_relevant_chunks():
    pytest.importorskip("faiss")
    pytest.importorskip("sentence_transformers")
    index_dir = REPO_ROOT / "data" / "index"
    assert (index_dir / "lessons.faiss").is_file(), "data/index/lessons.faiss is missing"
    retriever = FaissRetriever(index_dir, "Qwen/Qwen3-Embedding-0.6B", SUBJECT_TO_DATA)
    chunks = retriever.retrieve("What is a river?", "Geography", k=4)
    assert retriever.ready
    assert 1 <= len(chunks) <= 4
    assert all(c.text and c.source for c in chunks)
    assert chunks[0].score >= chunks[-1].score
