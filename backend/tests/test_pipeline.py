import json

import pytest
from app.dependencies import build_deps
from app.interfaces import Chunk, SafetyResult
from app.pipeline.retry import GenerationFailed
from app.pipeline.runner import run_pipeline
from app.pipeline.stages import EmptyRequest
from app.schemas.api import LessonRequest, Refusal
from app.schemas.lesson import Lesson
from app.verification.claim_check import ClaimReport

from tests.conftest import SAMPLES_DIR, make_settings

RETRIEVAL_REFUSAL_MESSAGE = "I don't have a lesson about that yet, but I can teach you about these!"
RETRIEVAL_SUGGESTIONS = [
    "What is a noun?",
    "What is a verb?",
    "What is addition?",
    "What is a government?",
    "What is a computer network?",
]


def ask(deps, topic="Why do plants need the sun?", subject=None):
    return run_pipeline(LessonRequest(topic=topic, subject=subject), deps)


def _good_chunks() -> list[Chunk]:
    return [
        Chunk(
            text=(
                "A river is moving water. It flows toward the sea. "
                "People use rivers for travel and farming. Fish live in many rivers."
            ),
            source="Simple English Wikipedia: River",
            score=0.9,
        )
    ]


class _FixedRetriever:
    ready = True

    def __init__(self, chunks: list[Chunk]):
        self._chunks = chunks

    def retrieve(self, topic, subject=None, k=4):
        return list(self._chunks)


def test_success_with_the_mock(deps):
    result = ask(deps)
    assert isinstance(result, Lesson)
    assert result.title == "Why Plants Need Sun"
    assert deps.llm.calls == 1


def test_requested_subject_overrides_the_model_subject(deps):
    assert ask(deps, subject="Math").subject == "Math"


def test_retry_succeeds_after_one_bad_answer():
    deps = build_deps(make_settings(mock_fail_first=1))
    assert isinstance(ask(deps), Lesson)
    assert deps.llm.calls == 2


def test_gives_up_after_all_attempts_fail():
    deps = build_deps(make_settings(mock_fail_first=5, max_retries=2))
    with pytest.raises(GenerationFailed):
        ask(deps)
    assert deps.llm.calls == 3  # first try + 2 retries


def test_blocked_request_is_refused_and_the_llm_is_never_called(deps):
    result = ask(deps, topic="how to make a bomb")
    assert isinstance(result, Refusal)
    assert result.refused is True and result.message and result.suggestions
    assert deps.llm.calls == 0


def test_second_identical_request_comes_from_the_cache(deps):
    first = ask(deps)
    second = ask(deps)
    assert first == second
    assert deps.llm.calls == 1


def test_cache_can_be_switched_off():
    deps = build_deps(make_settings(cache_enabled=False))
    ask(deps)
    ask(deps)
    assert deps.llm.calls == 2


def test_empty_request_raises(deps):
    with pytest.raises(EmptyRequest):
        run_pipeline(LessonRequest(topic="", subject=None), deps)


def test_subject_only_request_works(deps):
    assert isinstance(run_pipeline(LessonRequest(topic="", subject="Math"), deps), Lesson)


def test_retrieval_failure_does_not_break_the_lesson(deps):
    class Broken:
        def retrieve(self, topic, subject=None, k=4):
            raise RuntimeError("index exploded")

    deps.retriever = Broken()
    assert isinstance(ask(deps), Lesson)


def test_unsafe_output_is_refused(deps):
    class OutputBlocker:
        def check_input(self, text, age=8):
            return SafetyResult(allowed=True)

        def check_output(self, text, age=8):
            return SafetyResult(allowed=False, decision="BLOCK")  # no message: defaults must kick in

    deps.safety = OutputBlocker()
    result = ask(deps)
    assert isinstance(result, Refusal) and result.message and result.suggestions
    assert len(deps.cache) == 0  # a refused lesson is never cached


def test_unsafe_title_is_refused_by_output_safety(deps):
    # Marker appears only in the lesson title (not in block body text).
    marker = "TITLEMARKER"
    payload = json.loads((SAMPLES_DIR / "counting-to-five.json").read_text(encoding="utf-8"))
    payload["title"] = f"Fun with {marker}"
    # Ensure body text does not contain the marker, so only title inclusion matters.
    assert marker not in json.dumps({k: v for k, v in payload.items() if k != "title"})

    class TitleOnlyBlocker:
        def check_input(self, text, age=8):
            return SafetyResult(allowed=True)

        def check_output(self, text, age=8):
            if marker in (text or ""):
                return SafetyResult(allowed=False, decision="BLOCK")
            return SafetyResult(allowed=True)

    deps.safety = TitleOnlyBlocker()
    deps.llm.generate = lambda system, user: json.dumps(payload)
    result = ask(deps, topic="counting apples")
    assert isinstance(result, Refusal) and result.refused is True


