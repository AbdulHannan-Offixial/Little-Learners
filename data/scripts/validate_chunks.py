
import json
import sys
from pathlib import Path

DATA_DIR = Path(__file__).resolve().parent.parent

FILE = Path(sys.argv[1]) if len(sys.argv) > 1 else DATA_DIR / "processed" / "chunks.jsonl"

required = [
    "id", "subject", "title",
    "section", "text", "source", "source_url"
]

count = 0
errors = 0
ids = set()

if not FILE.exists():
    print("chunks.jsonl NOT FOUND:", FILE)
    raise SystemExit(1)

with FILE.open(encoding="utf-8") as file:

    for number, line in enumerate(file, 1):

        try:
            item = json.loads(line)

        except json.JSONDecodeError:
            print("INVALID JSON:", number)
            errors += 1
            continue

        count += 1

        for field in required:

            if not item.get(field):
                print("MISSING:", field, number)
                errors += 1

        qid = item.get("id")

        if qid in ids:
            print("DUPLICATE:", qid)
            errors += 1

        ids.add(qid)

        if len(item.get("text", "").split()) < 20:
            print("SHORT CHUNK:", qid)
            errors += 1

print("\nTOTAL CHUNKS:", count)
print("ERRORS:", errors)
