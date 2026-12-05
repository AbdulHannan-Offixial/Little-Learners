"""
Download topic pages into data/raw_v2/ from topics.py.

Sources:
  - Simple English Wikipedia (plain-text extracts)
  - Wikijunior only (en.wikibooks.org titles starting with "Wikijunior:")

Never fetches other Wikibooks pages. Resumable: skips files that already exist.
"""

from __future__ import annotations

import json
import re
import time
from collections import defaultdict
from pathlib import Path
from urllib.parse import quote

import requests
from tqdm import tqdm

from topics import TOPICS

DATA_DIR = Path(__file__).resolve().parent.parent
RAW_V2 = DATA_DIR / "raw_v2"

SIMPLE_API = "https://simple.wikipedia.org/w/api.php"
WIKIBOOKS_API = "https://en.wikibooks.org/w/api.php"

USER_AGENT = "LittleLearnersAI/1.0 (educational project; contact: fyp-little-learners)"
REQUEST_GAP_SEC = 0.5
MAX_RETRIES = 2  # retries after the first attempt → 3 tries total
RATE_LIMIT_BACKOFF_SEC = 20  # extra wait on HTTP 429 before retrying
MIN_CHARS = 300
MIN_ASCII_LETTER_RATIO = 0.90
MAX_WJ_SUBPAGES = 10

session = requests.Session()
session.headers.update({"User-Agent": USER_AGENT})

# Filled during the run for the end-of-run report.
SKIPPED: list[dict] = []
FAILED: list[dict] = []
SAVED: list[dict] = []


def safe_name(text: str) -> str:
    return re.sub(r"[^a-zA-Z0-9_-]+", "_", text).strip("_")[:120]


def source_dir(source: str) -> Path:
    path = RAW_V2 / source
    path.mkdir(parents=True, exist_ok=True)
    return path


def page_path(source: str, title: str) -> Path:
    return source_dir(source) / f"{safe_name(title)}.json"


def wiki_url(base_wiki: str, title: str) -> str:
    return f"{base_wiki}/wiki/{quote(title.replace(' ', '_'))}"


def ascii_letter_ratio(text: str) -> float:
    letters = [ch for ch in text if ch.isalpha()]
    if not letters:
        return 0.0
    ascii_letters = sum(1 for ch in letters if ch.isascii())
    return ascii_letters / len(letters)


def quality_issue(text: str) -> str | None:
    if len(text) < MIN_CHARS:
        return f"too_short ({len(text)} < {MIN_CHARS})"
    ratio = ascii_letter_ratio(text)
    if ratio < MIN_ASCII_LETTER_RATIO:
        return f"non_english_ascii_ratio ({ratio:.2%} < {MIN_ASCII_LETTER_RATIO:.0%})"
    return None


def request_json(api: str, params: dict) -> dict:
    """GET JSON with ~0.5 s pacing and up to 2 retries (longer wait on 429)."""
    last_error: Exception | None = None
    for attempt in range(MAX_RETRIES + 1):
        try:
            time.sleep(REQUEST_GAP_SEC)
            response = session.get(api, params=params, timeout=60)
            if response.status_code in (429, 503):
                wait = RATE_LIMIT_BACKOFF_SEC * (attempt + 1)
                tqdm.write(f"RATE LIMIT {response.status_code}; sleeping {wait}s then retry")
                time.sleep(wait)
                last_error = RuntimeError(f"{response.status_code} Client Error for url: {response.url}")
                continue
            response.raise_for_status()
            return response.json()
        except Exception as exc:  # noqa: BLE001 — log and retry
            last_error = exc
            if attempt < MAX_RETRIES:
                wait = RATE_LIMIT_BACKOFF_SEC * (attempt + 1) if "429" in str(exc) else 2 ** attempt
                time.sleep(wait)
                continue
            raise RuntimeError(str(last_error)) from last_error
    raise RuntimeError(str(last_error))


def _strip_html(html: str) -> str:
    try:
        from bs4 import BeautifulSoup

        return BeautifulSoup(html, "html.parser").get_text("\n", strip=True)
    except Exception:  # noqa: BLE001 — regex fallback if bs4 missing
        text = re.sub(r"(?is)<script[^>]*>.*?</script>", " ", html)
        text = re.sub(r"(?is)<style[^>]*>.*?</style>", " ", text)
        text = re.sub(r"(?s)<[^>]+>", " ", text)
        return re.sub(r"\s+", " ", text).strip()


