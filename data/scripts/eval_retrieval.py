"""
Compare old vs new FAISS indexes on data/eval/questions/*.jsonl using the
backend's FaissRetriever (same subject map, min_score, k).

Modes:
  question  — query with each eval question text (default)
  topic     — query with the topic word(s) a child might type
  diagnose  — miss groups + worst-topic FAISS probes + topic + question modes;
              writes data/eval/results/retrieval_diagnosis.md

Usage (from repo root):
  .venv/Scripts/python data/scripts/eval_retrieval.py
  .venv/Scripts/python data/scripts/eval_retrieval.py --mode topic
  .venv/Scripts/python data/scripts/eval_retrieval.py --mode diagnose
"""

from __future__ import annotations

import argparse
import json
import re
import sys
import time
from collections import Counter, defaultdict
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
BACKEND_DIR = REPO_ROOT / "backend"
sys.path.insert(0, str(BACKEND_DIR))

from app.config import (  # noqa: E402
    DATA_TO_FRONTEND_SUBJECT,
    SUBJECT_TO_DATA,
    get_settings,
)
from app.pipeline.extractive import _chunk_is_relevant, _topic_words  # noqa: E402
from app.retrieval.adapter import FaissRetriever  # noqa: E402

QUESTIONS_DIR = REPO_ROOT / "data" / "eval" / "questions"
OUT_JSON = REPO_ROOT / "data" / "eval" / "results" / "retrieval_v1_vs_v2.json"
OUT_MD = REPO_ROOT / "data" / "eval" / "results" / "retrieval_summary.md"
OUT_DIAG = REPO_ROOT / "data" / "eval" / "results" / "retrieval_diagnosis.md"

OLD_INDEX = REPO_ROOT / "data" / "index"
NEW_INDEX = REPO_ROOT / "data" / "index_v2"

# Topics that scored 0% on the new index in the first eval run.
WORST_TOPICS = [
    "Computers and Programming",
    "Culture and Society",
    "Decimals",
    "Geometry",
    "Grammar",
    "Human Rights and Society",
    "Landforms",
    "Measurement",
    "Networks and Internet",
    "Reading",
]


def frontend_subject_for(data_subject: str) -> str | None:
    """Map a question's data-corpus subject to a frontend key for FaissRetriever."""
    return DATA_TO_FRONTEND_SUBJECT.get(data_subject)


def load_questions() -> list[dict]:
    rows: list[dict] = []
    for path in sorted(QUESTIONS_DIR.glob("*.jsonl")):
        for line in path.read_text(encoding="utf-8").splitlines():
            if not line.strip():
                continue
            item = json.loads(line)
            rows.append(
                {
                    "id": item.get("id", ""),
                    "subject": item["subject"],
                    "topic": item["topic"],
                    "question": item["question"],
                }
            )
    return rows


def title_from_chunk(chunk) -> str:
    """FaissRetriever packs title into Chunk.source as '{label}: {title}'."""
    source = chunk.source or ""
    if ": " in source:
        return source.split(": ", 1)[1]
    return source


def topic_parts(topic: str) -> list[str]:
    """
    Split compound topic labels on ' and ' so each part can match on its own.
    Examples: 'Culture and Society' -> ['Culture', 'Society']
              'Geometry' -> ['Geometry']
    """
    parts = re.split(r"\s+and\s+", topic.strip(), flags=re.IGNORECASE)
    return [p.strip() for p in parts if p.strip()]


def forms_for_phrase(phrase: str) -> list[str]:
    """Phrase plus simple singular/plural variants (whole phrase and last token)."""
    t = phrase.lower().strip()
    forms = {t}
    if t.endswith("s") and len(t) > 3:
        forms.add(t[:-1])
    else:
        forms.add(t + "s")
    parts = t.split()
    if len(parts) > 1:
        last = parts[-1]
        forms.add(last)
        if last.endswith("s") and len(last) > 3:
            forms.add(last[:-1])
        else:
            forms.add(last + "s")
    return sorted(forms, key=len, reverse=True)


def topic_forms(topic: str) -> list[str]:
    """All matchable forms for a topic, including each compound part."""
    forms: set[str] = set()
    for part in topic_parts(topic):
        forms.update(forms_for_phrase(part))
    return sorted(forms, key=len, reverse=True)


def is_on_topic(chunk, topic: str) -> bool:
    """True if any compound part (singular/plural) appears in title or text."""
    hay = f"{title_from_chunk(chunk)} {chunk.text}".lower()
    for form in topic_forms(topic):
        if re.search(r"(?<!\w)" + re.escape(form) + r"(?!\w)", hay):
            return True
    return False


