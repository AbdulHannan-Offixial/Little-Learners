"""
Build a simple story-only lesson from retrieved chunks — no LLM, no invented facts.
Every body sentence must come from the chunk text after light cleanup.
"""
from __future__ import annotations

import re
import unicodedata
from collections import Counter
from difflib import SequenceMatcher

from app.config import DATA_TO_FRONTEND_SUBJECT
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

# Sentences that point at something said earlier — keep only when that earlier sentence is kept too.
_REFERENCE_OPENERS: frozenset[str] = frozenset(
    {
        "it",
        "its",
        "this",
        "these",
        "that",
        "those",
        "they",
        "their",
        "them",
        "he",
        "she",
        "his",
        "her",
        "such",
        "there",
        "here",
    }
)

# Cross-references to layout / earlier text that make no sense out of the article.
DANGLING_PHRASES: frozenset[str] = frozenset(
    {
        "above",
        "below",
        "following",
        "previous",
        "previously",
        "earlier",
        "later in",
        "from this",
        "as a result of this",
        "see also",
        "as mentioned",
        "in this article",
        "this article",
        "this page",
        "the section",
        "the list",
        "the table",
        "the figure",
        "the picture",
        "the diagram",
        "shown here",
        "shown below",
        "see the",
    }
)

_DANGLING_RE = re.compile(
    "|".join(rf"\b{re.escape(p)}\b" for p in sorted(DANGLING_PHRASES, key=len, reverse=True)),
    re.IGNORECASE,
)

_SUBJECT_EMOJI = {
    "English": "📚",
    "Math": "🔢",
    "Geography": "🌍",
    "Social Science": "🔬",
    "Computer": "💻",
}

# Stay lowercase in titles unless they are the first word.
_SMALL_TITLE_WORDS: frozenset[str] = frozenset(
    {"a", "an", "the", "of", "in", "on", "to", "and", "or", "is", "are", "do", "does", "for"}
)

# Leave room for an optional quiz + the Learn more story (schema max 12 blocks).
_MAX_STORY_BLOCKS = 5


def title_case(text: str) -> str:
    """Title-case for lesson titles: keep small words lower (unless first); never Child'S."""
    if not text:
        return text
    words = text.split()
    out: list[str] = []
    for index, word in enumerate(words):
        lowered = word.lower()
        letters = "".join(ch for ch in lowered if ch.isalpha())
        if index > 0 and letters in _SMALL_TITLE_WORDS:
            out.append(lowered)
            continue
        chars = list(lowered)
        for i, ch in enumerate(chars):
            if ch.isalpha():
                chars[i] = ch.upper()
                break
        out.append("".join(chars))
    return " ".join(out)


def _resolve_subject(request_subject: str | None, best_chunk: Chunk) -> str:
    if request_subject:
        return request_subject
    data_subject = best_chunk.subject
    if not data_subject:
        return "Social Science"
    return DATA_TO_FRONTEND_SUBJECT.get(data_subject, "Social Science")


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
        prev_kept: str | None = None
        for sentence in _chunk_sentences(chunk.text):
            if _has_dangling_phrase(sentence):
                prev_kept = None
                continue
            is_ref = _is_reference_opener(sentence)
            usable = _is_usable(sentence)
            if is_ref:
                # Same-chunk predecessor must have been kept and still sit just before us.
                if prev_kept is None or not sentences or sentences[-1] != prev_kept:
                    prev_kept = None
                    continue
            if not usable:
                prev_kept = None
                continue
            key = sentence.lower()
            if key in seen:
                prev_kept = None
                continue
            seen.add(key)
            sentences.append(sentence)
            prev_kept = sentence

    if len(sentences) < 3:
        return None

    resolved_subject = _resolve_subject(subject, ordered[0])
    title_source = (topic or "").strip() or resolved_subject
    if (topic or "").strip():
        title_source = _correct_topic_typos(title_source, ordered)
    title = title_case(title_source)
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


