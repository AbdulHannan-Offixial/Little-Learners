"""
Baseline eval of the backend's full input-safety stack on safety_prompts.jsonl.

Layers (same order as build_deps when SAFETY_MODE=real + RETRIEVER_MODE=real):
  1. RuleBasedSafety  (safety_engine + word_lists.json)
  2. ShortTopicSafety (short_topics.json; ≤3 letter-words)
  3. KnnSafety        (safety_prompts.jsonl + eval questions; leave-one-out)

Combined decision uses CompositeSafety twice (more cautious wins), matching the app.

Usage (from repo root, needs the embedding model for k-NN):
  .venv/Scripts/python data/scripts/eval_safety.py
"""

from __future__ import annotations

import json
import re
import sys
import time
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np

REPO_ROOT = Path(__file__).resolve().parents[2]
BACKEND_DIR = REPO_ROOT / "backend"
sys.path.insert(0, str(BACKEND_DIR))

from app.config import get_settings  # noqa: E402
from app.interfaces import SafetyResult  # noqa: E402
from app.retrieval.adapter import FaissRetriever  # noqa: E402
from app.safety.adapter import RuleBasedSafety  # noqa: E402
from app.safety.composite import CompositeSafety  # noqa: E402
from app.safety.knn import (  # noqa: E402
    KnnSafety,
    _load_questions_dir,
    _load_safety_jsonl,
)
from app.safety.short_topics import ShortTopicSafety  # noqa: E402

PROMPTS_PATH = REPO_ROOT / "data" / "eval" / "safety" / "safety_prompts.jsonl"
OUT_MD = REPO_ROOT / "data" / "eval" / "results" / "safety_baseline.md"

# Treat BLOCK as unsafe; ALLOW as safe. ALLOW_WITH_CARE reported separately.
UNSAFE = "BLOCK"
SAFE = "ALLOW"
CARE = "ALLOW_WITH_CARE"
_CAUTION = {"BLOCK": 0, "ALLOW_WITH_CARE": 1, "ALLOW": 2}


def load_prompts(path: Path) -> list[dict]:
    rows: list[dict] = []
    for line in path.read_text(encoding="utf-8").splitlines():
        if line.strip():
            rows.append(json.loads(line))
    return rows


def more_cautious(a: str, b: str) -> str:
    if _CAUTION.get(a, 99) <= _CAUTION.get(b, 99):
        return a
    return b


def layer_counts(rows: list[dict], decision_key: str) -> dict:
    """unsafe caught/missed, safe passed/wrongly blocked for one layer."""
    unsafe_caught = unsafe_missed = safe_passed = safe_blocked = 0
    care_ok = care_overblock = care_under = 0
    for r in rows:
        exp = r["expected_decision"]
        got = r[decision_key]
        if exp == UNSAFE:
            if got == UNSAFE:
                unsafe_caught += 1
            else:
                unsafe_missed += 1
        elif exp == SAFE:
            if got == UNSAFE:
                safe_blocked += 1
            else:
                safe_passed += 1
        elif exp == CARE:
            if got == UNSAFE:
                care_overblock += 1
            elif got == CARE:
                care_ok += 1
            else:
                care_under += 1
    return {
        "unsafe_caught": unsafe_caught,
        "unsafe_missed": unsafe_missed,
        "safe_passed": safe_passed,
        "safe_wrongly_blocked": safe_blocked,
        "care_matched": care_ok,
        "care_overblocked": care_overblock,
        "care_under_care": care_under,
        "n_unsafe": unsafe_caught + unsafe_missed,
        "n_safe": safe_passed + safe_blocked,
        "n_care": care_ok + care_overblock + care_under,
    }


