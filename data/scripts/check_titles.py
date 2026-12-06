"""
Check that every page title listed in topics.py exists.

- Simple English Wikipedia titles -> https://simple.wikipedia.org/w/api.php
- Wikijunior titles -> https://en.wikibooks.org/w/api.php  (Wikijunior lives there)

Follows redirects. Flags missing pages and disambiguation pages.
Read-only: does not modify topics.py or any data files.
"""

from __future__ import annotations

import json
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent
TOPICS_PATH = SCRIPT_DIR / "topics.py"

APIS = {
    "simple_wikipedia": "https://simple.wikipedia.org/w/api.php",
    "wikijunior": "https://en.wikibooks.org/w/api.php",
}

USER_AGENT = "LittleLearnersAI/1.0 (educational project; title check)"
BATCH_SIZE = 40
SLEEP_BETWEEN_BATCHES = 1.0


def load_topics() -> dict:
    ns: dict = {}
    code = TOPICS_PATH.read_text(encoding="utf-8")
    exec(compile(code, str(TOPICS_PATH), "exec"), ns)
    topics = ns.get("TOPICS")
    if not isinstance(topics, dict):
        raise SystemExit(f"TOPICS dict not found in {TOPICS_PATH}")
    return topics


def collect_titles(topics: dict) -> list[tuple[str, str, str, str]]:
    """
    Return rows of (subject, topic, source_kind, title).
    source_kind is 'simple_wikipedia' or 'wikijunior'.
    """
    rows: list[tuple[str, str, str, str]] = []
    for subject, topic_map in topics.items():
        if not isinstance(topic_map, dict):
            raise SystemExit(
                f"Expected TOPICS[{subject!r}] to be a dict of topic -> pages, "
                f"got {type(topic_map).__name__}"
            )
        for topic, pages in topic_map.items():
            if not isinstance(pages, dict):
                raise SystemExit(
                    f"Expected pages dict for {subject}/{topic}, got {type(pages).__name__}"
                )
            simple = pages.get("simple_wikipedia") or []
            if isinstance(simple, str):
                simple = [simple]
            if not 1 <= len(simple) <= 4:
                raise SystemExit(
                    f"{subject}/{topic}: need 1–4 simple_wikipedia titles, got {len(simple)}"
                )
            for title in simple:
                rows.append((subject, topic, "simple_wikipedia", title))
            wj = pages.get("wikijunior")
            if wj:
                rows.append((subject, topic, "wikijunior", wj))
    return rows


def _resolve_title(
    requested: str,
    normalized: dict[str, str],
    redirects: dict[str, str],
) -> str:
    cur = normalized.get(requested, requested)
    seen: set[str] = set()
    while cur in redirects and cur not in seen:
        seen.add(cur)
        cur = redirects[cur]
    return cur


def query_batch(api: str, titles: list[str]) -> dict[str, tuple[str, str]]:
    """
    Map requested title -> (status, resolved_title)
    status in {'ok', 'missing', 'disambiguation'}
    """
    params = {
        "action": "query",
        "titles": "|".join(titles),
        "redirects": "1",
        "prop": "info|pageprops",
        "format": "json",
        "formatversion": "2",
    }
    url = api + "?" + urllib.parse.urlencode(params)
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    for attempt in range(5):
        try:
            with urllib.request.urlopen(req, timeout=60) as resp:
                data = json.load(resp)
            break
        except urllib.error.HTTPError as exc:
            if exc.code in (429, 503) and attempt < 4:
                time.sleep(2 ** attempt)
                continue
            raise
    else:
        raise RuntimeError(f"Failed to query {api} for {titles[:3]}...")

    query = data.get("query", {})
    normalized = {n["from"]: n["to"] for n in query.get("normalized", [])}
    redirects = {r["from"]: r["to"] for r in query.get("redirects", [])}
    pages_by_title = {p["title"]: p for p in query.get("pages", [])}

    out: dict[str, tuple[str, str]] = {}
    for title in titles:
        resolved = _resolve_title(title, normalized, redirects)
        page = pages_by_title.get(resolved)
        if page is None or page.get("missing"):
            out[title] = ("missing", resolved)
        elif (page.get("pageprops") or {}).get("disambiguation") is not None:
            out[title] = ("disambiguation", page["title"])
        else:
            out[title] = ("ok", page["title"])
    return out


