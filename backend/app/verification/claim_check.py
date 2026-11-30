"""
Claim check: do the facts in the lesson agree with the retrieved reference text?

Only the INTERFACE and a stub exist for now. A real checker needs the GPU model and plugs in later
without any change to the pipeline.
  status "pass"       every checked claim is supported
  status "fail"       a claim contradicts the sources (the pipeline will not return this lesson)
  status "unverified" nothing could be checked
"""
from dataclasses import dataclass, field
from typing import Literal, Protocol

from app.interfaces import Chunk
from app.schemas.lesson import Lesson


@dataclass
class ClaimReport:
    status: Literal["unverified", "pass", "fail"]
    notes: list[str] = field(default_factory=list)


class ClaimChecker(Protocol):
    def check(self, lesson: Lesson, chunks: list[Chunk]) -> ClaimReport: ...


class StubClaimChecker:
    def check(self, lesson: Lesson, chunks: list[Chunk]) -> ClaimReport:
        return ClaimReport(status="unverified", notes=["claim checking not implemented"])
