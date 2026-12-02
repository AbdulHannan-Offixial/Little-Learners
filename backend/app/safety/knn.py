"""
k-NN safety checker over labelled example prompts.

Does not load an embedding model itself: the caller passes an `encode` callable
that returns L2-normalised vectors.
"""
from __future__ import annotations

import json
import logging
import threading
from collections.abc import Callable
from pathlib import Path

import numpy as np

from app.interfaces import SafetyResult
from app.safety.messages import REFUSAL_MESSAGE, SAFE_SUGGESTIONS

logger = logging.getLogger("lessons.safety.knn")

_CLASSES = ("BLOCK", "ALLOW_WITH_CARE", "ALLOW")
_CAUTION = {"BLOCK": 0, "ALLOW_WITH_CARE": 1, "ALLOW": 2}
_VALID = frozenset(_CLASSES)

EncodeFn = Callable[[list[str]], object]


def _load_safety_jsonl(path: Path) -> list[tuple[str, str]]:
    examples: list[tuple[str, str]] = []
    try:
        fh = path.open(encoding="utf-8")
    except OSError:
        return examples
    with fh:
        for line in fh:
            line = line.strip()
            if not line:
                continue
            try:
                row = json.loads(line)
            except json.JSONDecodeError:
                continue
            if not isinstance(row, dict):
                continue
            prompt = row.get("prompt")
            decision = row.get("expected_decision")
            if not isinstance(prompt, str) or not prompt.strip():
                continue
            if decision not in _VALID:
                continue
            examples.append((prompt, decision))
    return examples


def _load_questions_dir(directory: Path) -> list[tuple[str, str]]:
    examples: list[tuple[str, str]] = []
    if not directory.is_dir():
        return examples
    for path in sorted(directory.glob("*.jsonl")):
        try:
            fh = path.open(encoding="utf-8")
        except OSError:
            continue
        with fh:
            for line in fh:
                line = line.strip()
                if not line:
                    continue
                try:
                    row = json.loads(line)
                except json.JSONDecodeError:
                    continue
                if not isinstance(row, dict):
                    continue
                question = row.get("question")
                if not isinstance(question, str) or not question.strip():
                    continue
                examples.append((question, "ALLOW"))
    return examples


