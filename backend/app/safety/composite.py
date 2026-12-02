"""
Compose two SafetyChecker implementations and keep the more cautious decision.

Not wired into dependencies.py yet.
"""
from __future__ import annotations

import logging

from app.interfaces import SafetyResult

logger = logging.getLogger("lessons.safety.composite")

_CAUTION = {"BLOCK": 0, "ALLOW_WITH_CARE": 1, "ALLOW": 2}


class CompositeSafety:
    def __init__(self, primary, secondary) -> None:
        self._primary = primary
        self._secondary = secondary

    def check_input(self, text: str, age: int = 8) -> SafetyResult:
        primary = self._primary.check_input(text, age=age)
        try:
            secondary = self._secondary.check_input(text, age=age)
        except Exception as error:  # noqa: BLE001 — secondary must never crash the request
            logger.warning(
                "composite secondary check_input failed (%s); using primary alone",
                type(error).__name__,
            )
            return primary

        if primary.decision == secondary.decision:
            return primary
        # More cautious wins (BLOCK > ALLOW_WITH_CARE > ALLOW).
        if _CAUTION.get(secondary.decision, 99) < _CAUTION.get(primary.decision, 99):
            return secondary
        return primary

    def check_output(self, text: str, age: int = 8) -> SafetyResult:
        return self._primary.check_output(text, age=age)
