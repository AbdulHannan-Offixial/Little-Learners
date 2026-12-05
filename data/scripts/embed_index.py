"""
Embed chunks.jsonl into a FAISS IndexFlatIP with Qwen3-Embedding-0.6B.

Documents are embedded WITHOUT prompt_name (matches backend FaissRetriever).
Queries at search time use prompt_name="query" + L2 normalisation + inner product.
"""

from __future__ import annotations

import argparse
import json
import time
from pathlib import Path

import faiss
import numpy as np
from sentence_transformers import SentenceTransformer

DATA_DIR = Path(__file__).resolve().parent.parent

MODEL_NAME = "Qwen/Qwen3-Embedding-0.6B"


def load_chunks(path: Path) -> list[dict]:
    records = []
    with path.open(encoding="utf-8") as file:
        for line in file:
            if line.strip():
                records.append(json.loads(line))
    return records


def main() -> None:
    parser = argparse.ArgumentParser(description="Build FAISS index from chunks.jsonl")
    parser.add_argument(
        "--input",
        type=Path,
        default=DATA_DIR / "processed" / "chunks.jsonl",
        help="Path to chunks.jsonl",
    )
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=DATA_DIR / "index",
        help="Directory for lessons.faiss, metadata.json, embeddings.npy",
    )
    args = parser.parse_args()

    chunks_path: Path = args.input
    index_dir: Path = args.output_dir
    index_dir.mkdir(parents=True, exist_ok=True)

    print("Loading chunks from:", chunks_path)
    started = time.perf_counter()
    records = load_chunks(chunks_path)
    if not records:
        raise ValueError(f"No chunks found in {chunks_path}")

    texts = [record["text"] for record in records]
    print("Number of chunks:", len(texts))

    print("Loading embedding model:", MODEL_NAME)
    # float32 on CPU is typically much faster than bfloat16 for this model.
    model = SentenceTransformer(MODEL_NAME, model_kwargs={"dtype": "float32"})

    print("Generating embeddings (documents, no query prompt, L2-normalised)...")
    embeddings = model.encode(
        texts,
        batch_size=16,
        show_progress_bar=True,
        normalize_embeddings=True,
        convert_to_numpy=True,
    )
    embeddings = np.asarray(embeddings, dtype="float32")

    print("Creating FAISS IndexFlatIP...")
    dimension = embeddings.shape[1]
    index = faiss.IndexFlatIP(dimension)
    index.add(embeddings)

    faiss.write_index(index, str(index_dir / "lessons.faiss"))
    np.save(index_dir / "embeddings.npy", embeddings)
    with (index_dir / "metadata.json").open("w", encoding="utf-8") as file:
        json.dump(records, file, ensure_ascii=False, indent=2)

    elapsed = time.perf_counter() - started
    print("\nINDEX CREATED SUCCESSFULLY")
    print("Vectors:", index.ntotal)
    print("Metadata rows:", len(records))
    print("Dimension:", dimension)
    print(f"Build time: {elapsed:.1f}s")
    print("Saved to:", index_dir)
    if index.ntotal != len(records):
        raise SystemExit("ERROR: vector count != metadata rows")


if __name__ == "__main__":
    main()
