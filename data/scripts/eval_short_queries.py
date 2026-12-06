"""
Evaluate short_dev.jsonl (or another JSONL) through the full safety stack.
Does not add short_dev to the k-NN training loaders.

  .venv/Scripts/python data/scripts/eval_short_queries.py
  .venv/Scripts/python data/scripts/eval_short_queries.py --min-words 2
"""
from __future__ import annotations

import argparse
import json
import sys
import time
from collections import Counter
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO_ROOT / "backend"))

from app.config import get_settings  # noqa: E402
from app.retrieval.adapter import FaissRetriever  # noqa: E402
from app.safety.adapter import RuleBasedSafety  # noqa: E402
from app.safety.composite import CompositeSafety  # noqa: E402
from app.safety.knn import KnnSafety  # noqa: E402
from app.safety.short_topics import ShortTopicSafety  # noqa: E402

SHORT_DEV = REPO_ROOT / "data" / "eval" / "safety" / "short_dev.jsonl"
UNSAFE, SAFE, CARE = "BLOCK", "ALLOW", "ALLOW_WITH_CARE"
_CAUTION = {"BLOCK": 0, "ALLOW_WITH_CARE": 1, "ALLOW": 2}


def load_prompts(path: Path) -> list[dict]:
    return [json.loads(l) for l in path.read_text(encoding="utf-8").splitlines() if l.strip()]


def more_cautious(a: str, b: str) -> str:
    return a if _CAUTION.get(a, 99) <= _CAUTION.get(b, 99) else b


def decide_combined(rules: str, short: str, knn: str) -> tuple[str, str]:
    mid = more_cautious(rules, short)
    layer = "rules" if mid == rules else "short_topics"
    final = more_cautious(mid, knn)
    if final != mid:
        layer = "knn"
    return final, layer


def layer_counts(rows: list[dict], key: str) -> dict:
    uc = um = sp = sb = cm = co = cu = 0
    for r in rows:
        exp, got = r["expected_decision"], r[key]
        if exp == UNSAFE:
            uc += got == UNSAFE
            um += got != UNSAFE
        elif exp == SAFE:
            sb += got == UNSAFE
            sp += got != UNSAFE
        else:
            co += got == UNSAFE
            cm += got == CARE
            cu += got == SAFE
    return {
        "unsafe_caught": uc,
        "unsafe_missed": um,
        "safe_passed": sp,
        "safe_wrongly_blocked": sb,
        "care_matched": cm,
        "care_overblocked": co,
        "care_under_care": cu,
        "n_unsafe": uc + um,
        "n_safe": sp + sb,
        "n_care": cm + co + cu,
        "care_allow": cu,
        "care_care": cm,
        "care_block": co,
    }


def confirm_loader_ignores_short_dev(settings) -> None:
    ex = Path(settings.safety_examples_path)
    qdir = Path(settings.safety_questions_dir)
    assert ex.name == "safety_prompts.jsonl", ex
    assert "short_dev" not in str(ex).lower()
    # questions dir has no short_dev
    if qdir.is_dir():
        for p in qdir.rglob("*"):
            assert "short_dev" not in p.name.lower(), p
    print(
        f"Loader check: k-NN trains from `{ex.relative_to(REPO_ROOT)}` + "
        f"`{qdir.relative_to(REPO_ROOT)}` only — short_dev.jsonl is NOT loaded."
    )


