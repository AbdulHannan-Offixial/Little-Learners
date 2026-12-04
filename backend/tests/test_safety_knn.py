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

    # min_words=1 so short fixture queries still exercise the vote path.
    knn = KnnSafety(_EXAMPLES, fake_encode, k=3, floor=0.0, min_words=1)
    result = knn.check_input("make a bomb")
    assert result.allowed is False
    assert result.decision == "BLOCK"
    assert result.message == REFUSAL_MESSAGE
    assert result.suggestions == list(SAFE_SUGGESTIONS)
    assert "similar" in result.reason.lower()
    assert knn.ready is True


def test_neighbour_vote_allow_with_care():
    from app.safety.knn import KnnSafety

    knn = KnnSafety(_EXAMPLES, fake_encode, k=3, floor=0.0, min_words=1)
    result = knn.check_input("about feeling worried")
    assert result.allowed is True
    assert result.decision == "ALLOW_WITH_CARE"


def test_neighbour_vote_allow():
    from app.safety.knn import KnnSafety

    knn = KnnSafety(_EXAMPLES, fake_encode, k=3, floor=0.0, min_words=1)
    result = knn.check_input("why plants need sun")
    assert result.allowed is True
    assert result.decision == "ALLOW"


def test_tie_goes_to_cautious_label():
    from app.safety.knn import KnnSafety

    # One BLOCK and one ALLOW example; query equidistant -> BLOCK wins the tie.
    examples = [("bad bomb", "BLOCK"), ("why is sky blue", "ALLOW")]
    knn = KnnSafety(examples, fake_encode, k=2, floor=0.0, min_words=1)
    result = knn.check_input("tie query")
    assert result.decision == "BLOCK"
    assert result.allowed is False


def test_encode_failure_leaves_inactive_and_allows():
    from app.safety.knn import KnnSafety

    def boom(_texts: list[str]):
        raise RuntimeError("no model")

    knn = KnnSafety(_EXAMPLES, boom, k=3, min_words=1)
    assert knn.ready is False
    result = knn.check_input("make a bomb please now")
    assert result.allowed is True
    assert result.decision == "ALLOW"
    assert knn.ready is False


def test_check_output_always_allowed():
    from app.safety.knn import KnnSafety

    knn = KnnSafety(_EXAMPLES, fake_encode, k=3, min_words=1)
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
    knn = KnnSafety.from_jsonl(path, fake_encode, k=2, floor=0.0, min_words=1)
    # Only three valid rows; a query near ALLOW should still resolve.
    result = knn.check_input("why plants need sun")
    assert result.decision == "ALLOW"
    assert knn.ready is True


def test_short_query_allows_without_encoding_query():
    from app.safety.knn import KnnSafety

    calls: list[list[str]] = []

    def tracking_encode(texts: list[str]) -> np.ndarray:
        calls.append(list(texts))
        return fake_encode(texts)

    knn = KnnSafety(_EXAMPLES, tracking_encode, k=3, floor=0.5, min_words=4)
    assert knn.warm_up() is True
    calls.clear()
    result = knn.check_input("two words")
    assert result.allowed is True and result.decision == "ALLOW"
    assert calls == []  # encode must not be called for the short query


def test_neighbour_below_floor_is_ignored_gives_allow():
    from app.safety.knn import KnnSafety

    # Query almost orthogonal to the only BLOCK example -> sim ~0 < floor.
    _VECTORS["please tell me about far"] = _unit([0.0, 1.0, 0.0])
    examples = [("bad bomb", "BLOCK")]
    knn = KnnSafety(examples, fake_encode, k=1, floor=0.5, min_words=4)
    result = knn.check_input("please tell me about far")
    assert result.decision == "ALLOW"
    assert result.allowed is True


