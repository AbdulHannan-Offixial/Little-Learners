"""
Builds the objects the pipeline needs (safety, retriever, LLM, cache) from the settings.
Passing them in (instead of creating them inside the pipeline) is what lets tests swap in fakes.
"""
import logging
from dataclasses import dataclass

from app.cache.lesson_cache import LessonCache
from app.config import SUBJECT_TO_DATA, Settings
from app.interfaces import Retriever, SafetyChecker
from app.llm.base import LLMClient
from app.llm.factory import make_llm
from app.verification.claim_check import ClaimChecker, LexicalClaimChecker, StubClaimChecker

logger = logging.getLogger("lessons.deps")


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
        from app.safety.composite import CompositeSafety
        from app.safety.short_topics import ShortTopicSafety

        # Always pair rules with short-topic checks (k-NN skips <4-word queries).
        safety: SafetyChecker = CompositeSafety(RuleBasedSafety(), ShortTopicSafety())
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

    # Optional third input-safety layer: k-NN over labelled prompts (needs real FAISS embedder).
    if (
        settings.safety_mode == "real"
        and settings.retriever_mode == "real"
        and settings.safety_knn_enabled
    ):
        examples_path = settings.safety_examples_path
        if examples_path.is_file():
            from app.safety.composite import CompositeSafety
            from app.safety.knn import KnnSafety

            knn = KnnSafety.from_files(
                examples_path,
                settings.safety_questions_dir,
                encode=retriever.embed_documents,
                k=settings.safety_knn_k,
                floor=settings.safety_knn_floor,
                min_words=settings.safety_knn_min_words,
                cache_path=settings.safety_cache_dir / "safety_examples.npz",
                cache_tag=settings.embedding_model,
            )
            safety = CompositeSafety(safety, knn)
        else:
            logger.warning(
                "safety_knn_enabled but examples file missing at %s; using rules+short alone",
                examples_path,
            )

    if settings.llm_mode == "retrieval":
        llm: LLMClient = _RetrievalModeLLM()
    elif settings.llm_mode in ("mock", "vllm"):
        llm = make_llm(settings)
    else:
        raise ValueError(
            f"Unknown LLM_MODE '{settings.llm_mode}'. Use 'mock', 'vllm' or 'retrieval'."
        )

    if settings.claim_checker_mode == "stub":
        claim_checker: ClaimChecker = StubClaimChecker()
    elif settings.claim_checker_mode == "lexical":
        claim_checker = LexicalClaimChecker(min_support=settings.claim_min_support)
    else:
        raise ValueError(
            f"Unknown CLAIM_CHECKER_MODE '{settings.claim_checker_mode}'. Use 'stub' or 'lexical'."
        )

    return PipelineDeps(
        settings=settings,
        safety=safety,
        retriever=retriever,
        llm=llm,
        claim_checker=claim_checker,
        cache=LessonCache(settings.cache_max_items) if settings.cache_enabled else None,
    )