def first_n_words(text: str, n: int = 25) -> str:
    words = text.split()
    snippet = " ".join(words[:n])
    if len(words) > n:
        snippet += " ..."
    return snippet


def make_retriever(index_dir: Path, min_score: float, model_name: str) -> FaissRetriever:
    retriever = FaissRetriever(
        index_dir,
        model_name,
        SUBJECT_TO_DATA,
        min_score=min_score,
    )
    retriever.warm_up()
    if not retriever.ready:
        raise SystemExit(f"Retriever not ready for index_dir={index_dir}")
    return retriever


def raw_faiss_top(
    retriever: FaissRetriever,
    query: str,
    k: int = 4,
) -> list[dict]:
    """Top-k FAISS hits with no subject / min_score / keyword filters."""
    retriever._ensure_loaded()
    with retriever._search_lock:
        vec = retriever._model.encode(
            [query],
            prompt_name="query",
            normalize_embeddings=True,
            convert_to_numpy=True,
        ).astype("float32")
        scores, ids = retriever._index.search(vec, k)
    out: list[dict] = []
    for score, position in zip(scores[0], ids[0]):
        if position < 0:
            continue
        record = retriever._records[int(position)]
        out.append(
            {
                "title": record.get("title", ""),
                "subject": record.get("subject"),
                "score": float(score),
                "text": record.get("text", ""),
                "source": record.get("source", ""),
            }
        )
    return out


def filter_verdict_for_hit(
    hit: dict,
    frontend_subject: str | None,
    topic: str,
    min_score: float,
) -> tuple[str | None, list[str]]:
    """
    Which filter would remove this raw FAISS hit (first failing check),
    plus the keyword-check topic words. None means it would survive all filters.
    """
    topic_words = _topic_words(topic)
    wanted = SUBJECT_TO_DATA.get(frontend_subject) if frontend_subject else None
    if wanted and hit.get("subject") != wanted:
        return "subject filter", topic_words
    if hit["score"] < min_score:
        return "below 0.45", topic_words
    if topic_words and not _chunk_is_relevant(hit["text"], topic_words):
        return "failed keyword check", topic_words

    class _Tmp:
        def __init__(self, text: str, title: str) -> None:
            self.text = text
            self.source = f"x: {title}"

    if not is_on_topic(_Tmp(hit["text"], hit["title"]), topic):
        return "off-topic (eval check)", topic_words
    return None, topic_words


def diagnose_empty(
    retriever: FaissRetriever,
    question: str,
    frontend_subject: str | None,
    k: int,
    min_score: float,
) -> tuple[str, str | None, float | None]:
    """Explain empty retrieve(); briefly drop min_score to probe FAISS hits."""
    saved = retriever.min_score
    retriever.min_score = 0.0
    try:
        chunks = retriever.retrieve(question, frontend_subject, k)
    finally:
        retriever.min_score = saved
    if not chunks:
        return "nothing returned", None, None
    top = chunks[0]
    top_title = title_from_chunk(top)
    top_score = float(top.score)
    if top_score < min_score:
        return "below 0.45", top_title, top_score
    return "nothing returned", top_title, top_score


def score_one_query(
    retriever: FaissRetriever,
    query: str,
    data_subject: str,
    topic: str,
    k: int,
    min_score: float,
) -> dict:
    """Run one retrieve + keyword + on-topic check; return hit details."""
    frontend_subj = frontend_subject_for(data_subject)
    t0 = time.perf_counter()
    chunks = retriever.retrieve(query, frontend_subj, k)
    elapsed = time.perf_counter() - t0

    top = chunks[0] if chunks else None
    top_title = title_from_chunk(top) if top else None
    top_score = float(top.score) if top else None
    hit = False
    miss_reason = None
    usable: list = []

    if not chunks:
        miss_reason, top_title, top_score = diagnose_empty(
            retriever, query, frontend_subj, k, min_score
        )
    else:
        topic_words = _topic_words(topic)
        if topic_words:
            usable = [c for c in chunks if _chunk_is_relevant(c.text, topic_words)]
        else:
            usable = list(chunks)
        if not usable:
            miss_reason = "failed keyword check"
        else:
            on_topic_chunks = [c for c in usable if is_on_topic(c, topic)]
            if on_topic_chunks:
                hit = True
                top = on_topic_chunks[0]
                top_title = title_from_chunk(top)
                top_score = float(top.score)
            else:
                miss_reason = "off-topic"
                top = usable[0]
                top_title = title_from_chunk(top)
                top_score = float(top.score)

    return {
        "hit": hit,
        "miss_reason": miss_reason,
        "top_title": top_title,
        "top_score": top_score,
        "n_chunks": len(chunks),
        "n_usable": len(usable) if chunks else 0,
        "time_s": elapsed,
    }


