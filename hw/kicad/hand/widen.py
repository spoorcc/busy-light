# SPDX-License-Identifier: Apache-2.0
"""Widen the narrow chains of the current-carrying nets (pcb_rules.NET_WIDTH) where the clearance allows it.

Usage: python3 widen.py <in.kicad_pcb> <out.kicad_pcb> [report.json]
The repair step joins islands with the branch width when the full width does not fit at a fine-pitch pin; most of such a join has room
for the full width. A chain of a net in NET_WIDTH (not a plane net: its stubs to the plane vias stay at the stitch width, except on the
pads of PLANE_MAIN_PADS, the source and load of the plane net in the power check) that is
narrower than the net's width gets the full width as a whole, when no copper of another net comes closer than the clearance
(pcb_fix._widening_blocked, the check of the width smoothing step) and no pad at its ends is narrower than the width (unless the router already ended a track of the full width on that pad). A chain that
does not fit stays as it is.
"""
from __future__ import annotations

import json
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "gen"))

import pcbnew  # noqa: E402

import pcb_fix as F  # noqa: E402
import pcb_rules as R  # noqa: E402
from part_pins import U7_OUT  # noqa: E402


# Plane nets keep their short stubs to the plane vias at the stitch width, except the stubs on the pads that the power check
# (pcb_power_check.CASES) uses as source or load of a plane net: the 1 A path of the +5V net needs a full-width way into the plane
# (owner request 2026-12-11: run the power check on the hand-routed board; "full_width_path" was false with 0.25 mm stubs).
PLANE_MAIN_PADS = {"+5V": {("U7", U7_OUT), ("U8", "1")}}


def widen(board):
    """Returns {net: number of pieces widened}. A chain (pieces of one net and layer that meet in plain two-piece nodes) is widened as a
    whole or not at all, so that the width changes only at a pad, a via or a branch (RQ-01). It stays when one of its pieces does not fit
    or when it ends on a pad that is narrower than the new width (the track would be wider than its pad)."""
    segs, nodes = F._run_nodes(board)
    touch = F._Touch(board)
    items = list(board.GetTracks())
    pads = [p for f in board.GetFootprints() for p in f.Pads()]
    clear = F.mm_to_nm(R.CLEARANCE + F.CLEAR_MARGIN)
    parent = {k: k for k in segs}

    def find(k):
        while parent[k] != k:
            parent[k] = parent[parent[k]]
            k = parent[k]
        return k

    for (net, lay, x, y), ends in nodes.items():
        if len(ends) == 2 and ends[0][0] != ends[1][0] and not touch.at(net, lay, x, y):
            parent[find(ends[0][0])] = find(ends[1][0])
    chains = {}
    for k in segs:
        chains.setdefault(find(k), []).append(k)

    def full_width_at(net, lay, px, py, reach, w):
        """The router already ended a track of the full width on this pad."""
        for t, n2, l2, a, b in segs.values():
            if n2 == net and l2 == lay and t.GetWidth() >= w and any(math.hypot(F.mmf(e[0]) - px, F.mmf(e[1]) - py) <= reach for e in (a, b)):
                return True
        return False

    def pad_too_narrow(net, lay, point, w_mm):
        x, y = F.mmf(point[0]), F.mmf(point[1])
        for px, py, reach, p in touch.pads.get(net, ()):
            if p.IsOnLayer(F.LAYER_ID[lay]) and math.hypot(px - x, py - y) <= reach:
                bb = p.GetBoundingBox()
                if min(F.mmf(bb.GetWidth()), F.mmf(bb.GetHeight())) < w_mm - 1e-6 and not full_width_at(net, lay, px, py, reach, F.mm_to_nm(w_mm)):
                    return True
        return False

    def on_main_pad(net, lay, point):
        x, y = F.mmf(point[0]), F.mmf(point[1])
        wanted = PLANE_MAIN_PADS.get(net, ())
        return any(
            p.IsOnLayer(F.LAYER_ID[lay]) and math.hypot(px - x, py - y) <= reach and (p.GetParentFootprint().GetReference(), p.GetNumber()) in wanted
            for px, py, reach, p in touch.pads.get(net, ())
        )

    done = {}
    for members in chains.values():
        net, lay = segs[members[0]][1], segs[members[0]][2]
        if net not in R.NET_WIDTH:
            continue
        if net in R.PLANE_NETS and not any(on_main_pad(net, lay, e) for k in members for e in (segs[k][3], segs[k][4])):
            continue
        w_mm = R.NET_WIDTH[net]
        w = F.mm_to_nm(w_mm)
        todo = [k for k in members if segs[k][0].GetWidth() < w]
        if not todo:
            continue
        if any(F._widening_blocked(items, pads, segs[k][0], net, segs[k][0].GetLayer(), w, clear) for k in members):
            continue
        if any(pad_too_narrow(net, lay, e, w_mm) for k in members for e in (segs[k][3], segs[k][4])):
            continue
        for k in todo:
            segs[k][0].SetWidth(w)
        done[net] = done.get(net, 0) + len(todo)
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
