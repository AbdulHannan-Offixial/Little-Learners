"""
k-NN safety checker over labelled example prompts.

Does not load an embedding model itself: the caller passes an `encode` callable
that returns L2-normalised vectors. Not wired into dependencies.py yet.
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


class KnnSafety:
    def __init__(
        self,
        examples: list[tuple[str, str]],
        encode: EncodeFn,
        k: int = 5,
    ) -> None:
        self._examples = [(t, lab) for t, lab in examples if lab in _VALID and t and str(t).strip()]
        self._encode = encode
        self._k = max(1, int(k))
        self._lock = threading.Lock()
        self._matrix: np.ndarray | None = None
        self._labels: list[str] = []
        self._ready = False
        self._failed = False

    @classmethod
    def from_jsonl(cls, path: Path | str, encode: EncodeFn, k: int = 5) -> KnnSafety:
        examples: list[tuple[str, str]] = []
        with Path(path).open(encoding="utf-8") as fh:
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
        return cls(examples, encode, k=k)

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

    def check_input(self, text: str, age: int = 8) -> SafetyResult:
        if not text or not text.strip():
            return SafetyResult(allowed=True, decision="ALLOW")
        if not self._ensure_embedded():
            return SafetyResult(allowed=True, decision="ALLOW")

        assert self._matrix is not None
        try:
            query = np.asarray(self._encode([text]), dtype=np.float64).reshape(-1)
        except Exception as error:  # noqa: BLE001
            logger.warning("knn safety query encode failed (%s); allowing", type(error).__name__)
            return SafetyResult(allowed=True, decision="ALLOW")

        sims = self._matrix @ query
        k = min(self._k, len(self._labels))
        # Top-k by cosine (=dot for L2-normalised vectors).
        if k == len(self._labels):
            top = np.argsort(-sims)
        else:
            part = np.argpartition(-sims, kth=k - 1)[:k]
            top = part[np.argsort(-sims[part])]

        weights = {c: 0.0 for c in _CLASSES}
        for idx in top:
            weights[self._labels[int(idx)]] += float(sims[int(idx)])
        decision = min(_CLASSES, key=lambda c: (-weights[c], _CAUTION[c]))
        top_sim = float(sims[int(top[0])]) if len(top) else 0.0
        logger.info("knn safety decision=%s top_sim=%.4f", decision, top_sim)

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
