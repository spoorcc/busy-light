#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Fail when a file other than led_out.c reaches the LED driver (plan 13 S2, SW-011).

led_out.c is the single choke point and total-current limiter. Every .c and .h file under
sw/app/src is scanned (the tests under sw/app/tests define the driver symbol as a stub and are not
scanned). Only led_out.c, led_driver.h and the driver's own files led_driver_*.c may include
led_driver.h or name led_driver_send, led_strip_update_rgb or led_strip_update_channels.
led_driver.h must exist.

The frames have one way too (SYS-058): only frame_mux.c, beside led_out.c and led_out.h, may name
led_out_submit or led_out_set_reference. A file under flow/ may include led_rgb.h and no other led_
header. Comments and string literals are not code: a comment may name the symbol.

Usage: check_led_choke_point.py [--root DIR] [--src DIR]    (exit 0 pass, 1 violation, 2 no source)
"""

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SRC = "sw/app/src"
EXIT_OK = 0
EXIT_VIOLATION = 1
EXIT_MISSING = 2

HEADER = "led_driver.h"
CHOKE = "led_out.c"
FORBIDDEN = ("led_driver_send", "led_strip_update_rgb", "led_strip_update_channels")
FRAME_SOURCES = ("frame_mux.c", CHOKE, "led_out.h")
FRAME_CALLS = ("led_out_submit", "led_out_set_reference")
FLOW_DIR = "flow"
FLOW_LED_HEADER = "led_rgb.h"
INCLUDE_RE = re.compile(r'^\s*#\s*include\s*[<"]([^>"]*)[>"]', re.MULTILINE)
STRING_RE = re.compile(r'"(?:\\.|[^"\\\n])*"')
# One pass: "//" inside a string is not a comment, and a quote inside a comment is not a string.
TOKEN_RE = re.compile(r"""/\*.*?\*/|//[^\n]*|"(?:\\.|[^"\\\n])*"|'(?:\\.|[^'\\\n])*'""", re.DOTALL)
WORD = "[A-Za-z0-9_]"


def allowed(name: str) -> bool:
    return name in (CHOKE, HEADER) or (name.startswith("led_driver_") and name.endswith(".c"))


def strip_comments(text: str) -> str:
    """Blank every comment, keeping the newlines, so that line numbers stay right."""

    def blank(m: re.Match[str]) -> str:
        tok = m.group(0)
        return re.sub(r"[^\n]", " ", tok) if tok.startswith("/") else tok

    return TOKEN_RE.sub(blank, text)


def blank_strings(text: str) -> str:
    return STRING_RE.sub(lambda m: '"' + " " * (len(m.group(0)) - 2) + '"', text)


def violations_of(path: Path, in_flow: bool) -> list[str]:
    raw = path.read_text(encoding="utf-8", errors="replace")
    code = strip_comments(raw)
    out: list[str] = []
    for match in INCLUDE_RE.finditer(code):
        name = Path(match.group(1)).name
        line = code.count("\n", 0, match.start()) + 1
        if name == HEADER and not allowed(path.name):
            out.append(f"{path.name}:{line}: includes {HEADER}")
        elif in_flow and name.startswith("led_") and name != FLOW_LED_HEADER:
            out.append(f"{path.name}:{line}: a flow module includes {name}")
    stripped = blank_strings(code)  # an #include "led_driver.h" was checked above
    symbols: tuple[str, ...] = () if allowed(path.name) else FORBIDDEN
    symbols += () if path.name in FRAME_SOURCES else FRAME_CALLS
    for symbol in symbols:
        for match in re.finditer(rf"(?<!{WORD}){symbol}(?!{WORD})", stripped):
            line = stripped.count("\n", 0, match.start()) + 1
            out.append(f"{path.name}:{line}: names {symbol}")
    return out


def scan(src: Path) -> list[str]:
    problems: list[str] = []
    if not (src / HEADER).is_file():
        problems.append(f"{HEADER} is missing under {src}")
    for path in sorted(src.rglob("*")):
        if path.suffix not in (".c", ".h") or not path.is_file():
            continue
        problems += violations_of(path, FLOW_DIR in path.relative_to(src).parts[:-1])
    return problems


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", default=str(ROOT), help="repository root (default: this one)")
    parser.add_argument("--src", help=f"source folder (default: <root>/{SRC})")
    args = parser.parse_args(argv)
    src = Path(args.src) if args.src else Path(args.root) / SRC
    if not src.is_dir():
        print(f"MISSING: {src}", file=sys.stderr)
        return EXIT_MISSING
    problems = scan(src)
    for problem in problems:
        print(f"FAIL: {problem}", file=sys.stderr)
    if problems:
        return EXIT_VIOLATION
    print(f"led choke point: only {CHOKE} and the driver files reach {HEADER},")
    print(f"  and only {FRAME_SOURCES[0]} gives frames to {CHOKE}")
    return EXIT_OK


if __name__ == "__main__":
    sys.exit(main())
