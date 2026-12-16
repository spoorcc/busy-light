# SPDX-License-Identifier: Apache-2.0
"""A test point with a pinned position goes there and nowhere else (hand/route_all.py TP_PINS): the free search picks a new spot
whenever other copper changes, and each new spot can give a new detour finding."""
import math
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "hand"))
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "gen"))
try:
    import pcbnew

    import route_all as RA
except ImportError:  # pragma: no cover
    pcbnew = None


def at(x, y):
    return pcbnew.VECTOR2I(pcbnew.FromMM(x), pcbnew.FromMM(y))


@unittest.skipIf(pcbnew is None, "pcbnew is not installed")
class PinnedTestPoint(unittest.TestCase):
    def run_stage(self, pins, extra_via=None):
        b = pcbnew.BOARD()
        b.SetCopperLayerCount(4)
        edge = pcbnew.PCB_SHAPE(b)
        edge.SetShape(pcbnew.SHAPE_T_RECT)
        edge.SetStart(at(20, 20))
        edge.SetEnd(at(60, 60))
        edge.SetLayer(pcbnew.Edge_Cuts)
        b.Add(edge)
        b.Add(pcbnew.NETINFO_ITEM(b, "/S"))
        via = pcbnew.PCB_VIA(b)
        via.SetPosition(at(40, 40))
        via.SetWidth(pcbnew.FromMM(0.6))
        via.SetDrill(pcbnew.FromMM(0.3))
        via.SetNet(b.FindNet("/S"))
        b.Add(via)
        if extra_via:
            v2 = pcbnew.PCB_VIA(b)
            v2.SetPosition(at(*extra_via))
            v2.SetWidth(pcbnew.FromMM(0.6))
            v2.SetDrill(pcbnew.FromMM(0.3))
            v2.SetNet(b.FindNet("/S"))
            b.Add(v2)
        fp = pcbnew.FOOTPRINT(b)
        fp.SetReference("TP8")
        b.Add(fp)
        saved = RA.TP_PINS
        RA.TP_PINS = pins
        try:
            res = RA.Router(b).place_tps([("TP8", fp, "/S")])
        finally:
            RA.TP_PINS = saved
        p = fp.GetPosition()
        ends = [(pcbnew.ToMM(e.x), pcbnew.ToMM(e.y)) for t in b.GetTracks() if t.GetClass() == "PCB_TRACK" for e in (t.GetStart(), t.GetEnd())]
        return res, (pcbnew.ToMM(p.x), pcbnew.ToMM(p.y)), ends

    def test_the_test_point_goes_to_its_pinned_position_and_is_connected(self):
        res, pos, ends = self.run_stage({"TP8": (43.0, 42.0)})
        self.assertEqual((res["failed"], [r.split()[0] for r in res["ok"]]), ([], ["TP8"]))
        self.assertEqual(pos, (43.0, 42.0))
        self.assertTrue(any(math.dist(e, (43.0, 42.0)) < 0.001 for e in ends))
        self.assertTrue(any(math.dist(e, (40.0, 40.0)) < 0.001 for e in ends))

    def test_a_test_pad_does_not_cover_a_via_of_its_own_net(self):
        """HW-008: no via in a solder pad, the test pads included (fab check via_in_smd_pad)."""
        res, _, _ = self.run_stage({"TP8": (43.0, 42.0)}, extra_via=(43.9, 42.0))
        self.assertEqual(res["failed"], ["TP8"])

    def test_without_a_pin_the_search_chooses(self):
        res, pos, _ = self.run_stage({})
        self.assertEqual(res["failed"], [])
        self.assertNotEqual(pos, (43.0, 42.0))


if __name__ == "__main__":
    unittest.main()
