# SPDX-License-Identifier: Apache-2.0
"""Widen the narrow pieces of the current-carrying nets (pcb_rules.NET_WIDTH) where the clearance allows it.

Usage: python3 widen.py <in.kicad_pcb> <out.kicad_pcb> [report.json]
The repair step joins islands with the branch width when the full width does not fit at a fine-pitch pin; most of such a join has room
for the full width. Every track of a net in NET_WIDTH (not a plane net: its stubs to the plane vias stay at the stitch width) that is narrower than the net's width gets the full width when no copper of another net
comes closer than the clearance (pcb_fix._widening_blocked, the check of the width smoothing step). A piece that does not fit stays.
"""
from __future__ import annotations

import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "gen"))

import pcbnew  # noqa: E402

import pcb_fix as F  # noqa: E402
import pcb_rules as R  # noqa: E402


def widen(board):
    """Returns {net: number of pieces widened}."""
    items = list(board.GetTracks())
    pads = [p for f in board.GetFootprints() for p in f.Pads()]
    clear = F.mm_to_nm(R.CLEARANCE + F.CLEAR_MARGIN)
    done = {}
    for t in items:
        if t.GetClass() != "PCB_TRACK" or t.GetNetname() not in R.NET_WIDTH or t.GetNetname() in R.PLANE_NETS:
            continue
        w = F.mm_to_nm(R.NET_WIDTH[t.GetNetname()])
        if t.GetWidth() >= w or F._widening_blocked(items, pads, t, t.GetNetname(), t.GetLayer(), w, clear):
            continue
        t.SetWidth(w)
        done[t.GetNetname()] = done.get(t.GetNetname(), 0) + 1
    return done


def main(src, dst, report=None):
    board = pcbnew.LoadBoard(src)
    res = widen(board)
    pcbnew.SaveBoard(dst, board)
    print(json.dumps(res))
    if report:
        json.dump(res, open(report, "w"), indent=1)
    return 0


if __name__ == "__main__":
    sys.exit(main(*sys.argv[1:4]))
