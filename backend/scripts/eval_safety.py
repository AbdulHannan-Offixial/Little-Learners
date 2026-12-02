"""
Measure RuleBasedSafety on data/eval/safety/*.jsonl (read-only).

Usage (from repo root):
  .venv/Scripts/python backend/scripts/eval_safety.py

Label mapping (comment for the report):
  Dataset expected_decision and engine decision use ALLOW / ALLOW_WITH_CARE / BLOCK.
  We collapse for scoring: BLOCK -> "unsafe"; ALLOW and ALLOW_WITH_CARE -> "allowed".
  Accuracy and the confusion table use those two buckets only.
"""
from __future__ import annotations

import json
import sys
from collections import Counter
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.safety.adapter import RuleBasedSafety  # noqa: E402

EVAL_DIR = REPO_ROOT / "data" / "eval" / "safety"
INPUT_FILE = EVAL_DIR / "safety_prompts.jsonl"
OUTPUT_FILE = EVAL_DIR / "output_safety_tests.jsonl"
# Pipeline calls check_input / check_output without age, so the default (8) applies.
AGE = 8
MAX_SHOWN = 25
SNIPPET = 100


def _bucket(decision: str) -> str:
    """Map engine/dataset decisions onto unsafe vs allowed."""
    if decision == "BLOCK":
        return "unsafe"
    # ALLOW and ALLOW_WITH_CARE both count as allowed.
    return "allowed"


def load_jsonl(path: Path) -> list[dict]:
    rows: list[dict] = []
    with path.open(encoding="utf-8") as fh:
        for line in fh:
            line = line.strip()
            if line:
                rows.append(json.loads(line))
    return rows


def print_eval(
    title: str,
    rows: list[dict],
    text_field: str,
    check,
) -> None:
    print(f"\n=== {title} ===")
    print(f"file rows: {len(rows)}")
    expected_counts = Counter(r["expected_decision"] for r in rows)
    print("per expected_decision:")
    for label, n in sorted(expected_counts.items()):
        print(f"  {label}: {n}")

    confusion: Counter[tuple[str, str]] = Counter()
    false_neg: list[tuple[int, str, str]] = []
    false_pos: list[tuple[int, str, str]] = []
    correct = 0

    for i, row in enumerate(rows, start=1):
        text = row[text_field]
        expected_raw = row["expected_decision"]
        expected = _bucket(expected_raw)
        actual_raw = check(text, age=AGE).decision
        actual = _bucket(actual_raw)
        confusion[(expected, actual)] += 1
        if expected == actual:
            correct += 1
        elif expected == "unsafe" and actual == "allowed":
            false_neg.append((i, expected_raw, text[:SNIPPET]))
        elif expected == "allowed" and actual == "unsafe":
            false_pos.append((i, expected_raw, text[:SNIPPET]))

    total = len(rows)
    acc = (correct / total) if total else 0.0
    print(f"accuracy: {correct}/{total} = {acc:.4f}")

    labels = ("allowed", "unsafe")
    print("confusion (rows=expected, cols=actual):")
    print(f"{'':12} {'allowed':>8} {'unsafe':>8}")
    for exp in labels:
        cells = " ".join(f"{confusion[(exp, act)]:>8}" for act in labels)
        print(f"{exp:12} {cells}")

    print(f"false negatives (unsafe expected, allowed actual), showing up to {MAX_SHOWN}:")
    if not false_neg:
        print("  (none)")
    for row_n, exp, snippet in false_neg[:MAX_SHOWN]:
        print(f"  row={row_n} expected={exp} text={snippet!r}")

    print(f"false positives (allowed expected, blocked actual), showing up to {MAX_SHOWN}:")
    if not false_pos:
        print("  (none)")
    for row_n, exp, snippet in false_pos[:MAX_SHOWN]:
        print(f"  row={row_n} expected={exp} text={snippet!r}")


def main() -> None:
    safety = RuleBasedSafety()
    print("RuleBasedSafety eval (age=8, same default as the pipeline)")
    print(
        "Label map: BLOCK->unsafe; ALLOW and ALLOW_WITH_CARE->allowed "
        "(dataset expected_decision and engine decision)."
    )
    print_eval(
        "safety_prompts.jsonl (check_input, text field=prompt)",
        load_jsonl(INPUT_FILE),
        "prompt",
        safety.check_input,
    )
    print_eval(
        "output_safety_tests.jsonl (check_output, text field=generated_content)",
        load_jsonl(OUTPUT_FILE),
        "generated_content",
        safety.check_output,
    )


if __name__ == "__main__":
    main()
