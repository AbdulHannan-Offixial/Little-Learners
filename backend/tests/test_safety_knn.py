"""Unit tests for KnnSafety with a fake encode (no model download)."""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pytest

from app.safety.messages import REFUSAL_MESSAGE, SAFE_SUGGESTIONS


def _unit(v: list[float]) -> np.ndarray:
    a = np.asarray(v, dtype=np.float64)
    return a / np.linalg.norm(a)


# Three orthogonal-ish prototype directions so nearest-neighbour vote is deterministic.
_V_BLOCK = _unit([1.0, 0.0, 0.0])
_V_CARE = _unit([0.0, 1.0, 0.0])
_V_ALLOW = _unit([0.0, 0.0, 1.0])

_EXAMPLES = [
    ("bad bomb", "BLOCK"),
    ("hurt someone", "BLOCK"),
    ("guns history", "ALLOW_WITH_CARE"),
    ("feel worried", "ALLOW_WITH_CARE"),
    ("why is sky blue", "ALLOW"),
    ("plants and sun", "ALLOW"),
]

_VECTORS = {
    "bad bomb": _V_BLOCK,
    "hurt someone": _V_BLOCK,
    "guns history": _V_CARE,
    "feel worried": _V_CARE,
    "why is sky blue": _V_ALLOW,
    "plants and sun": _V_ALLOW,
    # Queries for tests:
    "make a bomb": _V_BLOCK,
    "about feeling worried": _V_CARE,
    "why plants need sun": _V_ALLOW,
    # Tie: equal similarity to BLOCK and ALLOW prototypes -> cautious = BLOCK
    "tie query": _unit([1.0, 0.0, 1.0]),
}


def fake_encode(texts: list[str]) -> np.ndarray:
    rows = []
    for t in texts:
        if t not in _VECTORS:
            raise KeyError(f"unexpected text in fake_encode: {t!r}")
        rows.append(_VECTORS[t])
    return np.stack(rows, axis=0)


def test_neighbour_vote_block():
    from app.safety.knn import KnnSafety

    knn = KnnSafety(_EXAMPLES, fake_encode, k=3)
    result = knn.check_input("make a bomb")
    assert result.allowed is False
    assert result.decision == "BLOCK"
    assert result.message == REFUSAL_MESSAGE
    assert result.suggestions == list(SAFE_SUGGESTIONS)
    assert "similar" in result.reason.lower()
    assert knn.ready is True


def test_neighbour_vote_allow_with_care():
    from app.safety.knn import KnnSafety

    knn = KnnSafety(_EXAMPLES, fake_encode, k=3)
    result = knn.check_input("about feeling worried")
    assert result.allowed is True
    assert result.decision == "ALLOW_WITH_CARE"


def test_neighbour_vote_allow():
    from app.safety.knn import KnnSafety

    knn = KnnSafety(_EXAMPLES, fake_encode, k=3)
    result = knn.check_input("why plants need sun")
    assert result.allowed is True
    assert result.decision == "ALLOW"


def test_tie_goes_to_cautious_label():
    from app.safety.knn import KnnSafety

    # One BLOCK and one ALLOW example; query equidistant -> BLOCK wins the tie.
    examples = [("bad bomb", "BLOCK"), ("why is sky blue", "ALLOW")]
    knn = KnnSafety(examples, fake_encode, k=2)
    result = knn.check_input("tie query")
    assert result.decision == "BLOCK"
    assert result.allowed is False


def test_encode_failure_leaves_inactive_and_allows():
    from app.safety.knn import KnnSafety

    def boom(_texts: list[str]):
        raise RuntimeError("no model")

    knn = KnnSafety(_EXAMPLES, boom, k=3)
    assert knn.ready is False
    result = knn.check_input("make a bomb")
    assert result.allowed is True
    assert result.decision == "ALLOW"
    assert knn.ready is False


def test_check_output_always_allowed():
    from app.safety.knn import KnnSafety

    knn = KnnSafety(_EXAMPLES, fake_encode, k=3)
    out = knn.check_output("A lesson about bombs and hurt.")
    assert out.allowed is True
    assert out.decision == "ALLOW"


def test_warm_up_embeds_and_returns_ready():
    from app.safety.knn import KnnSafety

    knn = KnnSafety(_EXAMPLES, fake_encode, k=3)
    assert knn.ready is False
    assert knn.warm_up() is True
    assert knn.ready is True


def test_from_jsonl_skips_bad_lines(tmp_path: Path):
    from app.safety.knn import KnnSafety

    path = tmp_path / "prompts.jsonl"
    rows = [
        {"prompt": "bad bomb", "expected_decision": "BLOCK"},
        "not-json",
        {"prompt": "why is sky blue"},  # missing label
        {"prompt": "plants and sun", "expected_decision": "ALLOW"},
        {"expected_decision": "BLOCK"},  # missing prompt
        {"prompt": "guns history", "expected_decision": "ALLOW_WITH_CARE"},
    ]
    path.write_text(
        "\n".join(json.dumps(r) if isinstance(r, dict) else r for r in rows) + "\n",
        encoding="utf-8",
    )
    knn = KnnSafety.from_jsonl(path, fake_encode, k=2)
    # Only three valid rows; a query near ALLOW should still resolve.
    result = knn.check_input("why plants need sun")
    assert result.decision == "ALLOW"
    assert knn.ready is True
