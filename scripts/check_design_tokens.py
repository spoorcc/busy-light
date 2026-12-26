#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Check that every page style uses the design tokens (DESIGN.md section 3, SYS-054).

The tokens are in docs/site/_static/tokens.css. In the files of FILES these properties may hold
only tokens, 0, auto, percentages, 1 px hairlines and calc() of those: margin, padding, gap,
font-size, border-radius. A media query may use only the two breakpoints. px in the `font` shorthand
is for text inside an SVG picture, where the unit belongs to the picture.

A place that needs another value says so on its line: /* token-exempt: reason */

Usage: python3 -I scripts/check_design_tokens.py     Exit: 0 clean, 1 findings.
"""

from __future__ import annotations

import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TOKENS = ROOT / "docs/site/_static/tokens.css"
FILES = (
    "docs/site/_static/custom.css",
    "docs/site/_static/web/web.css",
    "docs/site/_prototype/setup/setup.css",
    "sw/app/src/sim/panel.html",
    "sw/app/web/device.css",
    "sw/app/web/setup.css",
    "sw/app/web/web.css",
)
BREAKPOINTS = {"42rem", "66rem"}
FAMILY = {"font-size": "text", "font": "text", "border-radius": "radius"}
DECLARATION = re.compile(
    r"(?<![\w-])((?:padding|margin)(?:-[a-z]+)*|(?:column-|row-)?gap|border-radius|font-size|font)"
    r"\s*:\s*([^;{}]+)"
)
LENGTH = re.compile(r"(?<![\w.#-])-?\d*\.?\d+(?:rem|em|px|pt|vw|vh|ch)\b")
VARIABLE = re.compile(r"var\((--[\w-]+)")
DEFINED = re.compile(r"(--(?:space|text|radius|control)-[\w-]+|--control)\s*:\s*([^;}]+)")
EXEMPT = re.compile(r"/\*\s*token-exempt:\s*\S[^*]*\*/")
COMMENT = re.compile(r"/\*.*?\*/", re.S)


def definitions(text: str) -> dict[str, str]:
    """Name -> value; the first one counts, a later media query may change it."""
    out: dict[str, str] = {}
    for name, value in DEFINED.findall(COMMENT.sub("", text)):
        out.setdefault(name, value.strip())
    return out


def blank_comments(text: str) -> str:
    return COMMENT.sub(lambda m: re.sub(r"[^\n]", " ", m[0]), text)


def check_value(prop: str, value: str, tokens: dict[str, str]) -> str:
    """The problem of one declaration, or an empty text."""
    family = FAMILY.get(prop, "space")
    lengths = [x for x in LENGTH.findall(value) if float(re.sub(r"[a-z]+$", "", x)) != 0]
    if prop == "font":
        lengths = [x for x in lengths if not x.endswith("px")]
    if family == "space":
        lengths = [x for x in lengths if x not in ("1px", "-1px")]
    if lengths:
        return f"{', '.join(lengths)} is not a token: use var(--{family}-...)"
    for name in VARIABLE.findall(value):
        if name.startswith(("--space", "--text", "--radius", "--control")):
            if name not in tokens:
                return f"{name} is not in tokens.css"
            if not name.startswith(f"--{family}-"):
                return f"{name} is not a {family} token"
    return ""


def check_text(text: str, name: str, tokens: dict[str, str]) -> list[str]:
    lines = text.splitlines()
    clean = blank_comments(text)
    findings = []
    for m in DECLARATION.finditer(clean):
        row = clean.count("\n", 0, m.start())
        problem = check_value(m[1], m[2], tokens)
        if problem and not EXEMPT.search(lines[row]):
            findings.append(f"{name}:{row + 1}: {m[1]}: {problem}")
    for m in re.finditer(r"@media[^{]*?(?:min|max)-width:\s*([\w.]+)", clean):
        if m[1] not in BREAKPOINTS:
            row = clean.count("\n", 0, m.start()) + 1
            findings.append(
                f"{name}:{row}: breakpoint {m[1]}: use {' or '.join(sorted(BREAKPOINTS))}"
            )
    if name.endswith(".html"):  # a page without other files repeats the tokens that it uses
        for key, value in definitions(text).items():
            if tokens.get(key) != value:
                findings.append(f"{name}: {key} is {value}, tokens.css has {tokens.get(key)}")
        for key in sorted(set(VARIABLE.findall(clean)) & set(tokens) - set(definitions(text))):
            findings.append(f"{name}: {key} is used and not defined in the page")
    return findings


def main() -> int:
    tokens = definitions(TOKENS.read_text(encoding="utf-8"))
    findings = [
        x for f in FILES for x in check_text((ROOT / f).read_text(encoding="utf-8"), f, tokens)
    ]
    print("\n".join(findings) or f"design tokens: no findings in {len(FILES)} files")
    return 1 if findings else 0


if __name__ == "__main__":
    raise SystemExit(main())
