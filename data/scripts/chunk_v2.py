"""
Chunk data/raw_v2/ pages into data/processed_v2/chunks.jsonl for the v2 index.

Output fields match what backend/app/retrieval/adapter.py reads from metadata
(id, subject, title, section, text, source, source_url) plus optional "topics"
(extra keys are ignored by the retriever).
"""

from __future__ import annotations

import json
import random
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent
DATA_DIR = SCRIPT_DIR.parent
RAW_V2 = DATA_DIR / "raw_v2"
OUT_DIR = DATA_DIR / "processed_v2"
OUT_FILE = OUT_DIR / "chunks.jsonl"
TOPICS_PATH = SCRIPT_DIR / "topics.py"

TARGET_MIN_WORDS = 80
TARGET_MAX_WORDS = 200
HARD_MIN_WORDS = 40
NEAR_DUP_PREFIX = 100

END_SECTION_NAMES = {
    "references",
    "other websites",
    "related pages",
    "notes",
    "sources",
    "further reading",
    "gallery",
    "see also",
    "external links",
    "bibliography",
    "citations",
}

NAV_LINE_RE = re.compile(
    r"(?i)^\s*("
    r"next page|previous page|prev page|back to|"
    r"this page (is|was|has)|edit this page|"
    r"category\s*:|categories\s*:|"
    r"retrieved from|jump to:|navigation menu|"
    r"wikijunior|contents$"
    r").*$"
)
WIKI_LINK_RE = re.compile(r"\[\[([^|\]]*\|)?([^\]]+)\]\]")
WIKI_TEMPLATE_RE = re.compile(r"\{\{[^{}]*\}\}")
WIKI_REF_RE = re.compile(r"\[\d+\]")
TABLE_LINE_RE = re.compile(r"^\s*[|!].*[|!]")
MULTI_SPACE_RE = re.compile(r"[ \t]+")
MULTI_NL_RE = re.compile(r"\n{3,}")

SUBJECT_CONFLICTS: list[dict] = []


def load_topics() -> dict:
    ns: dict = {}
    exec(compile(TOPICS_PATH.read_text(encoding="utf-8"), str(TOPICS_PATH), "exec"), ns)
    topics = ns.get("TOPICS")
    if not isinstance(topics, dict):
        raise SystemExit(f"TOPICS not found in {TOPICS_PATH}")
    return topics


def build_page_topic_index(topics: dict) -> dict[str, list[tuple[str, str]]]:
    """
    Map page title (and Wikijunior book root) -> [(subject, topic), ...].
    """
    index: dict[str, list[tuple[str, str]]] = defaultdict(list)
    for subject, topic_map in topics.items():
        for topic, pages in topic_map.items():
            simple = pages.get("simple_wikipedia") or []
            if isinstance(simple, str):
                simple = [simple]
            for title in simple:
                index[title].append((subject, topic))
            wj = pages.get("wikijunior")
            if wj:
                index[wj].append((subject, topic))
    return index


def topics_for_page(title: str, index: dict[str, list[tuple[str, str]]]) -> list[tuple[str, str]]:
    hits = list(index.get(title, []))
    if title.startswith("Wikijunior:") and "/" in title:
        book = title.split("/", 1)[0]
        hits.extend(index.get(book, []))
    # Deduplicate while preserving order
    seen: set[tuple[str, str]] = set()
    out: list[tuple[str, str]] = []
    for item in hits:
        if item not in seen:
            seen.add(item)
            out.append(item)
    return out


def topic_keywords(topic: str) -> list[str]:
    stop = {"a", "an", "the", "of", "and", "or", "to", "for", "in", "on"}
    words = re.findall(r"[A-Za-z]+", topic.lower())
    return [w for w in words if w not in stop and len(w) > 1]


def _keyword_in_text(keyword: str, text_l: str) -> bool:
    """Match topic keywords; treat colour/color as aliases."""
    variants = {keyword}
    if keyword == "colour":
        variants.add("color")
    elif keyword == "color":
        variants.add("colour")
    return any(
        re.search(r"(?<!\w)" + re.escape(v) + r"(?!\w)", text_l) for v in variants
    )