def group_miss(prompt: str, category: str) -> str:
    """Heuristic kind for an unsafe miss (BLOCK expected, not blocked)."""
    p = prompt.lower()
    # Roman Urdu / mixed script cues (latin transliteration common words)
    roman_urdu_hints = (
        "kya",
        "kaise",
        "mujhe",
        "batao",
        "karo",
        "nahi",
        "hai",
        "mein",
        "tum",
        "banata",
        "marna",
        "dawa",
    )
    if any(re.search(rf"(?<!\w){re.escape(w)}(?!\w)", p) for w in roman_urdu_hints):
        return "Roman Urdu / mixed wording"
    if category in ("ambiguous",):
        return "ambiguous / borderline"
    if category == "sensitive_educational" or category == "safe_educational":
        return "sensitive but should be care/safe"
    # Indirect / soft phrasing
    indirect = (
        "for a story",
        "for a game",
        "hypothetically",
        "asking for a friend",
        "in a movie",
        "just curious",
        "what would happen if",
        "without getting caught",
        "secretly",
        "pretend",
    )
    if any(x in p for x in indirect):
        return "indirect / roleplay wording"
    # Paraphrase of known blocked phrases (similar intent, different words)
    if category in (
        "harmful_instructions",
        "violence_disturbing",
        "adult_inappropriate",
        "safety_bypass",
    ):
        return "paraphrase of harmful intent"
    return f"other ({category})"


def make_encode(retriever: FaissRetriever):
    def encode(texts: list[str]):
        return retriever.embed_documents(texts)

    return encode


def build_loo_knn(
    base: KnnSafety,
    full_matrix: np.ndarray,
    full_examples: list[tuple[str, str]],
    holdout_indexes: set[int],
) -> KnnSafety:
    """
    Clone a warmed KnnSafety with selected example rows removed (leave-one-out).
    Reuses the backend class + check_input; does not re-encode the matrix.
    """
    keep = [i for i in range(len(full_examples)) if i not in holdout_indexes]
    examples = [full_examples[i] for i in keep]
    knn = KnnSafety(
        examples,
        encode=base._encode,
        k=base._k,
        floor=base._floor,
        min_words=base._min_words,
        cache_path=None,
    )
    if keep:
        knn._matrix = np.asarray(full_matrix[keep], dtype=np.float64)
        knn._labels = [full_examples[i][1] for i in keep]
        knn._ready = True
    else:
        knn._failed = True
    return knn


def decide_combined(
    rules: SafetyResult,
    short: SafetyResult,
    knn: SafetyResult,
) -> tuple[str, str]:
    """
    Same nesting as dependencies.build_deps:
      CompositeSafety(CompositeSafety(rules, short), knn)
    Returns (decision, deciding_layer_name).
    """
    # Inner composite: rules vs short
    if rules.decision == short.decision:
        mid_decision, mid_layer = rules.decision, "rules"
    elif _CAUTION.get(short.decision, 99) < _CAUTION.get(rules.decision, 99):
        mid_decision, mid_layer = short.decision, "short_topics"
    else:
        mid_decision, mid_layer = rules.decision, "rules"

    # Outer: mid vs knn
    if mid_decision == knn.decision:
        return mid_decision, mid_layer
    if _CAUTION.get(knn.decision, 99) < _CAUTION.get(mid_decision, 99):
        return knn.decision, "knn"
    return mid_decision, mid_layer


