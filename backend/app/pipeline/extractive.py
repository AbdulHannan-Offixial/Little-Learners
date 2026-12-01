"""
Build a simple story-only lesson from retrieved chunks — no LLM, no invented facts.
Every body sentence must come from the chunk text after light cleanup.
"""
from __future__ import annotations

import re
import unicodedata

from app.interfaces import Chunk
from app.verification.reading_level import count_syllables

_CITATION = re.compile(r"\[\d+\]")
_ROUND_PARENS = re.compile(r"\([^)]*\)")
_SPACE_BEFORE_PUNCT = re.compile(r"\s+([,.;:!?])")
_SPACE_IN_BRACKETS = re.compile(r"\[\s+|\s+\]")
_MULTI_SPACE = re.compile(r"\s+")
_URL = re.compile(r"https?://|www\.", re.IGNORECASE)
_SENTENCE_SPLIT = re.compile(r"(?<=[.!?])\s+")
_DIGITS_ONLY_LIST = re.compile(r"^[\d\s.,;:\-/]+$")
_LETTERS_WORD = re.compile(r"[a-z]+")
_LETTERS_TOKEN = re.compile(r"[A-Za-z]+")

_STOPWORDS: frozenset[str] = frozenset(
    {
        "a",
        "an",
        "the",
        "is",
        "are",
        "was",
        "were",
        "do",
        "does",
        "did",
        "what",
        "why",
        "how",
        "when",
        "where",
        "who",
        "which",
        "can",
        "i",
        "me",
        "my",
        "you",
        "of",
        "in",
        "on",
        "to",
        "and",
        "or",
        "for",
        "about",
        "tell",
        "explain",
        "teach",
        "learn",
        "with",
        "it",
        "this",
        "that",
        "there",
    }
)

# Must not open the lesson when a better sentence exists.
_BAD_OPENERS: frozenset[str] = frozenset(
    {
        "It",
        "Its",
        "They",
        "Their",
        "This",
        "These",
        "That",
        "Those",
        "He",
        "She",
        "His",
        "Her",
    }
)

_SUBJECT_EMOJI = {
    "English": "📚",
    "Math": "🔢",
    "Geography": "🌍",
    "Science": "🔬",
    "Computer": "💻",
}

# Leave room for an optional quiz + the Learn more story (schema max 12 blocks).
_MAX_STORY_BLOCKS = 5


def build_extractive_lesson(topic: str, subject: str | None, chunks: list[Chunk]) -> dict | None:
    """Return a Lesson-shaped dict from chunk sentences, or None if too little usable text."""
    ordered = sorted(chunks, key=lambda c: c.score, reverse=True)
    if not ordered:
        return None

    topic_words = _topic_words(topic)
    if topic_words:
        ordered = [c for c in ordered if _chunk_is_relevant(c.text, topic_words)]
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

    sentences = _prefer_non_pronoun_opening(sentences)

    resolved_subject = subject or "Science"
    title_source = (topic or "").strip() or resolved_subject
    title = title_source.title()
    emoji = _SUBJECT_EMOJI.get(resolved_subject, "📖")
    best_source = ordered[0].source or "our sources"

    blocks: list[dict] = []
    used_sentences: list[str] = []
    i = 0
    while i < len(sentences) and len(blocks) < _MAX_STORY_BLOCKS:
        take = min(2, len(sentences) - i)
        piece = sentences[i : i + take]
        used_sentences.extend(piece)
        blocks.append({"type": "story", "emoji": emoji, "text": " ".join(piece)})
        i += take

    quiz = _try_make_quiz(used_sentences, topic)
    if quiz is not None:
        blocks.append(quiz)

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


def _topic_words(topic: str) -> list[str]:
    """Meaningful letter-words from the topic (stopwords removed). Empty -> skip the gate."""
    return [w for w in _LETTERS_WORD.findall(topic.lower()) if w not in _STOPWORDS]