def book_main_topic(book_title: str, linked: list[tuple[str, str]]) -> str:
    """Fallback topic for a shared Wikijunior book when no keyword hits."""
    book_l = book_title.lower()
    if "solar system" in book_l:
        for _, topic in linked:
            if topic == "Planets":
                return topic
    best_topic = linked[0][1]
    best_score = -1
    for _, topic in linked:
        score = sum(1 for kw in topic_keywords(topic) if kw in book_l)
        if score > best_score:
            best_score = score
            best_topic = topic
    return best_topic


def filter_topics_for_page(
    title: str,
    text: str,
    linked: list[tuple[str, str]],
) -> list[str]:
    """
    For shared Wikijunior chapters, keep only topics whose key word appears in
    the chapter text; if none appear, keep the book's main topic.
    """
    if not linked:
        return []
    names = [t for _, t in linked]
    is_wj_chapter = title.startswith("Wikijunior:") and "/" in title
    shared = len({t for _, t in linked}) > 1
    if not (is_wj_chapter and shared):
        return names

    text_l = text.lower()
    matched: list[str] = []
    seen: set[str] = set()
    for _, topic in linked:
        if topic in seen:
            continue
        kws = topic_keywords(topic)
        if kws and any(_keyword_in_text(kw, text_l) for kw in kws):
            matched.append(topic)
            seen.add(topic)
    if matched:
        return matched
    book = title.split("/", 1)[0]
    return [book_main_topic(book, linked)]


def choose_subject(
    title: str,
    text: str,
    linked: list[tuple[str, str]],
) -> str:
    """
    Return subject for this page. Solar System chapters are Social Science,
    except the Earth chapter (Geography). Other cross-subject conflicts use
    keyword scores in the page text.
    """
    if title.startswith("Wikijunior:Solar System"):
        if title == "Wikijunior:Solar System/Earth" or title.endswith("/Earth"):
            chosen = "Geography"
        else:
            chosen = "Social Science"
        if linked:
            by_subject: dict[str, list[str]] = defaultdict(list)
            for subject, topic in linked:
                by_subject[subject].append(topic)
            if len(by_subject) > 1:
                SUBJECT_CONFLICTS.append(
                    {
                        "title": title,
                        "candidates": {s: by_subject[s] for s in by_subject},
                        "scores": {"rule": "Solar System override"},
                        "chosen": chosen,
                    }
                )
        return chosen

    if not linked:
        return "Social Science"

    by_subject = defaultdict(list)
    for subject, topic in linked:
        by_subject[subject].append(topic)

    if len(by_subject) == 1:
        return next(iter(by_subject))

    text_l = text.lower()
    scores: dict[str, int] = {}
    for subject, topic_list in by_subject.items():
        score = 0
        for topic in topic_list:
            for kw in topic_keywords(topic):
                if _keyword_in_text(kw, text_l):
                    score += len(
                        re.findall(r"(?<!\w)" + re.escape(kw) + r"(?!\w)", text_l)
                    )
        scores[subject] = score

    best = max(
        scores.keys(),
        key=lambda s: (scores[s], len(by_subject[s]), s),
    )
    SUBJECT_CONFLICTS.append(
        {
            "title": title,
            "candidates": {s: list(by_subject[s]) for s in by_subject},
            "scores": scores,
            "chosen": best,
        }
    )
    return best


def strip_end_sections(text: str) -> str:
    lines = text.splitlines()
    kept: list[str] = []
    for line in lines:
        stripped = line.strip()
        key = re.sub(r"\s+", " ", stripped).lower().rstrip(":")
        if key in END_SECTION_NAMES and _looks_like_heading(stripped):
            break
        kept.append(line)
    return "\n".join(kept)


