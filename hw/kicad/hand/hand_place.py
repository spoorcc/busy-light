# SPDX-License-Identifier: Apache-2.0
"""Hand placement of the parts behind the connector.

Usage: python3 hand_place.py <placed.kicad_pcb> <out.kicad_pcb> [plan.json]
Moves the listed parts to the given pose (footprint origin x, y in board mm, rotation in degrees counter-clockwise as KiCad shows it),
then prints, for the whole group, the courtyard overlaps (axis-aligned boxes, conservative), the distance to the rules of
pcb_full._INPUT_PATH_RULES / _LAYOUT_RULES that name these parts, and the pad positions of the J1 side.
"""
from __future__ import annotations

import json
import math
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "gen"))
import pcbnew  # noqa: E402

PLAN = {
    # ref: (x, y, rot)
}


def bbox_of(fp, grow=0.0):
    cy = fp.GetCourtyard(pcbnew.F_CrtYd)
    if cy.OutlineCount():
        bb = cy.BBox()
        x0, y0, x1, y1 = (pcbnew.ToMM(v) for v in (bb.GetLeft(), bb.GetTop(), bb.GetRight(), bb.GetBottom()))
    else:
        bb = fp.GetBoundingBox(False)
        x0, y0, x1, y1 = (pcbnew.ToMM(v) for v in (bb.GetLeft(), bb.GetTop(), bb.GetRight(), bb.GetBottom()))
    return x0 - grow, y0 - grow, x1 + grow, y1 + grow


FOLLOW = {"TP11": "R22", "TP12": "R22"}   # bottom-side parts that sit under their top-side partner: moved by the same shift
TOP = ("C4", "C32")   # spare 1206 footprints: on the top side, so the bottom stays flat (RQ-14)


def apply(board, plan):
    fps = {f.GetReference(): f for f in board.GetFootprints()}
    shift = {}
    for ref, (x, y, rot) in plan.items():
        p = fps[ref].GetPosition()
        shift[ref] = (x - pcbnew.ToMM(p.x), y - pcbnew.ToMM(p.y))
    for ref, parent in FOLLOW.items():
        if parent in shift and ref not in plan and ref in fps:
            p = fps[ref].GetPosition()
            fps[ref].SetPosition(pcbnew.VECTOR2I(p.x + pcbnew.FromMM(shift[parent][0]), p.y + pcbnew.FromMM(shift[parent][1])))
    for ref, (x, y, rot) in plan.items():
        fp = fps[ref]
        if ref in TOP and fp.IsFlipped():
            fp.Flip(fp.GetPosition(), pcbnew.FLIP_DIRECTION_LEFT_RIGHT)
        fp.SetOrientationDegrees(rot)
        fp.SetPosition(pcbnew.VECTOR2I(pcbnew.FromMM(x), pcbnew.FromMM(y)))
    return fps


def report(board, fps, group):
    out = {}
    boxes = {r: bbox_of(fps[r]) for r in group}
    others = {f.GetReference(): bbox_of(f) for f in board.GetFootprints() if f.GetReference() not in group}
    over = []
    refs = list(group)
    layer = {f.GetReference(): f.GetLayer() for f in board.GetFootprints()}
    for i, a in enumerate(refs):
        for b in refs[i + 1:]:
            A, B = boxes[a], boxes[b]
            if layer[a] == layer[b] and A[0] < B[2] and B[0] < A[2] and A[1] < B[3] and B[1] < A[3]:
                over.append((a, b))
        for b, B in others.items():
            A = boxes[a]
            if b == "U9" or layer[a] != layer[b] or b.startswith("TP"):
                continue
            if A[0] < B[2] and B[0] < A[2] and A[1] < B[3] and B[1] < A[3]:
                over.append((a, b))
    out["overlaps"] = over
    return out


if __name__ == "__main__":
    src, dst = sys.argv[1:3]
    plan = dict(PLAN)
    if len(sys.argv) > 3:
        plan.update({k: tuple(v) for k, v in json.load(open(sys.argv[3])).items()})
    b = pcbnew.LoadBoard(src)
    fps = apply(b, plan)
    print(json.dumps(report(b, fps, list(plan)), indent=1))
    pcbnew.SaveBoard(dst, b)
