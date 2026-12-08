# SPDX-License-Identifier: Apache-2.0
"""Which producer drew the copper of each routing finding (plan 22 S1 item 4; assumption A2).

Usage: python3 rq_attrib.py <board.kicad_pcb> <gate.json>
Reads the "prod:<producer>" groups of a work-folder board (prod_tags.py) and the RQ findings of a gate report
(`where` = "<net>@<x>,<y>"). Each finding is given to the segment of that net nearest to the point; the segment's
group names the producer ("untagged" when it is in none; "no segment" when the net has none within 0.1 mm).
Prints one line per rule and producer and a JSON summary. Reads the board as text (scripts/hwq/sexpr.py); no pcbnew.
Exit 0 printed; 2 usage error.
"""

from __future__ import annotations

import json
import math
import re
import sys
from collections import Counter
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "scripts"))
from hwq import sexpr  # noqa: E402

WHERE_RE = re.compile(r"^(?P<net>.+)@(?P<x>-?[\d.]+),(?P<y>-?[\d.]+)$")
NEAR_MM = 0.1


def _seg_dist(px: float, py: float, a: tuple[float, float], b: tuple[float, float]) -> float:
    dx, dy = b[0] - a[0], b[1] - a[1]
    n = dx * dx + dy * dy
    t = 0.0 if n == 0 else max(0.0, min(1.0, ((px - a[0]) * dx + (py - a[1]) * dy) / n))
    return math.hypot(px - (a[0] + t * dx), py - (a[1] + t * dy))


def _xy(node: list[Any] | None) -> tuple[float, float]:
    if node is None:
        return (0.0, 0.0)
    return (sexpr.as_float(node[1]), sexpr.as_float(node[2]))


def segments(board_text: str) -> list[tuple[str, tuple[float, float], tuple[float, float], str]]:
    """(net, start, end, producer) of every segment; producer from the "prod:" group holding its uuid."""
    root = sexpr.parse(board_text)
    nets = {sexpr.as_str(n[1]): sexpr.as_str(n[2]) for n in sexpr.children(root, "net") if len(n) > 2}
    owner: dict[str, str] = {}
    for g in sexpr.children(root, "group"):
        name = sexpr.as_str(g[1]) if len(g) > 1 and not isinstance(g[1], list) else ""
        members = sexpr.child(g, "members")
        if name.startswith("prod:") and members is not None:
            for m in members[1:]:
                owner[sexpr.as_str(m)] = name.removeprefix("prod:")
    out = []
    for s in sexpr.children(root, "segment"):
        net_node, uuid = sexpr.child(s, "net"), sexpr.child(s, "uuid")
        net = sexpr.as_str(net_node[1]) if net_node else ""
        net = nets.get(net, net).removeprefix("/")
        prod = owner.get(sexpr.as_str(uuid[1]), "untagged") if uuid else "untagged"
        out.append((net, _xy(sexpr.child(s, "start")), _xy(sexpr.child(s, "end")), prod))
    return out


def attribute(board_text: str, report: dict[str, Any]) -> Counter[tuple[str, str]]:
    segs = segments(board_text)
    counts: Counter[tuple[str, str]] = Counter()
    for rule, res in sorted(report.get("rules", {}).items()):
        if not rule.startswith("RQ-"):
            continue
        for f in res.get("findings", []):
            m = WHERE_RE.match(f["where"])
            if m is None:
                counts[(rule, "no location")] += 1
                continue
            px, py = float(m["x"]), float(m["y"])
            cands = [(_seg_dist(px, py, a, b), p) for net, a, b, p in segs if net == m["net"]]
            best = min(cands, default=(math.inf, "no segment"))
            counts[(rule, best[1] if best[0] <= NEAR_MM else "no segment")] += 1
    return counts


def main(argv: list[str]) -> int:
    if len(argv) != 2:  # noqa: PLR2004
        print(__doc__)
        return 2
    counts = attribute(Path(argv[0]).read_text(encoding="utf-8"), json.loads(Path(argv[1]).read_text()))
    for (rule, prod), n in sorted(counts.items()):
        print(f"{rule} {prod}: {n}")
    print(json.dumps({f"{r} {p}": n for (r, p), n in sorted(counts.items())}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
