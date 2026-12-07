# SPDX-License-Identifier: Apache-2.0
"""The LED ring cells: all 16 cells complete, no clearance finding, the capacitor pads sit under the LED pads of the same net."""
import json
import math
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

import pytest

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "gen"))
sys.path.insert(0, str(HERE))
from netlist_path import netlist_path  # noqa: E402
import pcbnew  # noqa: E402

import led_cells  # noqa: E402
import pcb_full  # noqa: E402
import pcb_ring  # noqa: E402

NETLIST = netlist_path()


class Cells(unittest.TestCase):
    """The cell list and the data links of pcb_ring come from led_cells (plan 08 section S item 3), for both profiles."""

    def test_cells_are_the_led_and_cap_pairs_of_cell_refs(self):
        r58 = pcb_ring.cells("r58r8")
        self.assertEqual(len(r58), 36)
        self.assertEqual((r58[0], r58[16], r58[31], r58[32], r58[35]),
                         (("D1", "C8"), ("D17", "C35"), ("D32", "C50"), ("D33", "C51"), ("D36", "C54")))

    def test_r58_lays_33_links_and_leaves_three_to_freerouting(self):
        laid = pcb_ring.laid_links("r58r8")
        self.assertEqual(len(laid), 33)
        self.assertEqual(laid[0], ("D17", "D18"))                  # arc B first: the chain starts at the input
        self.assertIn(("D33", "D34"), laid)
        self.assertEqual(sorted(pcb_ring.left_links("r58r8")), sorted([("INPUT", "D17"), ("D32", "D1"), ("D16", "D33")]))
        self.assertEqual(len({a for a, _ in laid} | {b for _, b in laid}), 36 - 0)   # every LED is on a laid link

    def test_the_default_profile_is_the_active_one(self):
        import mech_outline
        self.assertEqual(pcb_ring.cells(), pcb_ring.cells(mech_outline.P1_PROFILE))
        self.assertEqual([c.led for c in led_cells.cell_refs()], [d for d, _ in pcb_ring.cells()])