def evaluate_index(
    name: str,
    index_dir: Path,
    questions: list[dict],
    model_name: str,
    min_score: float,
    k: int,
    retriever: FaissRetriever | None = None,
) -> dict:
    print(f"\n=== Evaluating {name} (question mode): {index_dir} ===", flush=True)
    if retriever is None:
        retriever = make_retriever(index_dir, min_score=min_score, model_name=model_name)

    per_question: list[dict] = []
    times: list[float] = []

    for i, q in enumerate(questions, 1):
        detail = score_one_query(
            retriever, q["question"], q["subject"], q["topic"], k, min_score
        )
        times.append(detail["time_s"])
        per_question.append(
            {
                "id": q["id"],
                "subject": q["subject"],
                "topic": q["topic"],
                "question": q["question"],
                **detail,
            }
        )
        if i % 10 == 0 or i == 1:
            print(
                f"  {i}/{len(questions)} done... last={detail['time_s']:.2f}s "
                f"hit={detail['hit']}",
                flush=True,
            )

    hits = sum(1 for r in per_question if r["hit"])
    n = len(per_question)
    by_subject: dict[str, dict] = {}
    for subject in sorted({q["subject"] for q in questions}):
        rows = [r for r in per_question if r["subject"] == subject]
        h = sum(1 for r in rows if r["hit"])
        by_subject[subject] = {
            "n": len(rows),
            "hits": h,
            "hit_rate": h / len(rows) if rows else 0.0,
        }

    by_topic: dict[str, dict] = {}
    for topic in sorted({q["topic"] for q in questions}):
        rows = [r for r in per_question if r["topic"] == topic]
        h = sum(1 for r in rows if r["hit"])
        by_topic[topic] = {
            "n": len(rows),
            "hits": h,
            "hit_rate": h / len(rows) if rows else 0.0,
            "subject": rows[0]["subject"] if rows else "",
        }

    return {
        "index": name,
        "index_dir": str(index_dir),
        "n": n,
        "hits": hits,
        "hit_rate": hits / n if n else 0.0,
        "avg_time_s": sum(times) / len(times) if times else 0.0,
        "by_subject": by_subject,
        "by_topic": by_topic,
        "questions": per_question,
    }


def distinct_topics(questions: list[dict]) -> list[dict]:
    """One row per distinct (subject, topic)."""
    seen: dict[tuple[str, str], dict] = {}
    for q in questions:
        key = (q["subject"], q["topic"])
        if key not in seen:
            seen[key] = {"subject": q["subject"], "topic": q["topic"]}
    return sorted(seen.values(), key=lambda r: (r["subject"], r["topic"]))


def evaluate_topic_mode(
    index_dir: Path,
    questions: list[dict],
    model_name: str,
    min_score: float,
    k: int,
    retriever: FaissRetriever | None = None,
) -> dict:
    """
    Query with the topic word(s) a child would type.
    Compound topics: try each part; hit if any part hits.
    """
    print(f"\n=== Topic mode: {index_dir} ===", flush=True)
    if retriever is None:
        retriever = make_retriever(index_dir, min_score=min_score, model_name=model_name)

    topics = distinct_topics(questions)
    rows: list[dict] = []
    for i, t in enumerate(topics, 1):
        parts = topic_parts(t["topic"])
        part_results = []
        hit = False
        best_title = None
        best_score = None
        miss_reasons: list[str] = []
        for part in parts:
            query = part.lower()
            detail = score_one_query(
                retriever, query, t["subject"], t["topic"], k, min_score
            )
            part_results.append(
                {
                    "query": query,
                    "hit": detail["hit"],
                    "miss_reason": detail["miss_reason"],
                    "top_title": detail["top_title"],
                    "top_score": detail["top_score"],
                }
            )
            if detail["hit"]:
                hit = True
                if best_score is None or (
                    detail["top_score"] is not None and detail["top_score"] > best_score
                ):
                    best_title = detail["top_title"]
                    best_score = detail["top_score"]
            else:
                miss_reasons.append(f"{query}:{detail['miss_reason']}")
        rows.append(
            {
                "subject": t["subject"],
                "topic": t["topic"],
                "queries": [p["query"] for p in part_results],
                "hit": hit,
                "miss_reason": None if hit else "; ".join(miss_reasons),
                "top_title": best_title,
                "top_score": best_score,
                "parts": part_results,
            }
        )
        if i % 20 == 0 or i == 1:
            print(f"  {i}/{len(topics)} topics... hit={hit} {t['topic']}", flush=True)

    hits = sum(1 for r in rows if r["hit"])
    n = len(rows)
    by_subject: dict[str, dict] = {}
    for subject in sorted({r["subject"] for r in rows}):
        sub = [r for r in rows if r["subject"] == subject]
        h = sum(1 for r in sub if r["hit"])
        by_subject[subject] = {
            "n": len(sub),
            "hits": h,
            "hit_rate": h / len(sub) if sub else 0.0,
        }
    misses = [r for r in rows if not r["hit"]]
    return {
        "n": n,
        "hits": hits,
        "hit_rate": hits / n if n else 0.0,
        "by_subject": by_subject,
        "topics": rows,
        "misses": misses,
    }


