"""A tiny stand-in safety checker for development and tests (whole-word matching)."""
import re

from app.interfaces import SafetyResult
from app.safety.messages import REFUSAL_MESSAGE, SAFE_SUGGESTIONS

BLOCKED_WORDS = ["kill", "gun", "weapon", "bomb", "sex", "drugs", "suicide"]
_PATTERN = re.compile(r"\b(" + "|".join(BLOCKED_WORDS) + r")\b", re.IGNORECASE)


class StubSafety:
    def _check(self, text: str) -> SafetyResult:
        match = _PATTERN.search(text or "")
        if match:
            return SafetyResult(
                allowed=False,
                decision="BLOCK",
                reason=f"stub: blocked word '{match.group(1).lower()}'",
                message=REFUSAL_MESSAGE,
                suggestions=list(SAFE_SUGGESTIONS),
            )
        return SafetyResult(allowed=True, decision="ALLOW")

    def check_input(self, text: str, age: int = 8) -> SafetyResult:
        return self._check(text)

    def check_output(self, text: str, age: int = 8) -> SafetyResult:
        return self._check(text)
