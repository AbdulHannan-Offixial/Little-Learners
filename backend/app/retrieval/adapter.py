"""
Adapter: makes Obaidullah's FAISS index look like a Retriever.

It does exactly what data/scripts/search_test.py does:
  * documents were embedded WITHOUT a prompt, queries are embedded with prompt_name="query"
  * vectors are L2-normalised and the index is IndexFlatIP, so a higher score = closer
The model and index load lazily, once, on first use. faiss and sentence_transformers are imported
inside the loader so the rest of the app (and the tests) work without them installed.
"""
import json
import logging
import threading
import time
from pathlib import Path

from app.interfaces import Chunk

logger = logging.getLogger("lessons.retrieval")

SOURCE_LABELS = {
    "simple_wikipedia": "Simple English Wikipedia",
    "wikibooks": "Wikibooks",
}


class FaissRetriever:
    # After a failed load, wait this many seconds before trying again (transient download/disk errors).
    RETRY_AFTER_S = 60

    def __init__(
        self,
        index_dir: Path,
        model_name: str,
        subject_map: dict[str, str | None],
        min_score: float = 0.0,
    ) -> None:
        self.index_dir = Path(index_dir)
        self.model_name = model_name
        self.subject_map = subject_map
        self.min_score = min_score
        self._load_lock = threading.Lock()
        self._search_lock = threading.Lock()
        self._loaded = False
        self._ready = False
        self._failed_at: float | None = None  # time.monotonic() of the last failed load attempt
        self._model = None
        self._index = None
        self._records: list[dict] = []

    @property
    def ready(self) -> bool:
        """True once the model and index loaded successfully."""
        return self._ready

    def warm_up(self) -> None:
        """Load everything now (called at server start) so the first request is not slow."""
        self._ensure_loaded()

    def _load(self) -> None:
        """Load model + index into self. Raises on any failure (caller records timing)."""
        import faiss
        from sentence_transformers import SentenceTransformer

        index_path = self.index_dir / "lessons.faiss"
        meta_path = self.index_dir / "metadata.json"
        if not index_path.is_file() or not meta_path.is_file():
            raise FileNotFoundError(f"lessons.faiss / metadata.json not found in {self.index_dir}")

        index = faiss.read_index(str(index_path))
        records = json.loads(meta_path.read_text(encoding="utf-8"))
        if index.ntotal != len(records):
            raise ValueError(
                f"index has {index.ntotal} vectors but metadata has {len(records)} records; "
                "rebuild the index with data/scripts/embed_index.py"
            )
        model = SentenceTransformer(self.model_name)

        self._index, self._records, self._model = index, records, model

    def _ensure_loaded(self) -> None:
        if self._loaded:
            return
        if self._failed_at is not None and (time.monotonic() - self._failed_at) < self.RETRY_AFTER_S:
            return
        with self._load_lock:
            if self._loaded:
                return
            if self._failed_at is not None and (time.monotonic() - self._failed_at) < self.RETRY_AFTER_S:
                return
            try:
                self._load()
                self._ready = True
                self._loaded = True
                self._failed_at = None
                logger.info("retrieval ready: %d chunks, model %s", len(self._records), self.model_name)
            except Exception as error:  # noqa: BLE001 (any failure must not crash the server)
                logger.warning("retrieval unavailable, lessons will have no reference text: %s", error)
                self._ready = False
                self._failed_at = time.monotonic()

    def embed_documents(self, texts: list[str]):
        """Embed texts as documents (no query prompt). Raises RuntimeError if the model is not loaded."""
        self._ensure_loaded()
        if not self._ready or self._model is None:
            raise RuntimeError("retrieval model is not loaded")
        with self._search_lock:
            # Same encoding as the FAISS index documents: no prompt_name, L2-normalised.
            return self._model.encode(
                texts,
                normalize_embeddings=True,
                convert_to_numpy=True,
            )

    def retrieve(self, topic: str, subject: str | None = None, k: int = 4) -> list[Chunk]:
        self._ensure_loaded()
        if not self._ready or not topic.strip():
            return []

        wanted = self.subject_map.get(subject) if subject else None
        fetch = min(k * 5, len(self._records)) if wanted else min(k, len(self._records))

        with self._search_lock:
            query = self._model.encode(
                [topic], prompt_name="query", normalize_embeddings=True, convert_to_numpy=True
            ).astype("float32")
            scores, ids = self._index.search(query, fetch)

        chunks: list[Chunk] = []
        for score, position in zip(scores[0], ids[0]):
            if position < 0:
                continue
            record = self._records[int(position)]
            if wanted and record.get("subject") != wanted:
                continue
            score_f = float(score)
            if score_f < self.min_score:
                continue
            label = SOURCE_LABELS.get(record.get("source", ""), record.get("source", ""))
            chunks.append(
                Chunk(
                    text=record["text"],
                    source=f"{label}: {record.get('title', '')}",
                    url=record.get("source_url", ""),
                    score=score_f,
                    subject=record.get("subject"),
                )
            )
            if len(chunks) >= k:
                break
        return chunks