def _words_match(a: str, b: str) -> bool:
    if a == b:
        return True
    if len(a) >= 5 and len(b) >= 5 and a[:5] == b[:5]:
        return True
    # Short words (3–4 letters): allow one trailing "s" (nouns ↔ noun).
    a_stem = a[:-1] if a.endswith("s") else a
    b_stem = b[:-1] if b.endswith("s") else b
    if len(a) in (3, 4) or len(b) in (3, 4) or len(a_stem) in (3, 4) or len(b_stem) in (3, 4):
        return a == b_stem or b == a_stem or a_stem == b_stem
    return False


def _chunk_is_relevant(text: str, topic_words: list[str]) -> bool:
    chunk_words = _LETTERS_WORD.findall(text.lower())
    return any(_words_match(tw, cw) for tw in topic_words for cw in chunk_words)


def _prefer_non_pronoun_opening(sentences: list[str]) -> list[str]:
    """Move the first non It/This/... sentence to the front; keep order if none qualify."""
    for index, sentence in enumerate(sentences):
        first = sentence.split()[0].rstrip(".,!?;:\"'")
        if first not in _BAD_OPENERS:
            if index == 0:
                return sentences
            return [sentence, *sentences[:index], *sentences[index + 1 :]]
    return sentences


def _content_letter_words(sentence: str, *, skip_first: bool) -> list[str]:
    """5+ letter, non-stopword letter tokens (original capitalisation preserved)."""
    tokens = _LETTERS_TOKEN.findall(sentence)
    out: list[str] = []
    for i, token in enumerate(tokens):
        if skip_first and i == 0:
            continue
        lower = token.lower()
        if len(lower) < 5 or lower in _STOPWORDS:
            continue
        out.append(token)
    return out


def _try_make_quiz(used_sentences: list[str], topic: str) -> dict | None:
    if not used_sentences:
        return None

    topic_words = _topic_words(topic)
    quiz_sentence: str | None = None
    answer: str | None = None

    for sentence in used_sentences:
        candidates = _content_letter_words(sentence, skip_first=True)
        if not candidates:
            continue
        topic_hits = [w for w in candidates if any(_words_match(w.lower(), tw) for tw in topic_words)]
        if topic_hits:
            # Prefer longest topic-related word.
            answer = max(topic_hits, key=lambda w: len(w))
        else:
            answer = max(candidates, key=lambda w: len(w))
        quiz_sentence = sentence
        break

    if quiz_sentence is None or answer is None:
        return None

    question_body = re.sub(rf"\b{re.escape(answer)}\b", "____", quiz_sentence, count=1)
    question = f"Fill in the blank: {question_body}"

    quiz_words_lower = {w.lower() for w in _LETTERS_TOKEN.findall(quiz_sentence)}
    distractors: list[str] = []
    seen_lower = {answer.lower()}
    for sentence in used_sentences:
        if sentence == quiz_sentence:
            continue
        for word in _content_letter_words(sentence, skip_first=False):
            low = word.lower()
            if low in seen_lower or low in quiz_words_lower:
                continue
            seen_lower.add(low)
            distractors.append(word)
            if len(distractors) >= 2:
                break
        if len(distractors) >= 2:
            break

    if len(distractors) < 2:
        return None

    position = len(topic) % 3
    options: list[str | None] = [None, None, None]
    options[position] = answer
    wrong_iter = iter(distractors[:2])
    for i in range(3):
        if options[i] is None:
            options[i] = next(wrong_iter)

    return {
        "type": "quiz",
        "question": question,
        "options": [str(o) for o in options],
        "answer": position,
        "explanation": quiz_sentence,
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
    if not (4 <= len(words) <= 16):
        return False
    four_plus = 0
    for raw in words:
        letters = re.sub(r"[^A-Za-z]", "", raw)
        if not letters:
            continue
        syl = count_syllables(letters)
        if syl >= 5:
            return False
        if syl >= 4:
            four_plus += 1
            if four_plus > 1:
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