def fetch_plain_extract(api: str, title: str) -> tuple[str, str]:
    """
    Return (resolved_title, plain_text) using prop=extracts&explaintext.
    Follows redirects. If the extract is empty, fall back to parse+HTML strip
    (needed for some Wikijunior book pages).
    """
    params = {
        "action": "query",
        "titles": title,
        "prop": "extracts",
        "explaintext": "1",
        "exsectionformat": "plain",
        "redirects": "1",
        "format": "json",
        "formatversion": "2",
    }
    data = request_json(api, params)
    query = data.get("query", {})
    pages = query.get("pages") or []
    if not pages:
        raise RuntimeError(f"no pages in API response for {title!r}")
    page = pages[0]
    if page.get("missing"):
        raise RuntimeError(f"missing page {title!r}")
    resolved = page.get("title") or title
    text = (page.get("extract") or "").strip()

    if len(text) < MIN_CHARS:
        parse = request_json(
            api,
            {
                "action": "parse",
                "page": resolved,
                "prop": "text",
                "format": "json",
                "formatversion": "2",
                "disableeditsection": "1",
                "redirects": "1",
            },
        )
        html = ((parse.get("parse") or {}).get("text") or "")
        if isinstance(html, dict):
            html = html.get("*", "")
        parsed_title = (parse.get("parse") or {}).get("title") or resolved
        parsed_text = _strip_html(html or "")
        if len(parsed_text) > len(text):
            resolved, text = parsed_title, parsed_text

    return resolved, text


def list_wikijunior_subpages(book_title: str) -> list[str]:
    """
    Direct subpages under Wikijunior:<Book>/ … (max MAX_WJ_SUBPAGES).

    On en.wikibooks.org, Wikijunior content lives in namespace 110 (not 0).
    """
    if not book_title.startswith("Wikijunior:"):
        return []
    prefix = book_title + "/"
    # Prefer prefixsearch in the Wikijunior namespace; fall back to allpages.
    params = {
        "action": "query",
        "list": "prefixsearch",
        "pssearch": prefix,
        "pslimit": str(MAX_WJ_SUBPAGES),
        "psnamespace": "110",
        "format": "json",
        "formatversion": "2",
    }
    data = request_json(WIKIBOOKS_API, params)
    pages = data.get("query", {}).get("prefixsearch") or []
    titles = [p["title"] for p in pages if p.get("title", "").startswith(prefix)]
    if titles:
        return titles[:MAX_WJ_SUBPAGES]

    params = {
        "action": "query",
        "list": "allpages",
        "apprefix": prefix,
        "aplimit": str(MAX_WJ_SUBPAGES),
        "apnamespace": "110",
        "format": "json",
        "formatversion": "2",
    }
    data = request_json(WIKIBOOKS_API, params)
    pages = data.get("query", {}).get("allpages") or []
    return [p["title"] for p in pages if p.get("title", "").startswith(prefix)][:MAX_WJ_SUBPAGES]


def save_page(
    *,
    subject: str,
    topic: str,
    title: str,
    source: str,
    source_url: str,
    text: str,
) -> str:
    """
    Validate and write JSON. Returns status:
    'saved' | 'skipped_exists' | 'skipped_quality'
    """
    path = page_path(source, title)
    if path.is_file():
        return "skipped_exists"

    issue = quality_issue(text)
    if issue:
        SKIPPED.append(
            {
                "subject": subject,
                "topic": topic,
                "title": title,
                "source": source,
                "reason": issue,
            }
        )
        return "skipped_quality"

    record = {
        "subject": subject,
        "topic": topic,
        "title": title,
        "source": source,
        "source_url": source_url,
        "text": text,
    }
    path.write_text(json.dumps(record, ensure_ascii=False, indent=2), encoding="utf-8")
    SAVED.append(
        {
            "subject": subject,
            "topic": topic,
            "title": title,
            "source": source,
            "chars": len(text),
            "path": str(path.relative_to(DATA_DIR)),
        }
    )
    return "saved"


