"""
MockLLM: a fake language model for development and tests.

It returns one of the hand-written sample lessons in shared/samples/. It does NOT read the
real topic, so it is for testing the plumbing only, never for judging lesson quality.
"""
import json
import re
from pathlib import Path

from app.llm.base import LLMError

# Deliberately broken JSON, used to test the retry loop.
BROKEN_ANSWER = 'Sure! Here is your lesson: {"title": "Oops"'


class MockLLM:
    def __init__(self, samples_dir: Path, fail_first: int = 0) -> None:
        files = sorted(Path(samples_dir).glob("*.json"))
        self._samples = [json.loads(f.read_text(encoding="utf-8")) for f in files]
        if not self._samples:
            raise LLMError(f"No sample lessons found in {samples_dir}")
        self.fail_first = fail_first
        self.calls = 0  # how many times generate() was called (handy in tests)

    def generate(self, system: str, user: str) -> str:
        self.calls += 1
        if self.calls <= self.fail_first:
            return BROKEN_ANSWER
        return json.dumps(self._pick(user))

    def _pick(self, user: str) -> dict:
        text = user.lower()

        # 1) the sample whose title shares the most words (longer than 3 letters) with the request
        best, best_score = None, 0
        for sample in self._samples:
            words = [w for w in re.findall(r"[a-z]+", sample["title"].lower()) if len(w) > 3]
            score = sum(1 for w in words if w in text)
            if score > best_score:
                best, best_score = sample, score
        if best is not None:
            return best

        # 2) otherwise the first sample of the requested subject
        match = re.search(r"^subject:\s*(\w+)", user, flags=re.IGNORECASE | re.MULTILINE)
        if match:
            for sample in self._samples:
                if sample["subject"].lower() == match.group(1).lower():
                    return sample

        # 3) otherwise the first sample
        return self._samples[0]