class RingR58(unittest.TestCase):
    """The ring cells of the r58 board: 33 data links laid, 72 stubs, nothing failed. Needs the r58 module constants."""

    @classmethod
    def setUpClass(cls):
        import os
        cls.tmp = tempfile.TemporaryDirectory()
        old = os.environ.get("P1")
        os.environ["P1"] = "1"
        try:
            cls.pcb = pcb_full.build(str(netlist_path("r58r8")), cls.tmp.name + "/a", sa_iters=1, layers=4)
        finally:
            if old is None:
                os.environ.pop("P1")
            else:
                os.environ["P1"] = old
        cls.out = cls.tmp.name + "/a/ring.kicad_pcb"
        from unittest import mock
        cls.order = []
        real = pcb_ring.F.Fixer.commit

        def rec(fx, net, *a, **k):
            cls.order.append(net)
            return real(fx, net, *a, **k)
        with mock.patch.object(pcb_ring.F.Fixer, "commit", rec):
            cls.failed = pcb_ring.build(cls.pcb, cls.out)
        cls.board = pcbnew.LoadBoard(cls.out)

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def test_every_cell_completes(self):
        self.assertEqual(self.failed, [])

    def test_33_data_links_come_before_the_72_power_stubs(self):
        self.assertEqual(len(self.order), 33 + 72)
        self.assertTrue(all(n not in ("+5V", "GND") for n in self.order[:33]), self.order[:33])
        self.assertTrue(all(n in ("+5V", "GND") for n in self.order[33:]))
        self.assertEqual(self.order[33:].count("+5V"), 36)

    def test_the_three_left_links_have_no_track_of_their_own(self):
        """D32 DOUT to D1 DIN, D16 DOUT to D33 DIN and the input to D17 DIN stay open for Freerouting: the DIN net of D1, D33 and
        D17 carries no track (the net holds the two pads only)."""
        tr = self.board.Tracks()
        track_nets = {tr[i].GetNetname() for i in range(tr.size())}
        for led in ("D1", "D33", "D17"):
            fd = self.board.FindFootprintByReference(led)
            din = {p.GetNumber(): p.GetNetname() for p in fd.Pads()}[pcb_ring.LED_DIN]
            self.assertNotIn(din, track_nets, led)

    def test_every_laid_link_exists_as_copper_on_its_net(self):
        tr = self.board.Tracks()
        track_nets = {tr[i].GetNetname() for i in range(tr.size())}
        for src, dst in pcb_ring.laid_links("r58r8"):
            fd = self.board.FindFootprintByReference(src)
            net = {p.GetNumber(): p.GetNetname() for p in fd.Pads()}[pcb_ring.LED_DOUT]
            self.assertIn(net, track_nets, "%s to %s" % (src, dst))

    def test_the_ring_set_equals_the_cell_refs_set(self):
        leds = {f.GetReference() for f in self.board.GetFootprints() if f.GetReference()[0] == "D" and f.GetReference()[1:].isdigit()}
        self.assertEqual(leds, {d for d, _ in pcb_ring.cells()})
        self.assertEqual(len(leds), 36)

    @staticmethod
    def _vialess_islands(board, nets=("+5V", "GND")):
        """Copper islands (pads, tracks and vias of one net joined end to end, a via joining the layers) that hold a pad of a ring cell
        (an LED or its capacitor) and no via and no through-hole pad: they cannot reach the plane of their net. Independent of
        pcb_stitch (its own union-find)."""
        import collections
        out = {}
        tr = board.Tracks()
        for net in nets:
            nodes = []                                    # (kind, label, [points nm], layers)
            for f in board.GetFootprints():
                for p in f.Pads():
                    if p.GetNetname() == net:
                        lay = {board.GetLayerName(i) for i in (pcbnew.F_Cu, pcbnew.B_Cu) if p.IsOnLayer(i)}
                        nodes.append(("tht" if p.HasHole() else "pad", "%s.%s" % (f.GetReference(), p.GetNumber()), [(p.GetX(), p.GetY())], lay))
            for i in range(tr.size()):
                t = tr[i]
                if t.GetNetname() != net:
                    continue
                if t.GetClass() == "PCB_VIA":
                    nodes.append(("via", "via", [(t.GetX(), t.GetY())], {"F.Cu", "B.Cu", "In1.Cu", "In2.Cu"}))
                else:
                    nodes.append(("trk", "trk", [(t.GetStart().x, t.GetStart().y), (t.GetEnd().x, t.GetEnd().y)], {t.GetLayerName()}))
            par = list(range(len(nodes)))

            def find(a):
                while par[a] != a:
                    par[a] = par[par[a]]
                    a = par[a]
                return a
            for k in range(len(nodes)):
                for k2 in range(k + 1, len(nodes)):
                    if nodes[k][3] & nodes[k2][3] and any(abs(x - x2) < 1500 and abs(y - y2) < 1500
                                                          for x, y in nodes[k][2] for x2, y2 in nodes[k2][2]):
                        par[find(k)] = find(k2)
            comp = collections.defaultdict(list)
            for k, n in enumerate(nodes):
                comp[find(k)].append(n)
            ring = {r for pair in pcb_ring.cells() for r in pair}
            out[net] = sorted(sorted(n[1] for n in c if n[0] == "pad") for c in comp.values()
                              if any(n[0] == "pad" and n[1].split(".")[0] in ring for n in c) and not any(n[0] in ("via", "tht") for n in c))
        return out

    def test_the_stitcher_gives_every_plane_pad_island_a_via(self):
        """Plan 08 S4 (batch c2: three +5V islands, LED pad 4 with its capacitor pad 1 at D1/C8, D17/C35 and D23/C41, stayed open): the r58
        ring joins the two pads of a cell on F.Cu without a via, and the DRC names such an island by a track, not a pad, so the stitcher
        (which read pads only) never gave it a via. After the stitcher every +5V and GND island that holds a ring-cell pad has a via."""
        import pcb_stitch
        a = Path(self.tmp.name) / "a"
        for e in ("kicad_pro", "kicad_dru"):
            shutil.copy(a / ("busy_light." + e), a / ("ring." + e))
        drc = a / "ring_drc.json"
        subprocess.run(["kicad-cli", "pcb", "drc", "--format", "json", "--severity-all", "-o", str(drc), self.out], check=False, capture_output=True)
        before = self._vialess_islands(self.board)
        self.assertGreater(sum(len(v) for v in before.values()), 0, "premise: the ring leaves islands without a via")
        dst = str(a / "ring_stitched.kicad_pcb")
        pcb_stitch.main(self.out, str(drc), dst, reuse_max=1.6)       # other parts may fail on this one-iteration placement: not asserted
        after = self._vialess_islands(pcbnew.LoadBoard(dst))
        self.assertEqual(after, {"+5V": [], "GND": []})

    def test_every_ring_via_and_its_track_ends_sit_on_the_router_grid(self):
        """Plan 08 S4: the router reads the vias in 0.1 um units (DSN `resolution um 10`) and its tracks end on that grid. A via 1 nm off
        it (pcbnew.FromMM truncating 16.4885 to 16488499 nm) made KiCad report track_not_centered_on_via and the clean-up removed it."""
        tr = self.board.Tracks()
        items = [tr[i] for i in range(tr.size())]
        vias = [t for t in items if t.GetClass() == "PCB_VIA"]
        self.assertGreater(len(vias), 0)
        off = [(t.GetNetname(), t.GetX(), t.GetY()) for t in vias if t.GetX() % 100 or t.GetY() % 100]
        self.assertEqual(off[:5], [])
        for t in items:
            if t.GetClass() == "PCB_VIA":
                continue
            for e in (t.GetStart(), t.GetEnd()):
                for v in vias:
                    if abs(e.x - v.GetX()) < 2000 and abs(e.y - v.GetY()) < 2000:      # an end at a via is centred on it exactly
                        self.assertEqual((e.x, e.y), (v.GetX(), v.GetY()))


if __name__ == "__main__":
    unittest.main()