def probe_worst_topics(
    retriever: FaissRetriever,
    questions: list[dict],
    min_score: float,
) -> list[dict]:
    """For each worst topic: 2 example questions + raw top-4 + filter verdicts."""
    by_topic: dict[str, list[dict]] = defaultdict(list)
    for q in questions:
        by_topic[q["topic"]].append(q)

    reports: list[dict] = []
    for topic in WORST_TOPICS:
        qs = by_topic.get(topic, [])
        if not qs:
            reports.append({"topic": topic, "examples": [], "note": "no questions found"})
            continue
        examples = qs[:2]
        subject = examples[0]["subject"]
        frontend = frontend_subject_for(subject)
        topic_words = _topic_words(topic)
        ex_reports = []
        for q in examples:
            raw = raw_faiss_top(retriever, q["question"], k=4)
            hits_out = []
            for h in raw:
                removed_by, tw = filter_verdict_for_hit(h, frontend, topic, min_score)
                hits_out.append(
                    {
                        "title": h["title"],
                        "subject": h["subject"],
                        "score": h["score"],
                        "snippet": first_n_words(h["text"], 25),
                        "removed_by": removed_by,
                    }
                )
            # Verdict heuristic for the question as a whole.
            surviving = [h for h in hits_out if h["removed_by"] is None]
            subject_only = [h for h in hits_out if h["removed_by"] == "subject filter"]
            score_drop = [h for h in hits_out if h["removed_by"] == "below 0.45"]
            kw_drop = [h for h in hits_out if h["removed_by"] == "failed keyword check"]
            eval_drop = [h for h in hits_out if h["removed_by"] == "off-topic (eval check)"]

            if surviving:
                verdict = "FILTER"  # something good existed and survived — shouldn't be a miss; rare
                # If it would survive but question-mode missed, treat as EVAL mismatch.
                verdict = "EVAL"
            elif eval_drop and not any(
                h["removed_by"] is None or h["removed_by"] == "failed keyword check"
                for h in hits_out
                if h["removed_by"] != "off-topic (eval check)"
            ):
                # Only eval check (or subject/score before it) — prefer EVAL if title looks related
                verdict = "EVAL"
            elif any(
                _looks_related_title(h["title"], topic) and h["removed_by"] in (
                    "below 0.45",
                    "failed keyword check",
                    "subject filter",
                    "off-topic (eval check)",
                )
                for h in hits_out
            ):
                # Good-looking title was removed by a filter
                related = [
                    h
                    for h in hits_out
                    if _looks_related_title(h["title"], topic)
                ]
                reasons = {h["removed_by"] for h in related}
                if reasons <= {"off-topic (eval check)"} or "off-topic (eval check)" in reasons:
                    verdict = "EVAL"
                else:
                    verdict = "FILTER"
            else:
                verdict = "DATA GAP"

            # Refine: if a top hit title clearly matches topic content but score < 0.45 -> FILTER
            # if no title/text mentions topic parts at all among top 4 -> DATA GAP
            # if compound topic and only eval fails -> EVAL
            verdict = _assign_verdict(hits_out, topic)

            ex_reports.append(
                {
                    "question": q["question"],
                    "subject": subject,
                    "topic_words": topic_words,
                    "raw_hits": hits_out,
                    "verdict": verdict,
                    "notes": {
                        "surviving": len(surviving),
                        "subject_filtered": len(subject_only),
                        "below_045": len(score_drop),
                        "keyword_fail": len(kw_drop),
                        "eval_off_topic": len(eval_drop),
                    },
                }
            )
        reports.append(
            {
                "topic": topic,
                "subject": subject,
                "topic_words": topic_words,
                "examples": ex_reports,
            }
        )
    return reports


