"""
Build a simple story-only lesson from retrieved chunks — no LLM, no invented facts.
Every body sentence must come from the chunk text after light cleanup.
"""
from __future__ import annotations

import re
import unicodedata

from app.interfaces import Chunk

_CITATION = re.compile(r"\[\d+\]")
_ROUND_PARENS = re.compile(r"\([^)]*\)")
_SPACE_BEFORE_PUNCT = re.compile(r"\s+([,.;:!?])")
_SPACE_IN_BRACKETS = re.compile(r"\[\s+|\s+\]")
_MULTI_SPACE = re.compile(r"\s+")
_URL = re.compile(r"https?://|www\.", re.IGNORECASE)
_SENTENCE_SPLIT = re.compile(r"(?<=[.!?])\s+")
_DIGITS_ONLY_LIST = re.compile(r"^[\d\s.,;:\-/]+$")

_SUBJECT_EMOJI = {
    "English": "📚",
    "Math": "🔢",
    "Geography": "🌍",
    "Science": "🔬",
    "Computer": "💻",
}


def build_extractive_lesson(topic: str, subject: str | None, chunks: list[Chunk]) -> dict | None:
    """Return a Lesson-shaped dict from chunk sentences, or None if too little usable text."""
    ordered = sorted(chunks, key=lambda c: c.score, reverse=True)
    if not ordered:
        return None

    sentences: list[str] = []
    seen: set[str] = set()
    for chunk in ordered:
        for sentence in _usable_sentences(chunk.text):
            key = sentence.lower()
            if key in seen:
                continue
            seen.add(key)
            sentences.append(sentence)

    if len(sentences) < 3:
        return None

    resolved_subject = subject or "Science"
    title_source = (topic or "").strip() or resolved_subject
    title = title_source.title()
    emoji = _SUBJECT_EMOJI.get(resolved_subject, "📖")
    best_source = ordered[0].source or "our sources"

    blocks: list[dict] = []
    # At most 6 story blocks, 1–2 sentences each (extras beyond 12 sentences are unused).
    i = 0
    while i < len(sentences) and len(blocks) < 6:
        take = min(2, len(sentences) - i)
        text = " ".join(sentences[i : i + take])
        blocks.append({"type": "story", "emoji": emoji, "text": text})
        i += take

    blocks.append(
        {
            "type": "story",
            "emoji": "📚",
            "text": f"Learn more in {best_source}.",
        }
    )

    return {
        "title": title[:120],
        "subject": resolved_subject,
        "emoji": emoji,
        "blocks": blocks,
    }


def _clean_text(text: str) -> str:
    text = _CITATION.sub("", text)
    text = _ROUND_PARENS.sub("", text)
    text = _SPACE_BEFORE_PUNCT.sub(r"\1", text)
    text = _SPACE_IN_BRACKETS.sub(lambda m: m.group(0).strip(), text)
    text = _MULTI_SPACE.sub(" ", text).strip()
    return text


def _usable_sentences(text: str) -> list[str]:
    cleaned = _clean_text(text)
    if not cleaned:
        return []
    # Ensure terminal punctuation so a trailing clause still counts as a sentence.
    raw_parts = _SENTENCE_SPLIT.split(cleaned)
    out: list[str] = []
    for part in raw_parts:
        sentence = part.strip()
        if not sentence:
            continue
        if sentence[-1] not in ".!?":
            sentence = sentence + "."
        if _is_usable(sentence):
            out.append(sentence)
    return out


def _is_usable(sentence: str) -> bool:
    if not sentence or not sentence[0].isupper():
        return False
    if _URL.search(sentence):
        return False
    if "ISBN" in sentence.upper():
        return False
    if _DIGITS_ONLY_LIST.match(sentence):
        return False
    if not _latin_letters_only(sentence):
        return False
    words = sentence.split()
    if not (4 <= len(words) <= 22):
        return False
    return True


def _latin_letters_only(text: str) -> bool:
    """Reject Cyrillic, Gurmukhi, Arabic, and any other non-Latin letters."""
    for ch in text:
        if not ch.isalpha():
            continue
        name = unicodedata.name(ch, "")
        if not name.startswith("LATIN"):
            return False
    return True
