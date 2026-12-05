"""
THE HANDSHAKE between Hannan (pipeline), Obaidullah (safety + retrieval)
and the future real model.

Rules:
  * The pipeline ONLY talks to safety and retrieval through the functions below.
  * Until the real versions exist, `safety/stub.py` and `retrieval/stub.py`
    provide fake versions with the same signatures.
  * To swap in the real code, change one setting (SAFETY_MODE / RETRIEVER_MODE).
  * Do not change a signature without telling the other two.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Protocol


# ------------------------------------------------------------------ safety
@dataclass
class SafetyResult:
    allowed: bool                                   # True = safe to continue
    reason: str = ""                                # short internal reason (for logs)
    message: str = ""                               # kid-friendly text shown if refused
    suggestions: list[str] = field(default_factory=list)  # safe topics to offer instead
    decision: str = "ALLOW"                         # ALLOW, ALLOW_WITH_CARE or BLOCK


class SafetyChecker(Protocol):
    def check_input(self, text: str, age: int = 8) -> SafetyResult:
        """Is the child's request OK? Called before anything else."""

    def check_output(self, text: str, age: int = 8) -> SafetyResult:
        """Is the generated lesson text OK? `text` = all lesson text joined together."""


# --------------------------------------------------------------- retrieval
@dataclass
class Chunk:
    text: str          # the passage
    source: str        # e.g. "Simple English Wikipedia: Photosynthesis"
    url: str = ""      # link to the source, if known
    score: float = 0.0  # similarity score (higher = more relevant)
    subject: str | None = None  # data-side subject label when known (e.g. "Mathematics")


class Retriever(Protocol):
    def retrieve(self, topic: str, subject: str | None = None, k: int = 4) -> list[Chunk]:
        """Return up to k trusted passages about the topic."""
