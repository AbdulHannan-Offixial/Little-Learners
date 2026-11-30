"""
repair_jsonl.py: fix .jsonl files that were damaged by Markdown formatting.

Damage it repairs (all caused by text being pasted from a Markdown-rendered page):
  1. A stray backslash at the end of a line      {"id": 1}\\
  2. Markdown escapes inside strings              https\\://site\\.org   ->  https://site.org
  3. Code-fence lines such as ```json or ```     (dropped)
  4. Blank lines, and a byte-order mark at the start

It never changes the wording of any record. Every repaired line is checked with
json.loads, and the script reports any line it still cannot parse.

Usage (from the repo root):
  py -3.12 data/scripts/repair_jsonl.py                     # dry run: report only
  py -3.12 data/scripts/repair_jsonl.py --write             # repair the files in place
  py -3.12 data/scripts/repair_jsonl.py path/to/file.jsonl  # one file (dry run)
"""
import argparse
import json
import sys
from pathlib import Path

DATA_DIR = Path(__file__).resolve().parent.parent
DEFAULT_DIRS = [DATA_DIR / "eval" / "questions", DATA_DIR / "eval" / "safety"]

# Characters that are VALID after a backslash in JSON. Anything else is a Markdown escape.
VALID_JSON_ESCAPES = set('"\\/bfnrtu')


def strip_markdown_escapes(line: str) -> str:
    """Remove the backslash from invalid escapes like \\. and \\: but keep valid JSON ones."""
    out = []
    i = 0
    while i < len(line):
        ch = line[i]
        if ch == "\\" and i + 1 < len(line):
            nxt = line[i + 1]
            if nxt in VALID_JSON_ESCAPES:
                out.append(ch + nxt)      # valid escape: keep both characters
            else:
                out.append(nxt)           # Markdown escape: drop the backslash
            i += 2
        else:
            out.append(ch)
            i += 1
    return "".join(out)


def repair_line(raw: str) -> str | None:
    """Return the repaired line, or None if the line should be dropped."""
    line = raw.strip().lstrip("﻿")
    if not line or line.startswith("```"):
        return None
    # Trailing backslashes that sit after the closing brace.
    stripped = line.rstrip("\\").rstrip()
    if stripped.endswith("}") or stripped.endswith("]"):
        line = stripped
    return strip_markdown_escapes(line)


def process(path: Path, write: bool) -> bool:
    """Repair one file. Returns True if the file is valid afterwards."""
    text = path.read_text(encoding="utf-8-sig")
    fixed_lines, problems, dropped, changed = [], [], 0, 0
    for number, raw in enumerate(text.splitlines(), start=1):
        line = repair_line(raw)
        if line is None:
            dropped += 1
            continue
        try:
            json.loads(line)
        except json.JSONDecodeError as error:
            problems.append((number, str(error), line[:100]))
            continue
        if line != raw.strip():
            changed += 1
        fixed_lines.append(line)

    ids = [json.loads(l).get("id") for l in fixed_lines]
    duplicates = sorted({i for i in ids if i is not None and ids.count(i) > 1})

    print(f"{path.name}: {len(fixed_lines)} valid records, {changed} lines repaired, "
          f"{dropped} blank/fence lines dropped, {len(problems)} unreadable lines")
    for number, error, preview in problems:
        print(f"    line {number}: {error}\n      {preview}")
    if duplicates:
        print(f"    duplicate ids: {duplicates}")

    if write and not problems:
        path.write_text("\n".join(fixed_lines) + "\n", encoding="utf-8", newline="\n")
        print("    -> written")
    elif write:
        print("    -> NOT written because some lines are unreadable (fix them by hand first)")
    return not problems


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("paths", nargs="*", help="files to repair (default: data/eval/questions and data/eval/safety)")
    parser.add_argument("--write", action="store_true", help="rewrite the files (default is a dry run)")
    args = parser.parse_args()

    files = [Path(p) for p in args.paths]
    if not files:
        for folder in DEFAULT_DIRS:
            files += sorted(folder.glob("*.jsonl"))
    if not files:
        print("No .jsonl files found.")
        sys.exit(1)

    all_ok = all([process(f, args.write) for f in files])
    print("\nDRY RUN: nothing was changed. Add --write to repair." if not args.write else "\nDone.")
    sys.exit(0 if all_ok else 1)


if __name__ == "__main__":
    main()
