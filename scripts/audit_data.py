"""
Read-only audit of data/index for Little Learners (ages 6-10).

Does not modify, delete, or create any data files.
"""

from __future__ import annotations

import json
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TOPICS_PATH = ROOT / "data" / "scripts" / "topics.py"
METADATA_PATH = ROOT / "data" / "index" / "metadata.json"
FAISS_PATH = ROOT / "data" / "index" / "lessons.faiss"

SOURCE_LABELS = {
    "simple_wikipedia": "Simple Wikipedia",
    "wikijunior": "Wikijunior",
    "wikibooks": "Wikibooks",
}

# Extra keyword hints per topic (topic name itself is always included).
# Keep these short and literal so matches stay "clearly about" the topic.
TOPIC_KEYWORDS: dict[str, list[str]] = {
    "Noun": ["noun", "nouns"],
    "Verb": ["verb", "verbs"],
    "Adjective": ["adjective", "adjectives"],
    "Adverb": ["adverb", "adverbs"],
    "Pronoun": ["pronoun", "pronouns"],
    "Sentence": ["sentence", "sentences"],
    "Grammar": ["grammar", "grammatical"],
    "Punctuation": ["punctuation", "comma", "period", "question mark", "exclamation"],
    "Alphabet": ["alphabet", "letter of the alphabet", "abc"],
    "Reading": ["reading", "learn to read"],
    "Addition": ["addition", "adding", "plus sign"],
    "Subtraction": ["subtraction", "subtract", "minus"],
    "Multiplication": ["multiplication", "multiply", "times tables"],
    "Division": ["division", "divide", "quotient"],
    "Fraction": ["fraction", "fractions", "numerator", "denominator"],
    "Geometry": ["geometry", "geometric", "triangle", "rectangle", "polygon"],
    "Measurement": ["measurement", "measuring", "unit of measure"],
    "Number": ["number", "numbers", "counting"],
    "Decimal": ["decimal", "decimals", "decimal point"],
    "Percentage": ["percentage", "percent", "%"],
    "Earth": ["earth", "planet earth", "our planet"],
    "Continent": ["continent", "continents"],
    "Ocean": ["ocean", "oceans"],
    "River": ["river", "rivers"],
    "Mountain": ["mountain", "mountains"],
    "Climate": ["climate", "climates"],
    "Weather": ["weather", "forecast"],
    "Desert": ["desert", "deserts"],
    "Forest": ["forest", "forests"],
    "Natural resource": ["natural resource", "natural resources"],
    "Computer": ["computer", "computers"],
    "Computer hardware": ["computer hardware", "hardware", "cpu", "motherboard"],
    "Computer software": ["computer software", "software", "application program"],
    "Algorithm": ["algorithm", "algorithms"],
    "Internet": ["internet", "world wide web"],
    "Programming language": ["programming language", "programming languages"],
    "Data": ["data", "information stored"],
    "Computer network": ["computer network", "computer networks", "network"],
    "Input device": ["input device", "input devices", "keyboard", "mouse"],
    "Operating system": ["operating system", "operating systems"],
    "History": ["history", "historical"],
    "Culture": ["culture", "cultures", "cultural"],
    "Society": ["society", "societies"],
    "Community": ["community", "communities"],
    "Democracy": ["democracy", "democratic"],
    "Government": ["government", "governments"],
    "Tradition": ["tradition", "traditions"],
    "Economics": ["economics", "economy", "economic"],
    "Population": ["population", "populations"],
    "Human rights": ["human rights", "human right"],
}

# Title / path patterns that are wrong for ages 6-10.
SUSPECT_RULES: list[tuple[str, re.Pattern[str]]] = [
    (
        "Non-English language/grammar page labelled as English content",
        re.compile(
            r"\b(punjabi|russian|spanish|french|german|arabic|chinese|hindi|"
            r"urdu|japanese|korean|latin|greek|hebrew|turkish|portuguese|"
            r"italian|dutch|swedish|polish|bengali)\b",
            re.I,
        ),
    ),
    (
        "Software/tool manual (not a children's lesson)",
        re.compile(
            r"(internet explorer|question writer|latex|c\s*sharp|c#|"
            r"\br programming\b|\bc programming\b|wi-?fi manual|"
            r"quiz options|keywords/)",
            re.I,
        ),
    ),
    (
        "Exam or high-school / advanced study material",
        re.compile(r"(hkdse|fhsst|saaste|saylor\.org|a-?level|gcse|ap\s)", re.I),
    ),
    (
        "Fiction/fan guide, not educational geography",
        re.compile(r"muggles.?guide|harry potter", re.I),
    ),
    (
        "Adult / organisational / management material",
        re.compile(
            r"(e-?government|communication theory|handbook of management|"
            r"adventist|management scales|network society)",
            re.I,
        ),
    ),
    (
        "Specialised scientific / technical topic beyond ages 6-10",
        re.compile(r"(radon|vectors/|data structures)", re.I),
    ),
    (
        "Speed-reading / advanced reading technique (not core literacy for 6-10)",
        re.compile(r"speed reading", re.I),
    ),
]


