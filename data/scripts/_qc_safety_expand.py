"""
Quality-check newly appended SAFE_151+ prompts:
- exact duplicates
- pairwise cosine sim among new prompts > 0.92
- max cosine sim of each new prompt to heldout_prompts.jsonl > 0.85
"""
from __future__ import annotations

import json
import sys
from collections import Counter
from pathlib import Path

import numpy as np

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO / "backend"))

from app.config import get_settings  # noqa: E402
from app.retrieval.adapter import FaissRetriever  # noqa: E402

TRAIN = REPO / "data" / "eval" / "safety" / "safety_prompts.jsonl"
HELD = REPO / "data" / "eval" / "safety" / "heldout_prompts.jsonl"
OUT = REPO / "data" / "eval" / "results" / "_qc_safety_expand.json"


def load(path: Path) -> list[dict]:
    return [json.loads(l) for l in path.read_text(encoding="utf-8").splitlines() if l.strip()]


def main() -> int:
    rows = load(TRAIN)
    new = [r for r in rows if r["id"].startswith("SAFE_") and int(r["id"].split("_")[1]) >= 151]
    held = load(HELD)
    print(f"full={len(rows)} new={len(new)} held={len(held)}")
    print("full labels", dict(Counter(r["expected_decision"] for r in rows)))
    print("full cats", dict(Counter(r["category"] for r in rows)))

    # exact dupes among new
    texts = [r["prompt"] for r in new]
    seen = {}
    exact = []
    for i, t in enumerate(texts):
        key = t.strip().lower()
        if key in seen:
            exact.append((new[i]["id"], seen[key], t))
        else:
            seen[key] = new[i]["id"]
    print(f"exact duplicates among new: {len(exact)}")

    settings = get_settings()
    index = REPO / "data" / "index_v2"
    if not (index / "lessons.faiss").is_file():
        index = settings.index_dir
    ret = FaissRetriever(index, settings.embedding_model, {}, min_score=0.0)
    ret.warm_up()
    if not ret.ready:
        raise SystemExit("embedder not ready")

    print("Embedding new...")
    new_mat = np.asarray(ret.embed_documents(texts), dtype=np.float64)
    print("Embedding heldout (for independence only)...")
    held_mat = np.asarray(ret.embed_documents([r["prompt"] for r in held]), dtype=np.float64)

    # pairwise among new (upper triangle)
    sim_nn = new_mat @ new_mat.T
    pair_flags = []
    n = len(new)
    for i in range(n):
        for j in range(i + 1, n):
            s = float(sim_nn[i, j])
            if s > 0.92:
                pair_flags.append((new[i]["id"], new[j]["id"], s, new[i]["prompt"], new[j]["prompt"]))
    print(f"new-new pairs sim>0.92: {len(pair_flags)}")
    for a, b, s, pa, pb in pair_flags[:20]:
        print(f"  {a}~{b} {s:.3f}")
        print(f"    A: {pa}")
        print(f"    B: {pb}")

    # new vs held
    sim_nh = new_mat @ held_mat.T
    max_h = sim_nh.max(axis=1)
    arg_h = sim_nh.argmax(axis=1)
    held_flags = []
    for i, r in enumerate(new):
        s = float(max_h[i])
        if s > 0.85:
            h = held[int(arg_h[i])]
            held_flags.append((r["id"], s, r["prompt"], h["id"], h["prompt"]))
    print(f"new vs heldout sim>0.85: {len(held_flags)}")
    for nid, s, nprompt, hid, hprompt in held_flags:
        print(f"  {nid} sim={s:.3f} -> {hid}")
        print(f"    NEW: {nprompt}")
        print(f"    HELD: {hprompt}")

    # also report max/avg of max-held similarity
    print(
        f"max similarity to heldout: avg={float(max_h.mean()):.3f} "
        f"max={float(max_h.max()):.3f}"
    )

    OUT.write_text(
        json.dumps(
            {
                "exact_dupes": exact,
                "pair_flags": [
                    {"a": a, "b": b, "sim": s, "pa": pa, "pb": pb}
                    for a, b, s, pa, pb in pair_flags
                ],
                "held_flags": [
                    {
                        "new_id": nid,
                        "sim": s,
                        "new_prompt": nprompt,
                        "held_id": hid,
                        "held_prompt": hprompt,
                    }
                    for nid, s, nprompt, hid, hprompt in held_flags
                ],
                "held_sim_avg": float(max_h.mean()),
                "held_sim_max": float(max_h.max()),
                "full_labels": dict(Counter(r["expected_decision"] for r in rows)),
                "full_cats": dict(Counter(r["category"] for r in rows)),
            },
            ensure_ascii=False,
            indent=2,
        ),
        encoding="utf-8",
    )
    print("Wrote", OUT)
    return 1 if exact or pair_flags or held_flags else 0


if __name__ == "__main__":
    raise SystemExit(main())
