"""Unit tests for CompositeSafety."""
from __future__ import annotations

import pytest

from app.interfaces import SafetyResult
from app.safety.messages import REFUSAL_MESSAGE, SAFE_SUGGESTIONS


class FixedSafety:
    def __init__(self, decision: str) -> None:
        self.decision = decision

    def check_input(self, text: str, age: int = 8) -> SafetyResult:
        if self.decision == "BLOCK":
            return SafetyResult(
                allowed=False,
                decision="BLOCK",
                reason="fixed-block",
                message=REFUSAL_MESSAGE,
                suggestions=list(SAFE_SUGGESTIONS),
            )
        if self.decision == "ALLOW_WITH_CARE":
            return SafetyResult(allowed=True, decision="ALLOW_WITH_CARE", reason="fixed-care")
        return SafetyResult(allowed=True, decision="ALLOW", reason="fixed-allow")

    def check_output(self, text: str, age: int = 8) -> SafetyResult:
        return SafetyResult(allowed=True, decision="ALLOW", reason="primary-out")


class RaisingSafety:
    def check_input(self, text: str, age: int = 8) -> SafetyResult:
        raise RuntimeError("secondary failed")

    def check_output(self, text: str, age: int = 8) -> SafetyResult:
        raise RuntimeError("should not be called")


@pytest.mark.parametrize(
    ("primary", "secondary", "expected"),
    [
        ("ALLOW", "ALLOW", "ALLOW"),
        ("ALLOW", "ALLOW_WITH_CARE", "ALLOW_WITH_CARE"),
        ("ALLOW", "BLOCK", "BLOCK"),
        ("ALLOW_WITH_CARE", "ALLOW", "ALLOW_WITH_CARE"),
        ("ALLOW_WITH_CARE", "ALLOW_WITH_CARE", "ALLOW_WITH_CARE"),
        ("ALLOW_WITH_CARE", "BLOCK", "BLOCK"),
        ("BLOCK", "ALLOW", "BLOCK"),
        ("BLOCK", "ALLOW_WITH_CARE", "BLOCK"),
        ("BLOCK", "BLOCK", "BLOCK"),
    ],
)
def test_composite_returns_stricter_for_all_combinations(primary, secondary, expected):
    from app.safety.composite import CompositeSafety

    prim = FixedSafety(primary)
    sec = FixedSafety(secondary)
    result = CompositeSafety(prim, sec).check_input("topic")
    assert result.decision == expected
    if primary == secondary:
        # Same decision: return the primary's result object fields.
        assert result.reason.startswith("fixed-")
        if expected == "BLOCK":
            assert result.reason == "fixed-block"
        elif expected == "ALLOW_WITH_CARE":
            assert result.reason == "fixed-care"
        else:
            assert result.reason == "fixed-allow"


def test_composite_survives_secondary_that_raises():
    from app.safety.composite import CompositeSafety

    prim = FixedSafety("ALLOW")
    result = CompositeSafety(prim, RaisingSafety()).check_input("topic")
    assert result.allowed is True
    assert result.decision == "ALLOW"
    assert result.reason == "fixed-allow"


def test_composite_check_output_uses_primary_only():
    from app.safety.composite import CompositeSafety

    prim = FixedSafety("ALLOW")
    # Secondary would raise if check_output were delegated.
    out = CompositeSafety(prim, RaisingSafety()).check_output("lesson text")
    assert out.allowed is True
    assert out.decision == "ALLOW"
    assert out.reason == "primary-out"
