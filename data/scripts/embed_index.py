
import json
import numpy as np
import faiss

from pathlib import Path
from sentence_transformers import SentenceTransformer

ROOT = Path(__file__).resolve().parent.parent

CHUNKS = ROOT / "data" / "processed" / "chunks.jsonl"

INDEX_DIR = ROOT / "data" / "index"

INDEX_DIR.mkdir(parents=True, exist_ok=True)

MODEL_NAME = "Qwen/Qwen3-Embedding-0.6B"


def load_chunks():

    records = []

    with CHUNKS.open(encoding="utf-8") as file:

        for line in file:

            if line.strip():
                records.append(json.loads(line))

    return records


def main():

    print("Loading chunks...")

    records = load_chunks()

    if not records:
        raise ValueError("No chunks found.")

    texts = [record["text"] for record in records]

    print("Number of chunks:", len(texts))

    print("Loading Qwen embedding model...")

    model = SentenceTransformer(MODEL_NAME)

    print("Generating embeddings...")

    embeddings = model.encode(
        texts,
        batch_size=4,
        show_progress_bar=True,
        normalize_embeddings=True,
        convert_to_numpy=True
    )

    embeddings = np.asarray(
        embeddings,
        dtype="float32"
    )

    print("Creating FAISS index...")

    dimension = embeddings.shape[1]

    index = faiss.IndexFlatIP(dimension)

    index.add(embeddings)

    faiss.write_index(
        index,
        str(INDEX_DIR / "lessons.faiss")
    )

    np.save(
        INDEX_DIR / "embeddings.npy",
        embeddings
    )

    with (INDEX_DIR / "metadata.json").open(
        "w", encoding="utf-8"
    ) as file:

        json.dump(
            records,
            file,
            ensure_ascii=False,
            indent=2
        )

    print("\nINDEX CREATED SUCCESSFULLY")

    print("Vectors:", index.ntotal)

    print("Dimension:", dimension)

    print("Saved to:", INDEX_DIR)


if __name__ == "__main__":
    main()