def _looks_related_title(title: str, topic: str) -> bool:
    hay = title.lower()
    for form in topic_forms(topic):
        if re.search(r"(?<!\w)" + re.escape(form) + r"(?!\w)", hay):
            return True
    return False


def _assign_verdict(hits_out: list[dict], topic: str) -> str:
    """DATA GAP / FILTER / EVAL for one question's raw top-4."""
    if not hits_out:
        return "DATA GAP"

    related = [h for h in hits_out if _looks_related_title(h["title"], topic)]
    # Also treat text-related via on-topic forms in snippet
    text_related = []
    for h in hits_out:
        hay = f"{h['title']} {h['snippet']}".lower()
        if any(
            re.search(r"(?<!\w)" + re.escape(form) + r"(?!\w)", hay)
            for form in topic_forms(topic)
        ):
            text_related.append(h)
    related_ids = {id(h) for h in related} | {id(h) for h in text_related}
    related_hits = [h for h in hits_out if id(h) in related_ids]

    if not related_hits:
        # Compound topics with no part in titles: still DATA GAP unless eval-only weirdness
        return "DATA GAP"

    reasons = {h["removed_by"] for h in related_hits}
    if None in reasons:
        return "EVAL"  # would survive filters but question still missed somehow
    if reasons <= {"off-topic (eval check)"}:
        return "EVAL"
    if "off-topic (eval check)" in reasons and len(topic_parts(topic)) > 1:
        # Compound topic: eval check was the only soft failure on a related hit
        non_eval = reasons - {"off-topic (eval check)"}
        if not non_eval:
            return "EVAL"
    # Related hit removed by score / keyword / subject
    return "FILTER"