def load_topics() -> dict[str, list[str]]:
    """Load TOPICS from data/scripts/topics.py without importing the package."""
    ns: dict = {}
    code = TOPICS_PATH.read_text(encoding="utf-8")
    exec(compile(code, str(TOPICS_PATH), "exec"), ns)
    topics = ns.get("TOPICS")
    if not isinstance(topics, dict):
        raise SystemExit(f"TOPICS dict not found in {TOPICS_PATH}")
    return topics


def load_metadata() -> list[dict]:
    with METADATA_PATH.open(encoding="utf-8") as f:
        data = json.load(f)
    if not isinstance(data, list):
        raise SystemExit(f"Expected a list in {METADATA_PATH}")
    return data


def word_boundary_present(haystack: str, needle: str) -> bool:
    """Case-insensitive whole-phrase match (word boundaries on ends)."""
    pattern = r"(?<!\w)" + re.escape(needle.lower()) + r"(?!\w)"
    return re.search(pattern, haystack.lower()) is not None


def chunk_matches_topic(chunk: dict, topic: str, subject: str) -> bool:
    """
    True if the chunk is clearly about the topic.
    Prefer title alignment; also accept strong keyword hits in title or text.
    Subject mismatch alone does not disqualify (mislabelled pages still count).
    """
    title = (chunk.get("title") or "").strip()
    text = chunk.get("text") or ""
    title_l = title.lower()
    topic_l = topic.lower()

    # Strong title signals
    if title_l == topic_l:
        return True
    if title_l.startswith(topic_l + "/") or title_l.startswith(topic_l + " "):
        return True
    # e.g. "Punjabi/Grammar/Noun" contains topic as final path segment
    if re.search(r"(^|/)" + re.escape(topic_l) + r"(/|$)", title_l):
        return True
    if word_boundary_present(title, topic):
        return True

    keywords = TOPIC_KEYWORDS.get(topic, [topic_l])
    # Title keyword hit (any)
    for kw in keywords:
        if word_boundary_present(title, kw):
            return True

    # Text: require the topic phrase itself, or 2+ distinct keywords for short/noisy topics
    if word_boundary_present(text, topic):
        # Avoid ultra-generic single-token false positives unless subject aligns
        generic = topic_l in {
            "data", "number", "earth", "reading", "internet", "culture",
            "society", "community", "history", "government", "tradition",
            "forest", "measurement", "network",
        }
        if not generic:
            return True
        if (chunk.get("subject") or "") == subject:
            return True
        # Generic topic + wrong subject: only count if title also weakly related
        return False

    hits = {kw for kw in keywords if word_boundary_present(text, kw)}
    if len(hits) >= 2 and (chunk.get("subject") or "") == subject:
        return True
    return False


def classify_suspect(title: str, subject: str) -> str | None:
    for reason, pattern in SUSPECT_RULES:
        if pattern.search(title):
            # Extra guard: language pages under English subject
            if "Non-English" in reason and subject != "English":
                # Still suspect if the title itself is a foreign-language grammar book
                pass
            return reason
    return None


def source_label(raw: str) -> str:
    return SOURCE_LABELS.get(raw, raw or "(missing)")


def print_topic_coverage(topics: dict[str, list[str]], rows: list[dict]) -> None:
    print("=" * 72)
    print("1. TOPIC COVERAGE")
    print("=" * 72)

    covered = weak = missing = 0
    for subject, topic_list in topics.items():
        print(f"\n[{subject}]")
        for topic in topic_list:
            n = sum(1 for c in rows if chunk_matches_topic(c, topic, subject))
            if n >= 3:
                status = "COVERED"
                covered += 1
            elif n >= 1:
                status = "WEAK"
                weak += 1
            else:
                status = "MISSING"
                missing += 1
            print(f"  {topic:28s}  subject={subject:18s}  chunks={n:3d}  {status}")

    total = covered + weak + missing
    print("\n--- Topic coverage totals ---")
    print(f"  COVERED (3+): {covered}")
    print(f"  WEAK (1-2):   {weak}")
    print(f"  MISSING (0):  {missing}")
    print(f"  Topics total: {total}")