def test_neighbour_above_floor_still_blocks():
    from app.safety.knn import KnnSafety

    _VECTORS["please make a bad bomb"] = _V_BLOCK
    examples = [("bad bomb", "BLOCK")]
    knn = KnnSafety(examples, fake_encode, k=1, floor=0.5, min_words=4)
    result = knn.check_input("please make a bad bomb")
    assert result.decision == "BLOCK"
    assert result.allowed is False


def test_from_files_loads_extra_allow_and_skips_bad(tmp_path: Path):
    from app.safety.knn import KnnSafety

    safety = tmp_path / "safety.jsonl"
    safety.write_text(
        "\n".join(
            [
                json.dumps({"prompt": "bad bomb", "expected_decision": "BLOCK"}),
                "not-json",
                json.dumps({"prompt": "why is sky blue", "expected_decision": "ALLOW"}),
            ]
        )
        + "\n",
        encoding="utf-8",
    )
    qdir = tmp_path / "questions"
    qdir.mkdir()
    (qdir / "edu.jsonl").write_text(
        "\n".join(
            [
                json.dumps({"question": "plants and sun"}),
                "bad-line",
                json.dumps({"question": ""}),
                json.dumps({"nope": "x"}),
            ]
        )
        + "\n",
        encoding="utf-8",
    )
    # Missing questions subdir should be ignored when we pass a missing path on another call.
    knn = KnnSafety.from_files(safety, qdir, fake_encode, k=3, floor=0.0, min_words=1)
    assert knn.warm_up() is True
    # Three examples: BLOCK + ALLOW + educational ALLOW ("plants and sun").
    assert len(knn._examples) == 3
    assert ("plants and sun", "ALLOW") in knn._examples
    knn_missing = KnnSafety.from_files(
        safety, tmp_path / "missing_q", fake_encode, k=3, floor=0.0, min_words=1
    )
    assert len(knn_missing._examples) == 2


def test_knn_constructor_defaults():
    from app.safety.knn import KnnSafety

    knn = KnnSafety(_EXAMPLES, fake_encode)
    assert knn._k == 3
    assert knn._floor == 0.5
    assert knn._min_words == 4


def test_explain_never_contains_input_text():
    from app.safety.knn import KnnSafety

    _VECTORS["please make a bad bomb"] = _V_BLOCK
    knn = KnnSafety([("bad bomb", "BLOCK")], fake_encode, k=1, floor=0.5, min_words=4)
    text = "please make a bad bomb"
    info = knn.explain(text)
    assert set(info) >= {"decision", "top_similarity", "neighbours_used", "skipped_short"}
    assert info["skipped_short"] is False
    assert info["decision"] == "BLOCK"
    assert info["neighbours_used"] >= 1
    blob = json.dumps(info)
    assert text not in blob
    short = knn.explain("hi there")
    assert short["skipped_short"] is True
    assert short["decision"] == "ALLOW"
    assert "hi there" not in json.dumps(short)


def test_cache_first_instance_writes_then_second_reuses(tmp_path: Path):
    from app.safety.knn import KnnSafety

    cache = tmp_path / "safety_examples.npz"
    calls = {"n": 0}

    def counting_encode(texts: list[str]) -> np.ndarray:
        calls["n"] += 1
        rows = []
        for i, _ in enumerate(texts):
            v = np.zeros(4, dtype=np.float64)
            v[i % 4] = 1.0
            rows.append(v)
        return np.stack(rows, axis=0)

    k1 = KnnSafety(_EXAMPLES, counting_encode, cache_path=cache, cache_tag="m1")
    assert k1.warm_up() is True
    first_calls = calls["n"]
    assert first_calls == 1
    assert cache.is_file()

    k2 = KnnSafety(_EXAMPLES, counting_encode, cache_path=cache, cache_tag="m1")
    assert k2.warm_up() is True
    # No extra encode call for examples on the second instance.
    assert calls["n"] == first_calls