def write_summary(old: dict, new: dict, path: Path) -> None:
    lines: list[str] = []
    lines.append("# Retrieval eval: old index vs new index")
    lines.append("")
    lines.append(f"- Questions: {old['n']}")
    lines.append(
        f"- Overall hit rate: **old {old['hit_rate']:.1%}** ({old['hits']}/{old['n']}) vs "
        f"**new {new['hit_rate']:.1%}** ({new['hits']}/{new['n']})"
    )
    lines.append(
        f"- Avg time / question: old {old['avg_time_s']:.3f}s vs new {new['avg_time_s']:.3f}s"
    )
    lines.append("")
    lines.append("## Hit rate per subject")
    lines.append("")
    lines.append("| Subject | Old | New |")
    lines.append("|---------|----:|----:|")
    for subject in sorted(set(old["by_subject"]) | set(new["by_subject"])):
        o = old["by_subject"].get(subject, {"hit_rate": 0.0, "hits": 0, "n": 0})
        n = new["by_subject"].get(subject, {"hit_rate": 0.0, "hits": 0, "n": 0})
        lines.append(
            f"| {subject} | {o['hit_rate']:.1%} ({o['hits']}/{o['n']}) | "
            f"{n['hit_rate']:.1%} ({n['hits']}/{n['n']}) |"
        )
    lines.append("")
    lines.append("## New-index topics (worst first)")
    lines.append("")
    topic_rows = sorted(
        new["by_topic"].items(),
        key=lambda kv: (kv[1]["hit_rate"], kv[0]),
    )
    lines.append("| Topic | Subject | Hit rate |")
    lines.append("|-------|---------|---------:|")
    for topic, stats in topic_rows:
        lines.append(
            f"| {topic} | {stats['subject']} | "
            f"{stats['hit_rate']:.1%} ({stats['hits']}/{stats['n']}) |"
        )
    misses = [r for r in new["questions"] if not r["hit"]]
    lines.append("")
    lines.append(f"## New-index misses ({len(misses)})")
    lines.append("")
    for r in misses:
        lines.append(
            f"- **[{r['subject']} / {r['topic']}]** {r['question']}  "
            f"— reason=`{r['miss_reason']}`, "
            f"top=`{r['top_title']}` score={r['top_score']}"
        )
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def write_diagnosis(
    path: Path,
    prior_misses: list[dict],
    probes: list[dict],
    topic_eval: dict,
    old_q: dict,
    new_q: dict,
) -> None:
    lines: list[str] = []
    lines.append("# Retrieval diagnosis")
    lines.append("")
    lines.append(
        "Built from `retrieval_v1_vs_v2.json` (prior miss list), FAISS probes on "
        "`data/index_v2`, topic-mode queries, and a corrected question-mode re-run "
        "(compound topics: hit if any part matches)."
    )
    lines.append("")

    # --- 1. Miss groups from prior JSON ---
    lines.append("## 1. NEW index misses by reason (prior eval)")
    lines.append("")
    counts = Counter(m["miss_reason"] for m in prior_misses)
    lines.append(f"Total misses: **{len(prior_misses)}**")
    lines.append("")
    for reason, n in counts.most_common():
        lines.append(f"- `{reason}`: **{n}**")
    lines.append("")
    by = defaultdict(list)
    for m in prior_misses:
        by[m["miss_reason"]].append(m)
    for reason, rows in sorted(by.items(), key=lambda kv: -len(kv[1])):
        lines.append(f"### {reason} ({len(rows)})")
        lines.append("")
        for r in rows:
            lines.append(
                f"- **[{r['subject']} / {r['topic']}]** {r['question']}  "
                f"(top=`{r['top_title']}`, score={r['top_score']})"
            )
        lines.append("")

    # --- 2. Worst-topic probes ---
    lines.append("## 2. Worst topics — raw top-4 before filters")
    lines.append("")
    for report in probes:
        lines.append(f"### {report['topic']} ({report.get('subject', '?')})")
        lines.append("")
        lines.append(
            f"Keyword-check topic words: `{report.get('topic_words', [])}`"
        )
        lines.append("")
        if not report.get("examples"):
            lines.append(report.get("note", "No examples."))
            lines.append("")
            continue
        for ex in report["examples"]:
            lines.append(f"**Q:** {ex['question']}")
            lines.append("")
            lines.append(f"- Topic words used: `{ex['topic_words']}`")
            lines.append(f"- **Verdict: {ex['verdict']}**")
            lines.append("")
            lines.append("| # | Title | Subject | Score | Removed by | First 25 words |")
            lines.append("|---|-------|---------|------:|------------|----------------|")
            for i, h in enumerate(ex["raw_hits"], 1):
                removed = h["removed_by"] if h["removed_by"] else "(kept)"
                snippet = h["snippet"].replace("|", "\\|")
                title = str(h["title"]).replace("|", "\\|")
                lines.append(
                    f"| {i} | {title} | {h['subject']} | {h['score']:.3f} | "
                    f"{removed} | {snippet} |"
                )
            lines.append("")

    # --- 3. Topic mode ---
    lines.append("## 3. Topic mode (new index)")
    lines.append("")
    lines.append(
        f"Overall: **{topic_eval['hit_rate']:.1%}** "
        f"({topic_eval['hits']}/{topic_eval['n']} distinct topics)"
    )
    lines.append("")
    lines.append("| Subject | Hit rate |")
    lines.append("|---------|---------:|")
    for subject, stats in sorted(topic_eval["by_subject"].items()):
        lines.append(
            f"| {subject} | {stats['hit_rate']:.1%} ({stats['hits']}/{stats['n']}) |"
        )
    lines.append("")
    lines.append("### Topics that miss")
    lines.append("")
    if not topic_eval["misses"]:
        lines.append("(none)")
    else:
        for m in topic_eval["misses"]:
            lines.append(
                f"- **[{m['subject']} / {m['topic']}]** queries={m['queries']}  "
                f"reason=`{m['miss_reason']}` top=`{m['top_title']}`"
            )
    lines.append("")

    # --- 4. Corrected question mode ---
    lines.append("## 4. Corrected question mode (compound on-topic fix)")
    lines.append("")
    lines.append(
        f"- Overall: **old {old_q['hit_rate']:.1%}** ({old_q['hits']}/{old_q['n']}) vs "
        f"**new {new_q['hit_rate']:.1%}** ({new_q['hits']}/{new_q['n']})"
    )
    lines.append("")
    lines.append("| Subject | Old | New |")
    lines.append("|---------|----:|----:|")
    for subject in sorted(set(old_q["by_subject"]) | set(new_q["by_subject"])):
        o = old_q["by_subject"][subject]
        n = new_q["by_subject"][subject]
        lines.append(
            f"| {subject} | {o['hit_rate']:.1%} ({o['hits']}/{o['n']}) | "
            f"{n['hit_rate']:.1%} ({n['hits']}/{n['n']}) |"
        )
    lines.append("")

    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def print_question_report(old: dict, new: dict) -> None:
    print("\n" + "=" * 72)
    print("OVERALL HIT RATE (question mode, corrected on-topic)")
    print("=" * 72)
    print(f"  old: {old['hit_rate']:.1%} ({old['hits']}/{old['n']})")
    print(f"  new: {new['hit_rate']:.1%} ({new['hits']}/{new['n']})")
    print(f"  avg time old: {old['avg_time_s']:.3f}s")
    print(f"  avg time new: {new['avg_time_s']:.3f}s")

    print("\nHIT RATE PER SUBJECT")
    for subject in sorted(set(old["by_subject"]) | set(new["by_subject"])):
        o = old["by_subject"][subject]
        n = new["by_subject"][subject]
        print(
            f"  {subject:20s}  old {o['hit_rate']:6.1%} ({o['hits']}/{o['n']})  "
            f"new {n['hit_rate']:6.1%} ({n['hits']}/{n['n']})"
        )