def download_simple(subject: str, topic: str, title: str) -> None:
    source = "simple_wikipedia"
    path = page_path(source, title)
    if path.is_file():
        return
    try:
        resolved, text = fetch_plain_extract(SIMPLE_API, title)
        url = wiki_url("https://simple.wikipedia.org", resolved)
        # Prefer resolved title for the filename when redirects change it,
        # but also skip if either name already exists.
        if resolved != title and page_path(source, resolved).is_file():
            return
        status = save_page(
            subject=subject,
            topic=topic,
            title=resolved,
            source=source,
            source_url=url,
            text=text,
        )
        if status == "saved":
            tqdm.write(f"SAVED  [{source}] {resolved}")
        elif status == "skipped_quality":
            tqdm.write(f"SKIP   [{source}] {resolved}: {SKIPPED[-1]['reason']}")
    except Exception as exc:  # noqa: BLE001
        FAILED.append(
            {
                "subject": subject,
                "topic": topic,
                "title": title,
                "source": source,
                "reason": str(exc),
            }
        )
        tqdm.write(f"FAIL   [{source}] {title}: {exc}")


def download_wikijunior(subject: str, topic: str, book_title: str) -> None:
    source = "wikijunior"
    if not book_title.startswith("Wikijunior:"):
        SKIPPED.append(
            {
                "subject": subject,
                "topic": topic,
                "title": book_title,
                "source": source,
                "reason": "not_a_wikijunior_title",
            }
        )
        tqdm.write(f"SKIP   [{source}] {book_title}: not_a_wikijunior_title")
        return

    titles_to_fetch = [book_title]
    try:
        subpages = list_wikijunior_subpages(book_title)
        titles_to_fetch.extend(subpages[:MAX_WJ_SUBPAGES])
    except Exception as exc:  # noqa: BLE001
        FAILED.append(
            {
                "subject": subject,
                "topic": topic,
                "title": book_title,
                "source": source,
                "reason": f"subpage_list_failed: {exc}",
            }
        )
        tqdm.write(f"FAIL   [{source}] subpages of {book_title}: {exc}")

    for title in titles_to_fetch:
        path = page_path(source, title)
        if path.is_file():
            continue
        try:
            resolved, text = fetch_plain_extract(WIKIBOOKS_API, title)
            if not resolved.startswith("Wikijunior:"):
                SKIPPED.append(
                    {
                        "subject": subject,
                        "topic": topic,
                        "title": resolved,
                        "source": source,
                        "reason": "redirected_outside_wikijunior",
                    }
                )
                tqdm.write(f"SKIP   [{source}] {title} -> {resolved}: outside Wikijunior")
                continue
            url = wiki_url("https://en.wikibooks.org", resolved)
            status = save_page(
                subject=subject,
                topic=topic,
                title=resolved,
                source=source,
                source_url=url,
                text=text,
            )
            if status == "saved":
                tqdm.write(f"SAVED  [{source}] {resolved}")
            elif status == "skipped_quality":
                tqdm.write(f"SKIP   [{source}] {resolved}: {SKIPPED[-1]['reason']}")
        except Exception as exc:  # noqa: BLE001
            FAILED.append(
                {
                    "subject": subject,
                    "topic": topic,
                    "title": title,
                    "source": source,
                    "reason": str(exc),
                }
            )
            tqdm.write(f"FAIL   [{source}] {title}: {exc}")


def load_saved_index() -> dict[tuple[str, str], dict]:
    """Map (source, title) -> record for files already on disk."""
    index: dict[tuple[str, str], dict] = {}
    if not RAW_V2.is_dir():
        return index
    for path in RAW_V2.glob("*/*.json"):
        try:
            record = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            continue
        source = record.get("source") or path.parent.name
        title = record.get("title") or path.stem
        index[(source, title)] = record
    return index


def titles_for_topic(pages: dict) -> tuple[list[str], str | None]:
    simple = pages.get("simple_wikipedia") or []
    if isinstance(simple, str):
        simple = [simple]
    wj = pages.get("wikijunior")
    return list(simple), wj