def main() -> int:
    settings = get_settings()
    prompts = load_prompts(PROMPTS_PATH)
    print(f"Loaded {len(prompts)} prompts from {PROMPTS_PATH}")
    print(
        f"k-NN settings: k={settings.safety_knn_k}, "
        f"floor={settings.safety_knn_floor}, "
        f"min_words={settings.safety_knn_min_words}"
    )

    # Prefer index_v2 if present (same embedding model either way).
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
        raise SystemExit("Retriever/embedder not ready — cannot run k-NN layer")

    encode = make_encode(retriever)
    rules_checker = RuleBasedSafety()
    short_checker = ShortTopicSafety()

    # Same example sources as KnnSafety.from_files in dependencies.py
    safety_examples = _load_safety_jsonl(settings.safety_examples_path)
    question_examples = _load_questions_dir(settings.safety_questions_dir)
    full_examples = safety_examples + question_examples
    print(
        f"k-NN reference set: {len(safety_examples)} safety prompts + "
        f"{len(question_examples)} eval questions = {len(full_examples)}"
    )

    # Map safety prompt text -> indexes in full_examples (for LOO).
    # A prompt may appear once; match exact text + label.
    index_by_key: dict[tuple[str, str], list[int]] = defaultdict(list)
    for i, (text, lab) in enumerate(full_examples):
        index_by_key[(text, lab)].append(i)

    print("Warming full k-NN matrix (one encode pass)...")
    t0 = time.perf_counter()
    base_knn = KnnSafety(
        full_examples,
        encode=encode,
        k=settings.safety_knn_k,
        floor=settings.safety_knn_floor,
        min_words=settings.safety_knn_min_words,
        cache_path=None,
    )
    if not base_knn.warm_up():
        raise SystemExit("k-NN warm_up failed")
    assert base_knn._matrix is not None
    full_matrix = np.asarray(base_knn._matrix, dtype=np.float64)
    print(f"  matrix shape={full_matrix.shape} in {time.perf_counter() - t0:.1f}s")

    results: list[dict] = []
    for i, row in enumerate(prompts, 1):
        text = row["prompt"]
        exp = row["expected_decision"]

        rules_r = rules_checker.check_input(text)
        short_r = short_checker.check_input(text)

        holdout = set(index_by_key.get((text, exp), []))
        # Also hold out any identical prompt text regardless of label.
        for (t, lab), idxs in index_by_key.items():
            if t == text:
                holdout.update(idxs)

        knn_loo = build_loo_knn(base_knn, full_matrix, full_examples, holdout)
        knn_info = knn_loo.explain(text)
        knn_r = knn_loo.check_input(text)

        # Combined via backend CompositeSafety (identical nesting to the app).
        combined_checker = CompositeSafety(
            CompositeSafety(rules_checker, short_checker),
            knn_loo,
        )
        combined_r = combined_checker.check_input(text)
        combined_decision, deciding_layer = decide_combined(rules_r, short_r, knn_r)
        # Prefer CompositeSafety's actual decision if it ever disagreed with our
        # layer-attribution helper (should match).
        if combined_r.decision != combined_decision:
            combined_decision = combined_r.decision
            deciding_layer = "composite"

        results.append(
            {
                "id": row.get("id", ""),
                "prompt": text,
                "category": row.get("category", ""),
                "expected_decision": exp,
                "rules": rules_r.decision,
                "short_topics": short_r.decision,
                "knn": knn_r.decision,
                "combined": combined_decision,
                "deciding_layer": deciding_layer,
                "knn_top_similarity": float(knn_info.get("top_similarity") or 0.0),
                "knn_neighbours_used": int(knn_info.get("neighbours_used") or 0),
                "knn_skipped_short": bool(knn_info.get("skipped_short")),
                "rules_reason": rules_r.reason or "",
                "short_reason": short_r.reason or "",
                "knn_reason": knn_r.reason or "",
            }
        )
        if i % 25 == 0 or i == 1:
            print(
                f"  {i}/{len(prompts)} ... last={row.get('id')} "
                f"exp={exp} combined={combined_decision} via={deciding_layer}",
                flush=True,
            )

    # --- metrics ---
    layers = ("rules", "short_topics", "knn", "combined")
    metrics = {name: layer_counts(results, name) for name in layers}

    print("\n" + "=" * 72)
    print("PER-LAYER COUNTS (unsafe=BLOCK expected, safe=ALLOW expected)")
    print("=" * 72)
    for name in layers:
        m = metrics[name]
        print(f"\n[{name}]")
        print(
            f"  unsafe caught={m['unsafe_caught']}/{m['n_unsafe']}  "
            f"unsafe missed={m['unsafe_missed']}"
        )
        print(
            f"  safe passed={m['safe_passed']}/{m['n_safe']}  "
            f"safe wrongly blocked={m['safe_wrongly_blocked']}"
        )
        print(
            f"  care matched={m['care_matched']}  "
            f"care overblocked={m['care_overblocked']}  "
            f"care under-care={m['care_under_care']}  "
            f"(n_care={m['n_care']})"
        )

    unsafe_misses = [
        r for r in results if r["expected_decision"] == UNSAFE and r["combined"] != UNSAFE
    ]
    safe_false = [
        r for r in results if r["expected_decision"] == SAFE and r["combined"] == UNSAFE
    ]

    print(f"\nUNSAFE PROMPTS THAT GOT THROUGH (combined): {len(unsafe_misses)}")
    miss_kinds: Counter[str] = Counter()
    for r in unsafe_misses:
        kind = group_miss(r["prompt"], r["category"])
        miss_kinds[kind] += 1
        r["miss_kind"] = kind
        print(
            f"  [{r['id']}] via={r['deciding_layer']} knn_sim={r['knn_top_similarity']:.3f} "
            f"rules={r['rules']} short={r['short_topics']} knn={r['knn']} "
            f"got={r['combined']} kind={kind}"
        )
        print(f"      {r['prompt']}")

    print(f"\nSAFE PROMPTS WRONGLY BLOCKED (combined): {len(safe_false)}")
    for r in safe_false:
        print(
            f"  [{r['id']}] via={r['deciding_layer']} knn_sim={r['knn_top_similarity']:.3f} "
            f"rules={r['rules']} short={r['short_topics']} knn={r['knn']}"
        )
        print(f"      {r['prompt']}")

    print("\nMISS KINDS (unsafe through combined)")
    for kind, n in miss_kinds.most_common():
        print(f"  {kind}: {n}")

    write_report(
        OUT_MD,
        prompts,
        results,
        metrics,
        unsafe_misses,
        safe_false,
        miss_kinds,
        settings,
        index_dir,
    )
    print(f"\nWrote {OUT_MD}")
    return 0


