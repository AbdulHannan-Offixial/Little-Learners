"""The one interface every language-model client implements."""
from typing import Protocol


class LLMError(Exception):
    """The language model could not be reached or answered badly (not a bad lesson)."""


class LLMClient(Protocol):
    def generate(self, system: str, user: str) -> str:
        """Return the model's RAW text answer. Parsing and checking happen elsewhere."""