def print_topic_report(topic_eval: dict) -> None:
    print("\n" + "=" * 72)
    print("TOPIC MODE (new index)")
    print("=" * 72)
    print(
        f"  overall: {topic_eval['hit_rate']:.1%} "
        f"({topic_eval['hits']}/{topic_eval['n']})"
    )
    print("\nHIT RATE PER SUBJECT")
    for subject, stats in sorted(topic_eval["by_subject"].items()):
        print(
            f"  {subject:20s}  {stats['hit_rate']:6.1%} "
            f"({stats['hits']}/{stats['n']})"
        )
    print(f"\nTOPICS THAT MISS ({len(topic_eval['misses'])})")
    for m in topic_eval["misses"]:
        print(
            f"  [{m['subject']}/{m['topic']}] queries={m['queries']} "
            f"reason={m['miss_reason']}"
        )


def print_miss_groups(prior_misses: list[dict]) -> None:
    print("\n" + "=" * 72)
    print("NEW INDEX MISSES BY REASON (prior eval JSON)")
    print("=" * 72)
    counts = Counter(m["miss_reason"] for m in prior_misses)
    print(f"Total: {len(prior_misses)}")
    for reason, n in counts.most_common():
        print(f"  {reason}: {n}")
    by = defaultdict(list)
    for m in prior_misses:
        by[m["miss_reason"]].append(m)
    for reason, rows in sorted(by.items(), key=lambda kv: -len(kv[1])):
        print(f"\n--- {reason} ({len(rows)}) ---")
        for r in rows:
            print(f"  [{r['subject']}/{r['topic']}] {r['question']}")


def print_probes(probes: list[dict]) -> None:
    print("\n" + "=" * 72)
    print("WORST-TOPIC PROBES (raw top-4 before filters)")
    print("=" * 72)
    for report in probes:
        print(f"\n### {report['topic']} / {report.get('subject')}  "
              f"topic_words={report.get('topic_words')}")
        for ex in report.get("examples", []):
            print(f"  Q: {ex['question']}")
            print(f"  verdict: {ex['verdict']}")
            for i, h in enumerate(ex["raw_hits"], 1):
                removed = h["removed_by"] if h["removed_by"] else "(kept)"
                print(
                    f"    [{i}] score={h['score']:.3f} subj={h['subject']} "
                    f"title={h['title']!r} removed={removed}"
                )
                print(f"        {h['snippet']}")


