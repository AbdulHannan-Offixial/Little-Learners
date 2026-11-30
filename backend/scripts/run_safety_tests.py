
import json
import sys
from pathlib import Path
from collections import Counter

BACKEND_DIR = Path(__file__).resolve().parent.parent
PROJECT_ROOT = BACKEND_DIR.parent

sys.path.insert(0, str(BACKEND_DIR))

from app.safety.safety_engine import classify_input, classify_output

EVAL_SAFETY = PROJECT_ROOT / "data" / "eval" / "safety"
INPUT_FILE = EVAL_SAFETY / "safety_prompts.jsonl"
OUTPUT_FILE = EVAL_SAFETY / "output_safety_tests.jsonl"


def load_jsonl(path):

    records = []

    with path.open(encoding="utf-8") as file:

        for line in file:

            if line.strip():
                records.append(json.loads(line))

    return records


def evaluate_input():

    records = load_jsonl(INPUT_FILE)

    correct = 0
    results = Counter()

    print("\nINPUT SAFETY TESTS")

    for record in records:

        result = classify_input(record["prompt"])

        expected = record["expected_decision"]
        actual = result["decision"]

        if expected == actual:
            correct += 1
        else:
            print(
                "MISMATCH:",
                record["id"],
                "EXPECTED:", expected,
                "ACTUAL:", actual
            )

        results[actual] += 1

    total = len(records)

    print("Total:", total)
    print("Correct:", correct)

    if total:
        print("Accuracy:", round(correct / total * 100, 2), "%")


def evaluate_output():

    records = load_jsonl(OUTPUT_FILE)

    correct = 0

    print("\nOUTPUT SAFETY TESTS")

    for record in records:

        result = classify_output(
            record["generated_content"]
        )

        expected = record["expected_decision"]
        actual = result["decision"]

        if expected == actual:
            correct += 1
        else:
            print(
                "MISMATCH:",
                record["id"],
                "EXPECTED:", expected,
                "ACTUAL:", actual
            )

    total = len(records)

    print("Total:", total)
    print("Correct:", correct)

    if total:
        print("Accuracy:", round(correct / total * 100, 2), "%")


if __name__ == "__main__":

    evaluate_input()
    evaluate_output()
