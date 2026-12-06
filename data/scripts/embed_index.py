"""
Embed chunks.jsonl into a FAISS IndexFlatIP with Qwen3-Embedding-0.6B.

Documents are embedded WITHOUT prompt_name (matches backend FaissRetriever).
Queries at search time use prompt_name="query" + L2 normalisation + inner product.

Incremental: reuses vectors for unchanged chunk text via a SHA-256 keyed cache
(embedding_text_cache.npz next to the index; gitignored). Only new/changed
texts are sent through the model.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import time
from pathlib import Path

import faiss
import numpy as np
from sentence_transformers import SentenceTransformer

DATA_DIR = Path(__file__).resolve().parent.parent

MODEL_NAME = "Qwen/Qwen3-Embedding-0.6B"
CACHE_NAME = "embedding_text_cache.npz"


def load_chunks(path: Path) -> list[dict]:
    records = []
    with path.open(encoding="utf-8") as file:
        for line in file:
            if line.strip():
                records.append(json.loads(line))
    return records


def text_hash(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def load_cache(cache_path: Path) -> dict[str, np.ndarray]:
    """Map text SHA-256 hex -> float32 embedding vector."""
    if not cache_path.is_file():
        return {}
    data = np.load(cache_path, allow_pickle=False)
    hashes = data["hashes"]  # array of unicode/bytes strings
    vectors = data["vectors"]  # (n, dim) float32
    out: dict[str, np.ndarray] = {}
    for i, h in enumerate(hashes):
        key = h.decode("ascii") if isinstance(h, (bytes, np.bytes_)) else str(h)
        out[key] = np.asarray(vectors[i], dtype="float32")
    return out


def save_cache(cache_path: Path, cache: dict[str, np.ndarray]) -> None:
    if not cache:
        return
    keys = sorted(cache.keys())
    vectors = np.stack([cache[k] for k in keys], axis=0).astype("float32")
    hashes = np.array(keys, dtype="U64")
    np.savez_compressed(cache_path, hashes=hashes, vectors=vectors)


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
    parser.add_argument(
        "--no-cache",
        action="store_true",
        help="Ignore the text-hash cache and re-embed everything",
    )
    args = parser.parse_args()

    chunks_path: Path = args.input
    index_dir: Path = args.output_dir
    index_dir.mkdir(parents=True, exist_ok=True)
    cache_path = index_dir / CACHE_NAME

    print("Loading chunks from:", chunks_path)
    started = time.perf_counter()
    records = load_chunks(chunks_path)
    if not records:
        raise ValueError(f"No chunks found in {chunks_path}")

    texts = [record["text"] for record in records]
    hashes = [text_hash(t) for t in texts]
    print("Number of chunks:", len(texts))

    cache: dict[str, np.ndarray] = {} if args.no_cache else load_cache(cache_path)
    # First incremental run: seed cache from an existing embeddings.npy + metadata.
    meta_path = index_dir / "metadata.json"
    emb_path = index_dir / "embeddings.npy"
    if not args.no_cache and not cache and meta_path.is_file() and emb_path.is_file():
        old_records = json.loads(meta_path.read_text(encoding="utf-8"))
        old_emb = np.load(emb_path)
        if len(old_records) == len(old_emb):
            for rec, vec in zip(old_records, old_emb):
                cache[text_hash(rec["text"])] = np.asarray(vec, dtype="float32")
            print(
                f"Seeded cache from existing index: {len(cache)} embeddings "
                f"({emb_path.name} + {meta_path.name})"
            )
        else:
            print(
                f"WARNING: cannot seed cache "
                f"(metadata {len(old_records)} vs embeddings {len(old_emb)})"
            )
    print(f"Cache entries loaded: {len(cache)} from {cache_path.name}")

    reuse_idx: list[int] = []
    new_idx: list[int] = []
    for i, h in enumerate(hashes):
        if h in cache:
            reuse_idx.append(i)
        else:
            new_idx.append(i)

    print(f"Chunks reused (unchanged text): {len(reuse_idx)}")
    print(f"Chunks newly embedded:         {len(new_idx)}")

    dim: int | None = None
    if cache:
        dim = int(next(iter(cache.values())).shape[0])

    if new_idx:
        print("Loading embedding model:", MODEL_NAME)
        # float32 on CPU is typically much faster than bfloat16 for this model.
        model = SentenceTransformer(MODEL_NAME, model_kwargs={"dtype": "float32"})
        new_texts = [texts[i] for i in new_idx]
        print("Generating embeddings (documents, no query prompt, L2-normalised)...")
        new_vecs = model.encode(
            new_texts,
            batch_size=16,
            show_progress_bar=True,
            normalize_embeddings=True,
            convert_to_numpy=True,
        )
        new_vecs = np.asarray(new_vecs, dtype="float32")
        dim = int(new_vecs.shape[1])
        for local, global_i in enumerate(new_idx):
            cache[hashes[global_i]] = new_vecs[local]
    elif dim is None:
        raise SystemExit("No cache and no new chunks — nothing to embed")

    # Assemble embeddings in chunk order; keep only hashes still in use.
    embeddings = np.zeros((len(texts), dim), dtype="float32")
    used_cache: dict[str, np.ndarray] = {}
    for i, h in enumerate(hashes):
        vec = cache[h]
        embeddings[i] = vec
        used_cache[h] = vec

    print("Creating FAISS IndexFlatIP...")
    index = faiss.IndexFlatIP(dim)
    index.add(embeddings)

    faiss.write_index(index, str(index_dir / "lessons.faiss"))
    np.save(index_dir / "embeddings.npy", embeddings)
    save_cache(cache_path, used_cache)
    with (index_dir / "metadata.json").open("w", encoding="utf-8") as file:
        json.dump(records, file, ensure_ascii=False, indent=2)

    elapsed = time.perf_counter() - started
    print("\nINDEX CREATED SUCCESSFULLY")
    print("Chunks reused:", len(reuse_idx))
    print("Chunks newly embedded:", len(new_idx))
    print("Vectors:", index.ntotal)
    print("Metadata rows:", len(records))
    print("Dimension:", dim)
    print(f"Build time: {elapsed:.1f}s")
    print("Saved to:", index_dir)
    print("Text-hash cache:", cache_path)
    if index.ntotal != len(records):
        raise SystemExit("ERROR: vector count != metadata rows")


if __name__ == "__main__":
    main()