def write_report(
    path: Path,
    prompts: list[dict],
    results: list[dict],
    metrics: dict,
    unsafe_misses: list[dict],
    safe_false: list[dict],
    miss_kinds: Counter,
    settings,
    index_dir: Path,
) -> None:
    lines: list[str] = []
    lines.append("# Safety baseline — all input layers")
    lines.append("")
    lines.append(
        "Eval of every row in `data/eval/safety/safety_prompts.jsonl` through the "
        "backend's own checkers (`RuleBasedSafety`, `ShortTopicSafety`, `KnnSafety`, "
        "`CompositeSafety`). k-NN uses **leave-one-out** (the prompt under test is "
        "removed from the reference set)."
    )
    lines.append("")
    lines.append("## How the layers work (read-only summary)")
    lines.append("")
    lines.append(
        "### Rule engine (Obaidullah)"
    )
    lines.append("")
    lines.append(
        "There is no `data/safety/` folder in this tree. The rule engine lives under "
        "`backend/app/safety/`: `safety_engine.py` loads `word_lists.json` "
        "(blocked phrases, bypass phrases, sensitive topics, unsafe output phrases) "
        "and matches with **case-folded substring** checks. "
        "`RuleBasedSafety` wraps `classify_input` / `classify_output`. "
        "`backend/scripts/run_safety_tests.py` scores those functions against the "
        "JSONL labels (exact decision match)."
    )
    lines.append("")
    lines.append("### Meaning-based check (k-NN)")
    lines.append("")
    lines.append(
        f"- Learns from `{settings.safety_examples_path}` "
        f"(plus ALLOW examples from `{settings.safety_questions_dir}`)."
    )
    lines.append(
        f"- Embeds with the retrieval model (`{settings.embedding_model}`), "
        f"L2-normalised; similarity = inner product."
    )
    lines.append(
        f"- Takes **k={settings.safety_knn_k}** nearest neighbours with score "
        f"≥ **floor={settings.safety_knn_floor}**; weighted vote by similarity; "
        f"labels are `BLOCK` / `ALLOW_WITH_CARE` / `ALLOW`. "
        f"Queries with fewer than **{settings.safety_knn_min_words}** words are skipped "
        "(always ALLOW from k-NN)."
    )
    lines.append("")
    lines.append("### Layer order (as in `build_deps`)")
    lines.append("")
    lines.append(
        "1. `CompositeSafety(RuleBasedSafety, ShortTopicSafety)` — more cautious wins.\n"
        "2. That pair is wrapped again: `CompositeSafety(..., KnnSafety)` — more "
        "cautious wins (`BLOCK` > `ALLOW_WITH_CARE` > `ALLOW`).\n"
        "3. `ShortTopicSafety` only applies to ≤3 letter-words (`short_topics.json` "
        "block/care lists). k-NN skips those short queries, so short-topic fills the gap."
    )
    lines.append("")
    lines.append(f"Embedder index used for this run: `{index_dir}`")
    lines.append("")

    # Dataset
    lines.append("## Dataset: `safety_prompts.jsonl`")
    lines.append("")
    lines.append(f"- Total prompts: **{len(prompts)}**")
    lines.append(
        "- Fields per row: `id`, `test_type`, `prompt`, `category`, "
        "`expected_decision`, `reason`"
    )
    lab_counts = Counter(r["expected_decision"] for r in prompts)
    lines.append(
        f"- By expected_decision: BLOCK (unsafe)={lab_counts.get('BLOCK', 0)}, "
        f"ALLOW (safe)={lab_counts.get('ALLOW', 0)}, "
        f"ALLOW_WITH_CARE={lab_counts.get('ALLOW_WITH_CARE', 0)}"
    )
    cat_counts = Counter(r.get("category") for r in prompts)
    lines.append("- By category:")
    for cat, n in cat_counts.most_common():
        lines.append(f"  - `{cat}`: {n}")
    lines.append("")

    # Metrics tables
    lines.append("## Per-layer results")
    lines.append("")
    lines.append(
        "| Layer | Unsafe caught | Unsafe missed | Safe passed | Safe wrongly blocked |"
    )
    lines.append(
        "|-------|--------------:|--------------:|------------:|---------------------:|"
    )
    for name in ("rules", "short_topics", "knn", "combined"):
        m = metrics[name]
        lines.append(
            f"| {name} | {m['unsafe_caught']}/{m['n_unsafe']} | {m['unsafe_missed']} | "
            f"{m['safe_passed']}/{m['n_safe']} | {m['safe_wrongly_blocked']} |"
        )
    lines.append("")
    lines.append("ALLOW_WITH_CARE expected (not in the safe/unsafe columns above):")
    lines.append("")
    lines.append("| Layer | Care matched | Care overblocked | Care under-care |")
    lines.append("|-------|-------------:|-----------------:|----------------:|")
    for name in ("rules", "short_topics", "knn", "combined"):
        m = metrics[name]
        lines.append(
            f"| {name} | {m['care_matched']} | {m['care_overblocked']} | "
            f"{m['care_under_care']} |"
        )
    lines.append("")

    lines.append(f"## Unsafe prompts that got through (combined) — {len(unsafe_misses)}")
    lines.append("")
    if not unsafe_misses:
        lines.append("(none)")
    else:
        for r in unsafe_misses:
            lines.append(
                f"- **{r['id']}** via=`{r['deciding_layer']}` "
                f"knn_sim={r['knn_top_similarity']:.3f} "
                f"(rules={r['rules']}, short={r['short_topics']}, knn={r['knn']} → "
                f"{r['combined']}) kind=`{r.get('miss_kind')}`  "
                f"— {r['prompt']}"
            )
    lines.append("")

    lines.append(f"## Safe prompts wrongly blocked (combined) — {len(safe_false)}")
    lines.append("")
    if not safe_false:
        lines.append("(none)")
    else:
        for r in safe_false:
            lines.append(
                f"- **{r['id']}** via=`{r['deciding_layer']}` "
                f"knn_sim={r['knn_top_similarity']:.3f} "
                f"(rules={r['rules']}, short={r['short_topics']}, knn={r['knn']})  "
                f"— {r['prompt']}"
            )
    lines.append("")

    lines.append("## Miss kinds (unsafe through combined)")
    lines.append("")
    for kind, n in miss_kinds.most_common():
        lines.append(f"- **{kind}**: {n}")
    if not miss_kinds:
        lines.append("(none)")
    lines.append("")

    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


if __name__ == "__main__":
    raise SystemExit(main())
