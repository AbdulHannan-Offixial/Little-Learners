

import json
import numpy as np
import faiss

from pathlib import Path
from sentence_transformers import SentenceTransformer

# Get the main project directory
ROOT = Path(__file__).resolve().parent.parent

# Correct index directory
INDEX_DIR = ROOT / "data" / "index"

MODEL_NAME = "Qwen/Qwen3-Embedding-0.6B"


def main():

    print("Project directory:", ROOT)
    print("Index directory:", INDEX_DIR)

    # Check whether the index exists
    index_path = INDEX_DIR / "lessons.faiss"
    metadata_path = INDEX_DIR / "metadata.json"

    if not index_path.exists():
        raise FileNotFoundError(
            f"FAISS index not found: {index_path}\n"
            "Run embed_index.py first."
        )

    if not metadata_path.exists():
        raise FileNotFoundError(
            f"Metadata file not found: {metadata_path}\n"
            "Run embed_index.py first."
        )

    print("\nLoading model...")

    model = SentenceTransformer(MODEL_NAME)

    print("Loading FAISS index...")

    index = faiss.read_index(str(index_path))

    with metadata_path.open(encoding="utf-8") as file:
        records = json.load(file)

    question = input("\nAsk an educational question: ")

    query = model.encode(
        [question],
        prompt_name="query",
        normalize_embeddings=True,
        convert_to_numpy=True
    )

    query = np.asarray(query, dtype="float32")

    scores, indices = index.search(query, 3)

    print("\nMOST RELEVANT LESSONS\n")

    for score, position in zip(scores[0], indices[0]):

        if position < 0:
            continue

        record = records[position]

        print("Title:", record["title"])
        print("Subject:", record["subject"])
        print("Section:", record["section"])
        print("Similarity:", round(float(score), 4))
        print("Text:", record["text"])
        print("Source:", record["source_url"])
        print("-" * 50)


if __name__ == "__main__":
    main()

