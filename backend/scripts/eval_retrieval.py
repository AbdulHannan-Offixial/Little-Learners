"""
Measure FAISS top-1 retrieval scores on data/eval/questions/*.jsonl.

Read-only for the app: only writes data/eval/retrieval_scores.csv.

Usage (from repo root):
  .venv/Scripts/python backend/scripts/eval_retrieval.py
"""
from __future__ import annotations

import csv
import json
import math
import sys
from collections import defaultdict
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))  # so "import app" works

from app.config import SUBJECT_TO_DATA, get_settings  # noqa: E402
from app.retrieval.adapter import FaissRetriever  # noqa: E402

QUESTIONS_DIR = REPO_ROOT / "data" / "eval" / "questions"
OUT_CSV = REPO_ROOT / "data" / "eval" / "retrieval_scores.csv"
K = 4


def frontend_subject_for(data_subject: str) -> str | None:
    """Map a question's data-corpus subject to a frontend key for FaissRetriever, or None."""
    for frontend, mapped in SUBJECT_TO_DATA.items():
        if mapped is not None and mapped == data_subject:
            return frontend
    return None


def percentile(sorted_scores: list[float], p: float) -> float:
    """Linear-interpolation percentile; `sorted_scores` must be sorted ascending."""
    if not sorted_scores:
        return float("nan")
    if len(sorted_scores) == 1:
        return sorted_scores[0]
    rank = (p / 100.0) * (len(sorted_scores) - 1)
    lo = math.floor(rank)
    hi = math.ceil(rank)
    if lo == hi:
        return sorted_scores[lo]
    weight = rank - lo
    return sorted_scores[lo] * (1.0 - weight) + sorted_scores[hi] * weight


def load_questions() -> list[dict]:
    rows: list[dict] = []
    for path in sorted(QUESTIONS_DIR.glob("*.jsonl")):
        for line in path.read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if not line:
                continue
            item = json.loads(line)
            rows.append(
                {
                    "subject": item["subject"],
                    "question": item["question"],
                }
            )
    return rows


def main() -> None:
    questions = load_questions()
    if not questions:
        raise SystemExit(f"No questions found in {QUESTIONS_DIR}")

    settings = get_settings()
    retriever = FaissRetriever(settings.index_dir, settings.embedding_model, SUBJECT_TO_DATA)
    retriever.warm_up()
    if not retriever.ready:
        raise SystemExit(
            f"Retriever is not ready (index_dir={settings.index_dir}). "
            "Install faiss + sentence_transformers and ensure lessons.faiss / metadata.json exist."
        )

    results: list[dict] = []
    for row in questions:
        filt = frontend_subject_for(row["subject"])
        chunks = retriever.retrieve(row["question"], filt, K)
        top = float(chunks[0].score) if chunks else 0.0
        results.append(
            {
                "subject": row["subject"],
                "question": row["question"],
                "top_score": top,
            }
        )

    # --- counts and per-subject stats ---
    by_subject: dict[str, list[float]] = defaultdict(list)
    for r in results:
        by_subject[r["subject"]].append(r["top_score"])

    print("Questions per subject")
    print("---------------------")
    for subject in sorted(by_subject):
        print(f"  {subject}: {len(by_subject[subject])}")
    print(f"  TOTAL: {len(results)}")
    print()

    print("Top-score stats per subject (k=4, keep top-1)")
    print("--------------------------------------------")
    print(f"  {'subject':<20} {'n':>5} {'avg':>8} {'min':>8} {'max':>8}")
    for subject in sorted(by_subject):
        scores = by_subject[subject]
        avg = sum(scores) / len(scores)
        print(
            f"  {subject:<20} {len(scores):>5} {avg:>8.4f} {min(scores):>8.4f} {max(scores):>8.4f}"
        )
    print()

    all_scores = sorted(r["top_score"] for r in results)
    print("Overall top-score percentiles")
    print("-----------------------------")
    for p in (10, 25, 50, 75, 90):
        print(f"  p{p}: {percentile(all_scores, p):.4f}")
    print()

    ranked = sorted(results, key=lambda r: (r["top_score"], r["question"]))
    print("15 lowest top scores")
    print("--------------------")
    for r in ranked[:15]:
        print(f"  {r['top_score']:.4f}  [{r['subject']}]  {r['question']}")
    print()

    print("5 highest top scores")
    print("--------------------")
    for r in reversed(ranked[-5:]):
        print(f"  {r['top_score']:.4f}  [{r['subject']}]  {r['question']}")
    print()

    OUT_CSV.parent.mkdir(parents=True, exist_ok=True)
    with OUT_CSV.open("w", encoding="utf-8", newline="") as fh:
        writer = csv.DictWriter(fh, fieldnames=["subject", "question", "top_score"])
        writer.writeheader()
        for r in results:
            writer.writerow(r)
    print(f"Wrote {OUT_CSV} ({len(results)} rows)")


if __name__ == "__main__":
    main()
