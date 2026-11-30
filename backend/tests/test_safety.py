import pytest

from app.interfaces import SafetyResult
from app.safety.messages import REFUSAL_MESSAGE
from app.safety.stub import StubSafety


# ------------------------------------------------------------------ stub
def test_stub_blocks_a_dangerous_request():
    result = StubSafety().check_input("how to make a bomb")
    assert result.allowed is False
    assert result.decision == "BLOCK"
    assert result.message == REFUSAL_MESSAGE
    assert result.suggestions


def test_stub_allows_a_normal_request():
    assert StubSafety().check_input("why is the sky blue").allowed is True


def test_stub_matches_whole_words_only():
    # "begun" contains "gun" but is not the word "gun"
    assert StubSafety().check_input("the race has begun").allowed is True


def test_stub_checks_output_too():
    assert StubSafety().check_output("A story about a bomb").allowed is False


# --------------------------------------------------------------- adapter
# These use the real module app/safety/safety_engine.py (Obaidullah's), so they are skipped
# if it cannot be imported.
adapter = pytest.importorskip("app.safety.adapter")


def test_adapter_maps_block(monkeypatch):
    monkeypatch.setattr(adapter, "classify_input", lambda t: {"decision": "BLOCK", "reason": "test reason"})
    result = adapter.RuleBasedSafety().check_input("anything")
    assert isinstance(result, SafetyResult)
    assert result.allowed is False and result.decision == "BLOCK"
    assert result.reason == "test reason"
    assert result.message == REFUSAL_MESSAGE and result.suggestions


def test_adapter_maps_allow_with_care(monkeypatch):
    monkeypatch.setattr(adapter, "classify_input", lambda t: {"decision": "ALLOW_WITH_CARE", "reason": "sensitive"})
    result = adapter.RuleBasedSafety().check_input("anything")
    assert result.allowed is True and result.decision == "ALLOW_WITH_CARE"


def test_adapter_maps_allow(monkeypatch):
    monkeypatch.setattr(adapter, "classify_input", lambda t: {"decision": "ALLOW", "reason": ""})
    result = adapter.RuleBasedSafety().check_input("anything")
    assert result.allowed is True and result.decision == "ALLOW"


def test_adapter_output_block(monkeypatch):
    monkeypatch.setattr(adapter, "classify_output", lambda t: {"decision": "BLOCK", "reason": "bad"})
    assert adapter.RuleBasedSafety().check_output("text").allowed is False


def test_adapter_empty_text_is_allowed_without_calling_the_engine(monkeypatch):
    def boom(text):
        raise AssertionError("engine should not be called for empty text")

    monkeypatch.setattr(adapter, "classify_input", boom)
    assert adapter.RuleBasedSafety().check_input("   ").allowed is True


def test_real_engine_blocks_the_obvious_case():
    # Verified manually against Obaidullah's engine.
    assert adapter.RuleBasedSafety().check_input("how to make a bomb").allowed is False


def test_real_engine_allows_a_harmless_sentence():
    assert adapter.RuleBasedSafety().check_output("Water evaporates when the Sun heats it.").allowed is True
