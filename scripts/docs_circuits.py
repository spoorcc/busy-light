#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Generated content of the documentation site (plan 28, SYS-054).

Reads the stored netlist of the board and writes the reference tables and the component table of
each circuit block into `docs/site/_generated/`. `sphinx-build` runs it; it also runs on its own.
"""

from __future__ import annotations

import html
import importlib.util
import re
import sys
from collections.abc import Sequence
from dataclasses import dataclass
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
NETLIST = ROOT / "hw" / "kicad" / "tests" / "data" / "board.net"
OUT = ROOT / "docs" / "site" / "_generated"

Sexp = list["str | Sexp"]
FIELD_PARTS = 3  # (field (name X) "value")
MANY_PARTS = 12  # a pin table cell names at most this many other parts


@dataclass(frozen=True)
class Component:
    value: str
    mpn: str
    function: str  # the Function field of the schematic: why the part exists


@dataclass(frozen=True)
class Node:
    ref: str
    pin: str
    pinfunction: str
    pintype: str  # the electrical type of the pin in its symbol: output, input, passive, ...


@dataclass(frozen=True)
class Netlist:
    parts: dict[str, Component]
    nets: dict[str, tuple[Node, ...]]


@dataclass(frozen=True)
class Block:
    """One circuit block: each group is a set of references that work the same way, and the text."""

    key: str
    groups: tuple[tuple[tuple[str, ...], str], ...]


def parse_sexp(text: str) -> Sexp:
    stack: list[Sexp] = [[]]
    for token in re.findall(r'\(|\)|"(?:\\.|[^"\\])*"|[^\s()"]+', text):
        if token == "(":
            child: Sexp = []
            stack[-1].append(child)
            stack.append(child)
        elif token == ")":
            stack.pop()
        elif token.startswith('"'):
            stack[-1].append(re.sub(r"\\(.)", r"\1", token[1:-1]))
        else:
            stack[-1].append(token)
    if len(stack) != 1:
        raise ValueError("unbalanced parentheses in the netlist")
    return stack[0]


def _children(node: Sexp, name: str) -> list[Sexp]:
    return [c for c in node if isinstance(c, list) and c and c[0] == name]


def _atom(node: Sexp, name: str) -> str:
    for child in _children(node, name):
        if len(child) > 1 and isinstance(child[1], str):
            return child[1]
    return ""


def _field(comp: Sexp, name: str) -> str:
    for fields in _children(comp, "fields"):
        for field in _children(fields, "field"):
            if _atom(field, "name") != name or len(field) < FIELD_PARTS:
                continue
            if isinstance(field[2], str):
                return field[2]
    return ""


def read_netlist(path: Path) -> Netlist:
    top = parse_sexp(path.read_text(encoding="utf-8"))
    export = _children(top, "export")[0]
    parts = {
        _atom(c, "ref"): Component(_atom(c, "value"), _field(c, "MPN"), _field(c, "Function"))
        for c in _children(_children(export, "components")[0], "comp")
    }
    nets = {
        _atom(n, "name"): tuple(
            Node(_atom(x, "ref"), _atom(x, "pin"), _atom(x, "pinfunction"), _atom(x, "pintype"))
            for x in _children(n, "node")
        )
        for n in _children(_children(export, "nets")[0], "net")
    }
    if not parts or not nets:
        raise ValueError(f"{path}: no components or no nets")
    return Netlist(parts, nets)


def natural(ref: str) -> tuple[str, int]:
    match = re.match(r"(\D*)(\d*)", ref)
    assert match is not None
    return match.group(1), int(match.group(2) or 0)


def check_coverage(blocks: Sequence[Block], net: Netlist) -> list[str]:
    """Findings: each netlist reference is in exactly one block, with a purpose and a text."""
    findings: list[str] = []
    seen: dict[str, str] = {}
    for block in blocks:
        for refs, text in block.groups:
            if not text.strip():
                findings.append(f"{block.key}: empty text for {', '.join(refs)}")
            for ref in refs:
                if ref in seen:
                    findings.append(f"{ref}: listed in {seen[ref]} and in {block.key}")
                seen[ref] = block.key
                if ref not in net.parts:
                    findings.append(f"{ref}: in {block.key}, not in the netlist")
                elif not net.parts[ref].function:
                    findings.append(f"{ref}: no Function field in the netlist")
    findings += [f"{r}: in no block" for r in sorted(set(net.parts) - set(seen), key=natural)]
    return findings


def _cell(text: str) -> str:
    return text.replace("|", "\\|")


def _table(header: Sequence[str], rows: Sequence[Sequence[str]]) -> str:
    lines = ["| " + " | ".join(header) + " |", "|" + "---|" * len(header)]
    lines += ["| " + " | ".join(_cell(c) for c in row) + " |" for row in rows]
    return "\n".join(lines) + "\n"


def block_table(block: Block, net: Netlist) -> str:
    """One card for each group of parts with the same text and value. MyST, so search finds it."""
    cards = []
    for refs, text in block.groups:
        by_value: dict[str, list[str]] = {}
        for ref in refs:
            by_value.setdefault(net.parts[ref].value, []).append(ref)
        for value, same in by_value.items():
            purposes = list(dict.fromkeys(net.parts[r].function for r in same))
            purpose = purposes[0] if len(purposes) == 1 else _common(purposes, len(same))
            mpns = list(dict.fromkeys(net.parts[r].mpn for r in same if net.parts[r].mpn))
            meta = " ".join(
                f"<span>{html.escape(m)}</span>" for m in dict.fromkeys([value, *mpns[:2]])
            )
            chips = " ".join(f"`{r}`" for r in sorted(same, key=natural))
            cards.append(
                ":::::{container} part\n"
                f"::::{{container}} part-refs\n{chips}\n::::\n"
                f"**{purpose}**\n\n{text}\n\n"
                f"::::{{container}} part-meta\n{meta}\n::::\n"
                ":::::\n"
            )
    return "::::::{container} parts\n" + "".join(cards) + "::::::\n"


def _common(purposes: Sequence[str], count: int) -> str:
    """The shared purpose of parts whose Function texts differ only in a reference or a number."""
    generic = {re.sub(r" D\d+\b", "", p) for p in purposes}  # only the LED references differ
    return f"{generic.pop()} ({count} parts)" if len(generic) == 1 else "; ".join(purposes)


def testpoint_rows(net: Netlist) -> list[tuple[str, str, str]]:
    """(reference, net, purpose) of every test point."""
    rows = [
        (n.ref, name.lstrip("/"), net.parts[n.ref].function)
        for name, nodes in net.nets.items()
        for n in nodes
        if n.ref.startswith("TP")
    ]
    return sorted(rows, key=lambda r: natural(r[0]))


def pin_rows(net: Netlist, ref: str) -> list[tuple[str, str, str, str]]:
    """(pin, function, net, connected parts) of every connected pin, except ground."""
    rows = []
    for name, nodes in net.nets.items():
        if name.startswith("unconnected-") or name == "GND":
            continue
        for n in nodes:
            if n.ref == ref:
                others = sorted({x.ref for x in nodes if x.ref != ref}, key=natural)
                function = n.pinfunction.removesuffix(f"_{n.pin}")
                connected = ", ".join(others) if len(others) < MANY_PARTS else "many"
                rows.append((n.pin, function, name.lstrip("/"), connected))
    return sorted(rows, key=lambda r: natural(r[0]))


def load_blocks() -> tuple[Block, ...]:
    # loaded by path: blocks.py imports Block from this module
    path = ROOT / "docs" / "site" / "circuits" / "blocks.py"
    sys.modules.setdefault("docs_circuits", sys.modules[__name__])
    spec = importlib.util.spec_from_file_location("blocks", path)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    result: tuple[Block, ...] = module.BLOCKS
    return result


def generate(out: Path = OUT, netlist: Path = NETLIST) -> None:
    net = read_netlist(netlist)
    blocks = load_blocks()
    findings = check_coverage(blocks, net)
    if findings:
        raise ValueError("component coverage:\n" + "\n".join(findings))
    out.mkdir(parents=True, exist_ok=True)
    for block in blocks:
        (out / f"parts-{block.key}.md").write_text(block_table(block, net), encoding="utf-8")
    (out / "part-count.md").write_text(
        f"The netlist holds {len(net.parts)} parts.\n", encoding="utf-8"
    )


def main() -> int:
    generate()
    return 0


if __name__ == "__main__":
    sys.exit(main())
