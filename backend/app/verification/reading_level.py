"""
Reading-level score (Flesch-Kincaid grade). No external libraries.

grade = 0.39 * (words / sentences) + 11.8 * (syllables / words) - 15.59

Calibration: Abdullah's hand-written sample lessons score between about -1.5 and 2.9, so a
ceiling of 5.0 is comfortable for ages 6-10. A very short fragment counts as a sentence,
which pulls scores down; this is a rough guide, not an exact measure.
"""
import re
from dataclasses import dataclass

_WORD = re.compile(r"[A-Za-z']+")
_SENTENCE_END = re.compile(r"[.!?]+")


@dataclass
class ReadingReport:
    grade: float
    words: int
    sentences: int
    ok: bool


def count_syllables(word: str) -> int:
    """Rough vowel-group count: minimum 1, and a silent final 'e' is not counted."""
    w = re.sub(r"[^a-z]", "", word.lower())
    if not w:
        return 0
    count = len(re.findall(r"[aeiouy]+", w))
    if w.endswith("e") and not w.endswith(("le", "ee")) and count > 1:
        count -= 1
    return max(count, 1)


def reading_level(texts: list[str], max_grade: float) -> ReadingReport:
    words = 0
    syllables = 0
    sentences = 0
    for text in texts:
        for piece in _SENTENCE_END.split(text):
            found = _WORD.findall(piece)
            if not found:
                continue
            sentences += 1
            words += len(found)
            syllables += sum(count_syllables(w) for w in found)
    if words == 0 or sentences == 0:
        return ReadingReport(grade=0.0, words=0, sentences=0, ok=True)
    grade = round(0.39 * (words / sentences) + 11.8 * (syllables / words) - 15.59, 2)
    return ReadingReport(grade=grade, words=words, sentences=sentences, ok=grade <= max_grade)
