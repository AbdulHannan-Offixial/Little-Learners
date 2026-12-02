"""
Adapter: makes Obaidullah's rule-based engine (safety_engine.py) look like a SafetyChecker.

We only WRAP his functions; we do not change his logic. His engine returns
{"decision": "ALLOW" | "ALLOW_WITH_CARE" | "BLOCK", "reason": str}.

Known limitation: the engine matches substrings and has few phrases. Measure it with
scripts/run_safety_tests.py. Improving it is Obaidullah's job.
"""
from app.interfaces import SafetyResult
from app.safety.messages import REFUSAL_MESSAGE, SAFE_SUGGESTIONS
from app.safety.safety_engine import classify_input, classify_output

__all__ = ["REFUSAL_MESSAGE", "SAFE_SUGGESTIONS", "RuleBasedSafety"]


class RuleBasedSafety:
    def check_input(self, text: str, age: int = 8) -> SafetyResult:
        # TODO: use age (age_appropriate_words.json) once the engine supports it.
        if not text or not text.strip():
            return SafetyResult(allowed=True, decision="ALLOW")
        result = classify_input(text)
        decision = result.get("decision", "ALLOW")
        reason = result.get("reason", "")
        if decision == "BLOCK":
            return SafetyResult(
                allowed=False,
                decision="BLOCK",
                reason=reason,
                message=REFUSAL_MESSAGE,
                suggestions=list(SAFE_SUGGESTIONS),
            )
        if decision == "ALLOW_WITH_CARE":
            return SafetyResult(allowed=True, decision="ALLOW_WITH_CARE", reason=reason)
        return SafetyResult(allowed=True, decision="ALLOW", reason=reason)

    def check_output(self, text: str, age: int = 8) -> SafetyResult:
        if not text or not text.strip():
            return SafetyResult(allowed=True, decision="ALLOW")
        result = classify_output(text)
        if result.get("decision") == "BLOCK":
            return SafetyResult(
                allowed=False,
                decision="BLOCK",
                reason=result.get("reason", ""),
                message=REFUSAL_MESSAGE,
                suggestions=list(SAFE_SUGGESTIONS),
            )
        return SafetyResult(allowed=True, decision="ALLOW", reason=result.get("reason", ""))