def topic_coverage(saved_index: dict[tuple[str, str], dict]) -> list[dict]:
    """For each topic, count matching saved pages and total characters."""
    rows: list[dict] = []
    for subject, topic_map in TOPICS.items():
        for topic, pages in topic_map.items():
            simple, wj = titles_for_topic(pages)
            matched: list[dict] = []
            seen_titles: set[tuple[str, str]] = set()

            for title in simple:
                # Match exact title or any saved page whose requested/resolved
                # title equals one of the listed titles (redirects use resolved).
                for (source, saved_title), record in saved_index.items():
                    if source != "simple_wikipedia":
                        continue
                    if saved_title == title or record.get("title") == title:
                        key = (source, saved_title)
                        if key not in seen_titles:
                            seen_titles.add(key)
                            matched.append(record)

            if wj:
                for (source, saved_title), record in saved_index.items():
                    if source != "wikijunior":
                        continue
                    if saved_title == wj or saved_title.startswith(wj + "/"):
                        key = (source, saved_title)
                        if key not in seen_titles:
                            seen_titles.add(key)
                            matched.append(record)

            total_chars = sum(len(r.get("text") or "") for r in matched)
            rows.append(
                {
                    "subject": subject,
                    "topic": topic,
                    "pages": len(matched),
                    "chars": total_chars,
                }
            )
    return rows


def print_report() -> None:
    saved_index = load_saved_index()

    by_source: dict[str, int] = defaultdict(int)
    by_subject: dict[str, int] = defaultdict(int)
    for (source, _), record in saved_index.items():
        by_source[source] += 1
        by_subject[record.get("subject") or "(unknown)"] += 1

    print("\n" + "=" * 72)
    print("DOWNLOAD REPORT (data/raw_v2)")
    print("=" * 72)

    print("\nPages saved per source:")
    for source in ("simple_wikipedia", "wikijunior"):
        print(f"  {source}: {by_source.get(source, 0)}")
    for source, n in sorted(by_source.items()):
        if source not in ("simple_wikipedia", "wikijunior"):
            print(f"  {source}: {n}")

    print("\nPages saved per subject:")
    for subject in TOPICS:
        print(f"  {subject}: {by_subject.get(subject, 0)}")
    for subject, n in sorted(by_subject.items()):
        if subject not in TOPICS:
            print(f"  {subject}: {n}")
    print(f"  TOTAL files on disk: {len(saved_index)}")

    coverage = topic_coverage(saved_index)
    print("\nPer-topic coverage (matching titles / WJ subpages on disk):")
    print(f"  {'Subject':20} {'Topic':24} {'Pages':>5} {'Chars':>8}")
    for row in coverage:
        print(
            f"  {row['subject']:20} {row['topic']:24} {row['pages']:5d} {row['chars']:8d}"
        )

    weak = [r for r in coverage if r["pages"] == 0 or r["chars"] < 2000]
    print(f"\nTopics with 0 pages or under 2,000 characters ({len(weak)}):")
    if not weak:
        print("  (none)")
    else:
        for row in weak:
            print(
                f"  {row['subject']}/{row['topic']}: "
                f"pages={row['pages']} chars={row['chars']}"
            )

    print(f"\nSkipped this run ({len(SKIPPED)}):")
    if not SKIPPED:
        print("  (none)")
    else:
        for item in SKIPPED:
            print(
                f"  [{item['source']}] {item['title']!r} "
                f"({item['subject']}/{item['topic']}): {item['reason']}"
            )

    print(f"\nFailed this run ({len(FAILED)}):")
    if not FAILED:
        print("  (none)")
    else:
        for item in FAILED:
            print(
                f"  [{item['source']}] {item['title']!r} "
                f"({item['subject']}/{item['topic']}): {item['reason']}"
            )

    # Also note resumes that were already on disk before this process.
    print(f"\nNewly saved this run: {len(SAVED)}")


def main() -> None:
    RAW_V2.mkdir(parents=True, exist_ok=True)
    print("Output directory:", RAW_V2)
    print("Topics:", sum(len(t) for t in TOPICS.values()))

    jobs: list[tuple[str, str, str, str]] = []
    # (kind, subject, topic, title)  kind in simple|wikijunior
    for subject, topic_map in TOPICS.items():
        for topic, pages in topic_map.items():
            simple, wj = titles_for_topic(pages)
            for title in simple:
                jobs.append(("simple", subject, topic, title))
            if wj:
                jobs.append(("wikijunior", subject, topic, wj))

    for kind, subject, topic, title in tqdm(jobs, desc="download"):
        if kind == "simple":
            download_simple(subject, topic, title)
        else:
            download_wikijunior(subject, topic, title)

    print_report()


if __name__ == "__main__":
    main()
