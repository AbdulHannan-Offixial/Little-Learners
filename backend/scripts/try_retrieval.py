"""Try the real retrieval from the command line.  Usage (from backend/):  python scripts/try_retrieval.py "What is a river?" """
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))  # so "import app" works

from app.config import SUBJECT_TO_DATA, get_settings
from app.retrieval.adapter import FaissRetriever

topic = " ".join(sys.argv[1:]) or "What is a river?"
settings = get_settings()
retriever = FaissRetriever(settings.index_dir, settings.embedding_model, SUBJECT_TO_DATA)
chunks = retriever.retrieve(topic, None, 4)

print("retriever ready:", retriever.ready)
for chunk in chunks:
    print(f"\n[{chunk.score:.3f}] {chunk.source}\n{chunk.url}\n{chunk.text[:300]}...")