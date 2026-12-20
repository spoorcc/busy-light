#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Fail when the firmware core includes a Zephyr header or an adapter header (ADR-0041, plan 30 step 9).

The core is the domain (power_cap.c/.h, led_out.c/.h), the application (app/) and the port headers
(ports/). It must stay pure C: no header under zephyr/, and none of the adapter headers below. The
adapters (power_cap_zephyr.c, power_cap_hw.c, led_driver_stub.c, main.c, app_config.c/.h) implement
or wire the core and may include anything. led_out.c's include of led_driver.h is checked by
check_led_choke_point.py, not here.

Comments are not code: a comment may name a header. Missing core files are a failure, so that
moving a file out of the core cannot pass silently.

Usage: check_port_boundary.py [--root DIR] [--src DIR]    (exit 0 pass, 1 violation, 2 missing)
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

CORE_FILES = (
    "power_cap.c",
    "power_cap.h",
    "led_out.c",
    "led_out.h",
    "app/power_cap_app.c",
    "app/power_cap_app.h",
    "ports/supply_events.h",
    "ports/supply_state.h",
    "ports/power_state.h",
    "ports/device_services.h",
    "ports/app_log.h",
    "core/status_state.h",
    "core/status_json.h",
    "core/status_json.c",
    "core/status_mapper.h",
    "core/status_mapper.c",
    "core/status_poll.h",
    "core/status_poll.c",
    "core/status_push.h",
    "core/status_push.c",
    "app/status_app.h",
    "app/status_app.c",
    "ports/status_fetch.h",
)
ZEPHYR_PREFIX = "zephyr/"
ADAPTER_HEADERS = ("power_cap_hw.h", "power_cap_zephyr.h", "led_driver_stub.h", "app_config.h")
INCLUDE_RE = re.compile(r'^\s*#\s*include\s*[<"]([^>"]*)[>"]', re.MULTILINE)
# One pass: "//" inside a string is not a comment, and a quote inside a comment is not a string.
TOKEN_RE = re.compile(r"""/\*.*?\*/|//[^\n]*|"(?:\\.|[^"\\\n])*"|'(?:\\.|[^'\\\n])*'""", re.DOTALL)


def strip_comments(text: str) -> str:
    """Blank every comment, keeping the newlines, so that line numbers stay right."""

    def blank(m: re.Match[str]) -> str:
        tok = m.group(0)
        return re.sub(r"[^\n]", " ", tok) if tok.startswith("/") else tok

    return TOKEN_RE.sub(blank, text)


def forbidden(include: str) -> str | None:
    """Return why an include is not allowed in the core, or None."""
    if include.startswith(ZEPHYR_PREFIX):
        return f"includes {include} (Zephyr)"
    if Path(include).name in ADAPTER_HEADERS:
        return f"includes {include} (adapter header)"
    return None


def violations_of(path: Path) -> list[str]:
    code = strip_comments(path.read_text(encoding="utf-8", errors="replace"))
    out: list[str] = []
    for match in INCLUDE_RE.finditer(code):
        why = forbidden(match.group(1))
        if why is not None:
            line = code.count("\n", 0, match.start()) + 1
            out.append(f"{path.as_posix()}:{line}: {why}")
    return out


def scan(src: Path) -> list[str]:
    problems: list[str] = []
    for rel in CORE_FILES:
        path = src / rel
        if not path.is_file():
            problems.append(f"core file missing: {rel}")
            continue
        problems += violations_of(path)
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
    if any(p.startswith("core file missing") for p in problems):
        return EXIT_MISSING
    if problems:
        return EXIT_VIOLATION
    print(f"port boundary: {len(CORE_FILES)} core files include no Zephyr or adapter header")
    return EXIT_OK


if __name__ == "__main__":
    sys.exit(main())