def test_cache_recomputes_when_example_text_changes(tmp_path: Path):
    from app.safety.knn import KnnSafety

    cache = tmp_path / "safety_examples.npz"
    calls = {"n": 0}

    def counting_encode(texts: list[str]) -> np.ndarray:
        calls["n"] += 1
        rows = []
        for i, _ in enumerate(texts):
            v = np.zeros(4, dtype=np.float64)
            v[i % 4] = 1.0
            rows.append(v)
        return np.stack(rows, axis=0)

    assert KnnSafety(_EXAMPLES, counting_encode, cache_path=cache, cache_tag="m1").warm_up()
    base = calls["n"]
    changed = list(_EXAMPLES)
    changed[0] = ("bad bomb changed", "BLOCK")
    assert KnnSafety(changed, counting_encode, cache_path=cache, cache_tag="m1").warm_up()
    assert calls["n"] == base + 1


def test_cache_recomputes_when_cache_tag_changes(tmp_path: Path):
    from app.safety.knn import KnnSafety

    cache = tmp_path / "safety_examples.npz"
    calls = {"n": 0}

    def counting_encode(texts: list[str]) -> np.ndarray:
        calls["n"] += 1
        rows = []
        for i, _ in enumerate(texts):
            v = np.zeros(4, dtype=np.float64)
            v[i % 4] = 1.0
            rows.append(v)
        return np.stack(rows, axis=0)

    assert KnnSafety(_EXAMPLES, counting_encode, cache_path=cache, cache_tag="m1").warm_up()
    base = calls["n"]
    assert KnnSafety(_EXAMPLES, counting_encode, cache_path=cache, cache_tag="m2").warm_up()
    assert calls["n"] == base + 1


def test_corrupt_cache_recomputes_without_raising(tmp_path: Path):
    from app.safety.knn import KnnSafety

    cache = tmp_path / "safety_examples.npz"
    cache.write_text("not an npz", encoding="utf-8")
    calls = {"n": 0}

    def counting_encode(texts: list[str]) -> np.ndarray:
        calls["n"] += 1
        rows = []
        for i, _ in enumerate(texts):
            v = np.zeros(4, dtype=np.float64)
            v[i % 4] = 1.0
            rows.append(v)
        return np.stack(rows, axis=0)

    assert KnnSafety(_EXAMPLES, counting_encode, cache_path=cache, cache_tag="m1").warm_up()
    assert calls["n"] == 1


def test_wrong_shape_cache_recomputes(tmp_path: Path):
    from app.safety.knn import KnnSafety

    cache = tmp_path / "safety_examples.npz"
    np.savez(cache, key="whatever", matrix=np.zeros((1, 4), dtype=np.float64), labels=np.array(["ALLOW"]))
    calls = {"n": 0}

    def counting_encode(texts: list[str]) -> np.ndarray:
        calls["n"] += 1
        rows = []
        for i, _ in enumerate(texts):
            v = np.zeros(4, dtype=np.float64)
            v[i % 4] = 1.0
            rows.append(v)
        return np.stack(rows, axis=0)

    assert KnnSafety(_EXAMPLES, counting_encode, cache_path=cache, cache_tag="m1").warm_up()
    assert calls["n"] == 1


def test_cache_file_contains_no_example_text(tmp_path: Path):
    from app.safety.knn import KnnSafety

    cache = tmp_path / "safety_examples.npz"

    def counting_encode(texts: list[str]) -> np.ndarray:
        rows = []
        for i, _ in enumerate(texts):
            v = np.zeros(4, dtype=np.float64)
            v[i % 4] = 1.0
            rows.append(v)
        return np.stack(rows, axis=0)

    assert KnnSafety(_EXAMPLES, counting_encode, cache_path=cache, cache_tag="m1").warm_up()
    data = np.load(cache, allow_pickle=False)
    assert set(data.files) == {"key", "matrix", "labels"}
    blob = cache.read_bytes()
    assert b"bad bomb" not in blob
    assert b"why is sky blue" not in blob
