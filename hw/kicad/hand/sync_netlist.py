# SPDX-License-Identifier: Apache-2.0
"""Bring the input board of the hand flow in line with the netlist of the schematic.

Usage: python3 sync_netlist.py <in.kicad_pcb> <out.kicad_pcb> <netlist>
The ring cells of the input board are drawn once (inputs/ring.kicad_pcb.src). A change of the schematic reaches the board here:
a footprint whose part left the netlist is removed, a part of the netlist with no footprint is added (at TARGET,
hand_place.py moves it; test points go to the bottom side), every pad gets the net of the netlist, and the signal tracks drawn in the input get the preferred width (RQ-08).
"""
from __future__ import annotations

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
    for ref in sorted(set(have) - set(comps)):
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
    new = {r: have[r] for r in added}
    P.set_sourcing_fields(new, comps)
    P.set_function_fields(new, functions)
    for ref in added:
        if ref.startswith("TP"):
            have[ref].SetExcludedFromBOM(True)
            have[ref].Flip(have[ref].GetPosition(), pcbnew.FLIP_DIRECTION_LEFT_RIGHT)
    for name, nodes in nets.items():
        for ref, pin in nodes:
            for p in have[ref].Pads():
                if p.GetNumber() == pin:
                    p.SetNet(items[name])
    narrow = pcbnew.FromMM(PREF_TRACK)
    for t in board.GetTracks():
        if t.GetClass() == "PCB_TRACK" and t.GetWidth() < narrow:
            t.SetWidth(narrow)
    return added


def main(src, dst, netlist):
    board = pcbnew.LoadBoard(src)
    added = sync(board, netlist)
    pcbnew.SaveBoard(dst, board)
    print("added: %s" % ", ".join(added))
    return 0


if __name__ == "__main__":
    sys.exit(main(*sys.argv[1:4]))