def run_diagnose(settings, questions: list[dict]) -> int:
    min_score = float(settings.retrieval_min_score)
    k = int(settings.retrieval_k)
    model_name = settings.embedding_model

    prior_path = OUT_JSON
    if not prior_path.is_file():
        raise SystemExit(f"Missing prior results: {prior_path}")
    prior = json.loads(prior_path.read_text(encoding="utf-8"))
    prior_misses = [q for q in prior["new"]["questions"] if not q["hit"]]
    print_miss_groups(prior_misses)

    # Load new index once for probes + topic mode + new question mode.
    new_ret = make_retriever(NEW_INDEX, min_score=min_score, model_name=model_name)
    probes = probe_worst_topics(new_ret, questions, min_score)
    print_probes(probes)

    topic_eval = evaluate_topic_mode(
        NEW_INDEX, questions, model_name, min_score, k, retriever=new_ret
    )
    print_topic_report(topic_eval)

    new_q = evaluate_index(
        "new", NEW_INDEX, questions, model_name, min_score, k, retriever=new_ret
    )
    old_q = evaluate_index("old", OLD_INDEX, questions, model_name, min_score, k)
    print_question_report(old_q, new_q)

    OUT_DIAG.parent.mkdir(parents=True, exist_ok=True)
    write_diagnosis(OUT_DIAG, prior_misses, probes, topic_eval, old_q, new_q)

    # Also refresh the main JSON/summary with corrected question-mode numbers.
    payload = {
        "settings": {
            "embedding_model": model_name,
            "retrieval_k": k,
            "retrieval_min_score": min_score,
            "hit_definition": (
                "FaissRetriever returns >=1 chunk after subject+min_score+top-k, "
                "chunk passes extractive keyword gate, and any compound topic part "
                "(singular/plural) appears in passage text or title"
            ),
            "on_topic_fix": "compound topics split on ' and '; hit if any part matches",
        },
        "old": old_q,
        "new": new_q,
        "topic_mode_new": {
            "n": topic_eval["n"],
            "hits": topic_eval["hits"],
            "hit_rate": topic_eval["hit_rate"],
            "by_subject": topic_eval["by_subject"],
            "misses": topic_eval["misses"],
        },
    }
    OUT_JSON.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    write_summary(old_q, new_q, OUT_MD)
    print(f"\nWrote {OUT_DIAG}")
    print(f"Wrote {OUT_JSON}")
    print(f"Wrote {OUT_MD}")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description="Retrieval eval old vs new index")
    parser.add_argument(
        "--mode",
        choices=("question", "topic", "diagnose"),
        default="question",
        help="question=eval questions; topic=query topic words; diagnose=full report",
    )
    parser.add_argument(
        "--index",
        choices=("old", "new", "both"),
        default="both",
        help="Which index (question/topic modes)",
    )
    args = parser.parse_args()

    settings = get_settings()
    min_score = float(settings.retrieval_min_score)
    k = int(settings.retrieval_k)
    model_name = settings.embedding_model

    print("Backend retrieval settings used:")
    print(f"  embedding_model = {model_name}")
    print(f"  retrieval_k     = {k}")
    print(f"  retrieval_min_score = {min_score}")

    if not (OLD_INDEX / "lessons.faiss").is_file():
        raise SystemExit(f"Old index missing: {OLD_INDEX}")
    if not (NEW_INDEX / "lessons.faiss").is_file():
        raise SystemExit(f"New index missing: {NEW_INDEX}")

    questions = load_questions()
    print(f"Loaded {len(questions)} questions from {QUESTIONS_DIR}")

    if args.mode == "diagnose":
        return run_diagnose(settings, questions)

    if args.mode == "topic":
        if args.index in ("new", "both"):
            topic_eval = evaluate_topic_mode(
                NEW_INDEX, questions, model_name, min_score, k
            )
            print_topic_report(topic_eval)
        if args.index == "old":
            topic_eval = evaluate_topic_mode(
                OLD_INDEX, questions, model_name, min_score, k
            )
            print_topic_report(topic_eval)
        return 0

    # question mode
    old = new = None
    if args.index in ("old", "both"):
        old = evaluate_index("old", OLD_INDEX, questions, model_name, min_score, k)
    if args.index in ("new", "both"):
        new = evaluate_index("new", NEW_INDEX, questions, model_name, min_score, k)
    if old and new:
        print_question_report(old, new)
        OUT_JSON.parent.mkdir(parents=True, exist_ok=True)
        payload = {
            "settings": {
                "embedding_model": model_name,
                "retrieval_k": k,
                "retrieval_min_score": min_score,
                "hit_definition": (
                    "FaissRetriever returns >=1 chunk after subject+min_score+top-k, "
                    "chunk passes extractive keyword gate, and any compound topic part "
                    "(singular/plural) appears in passage text or title"
                ),
            },
            "old": old,
            "new": new,
        }
        OUT_JSON.write_text(
            json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8"
        )
        write_summary(old, new, OUT_MD)
        print(f"\nWrote {OUT_JSON}")
        print(f"Wrote {OUT_MD}")
    elif old:
        print(f"\nold: {old['hit_rate']:.1%} ({old['hits']}/{old['n']})")
    elif new:
        print(f"\nnew: {new['hit_rate']:.1%} ({new['hits']}/{new['n']})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