def print_source_summary(rows: list[dict]) -> None:
    print("\n" + "=" * 72)
    print("2. SOURCE SUMMARY")
    print("=" * 72)

    by_source_chunks: Counter = Counter()
    by_source_pages: dict[str, set] = defaultdict(set)
    by_subject_chunks: Counter = Counter()
    by_subject_pages: dict[str, set] = defaultdict(set)

    for r in rows:
        src = source_label(r.get("source") or "")
        subj = r.get("subject") or "(missing)"
        title = r.get("title") or "(missing)"
        by_source_chunks[src] += 1
        by_source_pages[src].add(title)
        by_subject_chunks[subj] += 1
        by_subject_pages[subj].add(title)

    print("\nPer source:")
    print(f"  {'Source':22s}  {'Chunks':>7s}  {'Distinct pages':>14s}")
    for src in ["Simple Wikipedia", "Wikijunior", "Wikibooks"]:
        print(
            f"  {src:22s}  {by_source_chunks.get(src, 0):7d}  "
            f"{len(by_source_pages.get(src, set())):14d}"
        )
    # Any unexpected source keys
    known = set(SOURCE_LABELS.values())
    for src in sorted(by_source_chunks):
        if src not in known:
            print(
                f"  {src:22s}  {by_source_chunks[src]:7d}  "
                f"{len(by_source_pages[src]):14d}"
            )

    print("\nPer subject label:")
    print(f"  {'Subject':22s}  {'Chunks':>7s}  {'Distinct pages':>14s}")
    for subj in sorted(by_subject_chunks):
        print(
            f"  {subj:22s}  {by_subject_chunks[subj]:7d}  "
            f"{len(by_subject_pages[subj]):14d}"
        )

    print(f"\n  Total chunks: {len(rows)}")
    print(f"  Total distinct page titles: {len({r.get('title') for r in rows})}")


def print_suspect_pages(rows: list[dict]) -> None:
    print("\n" + "=" * 72)
    print("3. SUSPECT PAGES (ages 6-10)")
    print("=" * 72)

    page_info: dict[tuple[str, str, str], int] = Counter()
    for r in rows:
        key = (
            r.get("title") or "(missing)",
            source_label(r.get("source") or ""),
            r.get("subject") or "(missing)",
        )
        page_info[key] += 1

    suspects: list[tuple[str, str, str, int, str]] = []
    for (title, source, subject), n in sorted(page_info.items(), key=lambda x: (-x[1], x[0][0])):
        reason = classify_suspect(title, subject)
        if reason:
            suspects.append((title, source, subject, n, reason))

    if not suspects:
        print("\n  (none flagged)")
        return

    print(f"\n  Flagged distinct pages: {len(suspects)}\n")
    for title, source, subject, n, reason in suspects:
        print(f"  Title:   {title}")
        print(f"  Source:  {source}  |  Subject label: {subject}")
        print(f"  Chunks:  {n}")
        print(f"  Reason:  {reason}")
        print()


def print_index_check(n_meta: int) -> None:
    print("=" * 72)
    print("4. INDEX CHECK")
    print("=" * 72)

    n_vectors = None
    error = None
    try:
        import faiss  # type: ignore

        index = faiss.read_index(str(FAISS_PATH))
        n_vectors = int(index.ntotal)
    except Exception as exc:  # noqa: BLE001 — audit must still report
        error = exc
        # Fallback: IndexFlatIP ("IxFI") stores d (uint32) then ntotal (uint64) after fourcc
        try:
            raw = FAISS_PATH.read_bytes()
            if raw[:4] == b"IxFI":
                n_vectors = int.from_bytes(raw[8:16], "little")
                error = f"{error} (used binary header fallback)"
        except Exception as exc2:  # noqa: BLE001
            error = f"{error}; fallback failed: {exc2}"

    print(f"\n  metadata.json rows: {n_meta}")
    print(f"  lessons.faiss vectors: {n_vectors if n_vectors is not None else 'UNREADABLE'}")
    if error and n_vectors is not None:
        print(f"  Note: {error}")
    if n_vectors is None:
        print("  Result: FAIL (could not read FAISS index)")
    elif n_vectors == n_meta:
        print("  Result: OK — vector count equals metadata row count")
    else:
        print("  Result: MISMATCH — vector count does NOT equal metadata row count")


def main() -> int:
    print("Little Learners — data/index audit (read-only)")
    print(f"  topics:   {TOPICS_PATH}")
    print(f"  metadata: {METADATA_PATH}")
    print(f"  faiss:    {FAISS_PATH}")
    print()

    if not TOPICS_PATH.is_file():
        print(f"ERROR: missing {TOPICS_PATH}", file=sys.stderr)
        return 1
    if not METADATA_PATH.is_file():
        print(f"ERROR: missing {METADATA_PATH}", file=sys.stderr)
        return 1
    if not FAISS_PATH.is_file():
        print(f"ERROR: missing {FAISS_PATH}", file=sys.stderr)
        return 1

    topics = load_topics()
    rows = load_metadata()

    print_topic_coverage(topics, rows)
    print_source_summary(rows)
    print_suspect_pages(rows)
    print_index_check(len(rows))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
