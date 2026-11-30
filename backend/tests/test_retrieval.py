import os

import pytest

from app.config import REPO_ROOT, SUBJECT_TO_DATA
from app.interfaces import Chunk
from app.retrieval.adapter import FaissRetriever
from app.retrieval.stub import StubRetriever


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
