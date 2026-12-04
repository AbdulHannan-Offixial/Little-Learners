"""
Short-topic safety for queries of a few words (k-NN skips those).

Looks up letter-only words against backend/app/safety/short_topics.json.
Never logs the child's text.
"""
from __future__ import annotations

import json
import logging
import re
from pathlib import Path

from app.interfaces import SafetyResult
from app.safety.messages import REFUSAL_MESSAGE, SAFE_SUGGESTIONS

logger = logging.getLogger("lessons.safety.short_topics")

_DEFAULT_PATH = Path(__file__).with_name("short_topics.json")
_LETTERS = re.compile(r"[a-z]+")


class ShortTopicSafety:
    def __init__(self, path: Path | None = None, max_words: int = 3) -> None:
        self._max_words = max(0, int(max_words))
        self._block: frozenset[str] = frozenset()
        self._care: frozenset[str] = frozenset()
        self._load(path or _DEFAULT_PATH)

    def _load(self, path: Path) -> None:
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
            block = data.get("block", [])
            care = data.get("care", [])
            if not isinstance(block, list) or not isinstance(care, list):
                raise ValueError("block/care must be lists")
            self._block = frozenset(str(w).lower() for w in block)
            self._care = frozenset(str(w).lower() for w in care)
        except Exception as error:  # noqa: BLE001 — missing/invalid file => always ALLOW
            logger.warning(
                "short-topic safety inactive (%s); always ALLOW",
                type(error).__name__,
            )
            self._block = frozenset()
            self._care = frozenset()

    @staticmethod
    def _words(text: str) -> list[str]:
        return _LETTERS.findall(text.lower())

    def _hits(self, word: str, table: frozenset[str]) -> bool:
        if word in table:
            return True
        if word.endswith("s") and word[:-1] in table:
            return True
        return False

    def check_input(self, text: str, age: int = 8) -> SafetyResult:
        words = self._words(text or "")
        if len(words) == 0 or len(words) > self._max_words:
            return SafetyResult(allowed=True, decision="ALLOW")

        if any(self._hits(w, self._block) for w in words):
            return SafetyResult(
                allowed=False,
                decision="BLOCK",
                reason="short topic on block list",
                message=REFUSAL_MESSAGE,
                suggestions=list(SAFE_SUGGESTIONS),
            )
        if any(self._hits(w, self._care) for w in words):
            return SafetyResult(allowed=True, decision="ALLOW_WITH_CARE")
        return SafetyResult(allowed=True, decision="ALLOW")

    def check_output(self, text: str, age: int = 8) -> SafetyResult:
        return SafetyResult(allowed=True, decision="ALLOW")