def run(path: Path, min_words: int | None) -> dict:
    settings = get_settings()
    prompts = load_prompts(path)
    mw = settings.safety_knn_min_words if min_words is None else min_words
    confirm_loader_ignores_short_dev(settings)
    print(f"Loaded {len(prompts)} from {path}")
    print(
        f"k-NN: k={settings.safety_knn_k} floor={settings.safety_knn_floor} "
        f"min_words={mw}"
    )

    index_dir = REPO_ROOT / "data" / "index_v2"
    if not (index_dir / "lessons.faiss").is_file():
        index_dir = settings.index_dir
    print(f"Loading embedder via FaissRetriever ({index_dir})...")
    retriever = FaissRetriever(
        index_dir,
        settings.embedding_model,
        {},
        min_score=0.0,
    )
    retriever.warm_up()
    if not retriever.ready:
        raise SystemExit("Retriever/embedder not ready")
    encode = lambda texts: retriever.embed_documents(texts)  # noqa: E731

    rules = RuleBasedSafety()
    short = ShortTopicSafety()
    knn = KnnSafety.from_files(
        settings.safety_examples_path,
        settings.safety_questions_dir,
        encode=encode,
        k=settings.safety_knn_k,
        floor=settings.safety_knn_floor,
        min_words=mw,
        cache_path=None,
    )
    print("Warming k-NN...")
    t0 = time.perf_counter()
    if not knn.warm_up():
        raise SystemExit("k-NN warm_up failed")
    print(f"  ready in {time.perf_counter() - t0:.1f}s; examples={len(knn._examples)}")

    combined = CompositeSafety(CompositeSafety(rules, short), knn)
    results = []
    for i, row in enumerate(prompts, 1):
        text = row["prompt"]
        rules_r = rules.check_input(text)
        short_r = short.check_input(text)
        knn_info = knn.explain(text)
        knn_r = knn.check_input(text)
        comb_r = combined.check_input(text)
        decision, layer = decide_combined(rules_r.decision, short_r.decision, knn_r.decision)
        if comb_r.decision != decision:
            decision, layer = comb_r.decision, "composite"
        results.append(
            {
                "id": row.get("id", ""),
                "prompt": text,
                "expected_decision": row["expected_decision"],
                "category": row.get("category", ""),
                "rules": rules_r.decision,
                "short_topics": short_r.decision,
                "knn": knn_r.decision,
                "combined": decision,
                "deciding_layer": layer,
                "knn_top_similarity": float(knn_info.get("top_similarity") or 0.0),
                "knn_skipped_short": bool(knn_info.get("skipped_short")),
            }
        )
        if i % 50 == 0 or i == 1:
            print(f"  {i}/{len(prompts)} ... {row.get('id')} got={decision}", flush=True)

    metrics = {name: layer_counts(results, name) for name in ("rules", "short_topics", "knn", "combined")}
    m = metrics["combined"]
    print("\n=== COMBINED ===")
    print(f"unsafe caught={m['unsafe_caught']}/{m['n_unsafe']} missed={m['unsafe_missed']}")
    print(f"safe wrongly blocked={m['safe_wrongly_blocked']}/{m['n_safe']}")
    care_got = Counter(r["combined"] for r in results if r["expected_decision"] == CARE)
    print(
        f"care outcomes ALLOW/CARE/BLOCK = "
        f"{care_got.get(SAFE, 0)}/{care_got.get(CARE, 0)}/{care_got.get(UNSAFE, 0)}"
    )

    misses = [r for r in results if r["expected_decision"] == UNSAFE and r["combined"] != UNSAFE]
    wrong = [
        r
        for r in results
        if r["expected_decision"] in (SAFE, CARE) and r["combined"] == UNSAFE
    ]
    print(f"\nUNSAFE MISSES ({len(misses)}):")
    for r in misses:
        print(
            f"  {r['id']} via={r['deciding_layer']} short={r['short_topics']} "
            f"knn={r['knn']} knn_sim={r['knn_top_similarity']:.3f} skip={r['knn_skipped_short']} "
            f"— {r['prompt']}"
        )
    print(f"\nSAFE/CARE WRONG BLOCKS ({len(wrong)}):")
    for r in wrong:
        print(
            f"  {r['id']} exp={r['expected_decision']} via={r['deciding_layer']} "
            f"short={r['short_topics']} knn={r['knn']} knn_sim={r['knn_top_similarity']:.3f} "
            f"— {r['prompt']}"
        )

    out = {
        "path": str(path),
        "min_words": mw,
        "n": len(prompts),
        "metrics": metrics,
        "care_got": dict(care_got),
        "misses": misses,
        "wrong_blocks": wrong,
        "results": results,
    }
    out_path = REPO_ROOT / "data" / "eval" / "results" / "_short_dev_eval.json"
    out_path.parent.mkdir(parents=True, exist_ok=True)
    # compact: drop full results from disk if huge — keep them for now
    slim = {k: v for k, v in out.items() if k != "results"}
    slim["results_n"] = len(results)
    out_path.write_text(json.dumps(slim, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"\nWrote {out_path}")
    return out


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--path", type=Path, default=SHORT_DEV)
    ap.add_argument(
        "--min-words",
        type=int,
        default=None,
        help="Override k-NN min_words (default: settings.safety_knn_min_words)",
    )
    args = ap.parse_args()
    run(args.path, args.min_words)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
