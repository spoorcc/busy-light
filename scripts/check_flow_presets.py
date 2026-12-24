#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Check the preset flows with the flow validator (plan 30 5.1, SYS-061, TC-359).

Every preset of plan 30 section 4.6 is there, is valid, is in canonical form and has its own name.

Usage: check_flow_presets.py CLI [--presets DIR]    (exit 0 pass, 1 finding)
"""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
from pathlib import Path

PRESETS = Path(__file__).resolve().parents[1] / "sw/app/src/flow/presets"
REQUIRED = {
    "default-status",
    "jenkins-build",
    "level-gauge",
    "blink-on-failure",
    "meeting-and-build",
}


def check(cli: Path, presets: Path) -> list[str]:
    files = sorted(presets.glob("*.json"))
    problems = [f"{name}: missing" for name in sorted(REQUIRED - {p.stem for p in files})]
    names: dict[str, str] = {}
    for path in files:
        done = subprocess.run(
            [cli, "--canonical", path], capture_output=True, timeout=60, check=False
        )
        if done.returncode != 0:
            problems.append(f"{path.name}: refused: {done.stderr.decode().strip()}")
        elif done.stdout != path.read_bytes():
            problems.append(f"{path.name}: not in canonical form")
        else:
            name = json.loads(done.stdout)["name"]
            if name in names:
                problems.append(f"{path.name}: the same name as {names[name]}")
            names[name] = path.name
    return problems


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("cli", type=Path)
    ap.add_argument("--presets", type=Path, default=PRESETS)
    args = ap.parse_args(argv)
    problems = check(args.cli, args.presets)
    for p in problems:
        print(p)
    print(f"flow presets: {len(problems)} finding(s)")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
