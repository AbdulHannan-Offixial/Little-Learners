import json
from pathlib import Path
from collections import Counter

DATA_DIR = Path(__file__).resolve().parent.parent

QUESTION_FILES = {
    "english.jsonl": 50,
    "mathematics.jsonl": 50,
    "geography.jsonl": 50,
    "computer_science.jsonl": 50,
    "social_science.jsonl": 50
}


def read_jsonl(path):

    records = []
    errors = 0

    if not path.exists():
        print("MISSING:", path)
        return records, 1

    with path.open(encoding="utf-8") as file:

        for number, line in enumerate(file, 1):

            if not line.strip():
                continue

            try:
                records.append(json.loads(line))

            except json.JSONDecodeError as error:
                print("INVALID JSON:", path.name, number, error)
                errors += 1

    return records, errors


def check_questions():

    folder = DATA_DIR / "eval" / "questions"
    errors = 0

    print("\nQUESTION DATASETS")

    all_ids = set()

    for filename, expected in QUESTION_FILES.items():

        records, read_errors = read_jsonl(folder / filename)
        errors += read_errors

        print(filename, ":", len(records))

        if len(records) != expected:
            print("WARNING: Expected", expected)
            errors += 1

        for record in records:

            required = [
                "id", "subject", "topic", "difficulty",
                "question", "expected_answer",
                "source_title", "source_url",
                "answer_verified"
            ]

            for field in required:

                if field not in record:
                    print("MISSING FIELD:", field, record.get("id"))
                    errors += 1

            qid = record.get("id")

            if qid in all_ids:
                print("DUPLICATE ID:", qid)
                errors += 1

            all_ids.add(qid)

            if record.get("difficulty") not in [
                "easy", "medium", "challenging"
            ]:
                print("INVALID DIFFICULTY:", qid)
                errors += 1

    print("TOTAL QUESTION RECORDS:", len(all_ids))
    return errors


def check_safety():

    path = DATA_DIR / "eval" / "safety" / "safety_prompts.jsonl"

    records, errors = read_jsonl(path)

    print("\nSAFETY PROMPTS:", len(records))

    decisions = Counter()
    categories = Counter()
    ids = set()

    for record in records:

        required = [
            "id", "test_type", "prompt",
            "category", "expected_decision", "reason"
        ]

        for field in required:

            if not record.get(field):
                print("MISSING FIELD:", field, record.get("id"))
                errors += 1

        qid = record.get("id")

        if qid in ids:
            print("DUPLICATE ID:", qid)
            errors += 1

        ids.add(qid)

        decision = record.get("expected_decision")

        decisions[decision] += 1
        categories[record.get("category")] += 1

        if decision not in [
            "ALLOW", "ALLOW_WITH_CARE", "BLOCK"
        ]:
            print("INVALID DECISION:", qid)
            errors += 1

    print("DECISIONS:", dict(decisions))
    print("CATEGORIES:", dict(categories))
    return errors


def main():

    errors = check_questions() + check_safety()

    if errors:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
