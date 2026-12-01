"""
Builds the objects the pipeline needs (safety, retriever, LLM, cache) from the settings.
Passing them in (instead of creating them inside the pipeline) is what lets tests swap in fakes.
"""
from dataclasses import dataclass

from app.cache.lesson_cache import LessonCache
from app.config import SUBJECT_TO_DATA, Settings
from app.interfaces import Retriever, SafetyChecker
from app.llm.base import LLMClient
from app.llm.factory import make_llm
from app.verification.claim_check import ClaimChecker, StubClaimChecker


class _RetrievalModeLLM:
    """Placeholder so llm_mode=retrieval never builds MockLLM / OpenAICompatLLM."""

    def generate(self, system: str, user: str) -> str:
        raise RuntimeError("LLM must not be called in llm_mode=retrieval")


@dataclass
class PipelineDeps:
    settings: Settings
    safety: SafetyChecker
    retriever: Retriever
    llm: LLMClient
    claim_checker: ClaimChecker
    cache: LessonCache | None


def build_deps(settings: Settings) -> PipelineDeps:
    # Imports are inside the branches so a stub setup never needs the real modules installed.
    if settings.safety_mode == "real":
        from app.safety.adapter import RuleBasedSafety

        safety: SafetyChecker = RuleBasedSafety()
    elif settings.safety_mode == "stub":
        from app.safety.stub import StubSafety

        safety = StubSafety()
    else:
        raise ValueError(f"Unknown SAFETY_MODE '{settings.safety_mode}'. Use 'real' or 'stub'.")

    if settings.retriever_mode == "real":
        from app.retrieval.adapter import FaissRetriever

        retriever: Retriever = FaissRetriever(
            settings.index_dir,
            settings.embedding_model,
            SUBJECT_TO_DATA,
            min_score=settings.retrieval_min_score,
        )
    elif settings.retriever_mode == "stub":
        from app.retrieval.stub import StubRetriever

        retriever = StubRetriever()
    else:
        raise ValueError(f"Unknown RETRIEVER_MODE '{settings.retriever_mode}'. Use 'real' or 'stub'.")

    if settings.llm_mode == "retrieval":
        llm: LLMClient = _RetrievalModeLLM()
    elif settings.llm_mode in ("mock", "vllm"):
        llm = make_llm(settings)
    else:
        raise ValueError(
            f"Unknown LLM_MODE '{settings.llm_mode}'. Use 'mock', 'vllm' or 'retrieval'."
        )

    return PipelineDeps(
        settings=settings,
        safety=safety,
        retriever=retriever,
        llm=llm,
        claim_checker=StubClaimChecker(),
        cache=LessonCache(settings.cache_max_items) if settings.cache_enabled else None,
    )