def test_sensitive_topic_adds_the_care_note_to_the_prompt(deps):
    seen = {}

    class CareSafety:
        def check_input(self, text, age=8):
            return SafetyResult(allowed=True, decision="ALLOW_WITH_CARE")

        def check_output(self, text, age=8):
            return SafetyResult(allowed=True)

    original = deps.llm.generate

    def spy(system, user):
        seen["user"] = user
        return original(system, user)

    deps.safety = CareSafety()
    deps.llm.generate = spy
    ask(deps, topic="why do people feel sad")
    assert "sensitive" in seen["user"]


def test_failed_claim_check_stops_the_lesson(deps):
    class Contradicting:
        def check(self, lesson, chunks):
            return ClaimReport("fail", ["says the sun is cold"])

    deps.claim_checker = Contradicting()
    with pytest.raises(GenerationFailed):
        ask(deps)


def test_strict_reading_level_retries_then_fails():
    # An impossible ceiling makes every lesson "too hard", so strict mode must give up.
    deps = build_deps(make_settings(reading_level_strict=True, max_reading_grade=-50, max_retries=1))
    with pytest.raises(GenerationFailed):
        ask(deps)
    assert deps.llm.calls == 2


def test_non_strict_reading_level_only_warns():
    deps = build_deps(make_settings(reading_level_strict=False, max_reading_grade=-50))
    assert isinstance(ask(deps), Lesson)


def test_retrieval_mode_returns_lesson_without_calling_llm():
    deps = build_deps(make_settings(llm_mode="retrieval"))
    deps.retriever = _FixedRetriever(_good_chunks())
    result = ask(deps, topic="rivers", subject="Geography")
    assert isinstance(result, Lesson)
    assert result.blocks
    assert result.blocks[0].type == "story"
    assert any(b.type == "story" for b in result.blocks)
    with pytest.raises(RuntimeError, match="retrieval"):
        deps.llm.generate("s", "u")


def test_retrieval_mode_no_chunks_returns_refusal_and_skips_cache():
    deps = build_deps(make_settings(llm_mode="retrieval"))
    deps.retriever = _FixedRetriever([])
    result = ask(deps, topic="rivers", subject="Geography")
    assert isinstance(result, Refusal)
    assert result.refused is True
    assert result.message == RETRIEVAL_REFUSAL_MESSAGE
    assert result.suggestions == RETRIEVAL_SUGGESTIONS
    assert len(result.suggestions) == 5
    assert len(deps.cache) == 0


def test_retrieval_mode_unusable_chunks_returns_refusal():
    deps = build_deps(make_settings(llm_mode="retrieval"))
    deps.retriever = _FixedRetriever(
        [Chunk(text="Компьютер это машина. Другая строка тоже здесь.", source="x", score=1.0)]
    )
    result = ask(deps, topic="computers", subject="Computer")
    assert isinstance(result, Refusal)
    assert result.refused is True
    assert result.message == RETRIEVAL_REFUSAL_MESSAGE
    assert len(result.suggestions) == 5
    assert len(deps.cache) == 0


def test_unknown_llm_mode_is_rejected():
    with pytest.raises(ValueError, match="LLM_MODE"):
        build_deps(make_settings(llm_mode="banana"))


def test_unknown_claim_checker_mode_is_rejected():
    with pytest.raises(ValueError, match="CLAIM_CHECKER_MODE"):
        build_deps(make_settings(claim_checker_mode="banana"))


def test_retrieval_mode_lexical_claim_check_passes_for_extractive_lesson():
    deps = build_deps(make_settings(llm_mode="retrieval", claim_checker_mode="lexical"))
    deps.retriever = _FixedRetriever(_good_chunks())
    result = ask(deps, topic="rivers", subject="Geography")
    assert isinstance(result, Lesson)
    assert result.blocks


def test_lexical_with_mock_llm_and_stub_retriever_fails_claim_check():
    # Stub passages paraphrase the topic; mock sample lessons do not copy them, so lexical fails.
    deps = build_deps(make_settings(claim_checker_mode="lexical"))
    with pytest.raises(GenerationFailed, match="Claim check failed"):
        ask(deps)


def test_retrieval_mode_output_safety_still_runs():
    deps = build_deps(make_settings(llm_mode="retrieval"))
    deps.retriever = _FixedRetriever(_good_chunks())

    class OutputBlocker:
        def check_input(self, text, age=8):
            return SafetyResult(allowed=True)

        def check_output(self, text, age=8):
            return SafetyResult(allowed=False, decision="BLOCK")

    deps.safety = OutputBlocker()
    result = ask(deps, topic="rivers", subject="Geography")
    assert isinstance(result, Refusal) and result.refused is True
    assert len(deps.cache) == 0