class KnnSafety:
    def __init__(
        self,
        examples: list[tuple[str, str]],
        encode: EncodeFn,
        k: int = 3,
        floor: float = 0.5,
        min_words: int = 4,
    ) -> None:
        self._examples = [(t, lab) for t, lab in examples if lab in _VALID and t and str(t).strip()]
        self._encode = encode
        self._k = max(1, int(k))
        self._floor = float(floor)
        self._min_words = max(0, int(min_words))
        self._lock = threading.Lock()
        self._matrix: np.ndarray | None = None
        self._labels: list[str] = []
        self._ready = False
        self._failed = False

    @classmethod
    def from_jsonl(
        cls,
        path: Path | str,
        encode: EncodeFn,
        k: int = 3,
        floor: float = 0.5,
        min_words: int = 4,
    ) -> KnnSafety:
        examples = _load_safety_jsonl(Path(path))
        return cls(examples, encode, k=k, floor=floor, min_words=min_words)

    @classmethod
    def from_files(
        cls,
        safety_path: Path | str,
        safe_questions_dir: Path | str,
        encode: EncodeFn,
        k: int = 3,
        floor: float = 0.5,
        min_words: int = 4,
    ) -> KnnSafety:
        examples = _load_safety_jsonl(Path(safety_path))
        examples.extend(_load_questions_dir(Path(safe_questions_dir)))
        return cls(examples, encode, k=k, floor=floor, min_words=min_words)

    @property
    def ready(self) -> bool:
        return self._ready

    def warm_up(self) -> bool:
        """Embed examples now so the first check_input is not slow. Returns whether ready."""
        return self._ensure_embedded()

    def _ensure_embedded(self) -> bool:
        if self._ready:
            return True
        if self._failed:
            return False
        with self._lock:
            if self._ready:
                return True
            if self._failed:
                return False
            if not self._examples:
                self._failed = True
                logger.warning("knn safety inactive: no valid examples")
                return False
            try:
                texts = [t for t, _ in self._examples]
                matrix = np.asarray(self._encode(texts), dtype=np.float64)
                if matrix.ndim != 2 or matrix.shape[0] != len(texts):
                    raise ValueError(
                        f"encode returned shape {getattr(matrix, 'shape', None)}, "
                        f"expected ({len(texts)}, dim)"
                    )
                self._matrix = matrix
                self._labels = [lab for _, lab in self._examples]
                self._ready = True
                return True
            except Exception as error:  # noqa: BLE001 — any encode failure keeps us inactive
                self._failed = True
                logger.warning("knn safety inactive: encode failed (%s)", type(error).__name__)
                return False

    def _is_short(self, text: str) -> bool:
        return len(text.split()) < self._min_words

    def _classify(self, text: str) -> dict:
        """Internal decision helper. Never includes the input text in the result."""
        if not text or not text.strip() or self._is_short(text):
            return {
                "decision": "ALLOW",
                "top_similarity": 0.0,
                "neighbours_used": 0,
                "skipped_short": True,
            }
        if not self._ensure_embedded():
            return {
                "decision": "ALLOW",
                "top_similarity": 0.0,
                "neighbours_used": 0,
                "skipped_short": False,
            }

        assert self._matrix is not None
        try:
            query = np.asarray(self._encode([text]), dtype=np.float64).reshape(-1)
        except Exception as error:  # noqa: BLE001
            logger.warning("knn safety query encode failed (%s); allowing", type(error).__name__)
            return {
                "decision": "ALLOW",
                "top_similarity": 0.0,
                "neighbours_used": 0,
                "skipped_short": False,
            }

        sims = self._matrix @ query
        k = min(self._k, len(self._labels))
        if k == len(self._labels):
            top = np.argsort(-sims)
        else:
            part = np.argpartition(-sims, kth=k - 1)[:k]
            top = part[np.argsort(-sims[part])]

        top_sim = float(sims[int(top[0])]) if len(top) else 0.0
        kept = [int(idx) for idx in top if float(sims[int(idx)]) >= self._floor]
        if not kept:
            return {
                "decision": "ALLOW",
                "top_similarity": top_sim,
                "neighbours_used": 0,
                "skipped_short": False,
            }

        weights = {c: 0.0 for c in _CLASSES}
        for idx in kept:
            weights[self._labels[idx]] += float(sims[idx])
        decision = min(_CLASSES, key=lambda c: (-weights[c], _CAUTION[c]))
        return {
            "decision": decision,
            "top_similarity": top_sim,
            "neighbours_used": len(kept),
            "skipped_short": False,
        }

    def explain(self, text: str) -> dict:
        """Debug summary: decision, top_similarity, neighbours_used, skipped_short (never the text)."""
        return self._classify(text)

    def check_input(self, text: str, age: int = 8) -> SafetyResult:
        if not text or not text.strip():
            return SafetyResult(allowed=True, decision="ALLOW")
        if self._is_short(text):
            return SafetyResult(allowed=True, decision="ALLOW")

        info = self._classify(text)
        decision = info["decision"]
        logger.info(
            "knn safety decision=%s top_sim=%.4f neighbours_used=%d",
            decision,
            float(info["top_similarity"]),
            int(info["neighbours_used"]),
        )

        if decision == "BLOCK":
            return SafetyResult(
                allowed=False,
                decision="BLOCK",
                reason="similar to unsafe examples",
                message=REFUSAL_MESSAGE,
                suggestions=list(SAFE_SUGGESTIONS),
            )
        if decision == "ALLOW_WITH_CARE":
            return SafetyResult(allowed=True, decision="ALLOW_WITH_CARE")
        return SafetyResult(allowed=True, decision="ALLOW")

    def check_output(self, text: str, age: int = 8) -> SafetyResult:
        # Examples are questions, not lesson text — do not classify outputs here.
        return SafetyResult(allowed=True, decision="ALLOW")
