"""Pure comparison logic for gallery fixture checking (no git, no network)."""
from scripts.check_gallery_fixtures import compare_gallery_fixtures


class _Ok:
    def __call__(self, block: dict) -> None:
        return None


class _Fail:
    def __init__(self, message: str = "boom") -> None:
        self.message = message

    def __call__(self, block: dict) -> None:
        raise ValueError(self.message)


def test_valid_entry_that_validates_is_not_a_mismatch():
    entries = [{"id": "a", "expect": "valid", "block": {"type": "story"}}]
    assert compare_gallery_fixtures(entries, _Ok()) == []


def test_valid_entry_that_fails_is_valid_but_rejected():
    entries = [{"id": "a", "expect": "valid", "block": {"type": "story"}, "reason": "n/a"}]
    mismatches = compare_gallery_fixtures(entries, _Fail("first error here"))
    assert len(mismatches) == 1
    assert mismatches[0]["id"] == "a"
    assert mismatches[0]["kind"] == "valid_but_rejected"
    assert mismatches[0]["error"] == "first error here"


def test_invalid_entry_that_is_rejected_is_not_a_mismatch():
    entries = [{"id": "b", "expect": "invalid", "reason": "too many", "block": {}}]
    assert compare_gallery_fixtures(entries, _Fail("too many")) == []


def test_invalid_entry_that_passes_is_invalid_but_accepted():
    entries = [{"id": "b", "expect": "invalid", "reason": "should fail", "block": {}}]
    mismatches = compare_gallery_fixtures(entries, _Ok())
    assert len(mismatches) == 1
    assert mismatches[0]["id"] == "b"
    assert mismatches[0]["kind"] == "invalid_but_accepted"


def test_missing_or_unknown_expect_is_bad_expect():
    entries = [
        {"id": "c", "block": {}},
        {"id": "d", "expect": "maybe", "block": {}},
    ]
    mismatches = compare_gallery_fixtures(entries, _Ok())
    assert [m["kind"] for m in mismatches] == ["bad_expect", "bad_expect"]
    assert [m["id"] for m in mismatches] == ["c", "d"]
