# SPDX-License-Identifier: Apache-2.0
"""Rename the file stem that a KiCad 10 project file names (plan 18 S2; DEV-010).

Usage: python3 -I scripts/hw_rename_project.py <project.kicad_pro> <old stem> <new stem>

KiCad 10 has no API that renames a project. After `git mv` of the project files, the `.kicad_pro`
still names the old files in `meta.filename` and in `top_level_sheets[].filename` / `.name`. This
script rewrites exactly those three values as text, so every other byte stays as it was, and checks
with the json module before and after that nothing else changed.
Exit codes: 0 done, 1 the file does not have the expected fields, 2 usage error.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any

USAGE_ARGS = 3


def _fields(doc: dict[str, Any]) -> list[str]:
    sheets = doc.get("schematic", {}).get("top_level_sheets") or doc.get("top_level_sheets") or []
    out = [doc.get("meta", {}).get("filename", "")]
    for s in sheets:
        out += [s.get("filename", ""), s.get("name", "")]
    return out


def _strip(doc: dict[str, Any]) -> dict[str, Any]:
    """The document without the renamed fields, for the 'nothing else changed' check."""
    copy: dict[str, Any] = json.loads(json.dumps(doc))
    copy.get("meta", {}).pop("filename", None)
    for holder in (copy.get("schematic", {}), copy):
        for s in holder.get("top_level_sheets") or []:
            s.pop("filename", None)
            s.pop("name", None)
    return copy


def rename(text: str, old: str, new: str) -> str:
    """The project text with the three file-name fields moved from `old` to `new`."""
    doc = json.loads(text)
    want = [f"{old}.kicad_pro", f"{old}.kicad_sch", old]
    if _fields(doc) != want:
        raise ValueError(f"unexpected file-name fields {_fields(doc)}, expected {want}")
    out = text
    for a, b in (
        (f'"filename": "{old}.kicad_pro"', f'"filename": "{new}.kicad_pro"'),
        (f'"filename": "{old}.kicad_sch"', f'"filename": "{new}.kicad_sch"'),
        (f'"name": "{old}"', f'"name": "{new}"'),
    ):
        if out.count(a) != 1:
            raise ValueError(f"{a} occurs {out.count(a)} times, expected once")
        out = out.replace(a, b)
    after = json.loads(out)
    if _fields(after) != [f"{new}.kicad_pro", f"{new}.kicad_sch", new]:
        raise ValueError("the rename did not reach every field")
    if _strip(after) != _strip(doc):
        raise ValueError("the rename changed another field")
    return out


def main(argv: list[str] | None = None) -> int:
    args = sys.argv[1:] if argv is None else argv
    if len(args) != USAGE_ARGS:
        print(__doc__, file=sys.stderr)
        return 2
    path = Path(args[0])
    try:
        text = rename(path.read_text(encoding="utf-8"), args[1], args[2])
    except ValueError as err:
        print(f"hw_rename_project: {err}", file=sys.stderr)
        return 1
    path.write_text(text, encoding="utf-8")
    print(f"hw_rename_project: {path} now names {args[2]}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
