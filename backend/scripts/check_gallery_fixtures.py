"""
Read-only check: do Abdullah's gallery fixtures match our Pydantic Block schema?

From the backend/ folder:
  python scripts/check_gallery_fixtures.py
  python scripts/check_gallery_fixtures.py path/to/fixtures.json

Default source is git: origin/abdullah/frontend-v2:frontend/src/gallery/fixtures.json
"""
from __future__ import annotations

import argparse
import json
import subprocess
import sys
from collections.abc import Callable
from pathlib import Path
from typing import Any

# So `python scripts/check_gallery_fixtures.py` works from backend/ (same as other scripts).
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from pydantic import TypeAdapter, ValidationError  # noqa: E402

from app.schemas.lesson import Block  # noqa: E402

REPO_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_GIT_REF = "origin/abdullah/frontend-v2:frontend/src/gallery/fixtures.json"

_block_adapter = TypeAdapter(Block)


def compare_gallery_fixtures(
    entries: list[dict[str, Any]],
    validate: Callable[[dict[str, Any]], None],
) -> list[dict[str, Any]]:
    """Compare fixture expect markers with validate(block). Returns mismatch dicts only."""
    mismatches: list[dict[str, Any]] = []
    for entry in entries:
        entry_id = str(entry.get("id", "?"))
        expect = entry.get("expect")
        block = entry.get("block")
        reason = entry.get("reason")

        if expect not in ("valid", "invalid"):
            mismatches.append(
                {
                    "id": entry_id,
                    "kind": "bad_expect",
                    "expect": expect,
                    "error": f"unknown expect {expect!r}",
                    "reason": reason,
                }
            )
            continue

        try:
            validate(block if isinstance(block, dict) else {})
            accepted = True
            error = None
        except Exception as exc:  # noqa: BLE001 — any validator failure counts as reject
            accepted = False
            error = _short_error(exc)

        if expect == "valid" and not accepted:
            mismatches.append(
                {
                    "id": entry_id,
                    "kind": "valid_but_rejected",
                    "expect": expect,
                    "error": error,
                    "reason": reason,
                }
            )
        elif expect == "invalid" and accepted:
            mismatches.append(
                {
                    "id": entry_id,
                    "kind": "invalid_but_accepted",
                    "expect": expect,
                    "error": None,
                    "reason": reason,
                }
            )
    return mismatches


def _short_error(exc: BaseException) -> str:
    if isinstance(exc, ValidationError) and exc.errors():
        first = exc.errors()[0]
        loc = ".".join(str(part) for part in first.get("loc", ()))
        msg = first.get("msg", str(exc))
        return f"{loc}: {msg}" if loc else str(msg)
    text = str(exc).strip().splitlines()[0]
    return text[:200]


def validate_block(block: dict[str, Any]) -> None:
    _block_adapter.validate_python(block)


def load_fixtures(path: Path | None) -> list[dict[str, Any]]:
    if path is not None:
        raw = path.read_bytes().decode("utf-8")
    else:
        result = subprocess.run(
            ["git", "show", DEFAULT_GIT_REF],
            cwd=REPO_ROOT,
            capture_output=True,
            check=False,
        )
        if result.returncode != 0:
            err = result.stderr.decode("utf-8", errors="replace").strip()
            raise SystemExit(f"git show failed ({result.returncode}): {err}")
        raw = result.stdout.decode("utf-8")
    data = json.loads(raw)
    if not isinstance(data, list):
        raise SystemExit("fixtures JSON must be a list of entries")
    return data


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "json_path",
        nargs="?",
        default=None,
        help="optional local fixtures.json (default: git show from frontend-v2)",
    )
    args = parser.parse_args(argv)
    path = Path(args.json_path) if args.json_path else None
    entries = load_fixtures(path)

    n_valid = sum(1 for e in entries if e.get("expect") == "valid")
    n_invalid = sum(1 for e in entries if e.get("expect") == "invalid")
    mismatches = compare_gallery_fixtures(entries, validate_block)
    matched = len(entries) - len(mismatches)

    print(f"entries: {len(entries)}  (valid={n_valid}, invalid={n_invalid})")
    print(f"matches: {matched}")
    if mismatches:
        print("mismatches:")
        for m in mismatches:
            err = m.get("error") or "-"
            line = f"  {m['id']} | expect={m['expect']} | {m['kind']} | {err}"
            if m.get("reason"):
                line += f" | abdullah_reason={m['reason']}"
            print(line)
        print(f"{len(mismatches)} MISMATCHES")
        return 1

    print("ALL MATCH")
    return 0


if __name__ == "__main__":
    sys.exit(main())