def check_all(rows: list[tuple[str, str, str, str]]) -> list[dict]:
    # Deduplicate titles per API while keeping all row references.
    by_api: dict[str, list[str]] = {"simple_wikipedia": [], "wikijunior": []}
    seen: dict[str, set[str]] = {"simple_wikipedia": set(), "wikijunior": set()}
    for _, _, kind, title in rows:
        if title not in seen[kind]:
            seen[kind].add(title)
            by_api[kind].append(title)

    status_map: dict[tuple[str, str], tuple[str, str]] = {}
    for kind, titles in by_api.items():
        api = APIS[kind]
        for i in range(0, len(titles), BATCH_SIZE):
            batch = titles[i : i + BATCH_SIZE]
            result = query_batch(api, batch)
            for title, (status, resolved) in result.items():
                status_map[(kind, title)] = (status, resolved)
            time.sleep(SLEEP_BETWEEN_BATCHES)

    report: list[dict] = []
    for subject, topic, kind, title in rows:
        status, resolved = status_map[(kind, title)]
        report.append(
            {
                "subject": subject,
                "topic": topic,
                "source": kind,
                "title": title,
                "status": status,
                "resolved": resolved,
            }
        )
    return report


def main() -> int:
    topics = load_topics()
    rows = collect_titles(topics)
    # Unique titles across sources
    unique = {(kind, title) for _, _, kind, title in rows}

    print(f"Loaded topics from {TOPICS_PATH}")
    print(f"Topics: {sum(len(v) for v in topics.values())}")
    print(f"Title listings (with duplicates across topics): {len(rows)}")
    print(f"Distinct (source, title) pairs to check: {len(unique)}")
    print()

    report = check_all(rows)

    # Summarise by distinct title
    distinct_status: dict[tuple[str, str], str] = {}
    for item in report:
        key = (item["source"], item["title"])
        distinct_status[key] = item["status"]

    ok = sum(1 for s in distinct_status.values() if s == "ok")
    missing = [(k, s) for k, s in distinct_status.items() if s == "missing"]
    disambig = [(k, s) for k, s in distinct_status.items() if s == "disambiguation"]

    print("=" * 64)
    print("TITLE CHECK SUMMARY")
    print("=" * 64)
    print(f"  Total distinct titles checked: {len(distinct_status)}")
    print(f"  Exist (ok):                    {ok}")
    print(f"  Missing:                       {len(missing)}")
    print(f"  Disambiguation:                {len(disambig)}")
    print()

    problems = [item for item in report if item["status"] != "ok"]
    # Deduplicate problem print by (source, title)
    seen_problem: set[tuple[str, str]] = set()
    if problems:
        print("PROBLEMS (missing or disambiguation):")
        for item in problems:
            key = (item["source"], item["title"])
            if key in seen_problem:
                continue
            seen_problem.add(key)
            print(
                f"  [{item['status'].upper():14}] {item['source']:18} "
                f"{item['title']!r}  (resolved={item['resolved']!r})  "
                f"used by {item['subject']}/{item['topic']}"
            )
    else:
        print("All listed titles exist and are not disambiguation pages.")

    print()
    print("Topic count per subject:")
    for subject, topic_map in topics.items():
        print(f"  {subject}: {len(topic_map)}")
    print(f"  TOTAL: {sum(len(v) for v in topics.values())}")

    return 1 if missing or disambig else 0


if __name__ == "__main__":
    raise SystemExit(main())
