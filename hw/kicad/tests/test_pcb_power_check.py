# SPDX-License-Identifier: Apache-2.0
"""Plan 08 step 3 (HW-017, RV-014 finding 9): the power check follows the VBUS split at R22.

The cases must name pads that sit on the case's own net in the full-board netlist, otherwise the effective-resistance
solver finds no path and every routing run gets the same "no path" failure in the picker.
"""
import json
import sys
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "gen"))
sys.path.insert(0, str(HERE))
from netlist_path import netlist_path  # noqa: E402

try:
    import pcb_power_check as PC
    import pcb_full
except ImportError as e:     # pcbnew, numpy or scipy missing
    PC = None
    WHY = str(e)
try:
    import pcbnew
except ImportError:
    pcbnew = None

NETLIST = netlist_path()


@unittest.skipIf(PC is None, "pcb_power_check needs pcbnew, numpy and scipy")
class VbusSplit(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.comps, cls.nets = pcb_full.read_netlist(str(NETLIST))
        cls.pin_net = {(r, p): n for n, nodes in cls.nets.items() for r, p in nodes}

    def test_two_input_cases_in_series(self):
        self.assertEqual(PC.CASES["VBUS"][0], ("J1", None))
        self.assertEqual(PC.CASES["VBUS"][1], ("R22", "1"))
        self.assertEqual(PC.CASES["VBUS_IC"][0], ("R22", "2"))
        self.assertEqual(PC.CASES["VBUS_IC"][1], ("U7", "1"))
        self.assertEqual(PC.CASES["VBUS"][2], PC.CASES["VBUS_IC"][2])          # the same current flows through both

    def test_input_path_sum_with_the_jumper(self):
        """RV-016 row 14: numbers of the first stored board of 2026-11-20 (VBUS 23.9 mV, VBUS_IC 44.1 mV at 1.5 A)."""
        doc = PC.input_path({"VBUS": {"drop_mv": 23.9, "current_a": 1.5}, "VBUS_IC": {"drop_mv": 44.1, "current_a": 1.5}})
        self.assertEqual(doc["copper_drop_mv"], 68.0)
        self.assertEqual(doc["drop_with_r22_10_mohm_mv"], 83.0)
        self.assertEqual(doc["drop_with_r22_20_mohm_mv"], 98.0)
        self.assertIs(doc["within_budget"], True)                 # 83.0 mV <= 100 mV (HW-017 amendment 2026-11-22)
        over = PC.input_path({"VBUS": {"drop_mv": 50.0, "current_a": 1.5}, "VBUS_IC": {"drop_mv": 40.0, "current_a": 1.5}})
        self.assertIs(over["within_budget"], False)               # 90 + 15 = 105 mV
        self.assertIsNone(PC.input_path({"VBUS": {"drop_mv": None, "current_a": 1.5}}))

    def test_case_pads_are_on_the_case_net(self):
        for net, (src, dst, _amps, _basis) in PC.CASES.items():
            for ref, pad in (src, dst):
                if pad is None:      # all pads of the ref that are on this net
                    self.assertTrue(any(r == ref and n.lstrip("/") == net for (r, _p), n in self.pin_net.items()), (net, ref))
                else:
                    self.assertEqual(self.pin_net[(ref, pad)].lstrip("/"), net, (net, ref, pad))


@unittest.skipIf(PC is None, "pcb_power_check needs pcbnew, numpy and scipy")
@unittest.skipIf(PC is None, "pcb_power_check needs pcbnew, numpy and scipy")
class ReportCases(unittest.TestCase):
    """Plan 11 S3, C2: report-only far-load +3V3 cases. The module case shrinks from 23.4 mm to about 8 mm with the new
    placement, so its drop falls without a whole-net improvement; the far loads (U2, U10) keep the long trunk visible."""

    def test_the_report_cases_run_from_u8_pin_5_to_the_3v3_pad_of_u2_and_u10(self):
        rc = PC.report_cases()
        self.assertEqual(sorted(rc), ["+3V3:U10", "+3V3:U2"])
        for key, (src, dst, amps, basis) in rc.items():
            self.assertEqual(src, ("U8", "5"))
            self.assertEqual(dst, (key.split(":")[1], "5"))
            self.assertEqual(amps, PC.CASES["+3V3"][2])         # 0.5 A as the stored +3V3 case
            self.assertIn("report only", basis)

    def test_the_report_pads_are_on_the_3v3_net_of_the_netlist(self):
        comps, nets = pcb_full.read_netlist(str(netlist_path()))
        pin_net = {(r, p): n for n, nodes in nets.items() for r, p in nodes}
        gone = set()
        for key, (src, dst, _a, _b) in PC.report_cases().items():
            for ref, pad in (src, dst):
                if ref not in comps:                             # U10 left the board (ADR-0036); its report case gives no value
                    gone.add(ref)
                    continue
                self.assertEqual(pin_net[(ref, pad)], PC.case_net(key), (key, ref, pad))
        self.assertEqual(gone, {"U10"})                          # pcb_power_check.py is hash-controlled: the owner removes it

    def test_report_cases_are_not_in_the_cases_that_the_consumers_read(self):
        self.assertFalse(set(PC.report_cases()) & set(PC.cases()))

    def test_a_failing_report_case_fails_neither_consumer(self):
        import pcb_pick
        doc = {"nets": {"+3V3": {"within_50mv": True, "full_width_path": True}},
               "report": {"+3V3:U2": {"within_50mv": False, "full_width_path": False}}}
        self.assertEqual(pcb_pick.power_fails_from(json.dumps(doc)), 0)
        script = (Path(__file__).resolve().parents[3] / "scripts" / "fab.sh").read_text(encoding="utf-8")
        self.assertIn('json.load(open(sys.argv[1], encoding="utf-8"))["nets"]', script)
        self.assertNotIn("report", script.split("# Placement rules")[0].split("== power check")[1])


@unittest.skipIf(PC is None or pcbnew is None, "pcb_power_check needs pcbnew, numpy and scipy")
class TrunkLength(unittest.TestCase):
    """The length in mm of the shortest path of +3V3 track and via segments between two pads."""

    @staticmethod
    def board(tracks, vias=(), pads=((0.0, 0.0), (10.0, 0.0))):
        import pcbnew
        mm = pcbnew.FromMM
        b = pcbnew.BOARD()
        b.SetCopperLayerCount(4)
        net = pcbnew.NETINFO_ITEM(b, "+3V3")
        b.Add(net)
        for ref, (x, y) in zip(("A", "B"), pads, strict=True):
            fp = pcbnew.FOOTPRINT(b)
            fp.SetReference(ref)
            pad = pcbnew.PAD(fp)
            pad.SetNumber("1")
            pad.SetShape(pcbnew.PAD_SHAPE_RECT)
            pad.SetAttribute(pcbnew.PAD_ATTRIB_SMD)
            pad.SetLayerSet(pcbnew.PAD.SMDMask())
            pad.SetSize(pcbnew.VECTOR2I(mm(1.0), mm(1.0)))
            pad.SetPosition(pcbnew.VECTOR2I(mm(x), mm(y)))
            pad.SetNet(net)
            fp.Add(pad)
            b.Add(fp)
        for x0, y0, x1, y1, layer in tracks:
            t = pcbnew.PCB_TRACK(b)
            t.SetStart(pcbnew.VECTOR2I(mm(x0), mm(y0)))
            t.SetEnd(pcbnew.VECTOR2I(mm(x1), mm(y1)))
            t.SetWidth(mm(0.3))
            t.SetLayer(layer)
            t.SetNet(net)
            b.Add(t)
        for x, y in vias:
            v = pcbnew.PCB_VIA(b)
            v.SetPosition(pcbnew.VECTOR2I(mm(x), mm(y)))
            v.SetWidth(mm(0.6))
            v.SetDrill(mm(0.3))
            v.SetNet(net)
            b.Add(v)
        return b

    def test_two_tracks_in_series_add_up(self):
        import pcbnew
        b = self.board([(0, 0, 4, 0, pcbnew.F_Cu), (4, 0, 10, 0, pcbnew.F_Cu)])
        self.assertAlmostEqual(PC.trunk_length_mm(b, "+3V3", ("A", "1"), ("B", "1")), 10.0, places=3)

    def test_the_shortest_of_two_routes_counts(self):
        import pcbnew
        b = self.board([(0, 0, 10, 0, pcbnew.F_Cu), (0, 0, 0, 8, pcbnew.F_Cu), (0, 8, 10, 8, pcbnew.F_Cu),
                        (10, 8, 10, 0, pcbnew.F_Cu)])
        self.assertAlmostEqual(PC.trunk_length_mm(b, "+3V3", ("A", "1"), ("B", "1")), 10.0, places=3)

    def test_a_via_joins_two_layers_without_length(self):
        import pcbnew
        b = self.board([(0, 0, 5, 0, pcbnew.F_Cu), (5, 0, 5, 3, pcbnew.B_Cu), (5, 3, 10, 0, pcbnew.F_Cu)],
                       vias=[(5.0, 0.0), (5.0, 3.0)])      # the pads are SMD pads on F.Cu: the way down and up needs two vias
        self.assertAlmostEqual(PC.trunk_length_mm(b, "+3V3", ("A", "1"), ("B", "1")), 5.0 + 3.0 + 34.0**0.5, places=3)

    def test_tracks_on_two_layers_without_a_via_are_not_joined(self):
        import pcbnew
        b = self.board([(0, 0, 5, 0, pcbnew.F_Cu), (5, 0, 5, 3, pcbnew.B_Cu), (5, 3, 10, 0, pcbnew.F_Cu)])
        self.assertIsNone(PC.trunk_length_mm(b, "+3V3", ("A", "1"), ("B", "1")))

    def test_no_track_gives_none_not_zero(self):
        self.assertIsNone(PC.trunk_length_mm(self.board([]), "+3V3", ("A", "1"), ("B", "1")))


class RingCases(unittest.TestCase):
    """Plan 08 section S item 4: ring supply cases `<net>:<name>` for the active profile only. Each carries the whole ring current
    (1.72 A, the HW-020 limit maximum) from U7 pin 6 to the VDD pad 4 of an end or centre LED, as a screening bound."""

    RING_KEYS = ["+5V:D1", "+5V:D16", "+5V:D17", "+5V:D32", "+5V:D33", "+5V:D34", "+5V:D35", "+5V:D36"]

    def test_the_ring_cases_are_added_to_the_net_cases(self):
        self.assertEqual(sorted(PC.ring_cases()), sorted(self.RING_KEYS))
        self.assertEqual(sorted(PC.cases()), sorted(list(PC.CASES) + self.RING_KEYS))

    def test_each_case_runs_from_u7_pin_6_to_pad_4_of_its_led_with_the_whole_ring_current(self):
        for key, (src, dst, amps, basis) in PC.ring_cases().items():
            self.assertEqual(src, ("U7", "6"))
            self.assertEqual(dst, (key.split(":", 1)[1], "4"))
            self.assertAlmostEqual(amps, 1.72)
            self.assertIn("screening", basis)
            self.assertIn("HW-020", basis)

    def test_the_ring_current_is_the_hw020_limit_maximum_and_not_tied_to_a_gate_step(self):
        sys.path.insert(0, str(HERE.parents[1] / "sim" / "scripts"))
        import power_budget
        self.assertAlmostEqual(PC.RING_CURRENT_A * 1000.0, power_budget.BRACKET_MA[1])
        self.assertEqual(PC.HW020_MAX_A, PC.RING_CURRENT_A)

    def test_the_input_cases_carry_the_hw020_maximum_and_say_so(self):
        for net in ("VBUS", "VBUS_IC"):
            self.assertAlmostEqual(PC.CASES[net][2], PC.HW020_MAX_A)
            self.assertIn("HW-020", PC.CASES[net][3])
            self.assertNotIn("HW-010", PC.CASES[net][3])

    def test_the_net_of_a_key_is_the_part_before_the_colon(self):
        self.assertEqual(PC.case_net("+5V:D1"), "+5V")
        self.assertEqual(PC.case_net("VBUS_IC"), "VBUS_IC")
        for key in PC.cases():
            self.assertIn(PC.case_net(key), PC.CASES)                       # the net has a width and a plane

    def test_the_case_pads_are_on_the_plus_5v_net_of_the_netlist(self):
        comps, nets = pcb_full.read_netlist(str(netlist_path()))
        pin_net = {(r, p): n for n, nodes in nets.items() for r, p in nodes}
        for key, (src, dst, _a, _b) in PC.ring_cases().items():
            for ref, pad in (src, dst):
                self.assertEqual(pin_net[(ref, pad)], PC.case_net(key), (key, ref, pad))

    # ---- synthetic boards: U7 pin 6 and D1 pad 4 on +5V, 20 mm apart
    @staticmethod
    def board(thin_track, plane):
        import pcbnew
        mm = pcbnew.FromMM
        b = pcbnew.BOARD()
        b.SetCopperLayerCount(4)
        net = pcbnew.NETINFO_ITEM(b, "+5V")
        b.Add(net)
        for ref, num, x in (("U7", "6", 10.0), ("D1", "4", 30.0)):
            fp = pcbnew.FOOTPRINT(b)
            fp.SetReference(ref)
            pad = pcbnew.PAD(fp)
            pad.SetNumber(num)
            pad.SetShape(pcbnew.PAD_SHAPE_RECT)
            pad.SetAttribute(pcbnew.PAD_ATTRIB_SMD)
            pad.SetLayerSet(pcbnew.PAD.SMDMask())
            pad.SetSize(pcbnew.VECTOR2I(mm(1.0), mm(1.0)))
            pad.SetPosition(pcbnew.VECTOR2I(mm(x), mm(10.0)))
            pad.SetNet(net)
            fp.Add(pad)
            b.Add(fp)
        if thin_track:
            tr = pcbnew.PCB_TRACK(b)
            tr.SetStart(pcbnew.VECTOR2I(mm(10.0), mm(10.0)))
            tr.SetEnd(pcbnew.VECTOR2I(mm(30.0), mm(10.0)))
            tr.SetWidth(mm(0.1))
            tr.SetLayer(pcbnew.F_Cu)
            tr.SetNet(net)
            b.Add(tr)
        edge = pcbnew.PCB_SHAPE(b)
        edge.SetShape(pcbnew.SHAPE_T_RECT)
        edge.SetStart(pcbnew.VECTOR2I(mm(5.0), mm(5.0)))
        edge.SetEnd(pcbnew.VECTOR2I(mm(35.0), mm(15.0)))
        edge.SetLayer(pcbnew.Edge_Cuts)
        b.Add(edge)
        if plane:
            for x in (10.0, 30.0):
                via = pcbnew.PCB_VIA(b)
                via.SetPosition(pcbnew.VECTOR2I(mm(x), mm(10.0)))
                via.SetWidth(mm(0.6))
                via.SetDrill(mm(0.3))
                via.SetNet(net)
                b.Add(via)
            z = pcbnew.ZONE(b)
            z.SetLayer(pcbnew.In2_Cu)
            z.SetNet(net)
            ol = z.Outline()
            ol.NewOutline()
            for x, y in ((6.0, 6.0), (34.0, 6.0), (34.0, 14.0), (6.0, 14.0)):
                ol.Append(mm(x), mm(y))
            b.Add(z)
            pcbnew.ZONE_FILLER(b).Fill(b.Zones())
        return b

    def result(self, board):
        ras = PC.Raster(board)
        layers = [board.GetLayerName(l) for l in board.GetEnabledLayers().CuStack()]
        return PC.case_result(board, ras, layers, "+5V:D1", PC.ring_cases()["+5V:D1"])

    def test_a_ring_pad_joined_by_one_thin_track_is_over_the_50_mv_target(self):
        res = self.result(self.board(thin_track=True, plane=False))
        self.assertIs(res["within_50mv"], False, res)
        self.assertGreater(res["drop_mv"], 50.0)
        self.assertAlmostEqual(res["current_a"], 1.72)

    def main_result(self, layers):
        import contextlib
        import io
        import pcbnew
        import tempfile
        b = self.board(thin_track=False, plane=layers == 4)
        b.SetCopperLayerCount(layers)
        with tempfile.TemporaryDirectory() as t:
            f = str(Path(t) / "b.kicad_pcb")
            pcbnew.SaveBoard(f, b)
            with contextlib.redirect_stdout(io.StringIO()):
                return PC.main(f)

    def test_a_two_layer_board_reports_no_planes_and_runs_the_cases_on_the_outer_layers(self):
        """Plan 22 S3 item 8: no In1/In2 planes; `mode` says two-layer and `planes` says not applicable."""
        res = self.main_result(2)
        self.assertEqual(res["mode"], "two-layer")
        self.assertEqual(list(res["planes"]), ["not_applicable"])
        self.assertIn("nets", res)

    def test_a_four_layer_board_keeps_the_plane_report(self):
        res = self.main_result(4)
        self.assertEqual(res["mode"], "four-layer")
        self.assertEqual(set(res["planes"]), {"In1.Cu", "In2.Cu"})

    def test_an_intact_plane_gives_a_short_path_under_the_target(self):
        res = self.result(self.board(thin_track=False, plane=True))
        self.assertIs(res["within_50mv"], True, res)
        self.assertLess(res["drop_mv"], 50.0)

    def test_a_ring_case_has_no_full_width_rule_and_is_not_a_failure_for_the_consumers(self):
        """The plane carries the ring current and a stub carries one LED: full_width_path and min_path_width_mm are null (not
        assessed). The consumers (fab.sh, ci_hw.sh, pcb_pick.py) fail on `is False` only; the 50 mV target decides."""
        res = self.result(self.board(thin_track=False, plane=True))
        self.assertIsNone(res["full_width_path"])
        self.assertIsNone(res["min_path_width_mm"])
        self.assertIsNone(res["nominal_width_path"])

    def test_the_result_of_a_plain_net_is_unchanged(self):
        """A net case (`+5V`, not `+5V:D1`) keeps its full-width rule and its width record."""
        b = self.board(thin_track=True, plane=False)
        ras = PC.Raster(b)
        layers = [b.GetLayerName(x) for x in b.GetEnabledLayers().CuStack()]
        res = PC.case_result(b, ras, layers, "+5V", (("U7", "6"), ("D1", "4"), 1.0, "test"))
        for key in ("resistance_mohm", "current_a", "drop_mv", "basis", "within_50mv", "full_width_path", "nominal_width_path",
                    "min_path_width_mm"):
            self.assertIn(key, res)
        self.assertIs(res["full_width_path"], False)                      # 0.1 mm track is under 0.75 x 0.6 mm
        self.assertAlmostEqual(res["min_path_width_mm"], 0.45)
        self.assertIsNone(res["nominal_width_path"])                      # only the two input-path nets have it


if __name__ == "__main__":
    unittest.main()


@unittest.skipIf(PC is None, "pcb_power_check needs pcbnew, numpy and scipy")
class FullWidthPath(unittest.TestCase):
    """Batch p1b7 (2026-11-19): the clean-up joined U7 pin 6 to the regulator through 0.15 mm track; the drop alone did not
    show it (29 mV at a 0.05 mm grid). The check solves each case again without the tracks narrower than
    WIDTH_SHARE x NET_WIDTH: no path then means the current needs a thin track."""

    def board(self, width):
        import pcbnew
        b = pcbnew.BOARD()
        b.SetCopperLayerCount(4)
        net = pcbnew.NETINFO_ITEM(b, "+5V")
        b.Add(net)
        for ref, x in (("A", 10.0), ("B", 20.0)):
            fp = pcbnew.FOOTPRINT(b)
            fp.SetReference(ref)
            pad = pcbnew.PAD(fp)
            pad.SetNumber("1")
            pad.SetShape(pcbnew.PAD_SHAPE_RECT)
            pad.SetAttribute(pcbnew.PAD_ATTRIB_SMD)
            pad.SetLayerSet(pcbnew.PAD.SMDMask())
            pad.SetSize(pcbnew.VECTOR2I(pcbnew.FromMM(1.0), pcbnew.FromMM(1.0)))
            pad.SetPosition(pcbnew.VECTOR2I(pcbnew.FromMM(x), pcbnew.FromMM(10.0)))
            pad.SetNet(net)
            fp.Add(pad)
            b.Add(fp)
        tr = pcbnew.PCB_TRACK(b)
        tr.SetStart(pcbnew.VECTOR2I(pcbnew.FromMM(10.0), pcbnew.FromMM(10.0)))
        tr.SetEnd(pcbnew.VECTOR2I(pcbnew.FromMM(20.0), pcbnew.FromMM(10.0)))
        tr.SetWidth(pcbnew.FromMM(width))
        tr.SetLayer(pcbnew.F_Cu)
        tr.SetNet(net)
        b.Add(tr)
        edge = pcbnew.PCB_SHAPE(b)
        edge.SetShape(pcbnew.SHAPE_T_RECT)
        edge.SetStart(pcbnew.VECTOR2I(pcbnew.FromMM(5.0), pcbnew.FromMM(5.0)))
        edge.SetEnd(pcbnew.VECTOR2I(pcbnew.FromMM(25.0), pcbnew.FromMM(15.0)))
        edge.SetLayer(pcbnew.Edge_Cuts)
        b.Add(edge)
        return b

    def path(self, width):
        b = self.board(width)
        ras = PC.Raster(b)
        layers = [b.GetLayerName(l) for l in b.GetEnabledLayers().CuStack()]
        r = PC.effective_resistance(b, ras, "+5V", ("A", "1"), ("B", "1"), layers, min_width=PC.min_path_width("+5V"))
        return r is not None and r != float("inf")

    def test_net_width_track_is_a_full_width_path(self):
        self.assertTrue(self.path(0.6))

    def test_neck_down_to_the_share_is_kept(self):
        self.assertTrue(self.path(0.45))

    def test_default_width_track_is_not(self):
        self.assertFalse(self.path(0.15))

    def test_min_width_per_case_net(self):
        import pcb_rules
        for net in PC.CASES:
            self.assertAlmostEqual(PC.min_path_width(net), PC.WIDTH_SHARE * pcb_rules.NET_WIDTH[net])

    def test_the_stored_board_is_measured_against_the_generator_widths(self):
        """Plan 22 S3 item 6 made NET_WIDTH 0.65 mm for VBUS and VBUS_IC. The stored board has U16 since plan 22 S5, so it is measured
        against that table; a board that still has U6 (an old board) keeps the 0.6 mm of `pcb_rules.STORED_NET_WIDTH`."""
        import pcb_rules
        import pcbnew
        stored = pcbnew.LoadBoard(str(Path(__file__).resolve().parent.parent / "board" / "busy_light.kicad_pcb"))
        self.assertFalse(PC.is_stored_board(stored))
        old = pcbnew.BOARD()
        fp = pcbnew.FOOTPRINT(old)
        fp.SetReference("U6")
        old.Add(fp)
        self.assertTrue(PC.is_stored_board(old))
        self.assertFalse(PC.is_stored_board(pcbnew.BOARD()))
        self.assertAlmostEqual(PC.min_path_width("VBUS", old), PC.WIDTH_SHARE * 0.6)
        self.assertAlmostEqual(PC.min_path_width("VBUS", stored), PC.WIDTH_SHARE * pcb_rules.NET_WIDTH["VBUS"])
        self.assertEqual(pcb_rules.NET_WIDTH["VBUS"], 0.65)
        self.assertEqual(pcb_rules.net_width_for("+5V", True), pcb_rules.NET_WIDTH["+5V"])
