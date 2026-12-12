# SPDX-License-Identifier: Apache-2.0
"""Reader for the netlist that `kicad-cli sch export netlist` writes, and a comparison with the net
model (plan 12, S1)."""

from __future__ import annotations

from pathlib import Path

from hwq.sch import Nets
from hwq.sexpr import as_str, child, children, parse

NodeSet = frozenset[tuple[str, str]]


def load_netlist(path: Path) -> dict[str, NodeSet]:
    """Net name to the set of (ref, pin) nodes. Raises `ValueError` when the file has no `nets`
    section."""
    root = parse(Path(path).read_text(encoding="utf-8"))
    nets = child(root, "nets")
    if nets is None:
        raise ValueError(f"no nets section in {path}")
    out: dict[str, NodeSet] = {}
    for n in children(nets, "net"):
        name_node = child(n, "name")
        name = as_str(name_node[1]) if name_node else ""
        nodes = set()
        for node in children(n, "node"):
            ref, pin = child(node, "ref"), child(node, "pin")
            if ref and pin:
                nodes.add((as_str(ref[1]), as_str(pin[1])))
        out[name] = frozenset(nodes)
    return out


AUTO_PREFIX = "Net-("


def compare(nets: Nets, netlist: dict[str, NodeSet]) -> list[str]:
    """One line per node set that exists on one side only, and one per net whose name differs.

    Sets of one node are ignored. A name differs when the model has a name that the netlist does
    not (after dropping the leading `/` of the root sheet), or the netlist has a name that the
    model lacks. An auto-name `Net-(...)` of the netlist equals "no name" in the model.
    """
    mine = {s for s in nets.node_sets() if len(s) > 1}
    theirs = {s for s in netlist.values() if len(s) > 1}
    name_of_set = {v: k for k, v in netlist.items() if len(v) > 1}
    renamed = []
    for net in nets.nets():
        nodes = frozenset((m.ref, m.pin) for m in nets.members(net))
        if nodes not in name_of_set:
            continue
        their = name_of_set[nodes]
        expected = None if their.startswith(AUTO_PREFIX) else their.removeprefix("/")
        if nets.name_of(net) != expected:
            renamed.append(
                f"name differs: model {nets.name_of(net)!r}, netlist {their!r} "
                f"({', '.join('{}.{}'.format(*t) for t in sorted(nodes)[:4])})"
            )
    lines = [
        "only in the model: {}".format(", ".join("{}.{}".format(*t) for t in sorted(s)[:6]))
        for s in mine - theirs
    ]
    lines += [
        "only in the netlist: {}".format(", ".join("{}.{}".format(*t) for t in sorted(s)[:6]))
        for s in theirs - mine
    ]
    return sorted(lines + renamed)
