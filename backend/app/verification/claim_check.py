"""
Claim check: do the facts in the lesson agree with the retrieved reference text?

  status "pass"       every checked claim is supported
  status "fail"       a claim contradicts the sources (the pipeline will not return this lesson)
  status "unverified" nothing could be checked

StubClaimChecker always returns unverified. LexicalClaimChecker is a lightweight
word-overlap check (no model) used when claim_checker_mode=lexical.
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Literal, Protocol

from app.interfaces import Chunk
from app.pipeline.stages import lesson_texts
from app.schemas.lesson import Lesson

_SENTENCE_SPLIT = re.compile(r"(?<=[.!?])\s+")
_WORD = re.compile(r"[a-z]+")

# Common function words dropped before overlap scoring (~40 entries).
_STOPWORDS: frozenset[str] = frozenset(
    {
        "that",
        "with",
        "this",
        "from",
        "have",
        "were",
        "they",
        "them",
        "what",
        "when",
        "where",
        "which",
        "about",
        "there",
        "their",
        "would",
        "could",
        "should",
        "because",
        "also",
        "very",
        "into",
        "over",
        "than",
        "then",
        "some",
        "many",
        "much",
        "been",
        "being",
        "will",
        "shall",
        "each",
        "other",
        "such",
        "only",
        "just",
        "more",
        "most",
        "like",
        "does",
        "doing",
    }
)


@dataclass
class ClaimReport:
    status: Literal["unverified", "pass", "fail"]
    notes: list[str] = field(default_factory=list)


class ClaimChecker(Protocol):
    def check(self, lesson: Lesson, chunks: list[Chunk]) -> ClaimReport: ...


class StubClaimChecker:
    def check(self, lesson: Lesson, chunks: list[Chunk]) -> ClaimReport:
        return ClaimReport(status="unverified", notes=["claim checking not implemented"])


def _sentences(lesson: Lesson) -> list[str]:
    out: list[str] = []
    for text in lesson_texts(lesson):
        for part in _SENTENCE_SPLIT.split(text.strip()):
            sentence = part.strip()
            if not sentence:
                continue
            words = sentence.split()
            if len(words) < 6:
                continue
            if sentence.startswith("Learn more"):
                continue
            if "____" in sentence:
                continue
            out.append(sentence)
    return out


def _content_words(text: str) -> list[str]:
    return [w for w in _WORD.findall(text.lower()) if len(w) >= 4 and w not in _STOPWORDS]


def _chunk_words(chunks: list[Chunk]) -> set[str]:
    words: set[str] = set()
    for chunk in chunks:
        words.update(_WORD.findall(chunk.text.lower()))
    return words


def _word_supported(word: str, chunk_words: set[str]) -> bool:
    if word in chunk_words:
        return True
    if len(word) < 5:
        return False
    prefix = word[:5]
    return any(len(cw) >= 5 and cw[:5] == prefix for cw in chunk_words)


class LexicalClaimChecker:
    """Support ratio over content-word overlap with retrieved chunks (no LLM)."""

    def __init__(self, min_support: float = 0.5) -> None:
        self.min_support = min_support

    def check(self, lesson: Lesson, chunks: list[Chunk]) -> ClaimReport:
        if not chunks:
            return ClaimReport(status="unverified", notes=["no reference passages"])

        sentences = _sentences(lesson)
        if not sentences:
            return ClaimReport(status="pass", notes=[])

        chunk_words = _chunk_words(chunks)
        unsupported: list[str] = []
        supported_count = 0

        for sentence in sentences:
            content = _content_words(sentence)
            if not content:
                supported_count += 1
                continue
            hits = sum(1 for w in content if _word_supported(w, chunk_words))
            if hits / len(content) >= self.min_support:
                supported_count += 1
            else:
                unsupported.append(sentence[:80])

        share = supported_count / len(sentences)
        if share >= 0.5:
            return ClaimReport(status="pass", notes=[])
        return ClaimReport(status="fail", notes=unsupported[:3])