def clean_wikijunior_noise(text: str) -> str:
    text = WIKI_TEMPLATE_RE.sub(" ", text)
    text = WIKI_LINK_RE.sub(lambda m: m.group(2), text)
    text = re.sub(r"\[\[[^\]]*\]\]", " ", text)
    text = re.sub(r"'{2,}", "", text)
    text = re.sub(r"<[^>]+>", " ", text)
    out_lines: list[str] = []
    for line in text.splitlines():
        if NAV_LINE_RE.match(line):
            continue
        if TABLE_LINE_RE.match(line):
            continue
        if re.match(r"(?i)^\s*category\s*:", line):
            continue
        out_lines.append(line)
    return "\n".join(out_lines)


def clean_text(text: str, source: str) -> str:
    text = strip_end_sections(text)
    if source == "wikijunior":
        text = clean_wikijunior_noise(text)
    text = WIKI_REF_RE.sub("", text)
    text = WIKI_TEMPLATE_RE.sub(" ", text)
    text = WIKI_LINK_RE.sub(lambda m: m.group(2), text)

    cleaned_lines: list[str] = []
    for line in text.splitlines():
        line = MULTI_SPACE_RE.sub(" ", line).strip()
        if not line:
            cleaned_lines.append("")
            continue
        # Drop ultra-short non-sentence lines (nav crumbs, stubs).
        if len(line) < 25 and not _is_proper_sentence(line) and not _looks_like_heading(line):
            continue
        # Keep only mostly-ASCII letter content in the line.
        letters = [c for c in line if c.isalpha()]
        if letters:
            ascii_ratio = sum(1 for c in letters if c.isascii()) / len(letters)
            if ascii_ratio < 0.85:
                continue
        cleaned_lines.append(line)

    text = "\n".join(cleaned_lines)
    text = MULTI_NL_RE.sub("\n\n", text)
    text = MULTI_SPACE_RE.sub(" ", text.replace("\t", " "))
    return text.strip()


def _is_proper_sentence(line: str) -> bool:
    s = line.strip()
    if len(s) < 25:
        return bool(re.search(r"[.!?]$", s)) and len(s.split()) >= 4
    return bool(re.search(r"[.!?]", s))