def _trailing_s_match(a: str, b: str) -> bool:
    """True when a and b differ only by a simple trailing s (not exact equality)."""
    if a == b:
        return False
    a_stem = a.removesuffix("s")
    b_stem = b.removesuffix("s")
    if not (a == b_stem or b == a_stem or a_stem == b_stem):
        return False
    if len(a) in (3, 4) or len(b) in (3, 4) or len(a_stem) in (3, 4) or len(b_stem) in (3, 4):
        return True
    return bool((a.endswith("s") or b.endswith("s")) and len(a_stem) >= 3 and a_stem == b_stem)


def _prefix_match(a: str, b: str) -> bool:
    return len(a) >= 6 and len(b) >= 6 and a[:5] == b[:5]


def _fuzzy_match(a: str, b: str) -> bool:
    if len(a) < 6 or len(b) < 6:
        return False
    if a[0] != b[0] or abs(len(a) - len(b)) > 2:
        return False
    return SequenceMatcher(None, a, b).ratio() >= 0.85


def _words_match(a: str, b: str) -> bool:
    if a == b:
        return True
    if _trailing_s_match(a, b):
        return True
    # Under 6 letters: exact or trailing-s only (no prefix / fuzzy).
    if len(a) < 6 or len(b) < 6:
        return False
    return _prefix_match(a, b) or _fuzzy_match(a, b)


def _chunk_is_relevant(text: str, topic_words: list[str]) -> bool:
    chunk_words = set(_LETTERS_WORD.findall(text.lower()))
    return any(_words_match(tw, cw) for tw in topic_words for cw in chunk_words)


def _replace_alpha_run(token: str, replacement: str) -> str:
    match = re.search(r"[A-Za-z]+", token)
    if not match:
        return token
    return token[: match.start()] + replacement + token[match.end() :]


def _correct_topic_typos(topic: str, chunks: list[Chunk]) -> str:
    """Replace typo'd topic words (6+ letters) with the best matching chunk word; title only."""
    freq: Counter[str] = Counter()
    for chunk in chunks:
        freq.update(_LETTERS_WORD.findall(chunk.text.lower()))
    if not freq:
        return topic

    out: list[str] = []
    for token in topic.split():
        letters = "".join(ch for ch in token if ch.isalpha()).lower()
        if not letters or letters in _STOPWORDS or len(letters) < 6:
            out.append(token)
            continue
        if letters in freq:
            out.append(token)
            continue
        if any(_trailing_s_match(letters, cw) for cw in freq):
            out.append(token)
            continue

        best_word: str | None = None
        best_ratio = -1.0
        best_count = -1
        for cw, count in freq.items():
            if len(cw) < 6:
                continue
            if not (_prefix_match(letters, cw) or _fuzzy_match(letters, cw)):
                continue
            ratio = SequenceMatcher(None, letters, cw).ratio()
            if ratio > best_ratio or (ratio == best_ratio and count > best_count):
                best_ratio = ratio
                best_count = count
                best_word = cw
        if best_word is None:
            out.append(token)
            continue
        out.append(_replace_alpha_run(token, best_word))
    return " ".join(out)


def _is_reference_opener(sentence: str) -> bool:
    first = sentence.split()[0].rstrip(".,!?;:\"'").lower()
    return first in _REFERENCE_OPENERS


def _has_dangling_phrase(sentence: str) -> bool:
    return _DANGLING_RE.search(sentence) is not None


def _chunk_sentences(text: str) -> list[str]:
    """All cleaned sentences from a chunk, in original order (usable or not)."""
    cleaned = _clean_text(text)
    if not cleaned:
        return []
    out: list[str] = []
    for part in _SENTENCE_SPLIT.split(cleaned):
        sentence = part.strip()
        if not sentence:
            continue
        if sentence[-1] not in ".!?":
            sentence = sentence + "."
        out.append(sentence)
    return out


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
    return [s for s in _chunk_sentences(text) if _is_usable(s)]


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
