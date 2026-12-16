#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Guard around a clean-up pass of the hand flow: a net that has more detours (quality gate RQ-13) after the pass than before
gets the copper it had before. A net stays as the pass left it when the old copper would now come closer than CLEARANCE to
another net. The detours are found with the function of the quality gate itself.

    python3 keep_direct.py before.kicad_pcb after.kicad_pcb out.kicad_pcb
"""
import collections
import json
import sys
from pathlib import Path

import pcbnew

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "scripts"))

from hwq import pcb, policy  # noqa: E402
from hwq.rules_pcb import rq13_pad_detour  # noqa: E402
from hwq.thresholds import DEFAULT  # noqa: E402

CLEARANCE = 0.15   # mm
POLICY = ROOT / "scripts" / "hwq" / "policy" / "busy-light.json"


def detours(path):
    """{net name without the leading "/": number of RQ-13 findings} of a board file."""
    found = rq13_pad_detour(pcb.load(Path(path)), policy.load_policy(POLICY), DEFAULT)
    return collections.Counter(f.where.split(":")[0].lstrip("/") for f in found)


def copper(board, name):
    return [t for t in board.GetTracks() if t.GetNetname().lstrip("/") == name]


def rebuild(board, item, net):
    """A copy of a track or via on `board` (Duplicate() of a via fails in the KiCad bindings)."""
    if item.GetClass() == "PCB_VIA":
        new = pcbnew.PCB_VIA(board)
        new.SetPosition(item.GetPosition())
        new.SetWidth(item.GetWidth(pcbnew.F_Cu))
        new.SetDrill(item.GetDrillValue())
    else:
        new = pcbnew.PCB_TRACK(board)
        new.SetStart(item.GetStart())
        new.SetEnd(item.GetEnd())
        new.SetWidth(item.GetWidth())
        new.SetLayer(item.GetLayer())
    board.Add(new)
    new.SetNet(net)
    return new


def layers(item):
    return [pcbnew.F_Cu, pcbnew.B_Cu] if item.GetClass() == "PCB_VIA" else [item.GetLayer()]


def clear(items, board, name):
    """True when none of `items` comes closer than CLEARANCE to a track, via or pad of another net of `board`."""
    others = [t for t in board.GetTracks() if t.GetNetname().lstrip("/") != name]
    others += [p for f in board.GetFootprints() for p in f.Pads() if p.GetNetname().lstrip("/") != name]
    gap = pcbnew.FromMM(CLEARANCE)
    for item in items:
        for layer in layers(item):
            shape = item.GetEffectiveShape(layer)
            for o in others:
                if o.IsOnLayer(layer) and shape.Collide(o.GetEffectiveShape(layer), gap):
                    return False
    return True


def unconnected(board):
    board.BuildConnectivity()
    return board.GetConnectivity().GetUnconnectedCount(False)


def main(before_path, after_path, out_path):
    was, now = detours(before_path), detours(after_path)
    before = pcbnew.LoadBoard(str(before_path))
    pcbnew.SaveBoard(str(out_path), pcbnew.LoadBoard(str(after_path)))
    info = {"restored": [], "blocked": [], "vias": 0}
    for name in sorted(n for n in now if now[n] > was.get(n, 0)):
        board = pcbnew.LoadBoard(str(out_path))         # fresh per net: a refused restore is simply not saved
        old, new = copper(before, name), copper(board, name)
        if not clear(old, board, name):
            info["blocked"].append(name)
            continue
        open_before = unconnected(board)
        net = new[0].GetNet()
        for item in new:
            board.Delete(item)
        for item in old:
            rebuild(board, item, net)
        if unconnected(board) > open_before:
            info["blocked"].append(name)
            continue
        pcbnew.SaveBoard(str(out_path), board)
        info["restored"].append(name)
        info["vias"] += sum(1 for t in old if t.GetClass() == "PCB_VIA")
    return info


if __name__ == "__main__":
    print(json.dumps(main(*sys.argv[1:4])))