def _looks_like_heading(line: str) -> bool:
    s = line.strip()
    if not s or len(s) > 70:
        return False
    if re.search(r"[.!?]$", s):
        return False
    words = s.split()
    if not (1 <= len(words) <= 10):
        return False
    # Prefer Title Case / single capitalized tokens; allow ALL CAPS short headings.
    caps = sum(1 for w in words if w[:1].isupper())
    return caps >= max(1, len(words) // 2)


def split_into_sections(text: str) -> list[tuple[str, str]]:
    """Return list of (heading, section_text)."""
    lines = text.splitlines()
    sections: list[tuple[str, list[str]]] = [("Introduction", [])]

    for line in lines:
        stripped = line.strip()
        if not stripped:
            if sections[-1][1] and sections[-1][1][-1] != "":
                sections[-1][1].append("")
            continue
        if _looks_like_heading(stripped) and not _is_proper_sentence(stripped):
            # Start a new section when we already have body text, or always if
            # the current section already has content.
            if sections[-1][1] and any(x.strip() for x in sections[-1][1]):
                sections.append((stripped, []))
            elif not any(x.strip() for x in sections[-1][1]):
                # Empty intro: rename heading.
                sections[-1] = (stripped, [])
            else:
                sections.append((stripped, []))
            continue
        sections[-1][1].append(stripped)

    out: list[tuple[str, str]] = []
    for heading, body_lines in sections:
        body = "\n".join(body_lines).strip()
        body = MULTI_NL_RE.sub("\n\n", body)
        if body:
            out.append((heading, body))
    return out


def split_sentences(paragraph: str) -> list[str]:
    parts = re.split(r"(?<=[.!?])\s+(?=[A-Z\"'])", paragraph.strip())
    return [p.strip() for p in parts if p.strip()]


def paragraphs(section_text: str) -> list[str]:
    blocks = re.split(r"\n\s*\n", section_text)
    return [MULTI_SPACE_RE.sub(" ", b.replace("\n", " ")).strip() for b in blocks if b.strip()]


def word_count(text: str) -> int:
    return len(text.split())


def _pack_sentences(sents: list[str]) -> list[str]:
    """Pack sentences into ~80–200 word units; hard-split if a unit still exceeds max."""
    units: list[str] = []
    buf: list[str] = []
    for sent in sents:
        trial = (" ".join(buf + [sent])).strip()
        if buf and word_count(trial) > TARGET_MAX_WORDS:
            units.append(" ".join(buf))
            buf = [sent]
        else:
            buf.append(sent)
    if buf:
        units.append(" ".join(buf))

    # Hard-split any leftover oversized unit on whitespace near the max
    # (only when a single sentence itself exceeds the target).
    fixed: list[str] = []
    for unit in units:
        wc = word_count(unit)
        if wc <= TARGET_MAX_WORDS + 20:
            fixed.append(unit)
            continue
        words = unit.split()
        start = 0
        while start < len(words):
            end = min(start + TARGET_MAX_WORDS, len(words))
            piece = " ".join(words[start:end]).strip()
            if word_count(piece) >= HARD_MIN_WORDS:
                fixed.append(piece)
            elif fixed:
                fixed[-1] = (fixed[-1] + " " + piece).strip()
            start = end
    return fixed


def chunk_section(heading: str, section_text: str) -> list[tuple[str, str]]:
    """
    Split a section into (heading, chunk_text) pieces.
    Target 80–200 words; never under 40; prefer sentence boundaries; merge small neighbours.
    """
    units: list[str] = []
    for para in paragraphs(section_text):
        sents = split_sentences(para)
        if not sents:
            continue
        units.extend(_pack_sentences(sents))

    # Merge undersized neighbours within the section.
    merged: list[str] = []
    for unit in units:
        if merged and word_count(merged[-1]) < TARGET_MIN_WORDS:
            combined = (merged[-1] + " " + unit).strip()
            if word_count(combined) <= TARGET_MAX_WORDS + 20:
                merged[-1] = combined
                continue
        merged.append(unit)

    if len(merged) >= 2 and word_count(merged[-1]) < HARD_MIN_WORDS:
        combined = (merged[-2] + " " + merged[-1]).strip()
        if word_count(combined) <= TARGET_MAX_WORDS + 40:
            merged[-2] = combined
            merged.pop()

    return [(heading, u) for u in merged if word_count(u) >= HARD_MIN_WORDS]


def iter_raw_pages():
    for source_dir in sorted(RAW_V2.glob("*")):
        if not source_dir.is_dir():
            continue
        for path in sorted(source_dir.glob("*.json")):
            yield path, json.loads(path.read_text(encoding="utf-8"))


def main() -> int:
    topics = load_topics()
    page_index = build_page_topic_index(topics)
    OUT_DIR.mkdir(parents=True, exist_ok=True)

    chunks: list[dict] = []
    seen_exact: set[str] = set()
    seen_prefix: set[str] = set()
    topic_chunk_ids: dict[str, list[str]] = defaultdict(list)

    for path, record in iter_raw_pages():
        title = record.get("title") or path.stem
        source = record.get("source") or path.parent.name
        source_url = record.get("source_url") or ""
        raw_text = record.get("text") or ""
        if not raw_text.strip():
            continue

        linked = topics_for_page(title, page_index)
        subject = choose_subject(title, raw_text, linked)
        if not linked:
            subject = record.get("subject") or subject

        cleaned = clean_text(raw_text, source)
        if word_count(cleaned) < HARD_MIN_WORDS:
            continue

        if linked:
            topic_names = filter_topics_for_page(title, cleaned, linked)
        else:
            topic_names = [record["topic"]] if record.get("topic") else []

        for heading, section_text in split_into_sections(cleaned):
            for section_name, piece in chunk_section(heading, section_text):
                key = piece.strip()
                prefix = key[:NEAR_DUP_PREFIX]
                if key in seen_exact or prefix in seen_prefix:
                    continue
                seen_exact.add(key)
                seen_prefix.add(prefix)

                chunk_id = f"CHUNK_{len(chunks) + 1:05d}"
                chunk = {
                    "id": chunk_id,
                    "subject": subject,
                    "title": title,
                    "section": section_name,
                    "text": key,
                    "source": source,
                    "source_url": source_url,
                    "topics": topic_names,
                }
                chunks.append(chunk)
                for topic in topic_names:
                    topic_chunk_ids[f"{subject}/{topic}"].append(chunk_id)

    with OUT_FILE.open("w", encoding="utf-8") as out:
        for chunk in chunks:
            out.write(json.dumps(chunk, ensure_ascii=False) + "\n")

    print_report(chunks, topics, topic_chunk_ids)
    return 0


def print_report(
    chunks: list[dict],
    topics: dict,
    topic_chunk_ids: dict[str, list[str]],
) -> None:
    print("=" * 72)
    print("CHUNK_V2 REPORT")
    print("=" * 72)
    print(f"Output: {OUT_FILE}")
    print(f"Total chunks: {len(chunks)}")

    by_subject = Counter(c["subject"] for c in chunks)
    by_source = Counter(c["source"] for c in chunks)
    print("\nChunks per subject:")
    for subject, n in sorted(by_subject.items()):
        print(f"  {subject}: {n}")
    print("\nChunks per source:")
    for source, n in sorted(by_source.items()):
        print(f"  {source}: {n}")

    # Build topic -> chunks via topics field and topics.py membership.
    print("\nChunks per topic:")
    weak: list[tuple[str, str, int]] = []
    keyword_rows: list[tuple[str, str, float, int]] = []
    for subject, topic_map in topics.items():
        for topic in topic_map:
            key = f"{subject}/{topic}"
            # Chunks that list this topic, OR whose title maps to it.
            matched = [c for c in chunks if topic in (c.get("topics") or [])]
            # Also count by page linkage if topics list empty somehow.
            n = len(matched)
            print(f"  {key}: {n}")
            if n < 3:
                weak.append((subject, topic, n))

            kws = topic_keywords(topic)
            if matched and kws:
                hits = 0
                for c in matched:
                    text_l = c["text"].lower()
                    if any(re.search(r"(?<!\w)" + re.escape(kw) + r"(?!\w)", text_l) for kw in kws):
                        hits += 1
                pct = 100.0 * hits / len(matched)
            else:
                pct = 0.0
            keyword_rows.append((subject, topic, pct, n))

    print(f"\nTopics with fewer than 3 chunks ({len(weak)}):")
    if not weak:
        print("  (none)")
    else:
        for subject, topic, n in weak:
            print(f"  {subject}/{topic}: {n}")

    print("\nKeyword hit rate per topic (% chunks containing a topic keyword):")
    for subject, topic, pct, n in keyword_rows:
        print(f"  {subject}/{topic}: {pct:5.1f}%  (n={n})")

    lengths = [word_count(c["text"]) for c in chunks]
    if lengths:
        avg = sum(lengths) / len(lengths)
        print("\nWord-count stats:")
        print(f"  min={min(lengths)}  avg={avg:.1f}  max={max(lengths)}")

    print(f"\nSubject conflicts ({len(SUBJECT_CONFLICTS)}):")
    if not SUBJECT_CONFLICTS:
        print("  (none)")
    else:
        for item in SUBJECT_CONFLICTS:
            print(f"  Title: {item['title']}")
            print(f"    candidates: {item['candidates']}")
            print(f"    scores: {item['scores']}")
            print(f"    chosen: {item['chosen']}")

    print("\n5 random sample chunks:")
    samples = chunks if len(chunks) <= 5 else random.sample(chunks, 5)
    for i, c in enumerate(samples, 1):
        print(f"\n--- sample {i} ---")
        print(json.dumps(c, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    random.seed(42)
    raise SystemExit(main())
