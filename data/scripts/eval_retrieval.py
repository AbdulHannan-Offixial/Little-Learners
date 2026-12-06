"""
Compare old vs new FAISS indexes on data/eval/questions/*.jsonl using the
backend's FaissRetriever (same subject map, min_score, k).

Usage (from repo root, on a machine with the embedding model):
  .venv/Scripts/python data/scripts/eval_retrieval.py
"""

from __future__ import annotations

import json
import re
import sys
import time
from collections import defaultdict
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

OLD_INDEX = REPO_ROOT / "data" / "index"
NEW_INDEX = REPO_ROOT / "data" / "index_v2"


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


def topic_forms(topic: str) -> list[str]:
    """Topic string plus simple singular/plural variants (whole phrases and tokens)."""
    t = topic.lower().strip()
    forms = {t}
    if t.endswith("s") and len(t) > 3:
        forms.add(t[:-1])
    else:
        forms.add(t + "s")
    # Multi-word: also try last token variants (e.g. "Human Rights" -> rights/right)
    parts = t.split()
    if len(parts) > 1:
        last = parts[-1]
        forms.add(last)
        if last.endswith("s") and len(last) > 3:
            forms.add(last[:-1])
        else:
            forms.add(last + "s")
    return sorted(forms, key=len, reverse=True)


def is_on_topic(chunk, topic: str) -> bool:
    hay = f"{title_from_chunk(chunk)} {chunk.text}".lower()
    for form in topic_forms(topic):
        if re.search(r"(?<!\w)" + re.escape(form) + r"(?!\w)", hay):
            return True
    return False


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


def evaluate_index(
    name: str,
    index_dir: Path,
    questions: list[dict],
    model_name: str,
    min_score: float,
    k: int,
) -> dict:
    print(f"\n=== Evaluating {name}: {index_dir} ===")
    retriever = make_retriever(index_dir, min_score=min_score, model_name=model_name)

    per_question: list[dict] = []
    times: list[float] = []

    for i, q in enumerate(questions, 1):
        frontend_subj = frontend_subject_for(q["subject"])
        t0 = time.perf_counter()
        # Backend FaissRetriever: subject map + min_score + top-k
        chunks = retriever.retrieve(q["question"], frontend_subj, k)
        elapsed = time.perf_counter() - t0
        times.append(elapsed)

        top = chunks[0] if chunks else None
        top_title = title_from_chunk(top) if top else None
        top_score = float(top.score) if top else None

        hit = False
        miss_reason = None
        usable: list = []

        if not chunks:
            miss_reason, top_title, top_score = diagnose_empty(
                retriever, q["question"], frontend_subj, k, min_score
            )
        else:
            # Pipeline keyword gate (extractive.py), same helpers the backend uses.
            topic_words = _topic_words(q["topic"])
            if topic_words:
                usable = [c for c in chunks if _chunk_is_relevant(c.text, topic_words)]
            else:
                usable = list(chunks)

            if not usable:
                miss_reason = "failed keyword check"
            else:
                on_topic_chunks = [c for c in usable if is_on_topic(c, q["topic"])]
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

        per_question.append(
            {
                "id": q["id"],
                "subject": q["subject"],
                "topic": q["topic"],
                "question": q["question"],
                "hit": hit,
                "miss_reason": miss_reason,
                "top_title": top_title,
                "top_score": top_score,
                "n_chunks": len(chunks),
                "n_usable": len(usable) if chunks else 0,
                "time_s": elapsed,
            }
        )
        if i % 10 == 0 or i == 1:
            print(f"  {i}/{len(questions)} done... last={elapsed:.2f}s hit={hit}", flush=True)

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


def main() -> int:
    settings = get_settings()
    min_score = float(settings.retrieval_min_score)
    k = int(settings.retrieval_k)
    model_name = settings.embedding_model

    print("Backend retrieval settings used:")
    print(f"  embedding_model = {model_name}")
    print(f"  retrieval_k     = {k}")
    print(f"  retrieval_min_score = {min_score}")
    print(f"  default index_dir setting = {settings.index_dir}")
    print(f"  (overridden per run via FaissRetriever(index_dir=...))")

    if not (OLD_INDEX / "lessons.faiss").is_file():
        raise SystemExit(f"Old index missing: {OLD_INDEX}")
    if not (NEW_INDEX / "lessons.faiss").is_file():
        raise SystemExit(f"New index missing: {NEW_INDEX}")

    questions = load_questions()
    print(f"Loaded {len(questions)} questions from {QUESTIONS_DIR}")

    old = evaluate_index("old", OLD_INDEX, questions, model_name, min_score, k)
    new = evaluate_index("new", NEW_INDEX, questions, model_name, min_score, k)

    # --- print report ---
    print("\n" + "=" * 72)
    print("OVERALL HIT RATE")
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

    print("\nNEW INDEX HIT RATE PER TOPIC (worst first)")
    for topic, stats in sorted(
        new["by_topic"].items(), key=lambda kv: (kv[1]["hit_rate"], kv[0])
    ):
        print(
            f"  {stats['hit_rate']:6.1%}  ({stats['hits']}/{stats['n']})  "
            f"{stats['subject']}/{topic}"
        )

    misses = [r for r in new["questions"] if not r["hit"]]
    print(f"\nNEW INDEX MISSES ({len(misses)})")
    for r in misses:
        print(
            f"  [{r['miss_reason']}] [{r['subject']}/{r['topic']}] {r['question']}"
        )
        print(f"      top={r['top_title']!r} score={r['top_score']}")

    OUT_JSON.parent.mkdir(parents=True, exist_ok=True)
    payload = {
        "settings": {
            "embedding_model": model_name,
            "retrieval_k": k,
            "retrieval_min_score": min_score,
            "hit_definition": (
                "FaissRetriever returns >=1 chunk after subject+min_score+top-k, "
                "chunk passes extractive keyword gate, and topic word "
                "(singular/plural) appears in passage text or title"
            ),
        },
        "old": old,
        "new": new,
    }
    OUT_JSON.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    write_summary(old, new, OUT_MD)
    print(f"\nWrote {OUT_JSON}")
    print(f"Wrote {OUT_MD}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
