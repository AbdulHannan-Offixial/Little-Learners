
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

PROCESSED = ROOT / "data" / "processed"

OUTPUT = PROCESSED / "chunks.jsonl"

CHUNK_SIZE = 200
OVERLAP = 30


def make_chunks(text):

    words = text.split()

    chunks = []

    step = CHUNK_SIZE - OVERLAP

    for start in range(0, len(words), step):

        part = words[start:start + CHUNK_SIZE]

        if len(part) < 20:
            continue

        chunks.append(" ".join(part))

        if start + CHUNK_SIZE >= len(words):
            break

    return chunks


def main():

    files = [
        path for path in PROCESSED.glob("*.json")
        if path.name != "chunks.jsonl"
    ]

    total = 0

    with OUTPUT.open(
        "w", encoding="utf-8"
    ) as output:

        for path in files:

            record = json.loads(
                path.read_text(encoding="utf-8")
            )

            for section in record["sections"]:

                pieces = make_chunks(
                    section["text"]
                )

                for piece in pieces:

                    chunk = {
                        "id": f"CHUNK_{total + 1:05d}",
                        "subject": record["subject"],
                        "title": record["title"],
                        "section": section["heading"],
                        "text": piece,
                        "source": record["source"],
                        "source_url": record["source_url"]
                    }

                    output.write(
                        json.dumps(
                            chunk,
                            ensure_ascii=False
                        ) + "\n"
                    )

                    total += 1

    print("CHUNKS CREATED:", total)
    print("SAVED TO:", OUTPUT)


if __name__ == "__main__":
    main()
