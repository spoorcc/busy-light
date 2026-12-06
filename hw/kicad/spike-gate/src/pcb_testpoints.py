# SPDX-License-Identifier: Apache-2.0
"""Test points TP1 to TP12 on a board (plan 11 S3, C6; HW-006).

Checks per test point: it exists; its pad is on the expected net; it is on B.Cu; its pad is at least MIN_PAD_MM across; it is excluded
from the BOM and from the position (CPL) files; its reference is visible text on B.SilkS (a part without a label fails; the lever is
room, not a waiver); and the centres of any two test points are at least MIN_SPACING_MM apart (a working value: a pad plus a probe tip).

Usage: python3 pcb_testpoints.py <board.kicad_pcb> <netlist.net> [--no-label]
Exit 0 every check passes, 1 a check failed, 2 usage error. `--no-label` leaves the label check out (before pcb_finish runs).
"""
import itertools
import math
import sys

import pcbnew

MIN_PAD_MM = 1.0            # HW-006: pad size at least [1.0] mm
MIN_SPACING_MM = 2.5        # [2.5] mm between centres
_EPS = 1e-4                 # mm: integer nm coordinates


def expected_nets(netlist_path):
    """{TP reference: net name} of a KiCad netlist (the net of the pad of each TP* component)."""
    import pcb_full  # noqa: PLC0415
    _comps, nets = pcb_full.read_netlist(str(netlist_path))
    out = {}
    for net, nodes in nets.items():
        for ref, _pad in nodes:
            if ref.startswith("TP"):
                out[ref] = net
    return out


def _tp_order(ref):
    digits = "".join(ch for ch in ref if ch.isdigit())
    return int(digits) if digits else 0


def check(board, expected, min_pad=MIN_PAD_MM, min_spacing=MIN_SPACING_MM, require_label=True):
    """One failure line per defect, in a fixed order; an empty list means every check passed."""
    fps = {f.GetReference(): f for f in board.GetFootprints()}
    fails = []
    centres = {}
    for ref in sorted(expected, key=_tp_order):
        fp = fps.get(ref)
        if fp is None:
            fails.append("%s: missing from the board" % ref)
            continue
        pads = list(fp.Pads())
        pad = pads[0] if pads else None
        net = pad.GetNetname() if pad is not None else None
        if net != expected[ref]:
            fails.append("%s: net %r, expected %r" % (ref, net, expected[ref]))
        if fp.GetLayer() != pcbnew.B_Cu:
            fails.append("%s: not on B.Cu (layer id %d)" % (ref, fp.GetLayer()))
        if pad is not None:
            size = min(pcbnew.ToMM(pad.GetSize().x), pcbnew.ToMM(pad.GetSize().y))
            if size < min_pad - _EPS:
                fails.append("%s: pad %.2f mm, at least %.1f mm needed" % (ref, size, min_pad))
        if not fp.IsExcludedFromBOM():
            fails.append("%s: not excluded from the BOM" % ref)
        if not fp.IsExcludedFromPosFiles():
            fails.append("%s: not excluded from the CPL (position files)" % ref)
        if require_label:
            r = fp.Reference()
            if fp.GetLayer() == pcbnew.B_Cu and (not r.IsVisible() or r.GetLayer() != pcbnew.B_SilkS):
                fails.append("%s: no visible reference text on B.SilkS" % ref)
        centres[ref] = (pcbnew.ToMM(fp.GetPosition().x), pcbnew.ToMM(fp.GetPosition().y))
    for a, b in itertools.combinations(sorted(centres, key=_tp_order), 2):
        d = math.dist(centres[a], centres[b])
        if d < min_spacing - _EPS:
            fails.append("%s and %s: %.2f mm apart, at least %.1f mm needed" % (a, b, d, min_spacing))
    return fails


def main(argv):
    args = [a for a in argv if a != "--no-label"]
    if len(args) != 2:
        print(__doc__, file=sys.stderr)
        return 2
    fails = check(pcbnew.LoadBoard(args[0]), expected_nets(args[1]), require_label="--no-label" not in argv)
    for f in fails:
        print("FAIL " + f)
    print("test points: %s" % ("PASS" if not fails else "%d failure(s)" % len(fails)))
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
