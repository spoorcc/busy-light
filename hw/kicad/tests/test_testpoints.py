# SPDX-License-Identifier: Apache-2.0
"""Plan 11 S3, C6: test points TP1 to TP14 (HW-006): net, layer B.Cu, pad size, exclusion from BOM and CPL, a reference
text on B.SilkS and a minimum centre spacing. `pcb_testpoints.check` runs on synthetic boards here; on the finished board
it runs in the S5 acceptance (j). Needs pcbnew."""
import sys
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "gen"))
sys.path.insert(0, str(HERE))

try:
    import pcbnew

    import pcb_full
    import pcb_testpoints as T
except ImportError:      # pragma: no cover
    pcbnew = None


def add_tp(board, ref, net, x, y, layer="B.Cu", dia=1.5, bom=True, pos=True, label="B.SilkS", visible=True):
    fp = pcbnew.FOOTPRINT(board)
    fp.SetReference(ref)
    fp.SetPosition(pcb_full.vec(x, y))
    pad = pcbnew.PAD(fp)
    pad.SetNumber("1")
    pad.SetShape(pcbnew.PAD_SHAPE_CIRCLE)
    pad.SetAttribute(pcbnew.PAD_ATTRIB_SMD)
    ls = pcbnew.LSET()
    ls.AddLayer(pcbnew.B_Cu if layer == "B.Cu" else pcbnew.F_Cu)
    pad.SetLayerSet(ls)
    pad.SetSize(pcb_full.vec(dia, dia))
    pad.SetPosition(pcb_full.vec(x, y))
    ni = board.FindNet(net)
    if ni is None:
        ni = pcbnew.NETINFO_ITEM(board, net)
        board.Add(ni)
    pad.SetNet(ni)
    fp.Add(pad)
    board.Add(fp)
    if layer == "B.Cu":
        fp.Flip(pcb_full.vec(x, y), False)
        pad = next(iter(fp.Pads()))
        pad.SetNet(ni)
    attrs = pcbnew.FP_EXCLUDE_FROM_BOM if bom else 0
    attrs |= pcbnew.FP_EXCLUDE_FROM_POS_FILES if pos else 0
    fp.SetAttributes(fp.GetAttributes() | attrs)
    fp.Reference().SetLayer({"B.SilkS": pcbnew.B_SilkS, "B.Fab": pcbnew.B_Fab}[label])
    fp.Reference().SetVisible(visible)
    return fp


def good_board():
    b = pcbnew.BOARD()
    b.SetCopperLayerCount(4)
    expected = {"TP1": "+5V", "TP2": "+3V3", "TP3": "GND"}
    for i, (ref, net) in enumerate(expected.items()):
        add_tp(b, ref, net, 10.0 + 4.0 * i, 10.0)
    return b, expected


@unittest.skipIf(pcbnew is None, "pcbnew (KiCad Python) not available")
class Check(unittest.TestCase):
    def test_a_good_board_has_no_failure(self):
        b, expected = good_board()
        self.assertEqual(T.check(b, expected), [])

    def test_a_missing_test_point_fails(self):
        b, expected = good_board()
        self.assertTrue(any("TP9" in f and "missing" in f for f in T.check(b, {**expected, "TP9": "GND"})))

    def test_the_wrong_net_fails(self):
        b, expected = good_board()
        fails = T.check(b, {**expected, "TP1": "+3V3"})
        self.assertEqual(len(fails), 1)
        self.assertIn("TP1", fails[0])
        self.assertIn("net", fails[0])

    def test_a_top_side_test_point_fails(self):
        b, expected = good_board()
        add_tp(b, "TP4", "GND", 30.0, 10.0, layer="F.Cu")
        fails = T.check(b, {**expected, "TP4": "GND"})
        self.assertEqual(len(fails), 1)
        self.assertIn("B.Cu", fails[0])

    def test_a_small_pad_fails_and_1_0_mm_passes(self):
        b, expected = good_board()
        add_tp(b, "TP4", "GND", 30.0, 10.0, dia=0.8)
        add_tp(b, "TP5", "GND", 34.0, 10.0, dia=1.0)
        fails = T.check(b, {**expected, "TP4": "GND", "TP5": "GND"})
        self.assertEqual([f.split(":")[0] for f in fails], ["TP4"])

    def test_a_part_that_is_in_the_bom_or_the_cpl_fails(self):
        b, expected = good_board()
        add_tp(b, "TP4", "GND", 30.0, 10.0, bom=False)
        add_tp(b, "TP5", "GND", 34.0, 10.0, pos=False)
        fails = T.check(b, {**expected, "TP4": "GND", "TP5": "GND"})
        self.assertEqual(sorted(f.split(":")[0] for f in fails), ["TP4", "TP5"])
        self.assertTrue(any("BOM" in f for f in fails))
        self.assertTrue(any("CPL" in f or "position" in f for f in fails))

    def test_a_missing_label_fails_and_can_be_left_out_before_the_finisher_runs(self):
        b, expected = good_board()
        add_tp(b, "TP4", "GND", 30.0, 10.0, label="B.Fab")
        add_tp(b, "TP5", "GND", 34.0, 10.0, visible=False)
        exp = {**expected, "TP4": "GND", "TP5": "GND"}
        fails = T.check(b, exp)
        self.assertEqual(sorted(f.split(":")[0] for f in fails), ["TP4", "TP5"])
        self.assertEqual(T.check(b, exp, require_label=False), [])

    def test_spacing_below_2_5_mm_fails_and_exactly_2_5_passes(self):
        b = pcbnew.BOARD()
        b.SetCopperLayerCount(4)
        add_tp(b, "TP1", "GND", 10.0, 10.0)
        add_tp(b, "TP2", "GND", 12.4, 10.0)
        add_tp(b, "TP3", "GND", 20.0, 10.0)
        add_tp(b, "TP4", "GND", 22.5, 10.0)
        fails = T.check(b, dict.fromkeys(("TP1", "TP2", "TP3", "TP4"), "GND"))
        self.assertEqual(len(fails), 1)
        self.assertIn("TP1", fails[0])
        self.assertIn("TP2", fails[0])
        self.assertIn("2.5", fails[0])

    def test_the_expected_nets_of_the_netlist_cover_tp1_to_tp16(self):
        exp = T.expected_nets(HERE / "data" / "board.net")
        self.assertEqual(sorted(exp, key=lambda r: int(r[2:])), ["TP%d" % i for i in range(1, 17)])
        self.assertEqual((exp["TP13"], exp["TP14"]), ("/UART_TXD", "/UART_RXD"))
        self.assertEqual((exp["TP15"], exp["TP16"]), ("/VDD_U1", "GND"))
        self.assertEqual((exp["TP8"], exp["TP9"], exp["TP10"], exp["TP11"], exp["TP12"]),
                         ("VBUS_IC", "/CC_OUT1_N", "GND", "/VBUS_KS", "/VBUS_IC_KS"))


if __name__ == "__main__":
    unittest.main()
