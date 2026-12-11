# SPDX-License-Identifier: Apache-2.0
"""Excess length of the two-pad signal nets that RQ-05 flags (plan 23, C).

Usage: python3 detour_excess.py <board.kicad_pcb>... [--json out.json]

For every net that `hwq.rules_pcb.rq05_detour` flags (ratio over 1.5, pads more than 3 mm apart) it prints the pad distance, the
routed length and the excess (routed length minus pad distance). The excess is what an absolute allowance would be compared with.
Reads the boards as text with the gate's loader; nothing is written except the optional JSON.
"""

from __future__ import annotations

import argparse
import json
import math
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "scripts"))

from hwq import pcb as hwpcb  # noqa: E402
from hwq.policy import load_policy  # noqa: E402
from hwq.rules_pcb import _routed_length, rq05_detour  # noqa: E402
from hwq.thresholds import DEFAULT  # noqa: E402

POLICY = ROOT / "scripts" / "hwq" / "policy" / "busy-light.json"


def flagged(path: Path) -> list[dict]:
    board = hwpcb.load(path)
    findings = rq05_detour(board, load_policy(POLICY), DEFAULT)
    lengths = _routed_length(board)
    pads = board.pads_by_net()
    out = []
    for f in findings:
        a, b = pads[f.where]
        dist = math.hypot(a.x - b.x, a.y - b.y)
        out.append(
            {
                "net": f.where,
                "pad_distance_mm": round(dist, 2),
                "routed_mm": round(lengths[f.where], 2),
                "excess_mm": round(lengths[f.where] - dist, 2),
            }
        )
    return out


def main(argv: list[str]) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("boards", nargs="+", type=Path)
    ap.add_argument("--json", type=Path)
    args = ap.parse_args(argv)
    result = {str(p): flagged(p) for p in args.boards}
    for p, items in result.items():
        print(p, [(i["net"], i["excess_mm"]) for i in items])
    if args.json:
        args.json.write_text(json.dumps(result, indent=1) + "\n", encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
