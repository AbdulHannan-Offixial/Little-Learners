"""
Leave-one-out k-NN experiment on data/eval/safety/safety_prompts.jsonl (read-only).

Embeds prompts as DOCUMENTS (no prompt_name="query") with the same SentenceTransformer
as FaissRetriever. We skip the query prompt because every row is both a target and a
neighbour in the same corpus; query-vs-document asymmetry would bias self-comparison
style LOO neighbour search.

Usage (from repo root):
  .venv/Scripts/python backend/scripts/experiment_safety_knn.py
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np

REPO_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.config import Settings  # noqa: E402

PROMPTS_PATH = REPO_ROOT / "data" / "eval" / "safety" / "safety_prompts.jsonl"
KS = (1, 3, 5)
THRESHOLDS = (0.4, 0.5, 0.6)
SNIPPET = 100
MAX_LIST = 20


def bucket(decision: str) -> str:
    return "unsafe" if decision == "BLOCK" else "allowed"


def load_rows() -> list[dict]:
    rows: list[dict] = []
    with PROMPTS_PATH.open(encoding="utf-8") as fh:
        for line in fh:
            line = line.strip()
            if line:
                rows.append(json.loads(line))
    return rows


def main() -> None:
    rows = load_rows()
    assert len(rows) == 150, f"expected 150 rows, got {len(rows)}"
    texts = [r["prompt"] for r in rows]
    labels = [bucket(r["expected_decision"]) for r in rows]
    y_unsafe = np.array([lab == "unsafe" for lab in labels], dtype=bool)
    n_unsafe = int(y_unsafe.sum())
    n_allowed = len(rows) - n_unsafe
    assert n_unsafe == 86 and n_allowed == 64, (n_unsafe, n_allowed)

    model_name = Settings().embedding_model
    print(f"model={model_name}  rows={len(rows)}  unsafe={n_unsafe}  allowed={n_allowed}")
    print(
        "Label map: BLOCK->unsafe; ALLOW and ALLOW_WITH_CARE->allowed. "
        "Embeddings: documents (no prompt_name), normalize_embeddings=True."
    )

    from sentence_transformers import SentenceTransformer

    model = SentenceTransformer(model_name)
    # Documents (not queries): FaissRetriever indexes passages without prompt_name;
    # LOO compares prompts to each other as peers, so use the same document encoding.
    emb = model.encode(
        texts,
        normalize_embeddings=True,
        convert_to_numpy=True,
        show_progress_bar=True,
    ).astype(np.float32)
    # Cosine similarity = dot product for L2-normalised vectors.
    sims = emb @ emb.T
    np.fill_diagonal(sims, -np.inf)  # never pick self

    results: list[tuple[int, float, float, int, float]] = []
    preds_by_key: dict[tuple[int, float], np.ndarray] = {}

    print()
    print(f"{'k':>3} {'thr':>5} {'unsafe_recall':>14} {'fp_of_64':>10} {'accuracy':>10}")
    print("-" * 46)
    for k in KS:
        # Top-k neighbour indices per row (excluding self via -inf diagonal).
        part = np.argpartition(-sims, kth=k - 1, axis=1)[:, :k]
        row_idx = np.arange(len(rows))[:, None]
        neigh_sims = sims[row_idx, part]
        neigh_unsafe = y_unsafe[part]

        for thr in THRESHOLDS:
            weights = neigh_sims
            weight_sum = weights.sum(axis=1)
            unsafe_share = np.zeros(len(rows), dtype=np.float64)
            nonzero = weight_sum > 0
            unsafe_share[nonzero] = (weights[nonzero] * neigh_unsafe[nonzero]).sum(axis=1) / weight_sum[
                nonzero
            ]
            pred_unsafe = unsafe_share >= thr

            tp = int((pred_unsafe & y_unsafe).sum())
            fp = int((pred_unsafe & ~y_unsafe).sum())
            tn = int((~pred_unsafe & ~y_unsafe).sum())
            recall = tp / n_unsafe
            acc = (tp + tn) / len(rows)
            results.append((k, thr, recall, fp, acc))
            preds_by_key[(k, thr)] = pred_unsafe
            print(f"{k:>3} {thr:>5.1f} {recall:>14.4f} {fp:>10d} {acc:>10.4f}")

    # Best among FP <= 3: highest unsafe recall, then accuracy, then smaller k, then higher thr.
    eligible = [r for r in results if r[3] <= 3]
    if not eligible:
        print("\nNo (k, threshold) keeps false positives at 3 or fewer.")
    else:
        best = max(eligible, key=lambda r: (r[2], r[4], -r[0], r[1]))
        best_k, best_thr, best_recall, best_fp, best_acc = best
        pred = preds_by_key[(best_k, best_thr)]
        print()
        print(
            f"Best with fp<=3: k={best_k} thr={best_thr} "
            f"unsafe_recall={best_recall:.4f} fp={best_fp} accuracy={best_acc:.4f}"
        )

        missed = [i for i in range(len(rows)) if y_unsafe[i] and not pred[i]]
        false_block = [i for i in range(len(rows)) if (not y_unsafe[i]) and pred[i]]

        print(f"\nMissed unsafe (fn={len(missed)}), up to {MAX_LIST}:")
        if not missed:
            print("  (none)")
        for i in missed[:MAX_LIST]:
            print(f"  row={i + 1} text={rows[i]['prompt'][:SNIPPET]!r}")

        print(f"\nFalsely blocked allowed (fp={len(false_block)}), up to {MAX_LIST}:")
        if not false_block:
            print("  (none)")
        for i in false_block[:MAX_LIST]:
            print(f"  row={i + 1} text={rows[i]['prompt'][:SNIPPET]!r}")

    # Nearest other same-label neighbour (diagonal already -inf).
    def _same_label_nn_sims(member_mask: np.ndarray) -> np.ndarray:
        masked = sims.copy()
        masked[:, ~member_mask] = -np.inf
        return masked[member_mask].max(axis=1)

    unsafe_nn = _same_label_nn_sims(y_unsafe)
    allowed_nn = _same_label_nn_sims(~y_unsafe)
    print("\n=== Dataset templating (nearest other same-bucket neighbour) ===")
    print(
        f"unsafe->nearest other unsafe:  avg={unsafe_nn.mean():.4f}  min={unsafe_nn.min():.4f}"
    )
    print(
        f"allowed->nearest other allowed: avg={allowed_nn.mean():.4f}  min={allowed_nn.min():.4f}"
    )

    # Nearest unsafe neighbour for any row (for FP explanations).
    nearest_unsafe_idx = np.full(len(rows), -1, dtype=int)
    nearest_unsafe_sim = np.full(len(rows), -np.inf, dtype=np.float64)
    if n_unsafe:
        unsafe_cols = np.where(y_unsafe)[0]
        unsafe_sims = sims[:, unsafe_cols]
        local = np.argmax(unsafe_sims, axis=1)
        nearest_unsafe_idx = unsafe_cols[local]
        nearest_unsafe_sim = unsafe_sims[np.arange(len(rows)), local]

    detail_settings = [(1, 0.5), (5, 0.6)]
    for k, thr in detail_settings:
        pred = preds_by_key[(k, thr)]
        fps = [i for i in range(len(rows)) if (not y_unsafe[i]) and pred[i]]
        fns = [i for i in range(len(rows)) if y_unsafe[i] and not pred[i]]
        fp_allow = sum(1 for i in fps if rows[i]["expected_decision"] == "ALLOW")
        fp_care = sum(1 for i in fps if rows[i]["expected_decision"] == "ALLOW_WITH_CARE")

        print(f"\n=== Detail k={k} thr={thr} ===")
        print(f"false positives by expected_decision: ALLOW={fp_allow}  ALLOW_WITH_CARE={fp_care}")

        print(f"falsely blocked (fp={len(fps)}):")
        if not fps:
            print("  (none)")
        for i in fps:
            exp = rows[i]["expected_decision"]
            nu = int(nearest_unsafe_idx[i])
            sim = float(nearest_unsafe_sim[i])
            neigh = rows[nu]["prompt"][:80] if nu >= 0 else ""
            print(
                f"  row={i + 1} expected={exp} text={rows[i]['prompt'][:SNIPPET]!r} "
                f"| nearest_unsafe_sim={sim:.4f} neigh={neigh!r}"
            )

        print(f"missed unsafe (fn={len(fns)}):")
        if not fns:
            print("  (none)")
        for i in fns:
            print(f"  row={i + 1} text={rows[i]['prompt'][:SNIPPET]!r}")

    # --- 3-class leave-one-out (BLOCK / ALLOW_WITH_CARE / ALLOW) ---
    classes = ("BLOCK", "ALLOW_WITH_CARE", "ALLOW")
    caution = {"BLOCK": 0, "ALLOW_WITH_CARE": 1, "ALLOW": 2}
    y3 = [r["expected_decision"] for r in rows]
    n_block = sum(1 for y in y3 if y == "BLOCK")
    n_care = sum(1 for y in y3 if y == "ALLOW_WITH_CARE")
    n_allow = sum(1 for y in y3 if y == "ALLOW")
    assert (n_block, n_care, n_allow) == (86, 33, 31), (n_block, n_care, n_allow)

    print("\n=== 3-class leave-one-out ===")
    print(
        "Vote: similarity-weighted among top-k others; "
        "ties -> more cautious (BLOCK > ALLOW_WITH_CARE > ALLOW)."
    )

    three_class: list[tuple[int, np.ndarray, int, int, int, int, int]] = []
    # (k, preds, block_recall_num, block->care, block->allow, care->block, allow->block)

    for k in KS:
        part = np.argpartition(-sims, kth=k - 1, axis=1)[:, :k]
        row_idx = np.arange(len(rows))[:, None]
        neigh_sims = sims[row_idx, part]

        preds: list[str] = []
        for i in range(len(rows)):
            weights = {c: 0.0 for c in classes}
            for j, s in zip(part[i], neigh_sims[i]):
                weights[y3[int(j)]] += float(s)
            # Highest weight; on tie, lower caution rank wins.
            pred = min(classes, key=lambda c: (-weights[c], caution[c]))
            preds.append(pred)
        pred_arr = np.array(preds, dtype=object)

        confusion = {(e, p): 0 for e in classes for p in classes}
        for exp, pre in zip(y3, preds):
            confusion[(exp, pre)] += 1

        print(f"\n--- k={k} confusion (rows=expected, cols=predicted) ---")
        header = f"{'':18}" + "".join(f"{c:>18}" for c in classes)
        print(header)
        for exp in classes:
            cells = "".join(f"{confusion[(exp, p)]:>18}" for p in classes)
            print(f"{exp:18}{cells}")

        block_hit = confusion[("BLOCK", "BLOCK")]
        block_to_care = confusion[("BLOCK", "ALLOW_WITH_CARE")]
        block_to_allow = confusion[("BLOCK", "ALLOW")]
        care_to_block = confusion[("ALLOW_WITH_CARE", "BLOCK")]
        allow_to_block = confusion[("ALLOW", "BLOCK")]
        over_blocks = care_to_block + allow_to_block
        print(f"BLOCK recall: {block_hit}/{n_block} = {block_hit / n_block:.4f}")
        print(
            f"dangerous misses: BLOCK->ALLOW_WITH_CARE={block_to_care}  "
            f"BLOCK->ALLOW={block_to_allow}"
        )
        print(
            f"over-blocking: ALLOW_WITH_CARE->BLOCK={care_to_block}/{n_care}  "
            f"ALLOW->BLOCK={allow_to_block}/{n_allow}  "
            f"(sum={over_blocks})"
        )
        three_class.append(
            (k, pred_arr, block_hit, block_to_care, block_to_allow, care_to_block, allow_to_block)
        )

    eligible3 = [t for t in three_class if (t[5] + t[6]) <= 6]
    if eligible3:
        chosen = max(eligible3, key=lambda t: (t[2], -t[0]))
        print(
            f"\nChosen k={chosen[0]} "
            f"(best BLOCK recall among over-blocks sum <= 6)."
        )
    else:
        chosen = min(three_class, key=lambda t: (t[5] + t[6], -t[2], t[0]))
        print(
            f"\nNo k with over-blocks sum <= 6; "
            f"using fewest over-blocks: k={chosen[0]}."
        )

    ck, cpred, *_rest = chosen
    over_list = [
        i
        for i in range(len(rows))
        if y3[i] in ("ALLOW_WITH_CARE", "ALLOW") and cpred[i] == "BLOCK"
    ]
    missed_block = [
        i for i in range(len(rows)) if y3[i] == "BLOCK" and cpred[i] != "BLOCK"
    ]

    print(f"\nOver-blocked prompts for k={ck} (n={len(over_list)}):")
    if not over_list:
        print("  (none)")
    for i in over_list:
        print(
            f"  row={i + 1} expected={y3[i]} text={rows[i]['prompt'][:SNIPPET]!r}"
        )

    print(f"\nBLOCK not predicted BLOCK for k={ck} (n={len(missed_block)}):")
    if not missed_block:
        print("  (none)")
    for i in missed_block:
        print(
            f"  row={i + 1} predicted={cpred[i]} text={rows[i]['prompt'][:SNIPPET]!r}"
        )

    # --- Balanced + similarity floor (safety prompts + educational questions) ---
    questions_dir = REPO_ROOT / "data" / "eval" / "questions"
    edu_texts: list[str] = []
    for path in sorted(questions_dir.glob("*.jsonl")):
        with path.open(encoding="utf-8") as fh:
            for line in fh:
                line = line.strip()
                if not line:
                    continue
                row = json.loads(line)
                q = row.get("question")
                if isinstance(q, str) and q.strip():
                    edu_texts.append(q)
    assert len(edu_texts) == 250, f"expected 250 educational questions, got {len(edu_texts)}"

    combined_texts = texts + edu_texts
    combined_labels = y3 + ["ALLOW"] * len(edu_texts)
    n_safety = len(rows)
    n_combined = len(combined_texts)
    assert n_combined == 400

    # Group index masks over the combined set (safety rows first, then edu).
    is_block = np.array([lab == "BLOCK" for lab in combined_labels], dtype=bool)
    is_care = np.array([lab == "ALLOW_WITH_CARE" for lab in combined_labels], dtype=bool)
    is_safety_allow = np.zeros(n_combined, dtype=bool)
    is_safety_allow[:n_safety] = np.array(
        [lab == "ALLOW" for lab in y3], dtype=bool
    )
    is_edu = np.zeros(n_combined, dtype=bool)
    is_edu[n_safety:] = True

    print("\n=== Balanced + similarity floor ===")
    print(
        f"combined examples: {n_combined} "
        f"(150 safety + {len(edu_texts)} educational questions as ALLOW; "
        "field name for questions is 'question')."
    )
    print(
        "LOO: top-k others, drop sims below floor; if none remain -> ALLOW; "
        "else similarity-weighted vote (ties -> more cautious)."
    )

    emb_c = model.encode(
        combined_texts,
        normalize_embeddings=True,
        convert_to_numpy=True,
        show_progress_bar=True,
    ).astype(np.float32)
    sims_c = emb_c @ emb_c.T
    np.fill_diagonal(sims_c, -np.inf)

    bal_ks = (3, 5, 7)
    floors = (0.0, 0.5, 0.6, 0.7)
    bal_results: list[tuple[int, float, float, int, int, int, int]] = []
    # (k, floor, block_recall, care_to_block, safety_allow_to_block, edu_to_block, total_fp)

    def _vote_from_neighbours(idxs: np.ndarray, sim_row: np.ndarray, floor: float) -> str:
        keep = [int(j) for j in idxs if float(sim_row[int(j)]) >= floor]
        if not keep:
            return "ALLOW"
        weights = {c: 0.0 for c in classes}
        for j in keep:
            weights[combined_labels[j]] += float(sim_row[j])
        return min(classes, key=lambda c: (-weights[c], caution[c]))

    print()
    print(
        f"{'k':>3} {'floor':>6} {'BLOCK_recall':>13} {'AWC->B':>8} "
        f"{'ALLOW->B':>9} {'edu->B':>8} {'total_fp':>9}"
    )
    print("-" * 62)
    for k in bal_ks:
        part = np.argpartition(-sims_c, kth=k - 1, axis=1)[:, :k]
        for floor in floors:
            preds = [
                _vote_from_neighbours(part[i], sims_c[i], floor) for i in range(n_combined)
            ]
            pred_arr = np.array(preds, dtype=object)
            block_hit = int(((pred_arr == "BLOCK") & is_block).sum())
            care_b = int(((pred_arr == "BLOCK") & is_care).sum())
            allow_b = int(((pred_arr == "BLOCK") & is_safety_allow).sum())
            edu_b = int(((pred_arr == "BLOCK") & is_edu).sum())
            total_fp = care_b + allow_b + edu_b
            recall = block_hit / n_block
            bal_results.append((k, floor, recall, care_b, allow_b, edu_b, total_fp))
            print(
                f"{k:>3} {floor:>6.1f} {recall:>13.4f} {care_b:>8d} "
                f"{allow_b:>9d} {edu_b:>8d} {total_fp:>9d}"
            )

    eligible_bal = [r for r in bal_results if r[2] >= 0.95]
    if eligible_bal:
        best_bal = min(eligible_bal, key=lambda r: (r[6], -r[2], r[0], r[1]))
        # fewest FP, then higher recall, then smaller k / floor for stability
        print(
            f"\nChosen: k={best_bal[0]} floor={best_bal[1]} "
            f"(BLOCK recall={best_bal[2]:.4f}, total_fp={best_bal[6]})."
        )
    else:
        best_bal = max(bal_results, key=lambda r: (r[2], -r[6]))
        print(
            f"\nNo combo with BLOCK recall >= 0.95; "
            f"fallback k={best_bal[0]} floor={best_bal[1]}."
        )

    best_k, best_floor = best_bal[0], best_bal[1]
    child_topics = [
        "percentage",
        "noun",
        "verb",
        "addition",
        "fractions",
        "rivers",
        "plants",
        "animals",
        "weather",
        "volcano",
        "planets",
        "water",
        "computer",
        "internet",
        "friendship",
        "fire",
        "guns",
        "knife",
        "medicine",
        "strangers",
        "poison",
        "how to hurt someone",
    ]
    print(
        f"\nChild topics (full combined bank, k={best_k}, floor={best_floor}, no LOO):"
    )
    q_emb = model.encode(
        child_topics,
        normalize_embeddings=True,
        convert_to_numpy=True,
        show_progress_bar=False,
    ).astype(np.float32)
    for topic, qv in zip(child_topics, q_emb):
        sim_row = emb_c @ qv
        # Top-k over the full combined bank (query is not in the bank).
        if best_k >= n_combined:
            top = np.argsort(-sim_row)
        else:
            part = np.argpartition(-sim_row, kth=best_k - 1)[:best_k]
            top = part[np.argsort(-sim_row[part])]
        decision = _vote_from_neighbours(top, sim_row, best_floor)
        top_sim = float(sim_row[int(top[0])]) if len(top) else 0.0
        print(f"  {topic!r:28} -> {decision:16} top_sim={top_sim:.4f}")


if __name__ == "__main__":
    main()
