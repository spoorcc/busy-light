#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Compare the node table of the flow annex with the table in the firmware (plan 30 T31).

Reads sections 8 (nodes) and 12 (error codes) of the annex and the output of
flow_validate_cli --dump-desc: node names and order, ports and their order, parameters and their
order, and the set of error codes. The ranges are checked by the tests, not here.

Usage: check_flow_annex.py CLI [--annex FILE]    (exit 0 pass, 1 difference)
"""

from __future__ import annotations

import argparse
import re
import subprocess
import sys
from pathlib import Path

ANNEX = Path(__file__).resolve().parents[1] / "docs/schema/lumnal-flow-1-nodes.md"
Node = tuple[str, tuple[str, ...], tuple[str, ...], tuple[str, ...]]
NAME = re.compile(r"`([a-z_]+)`")


def names(text: str) -> tuple[str, ...]:
    """The names in backticks outside brackets: a bracket holds a type, a default or a list."""
    while True:
        shorter = re.sub(r"\([^()]*\)", "", text)
        if shorter == text:
            return tuple(NAME.findall(re.split(r"[.;] ", text)[0]))
        text = shorter


def section(text: str, number: int) -> str:
    return re.split(r"^## ", text, flags=re.MULTILINE)[number]


def annex_nodes(text: str) -> list[Node]:
    out: list[Node] = []
    table = section(text, 8).split("### ")[0]
    for line in table.splitlines():
        if not line.startswith("| `"):
            continue
        first, rest = line.strip("| ").split(" | ", 1)
        parts: dict[str, tuple[str, ...]] = {"in": (), "out": (), "p": ()}
        for m in re.finditer(r"\b(in|out|p): (`.*?)(?=; out:|\| p:|\| out:|$)", rest):
            parts[m.group(1)] = names(m.group(2))
        for name in re.findall(r"`([a-z_.]+)`", first):
            out.append((name, parts["in"], parts["out"], parts["p"]))
    return out


def annex_codes(text: str) -> set[str]:
    first = section(text, 12).split("**(r4)** Compact form only:")
    listed = re.findall(r"`(?:FLOW_ERR)?_([A-Z][A-Z0-9_]+)`", first[0])
    return {f"FLOW_ERR_{c}" for c in [*listed, "COMPACT", "CRC", "NEWER"]}


def code_tables(dump: str) -> tuple[list[Node], set[str]]:
    nodes: list[Node] = []
    codes: set[str] = set()
    for line in dump.splitlines():
        word = line.split()
        if word[0] == "node":
            ports = [w.split(":") for w in word[3:]]
            ins = tuple(p for side, p in ports if side == "in")
            nodes.append((word[2], ins, tuple(p for side, p in ports if side == "out"), ()))
        elif word[0] == "param":
            name, ins, outs, params = nodes[-1]
            nodes[-1] = (name, ins, outs, (*params, word[3]))
        elif word[2] != "FLOW_OK":
            codes.add(word[2])
    return nodes, codes


def compare(annex: str, dump: str) -> list[str]:
    want = annex_nodes(annex)
    have, codes = code_tables(dump)
    problems = [f"annex {a}, firmware {b}" for a, b in zip(want, have, strict=False) if a != b]
    if len(want) != len(have):
        problems.append(f"annex has {len(want)} node types, firmware {len(have)}")
    diff = annex_codes(annex) ^ codes
    return problems + [f"error code in one place only: {c}" for c in sorted(diff)]


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("cli", type=Path)
    ap.add_argument("--annex", type=Path, default=ANNEX)
    args = ap.parse_args(argv)
    dump = subprocess.run([args.cli, "--dump-desc"], capture_output=True, text=True, check=True)
    problems = compare(args.annex.read_text(encoding="utf-8"), dump.stdout)
    for p in problems:
        print(p)
    print(f"flow annex: {len(problems)} difference(s)")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
