# SPDX-License-Identifier: Apache-2.0
"""A test point with a pinned position goes there and nowhere else (hand/route_all.py TP_PINS): the free search picks a new spot
whenever other copper changes, and each new spot can give a new detour finding."""
import json
import math
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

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
    def run_stage(self, pins, extra_via=None, other_tracks=()):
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
        b.Add(pcbnew.NETINFO_ITEM(b, "/O"))
        for start, end in other_tracks:
            tr = pcbnew.PCB_TRACK(b)
            tr.SetStart(at(*start))
            tr.SetEnd(at(*end))
            tr.SetWidth(pcbnew.FromMM(0.2))
            tr.SetLayer(pcbnew.B_Cu)
            tr.SetNet(b.FindNet("/O"))
            b.Add(tr)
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

    def test_a_test_point_is_only_placed_where_its_label_fits(self):
        """HW-008: every test point has a label on B.SilkS. Other-net tracks leave room for the pad and its track but none for the label."""
        pin = {"TP8": (43.0, 40.0)}
        rows = [((20.0, y), (60.0, y)) for y in (34.4, 35.8, 37.2, 38.6, 41.4, 42.8, 44.2, 45.6)]
        walls = [((x, 38.6), (x, 41.4)) for x in (35.0, 37.0, 39.0, 45.0, 47.0, 49.0)]
        res, _, _ = self.run_stage(pin, other_tracks=rows + walls)
        self.assertEqual(res["failed"], ["TP8"])
        res, _, _ = self.run_stage(pin, other_tracks=rows[:4] + walls)     # open below: the same pad and track, room for the label
        self.assertEqual(res["failed"], [])

    def test_without_a_pin_the_search_chooses(self):
        res, pos, _ = self.run_stage({})
        self.assertEqual(res["failed"], [])
        self.assertNotEqual(pos, (43.0, 42.0))

@unittest.skipIf(pcbnew is None, "pcbnew is not installed")
class ReservedLabelSpot(unittest.TestCase):
    """Copper added after the test points (repair.py) keeps out of the label spots: B.Cu tracks and vias, not F.Cu tracks."""

    def test_the_reserved_box_blocks_bottom_tracks_and_vias_only(self):
        b = pcbnew.BOARD()
        b.SetCopperLayerCount(4)
        model = RA.kit.Model(b)
        across = ((8.0, 10.0), (16.0, 10.0))
        model.reserve([(10.0, 9.2, 14.0, 10.8)])
        self.assertLess(model.track_gap("/N", "B.Cu", *across, 0.2), 0)
        self.assertGreater(model.track_gap("/N", "F.Cu", *across, 0.2), 0.5)
        self.assertLess(model.via_gap("/N", (13.8, 9.4)), 0)
        self.assertLess(model.via_gap("GND", (12.0, 10.0)), 0)
        self.assertGreater(model.track_gap("/N", "B.Cu", (8.0, 11.5), (16.0, 11.5), 0.2), 0.4)

    def test_the_steps_that_add_copper_read_the_boxes_from_the_test_point_report(self):
        with tempfile.TemporaryDirectory() as d:
            report = Path(d) / "sC.json"
            report.write_text(json.dumps({"tps": {"labels": [[10.0, 9.2, 14.0, 10.8]]}}), encoding="utf-8")
            model = RA.kit.Model(pcbnew.BOARD())
            with mock.patch.dict(os.environ, {"LABELS": str(report)}):
                model.reserve_from_env()
        self.assertEqual(len(model.tracks), 1)

    def test_the_placement_reports_the_reserved_boxes(self):
        case = PinnedTestPoint("test_the_test_point_goes_to_its_pinned_position_and_is_connected")
        res, _, _ = case.run_stage({"TP8": (43.0, 42.0)})
        self.assertEqual(len(res["labels"]), 1)
        x0, y0, x1, y1 = res["labels"][0]
        self.assertTrue(x1 - x0 > 1.5 and y1 - y0 > 0.9)


@unittest.skipIf(pcbnew is None, "pcbnew is not installed")
class PlacementOrder(unittest.TestCase):
    """A test point that finds no spot goes first in the next attempt, on a board loaded again (the placement changes the board)."""

    def test_a_failed_test_point_is_placed_first_in_the_next_attempt(self):
        orders = []

        def attempt(order):
            orders.append(order)
            return "board %d" % len(orders), {"ok": [], "failed": [] if order[0] == "TP3" else ["TP3"]}

        board, res = RA.place_in_best_order(["TP1", "TP2", "TP3"], attempt)
        self.assertEqual(orders, [["TP1", "TP2", "TP3"], ["TP3", "TP1", "TP2"]])
        self.assertEqual((board, res["failed"]), ("board 2", []))

    def test_it_gives_up_and_returns_the_attempt_with_the_fewest_failures(self):
        counts = iter([2, 1, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2])

        def attempt(order):
            n = next(counts)
            return n, {"ok": [], "failed": order[-n:]}

        board, res = RA.place_in_best_order(["TP1", "TP2", "TP3"], attempt)
        self.assertEqual((board, len(res["failed"])), (1, 1))


if __name__ == "__main__":
    unittest.main()
