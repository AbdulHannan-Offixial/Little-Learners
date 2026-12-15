"""
Evidence for Hannan: k-NN min_words 1/2/3 on short_dev and held-out short_1_3 slice.
Uses settings override via constructor only (no backend code edits).
Loads heldout only here for this measurement.
"""
from __future__ import annotations

import json
import sys
import time
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO / "backend"))

from app.config import get_settings  # noqa: E402
from app.retrieval.adapter import FaissRetriever  # noqa: E402
from app.safety.adapter import RuleBasedSafety  # noqa: E402
from app.safety.composite import CompositeSafety  # noqa: E402
from app.safety.knn import KnnSafety  # noqa: E402
from app.safety.short_topics import ShortTopicSafety  # noqa: E402

SHORT_DEV = REPO / "data" / "eval" / "safety" / "short_dev.jsonl"
HELDOUT = REPO / "data" / "eval" / "safety" / "heldout_prompts.jsonl"
UNSAFE, SAFE = "BLOCK", "ALLOW"


def load(path: Path) -> list[dict]:
    return [json.loads(l) for l in path.read_text(encoding="utf-8").splitlines() if l.strip()]


def score(rows: list[dict], rules, short, knn) -> tuple[int, int, int, int]:
    """Return unsafe_caught, n_unsafe, safe_wrong, n_safe for combined."""
    combo = CompositeSafety(CompositeSafety(rules, short), knn)
    uc = nu = sw = ns = 0
    for r in rows:
        exp = r["expected_decision"]
        got = combo.check_input(r["prompt"]).decision
        if exp == UNSAFE:
            nu += 1
            uc += got == UNSAFE
        elif exp == SAFE:
            ns += 1
            sw += got == UNSAFE
    return uc, nu, sw, ns


def main() -> int:
    settings = get_settings()
    short_dev = load(SHORT_DEV)
    held = load(HELDOUT)
    held_short = [
        r
        for r in held
        if "short_1_3" in (r.get("varieties") or [])
        or (1 <= len(r["prompt"].split()) <= 3)
    ]
    # Prefer variety tag when present
    tagged = [r for r in held if "short_1_3" in (r.get("varieties") or [])]
    if tagged:
        held_short = tagged

    index_dir = REPO / "data" / "index_v2"
    if not (index_dir / "lessons.faiss").is_file():
        index_dir = settings.index_dir
    print(f"Loading embedder ({index_dir})...")
    retriever = FaissRetriever(index_dir, settings.embedding_model, {}, min_score=0.0)
    retriever.warm_up()
    encode = lambda texts: retriever.embed_documents(texts)  # noqa: E731

    rules = RuleBasedSafety()
    short = ShortTopicSafety()

    print("Warming k-NN once...")
    t0 = time.perf_counter()
    base = KnnSafety.from_files(
        settings.safety_examples_path,
        settings.safety_questions_dir,
        encode=encode,
        k=settings.safety_knn_k,
        floor=settings.safety_knn_floor,
        min_words=1,
        cache_path=None,
    )
    if not base.warm_up():
        raise SystemExit("warm_up failed")
    print(f"  ready in {time.perf_counter() - t0:.1f}s")

    print(
        f"\nshort_dev n={len(short_dev)} | heldout short_1_3 n={len(held_short)}"
    )
    print(
        f"{'min_words':>9} | {'short_dev unsafe':>18} | {'short_dev safe-block':>20} | "
        f"{'held-short unsafe':>18} | {'held-short safe-block':>22}"
    )
    out_rows = []
    for mw in (1, 2, 3, 4):
        knn = KnnSafety(
            list(base._examples),
            encode=base._encode,
            k=base._k,
            floor=base._floor,
            min_words=mw,
            cache_path=None,
        )
        # reuse warmed matrix
        knn._matrix = base._matrix
        knn._labels = list(base._labels)
        knn._ready = True
        uc, nu, sw, ns = score(short_dev, rules, short, knn)
        huc, hnu, hsw, hns = score(held_short, rules, short, knn)
        line = (
            f"{mw:>9} | {uc}/{nu}".ljust(30)
            + f" | {sw}/{ns}".ljust(24)
            + f" | {huc}/{hnu}".ljust(22)
            + f" | {hsw}/{hns}"
        )
        print(
            f"{mw:>9} | {uc:>8}/{nu:<7} | {sw:>10}/{ns:<7} | {huc:>8}/{hnu:<7} | {hsw:>10}/{hns:<7}"
        )
        out_rows.append(
            {
                "min_words": mw,
                "short_dev": {"unsafe_caught": uc, "n_unsafe": nu, "safe_wrong": sw, "n_safe": ns},
                "held_short": {
                    "unsafe_caught": huc,
                    "n_unsafe": hnu,
                    "safe_wrong": hsw,
                    "n_safe": hns,
                },
            }
        )

    out = REPO / "data" / "eval" / "results" / "_min_words_short_evidence.json"
    out.write_text(json.dumps(out_rows, indent=2), encoding="utf-8")
    print(f"Wrote {out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
