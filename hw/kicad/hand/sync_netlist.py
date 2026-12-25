# SPDX-License-Identifier: Apache-2.0
"""Bring the input board of the hand flow in line with the netlist of the schematic.

Usage: python3 sync_netlist.py <in.kicad_pcb> <out.kicad_pcb> <netlist>
The ring cells of the input board are drawn once (inputs/ring.kicad_pcb.src). A change of the schematic reaches the board here:
a footprint whose part left the netlist or got another footprint is removed, a part of the netlist with no footprint is added (at TARGET,
hand_place.py moves it; test points go to the bottom side), a changed value is written, every pad gets the net of the netlist, the signal tracks drawn in the
input get the preferred width (RQ-08) and every via gets the size of the rules (plan 34 L3).
"""
from __future__ import annotations

import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "gen"))

import pcbnew  # noqa: E402

import pcb_full as P  # noqa: E402
import pcb_rules as R  # noqa: E402

PREF_TRACK = R.PREF_TRACK
TARGET = (40.0, 40.0)      # mm; every added part must be in plan.json or be a test point (route_all.py places those)
_REMOVED = []


CLEARANCE = 0.15           # mm, the board clearance
NUDGE = 0.001              # mm step of the sideways move of a widened track
NUDGE_MAX = 0.03           # mm


def _close(board, t):
    """True when the track comes closer than CLEARANCE to a pad of another net on its layer."""
    shape, gap = t.GetEffectiveShape(t.GetLayer()), pcbnew.FromMM(CLEARANCE)
    return any(p.IsOnLayer(t.GetLayer()) and p.GetNetname() != t.GetNetname() and shape.Collide(p.GetEffectiveShape(t.GetLayer()), gap)
               for f in board.GetFootprints() for p in f.Pads())


def _shift(board, t, dist):
    """Move a track sideways by `dist` mm. The pieces joined to its ends stretch along their own line, so no angle changes."""
    ax, ay, bx, by = t.GetStart().x, t.GetStart().y, t.GetEnd().x, t.GetEnd().y
    dx, dy = bx - ax, by - ay
    length = math.hypot(dx, dy)
    nx, ny = -dy / length * pcbnew.FromMM(dist), dx / length * pcbnew.FromMM(dist)
    for end, set_end in (((ax, ay), t.SetStart), ((bx, by), t.SetEnd)):
        new = (end[0] + nx, end[1] + ny)
        joined = [(o, which) for o in board.GetTracks() if o.GetClass() == "PCB_TRACK" and o.GetLayer() == t.GetLayer()
                  and o.GetNetname() == t.GetNetname() and o.GetStart() != o.GetEnd()
                  for which, q in (("start", o.GetStart()), ("end", o.GetEnd())) if (q.x, q.y) == end and o.m_Uuid != t.m_Uuid]
        if len(joined) == 1:                      # slide along the neighbour: cross point of its line and the shifted line
            o, which = joined[0]
            ox, oy = o.GetEnd().x - o.GetStart().x, o.GetEnd().y - o.GetStart().y
            det = dx * oy - dy * ox
            if det:
                s = ((end[0] - ax - nx) * oy - (end[1] - ay - ny) * ox) / det
                new = (ax + nx + s * dx, ay + ny + s * dy)
        point = pcbnew.VECTOR2I(round(new[0]), round(new[1]))
        for o, which in joined:
            (o.SetStart if which == "start" else o.SetEnd)(point)
        set_end(point)


def widen(board):
    """Give every track the preferred width (RQ-08). A widened track that now comes too close to a pad moves away from it."""
    narrow = pcbnew.FromMM(PREF_TRACK)
    thin = [t for t in board.GetTracks() if t.GetClass() == "PCB_TRACK" and t.GetWidth() < narrow]
    for t in thin:
        t.SetWidth(narrow)
    for t in thin:
        for step in range(1, int(NUDGE_MAX / NUDGE) + 1):
            if not _close(board, t):
                break
            for dist in (step * NUDGE, -2 * step * NUDGE):        # one side, then the other
                _shift(board, t, dist)
                if not _close(board, t):
                    break
            else:
                _shift(board, t, step * NUDGE)                    # back to the start


def sync(board, netlist):
    """Returns the references that were added."""
    comps, nets = P.read_netlist(netlist)
    functions = P.read_functions(netlist)
    have = {f.GetReference(): f for f in board.GetFootprints()}
    items = dict(board.GetNetsByName().asdict())
    for name in nets:
        if name not in items:
            items[name] = pcbnew.NETINFO_ITEM(board, name)
            board.Add(items[name])
    changed = {r for r in set(have) & set(comps) if str(have[r].GetFPID().GetLibItemName()) != comps[r][1].split(":", 1)[1]}
    for ref in sorted((set(have) - set(comps)) | changed):
        fp = have.pop(ref)
        board.Remove(fp)
        _REMOVED.append(fp)                      # stays referenced: the Python wrapper would free the removed item twice
    added = sorted(set(comps) - set(have))
    for ref in added:
        value, fpname, sym_uuid = comps[ref]
        fp = P.load_fp(P.FOOTPRINT_OVERRIDE.get(ref, fpname))
        fp.SetFPID(pcbnew.LIB_ID(*fpname.split(":", 1)))
        fp.SetReference(ref)
        fp.SetValue(value)
        fp.SetPath(pcbnew.KIID_PATH("/" + sym_uuid))
        fp.Reference().SetLayer(pcbnew.F_Fab)
        fp.Value().SetLayer(pcbnew.F_Fab)
        fp.SetUuid(P.det_uuid("fp:" + ref))
        for p in fp.Pads():
            p.SetUuid(P.det_uuid("pad:%s:%s:%d" % (ref, p.GetNumber(), P.id_counter(ref, p.GetNumber()))))
        fp.SetPosition(P.vec(*TARGET))
        board.Add(fp)
        have[ref] = fp
    for ref, fp in have.items():
        if fp.GetValue() != comps[ref][0]:
            fp.SetValue(comps[ref][0])
    new = {r: have[r] for r in added}
    P.set_sourcing_fields(new, comps)
    P.set_function_fields(have, functions)
    for ref in added:
        if ref.startswith("TP"):
            have[ref].SetExcludedFromBOM(True)
            have[ref].Flip(have[ref].GetPosition(), pcbnew.FLIP_DIRECTION_LEFT_RIGHT)
    for name, nodes in nets.items():
        for ref, pin in nodes:
            for p in have[ref].Pads():
                if p.GetNumber() == pin:
                    p.SetNet(items[name])
    widen(board)
    for v in board.GetTracks():
        if v.GetClass() == "PCB_VIA":
            v.SetWidth(pcbnew.PADSTACK.ALL_LAYERS, pcbnew.FromMM(R.VIA_DIA))
            v.SetDrill(pcbnew.FromMM(R.VIA_DRILL))
    return added


def main(src, dst, netlist):
    board = pcbnew.LoadBoard(src)
    added = sync(board, netlist)
    pcbnew.SaveBoard(dst, board)
    print("added: %s" % ", ".join(added))
    return 0


if __name__ == "__main__":
    sys.exit(main(*sys.argv[1:4]))
