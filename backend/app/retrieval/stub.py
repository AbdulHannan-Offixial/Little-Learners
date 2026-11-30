"""A fake retriever for development and tests: returns canned passages about the topic."""
from app.interfaces import Chunk


class StubRetriever:
    ready = True

    def retrieve(self, topic: str, subject: str | None = None, k: int = 4) -> list[Chunk]:
        t = topic.strip() or "this topic"
        chunks = [
            Chunk(
                text=f"{t.capitalize()} is something children can learn about. People have studied it for a long time.",
                source="Stub: sample",
                url="",
                score=1.0,
            ),
            Chunk(
                text=f"Learning about {t} helps us understand the world around us.",
                source="Stub: sample",
                url="",
                score=0.9,
            ),
        ]
        return chunks[:k]
