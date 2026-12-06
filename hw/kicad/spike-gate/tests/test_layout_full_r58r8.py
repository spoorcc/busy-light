# SPDX-License-Identifier: Apache-2.0
"""Plan 11 S2 = plan 13 S4: the schematic generator under profile `r58r8` (no gate, R28, C55, C56, C59, TP8 to TP12, the Kelvin R22).

The sheet is built in its own process with P1_PROFILE=r58r8 (`layout_full.PLACE` is mutated by a build), so the tests run under any
profile of the test process. Facts that the netlist can show are read from the stored `tests/data/full-r58r8.net`; the stored file
is compared with a regenerated one when kicad-cli is present.
"""
import re
import sys
import tempfile
import unittest
from pathlib import Path

import pytest

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "src"))
sys.path.insert(0, str(HERE))
import custom_fp  # noqa: E402
from netlist_path import netlist_path  # noqa: E402
from test_layout_full_r58 import (A2_MM, FRAME_MARGIN_MM, HAVE_KICAD_CLI, Schematic, build_sheet, export_netlist,  # noqa: E402
                                  strip_design)

pytestmark = pytest.mark.r58r8

R8 = "r58r8"
GATE_PARTS = ("U3", "U4", "U14", "U15", "DZ14", "DZ15", "R_SU14", "R_SU15", "R_ILIM2", "R_ILIM3", "R2", "R3", "R4", "R5",
              "R18", "R19", "R14", "R15", "C24", "C25")
GATE_NETS = ("ILIM_STEP2_EN", "ILIM_STEP3_EN", "SEL_STEP2_GPIO", "SEL_STEP3_GPIO", "VDD_U14", "VDD_U15", "ILIM_D_U14", "ILIM_D_U15",
             "STEP2_EN_RB", "STEP3_EN_RB")


def netlist_nets(text):
    """{net name: [(ref, pad), ...]} of a KiCad s-expression netlist (names with the sheet prefix, as stored)."""
    out = {}
    for chunk in re.split(r"\(net\s*\(code", text[text.index("(nets"):])[1:]:
        name = re.search(r'\(name\s+"([^"]*)"\)', chunk).group(1)
        out[name] = re.findall(r'\(node\s*\(ref\s+"([^"]+)"\)\s*\(pin\s+"([^"]+)"\)', chunk)
    return out


def joined(pins_a, pins_b, removed):
    """True when some part not in `removed` has a pin in both pin sets (a resistor that bridges the two nets)."""
    a = {r for r, _ in pins_a} - set(removed)
    b = {r for r, _ in pins_b} - set(removed)
    return bool(a & b)


@unittest.skipIf(Schematic is None, "kiutils is not available")
class SheetR58R8(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.sch_path, cls.intent = build_sheet(R8, cls.tmp.name)
        cls.pin_net = {tuple(p): n for n, pins in cls.intent.items() for p in pins}
        cls.sch = Schematic.from_file(str(cls.sch_path))
        cls.refs = [next(p.value for p in s.properties if p.key == "Reference") for s in cls.sch.schematicSymbols]
        cls.nets = netlist_nets(netlist_path(R8).read_text())

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    # ---- parts
    def test_no_gate_part_is_drawn_and_no_gate_net_exists(self):
        self.assertEqual(sorted(set(GATE_PARTS) & set(self.refs)), [])
        self.assertEqual(sorted(set(GATE_NETS) & set(self.intent)), [])
        names = {n.lstrip("/") for n in self.nets}
        self.assertEqual(sorted(set(GATE_NETS) & names), [])

    def test_references_are_unique_and_the_new_parts_are_drawn(self):
        self.assertEqual(len(self.refs), len(set(self.refs)))
        for ref in ("R28", "C55", "C56", "C59", "TP8", "TP9", "TP10", "TP11", "TP12"):
            self.assertIn(ref, self.refs)
        for ref in ("C57", "C58"):
            self.assertNotIn(ref, self.refs)       # plan 11 C3: the references stay unassigned

    def test_the_sheet_is_a2_and_every_symbol_and_label_lies_inside_the_frame(self):
        self.assertEqual(self.sch.paper.paperSize, "A2")
        w, h = A2_MM
        items = [(s.position.X, s.position.Y) for s in self.sch.schematicSymbols]
        items += [(lb.position.X, lb.position.Y) for lb in self.sch.labels]
        for x, y in items:
            self.assertTrue(FRAME_MARGIN_MM <= x <= w - FRAME_MARGIN_MM and FRAME_MARGIN_MM <= y <= h - FRAME_MARGIN_MM, (x, y))

    # ---- R_ILIM1 (plan 13)
    def test_r_ilim1_is_the_only_ilim_resistor(self):
        self.assertEqual({k for k, v in self.pin_net.items() if v == "ILIM"}, {("U7", "5"), ("R_ILIM1", "1")})
        self.assertEqual(self.pin_net[("R_ILIM1", "2")], "GND")
        import layout_full
        self.assertEqual(layout_full.REV8_ILIM1_VALUE, "16.2k 0.1%")

    # ---- R28 (plan 11 C1)
    def test_r28_parallels_r1_and_either_one_alone_keeps_the_pull_up(self):
        cc, vbus_ic = self.nets["/CC_OUT1_N"], self.nets["VBUS_IC"]
        self.assertTrue(joined(cc, vbus_ic, removed=()))
        self.assertTrue(joined(cc, vbus_ic, removed=("R1",)), "R28 alone must pull /CC_OUT1_N up")
        self.assertTrue(joined(cc, vbus_ic, removed=("R28",)), "R1 alone must pull /CC_OUT1_N up")
        self.assertFalse(joined(cc, vbus_ic, removed=("R1", "R28")))

    def test_the_connectivity_helper_fails_a_single_resistor_netlist(self):
        """The test above must be able to fail: with only R1 on the net, removing R1 breaks the pull-up."""
        cc = [p for p in self.nets["/CC_OUT1_N"] if p[0] != "R28"]
        vbus_ic = [p for p in self.nets["VBUS_IC"] if p[0] != "R28"]
        self.assertFalse(joined(cc, vbus_ic, removed=("R1",)))

    # ---- bypass capacitors (plan 11 C2, C3)
    def test_the_three_bypass_capacitors_are_on_3v3_and_gnd(self):
        for ref in ("C55", "C56", "C59"):
            self.assertEqual((self.pin_net[(ref, "1")], self.pin_net[(ref, "2")]), ("+3V3", "GND"), ref)

    # ---- test points (plan 11 C6)
    def test_test_point_nets(self):
        want = {"TP8": "VBUS_IC", "TP9": "CC_OK_1A5", "TP10": "GND", "TP11": "VBUS_KS", "TP12": "VBUS_IC_KS"}
        for ref, net in want.items():
            self.assertEqual(self.pin_net[(ref, "1")], net, ref)

    def test_test_points_are_not_in_the_bom(self):
        tps = [s for s in self.sch.schematicSymbols if any(p.key == "Reference" and p.value.startswith("TP") for p in s.properties)]
        self.assertEqual(len(tps), 12)
        self.assertTrue(all(s.inBom is False for s in tps))

    # ---- R22 Kelvin (plan 11 C5)
    def test_r22_symbol_has_the_pins_of_the_kelvin_table(self):
        sym = next(s for s in self.sch.libSymbols if s.entryName == "R_SHUNT_KELVIN" or s.libId.endswith("R_SHUNT_KELVIN"))
        drawn = {p.number: p.name for u in sym.units for p in u.pins}
        want = {pad: net.lstrip("/") for _pin, pad, net in custom_fp.R22_KELVIN_PINS}
        self.assertEqual(drawn, want)

    def test_r22_nets_follow_the_kelvin_table(self):
        for _pin, pad, net in custom_fp.R22_KELVIN_PINS:
            self.assertEqual(self.pin_net[("R22", pad)], net.lstrip("/"), pad)

    def test_each_sense_net_has_exactly_two_pads(self):
        for net, tp in (("/VBUS_KS", "TP11"), ("/VBUS_IC_KS", "TP12")):
            self.assertEqual(len(self.nets[net]), 2, net)
            self.assertEqual({r for r, _ in self.nets[net]}, {"R22", tp})

    def test_r22_footprint_and_value(self):
        import layout_full
        self.assertEqual(layout_full.build_parts(R8)["R22"][2:], ("CUSTOM:R_1206_Kelvin", "5m 1% 1W"))
        self.assertEqual(layout_full.build_parts("r58")["R22"][2], "Resistor_SMD:R_1206_3216Metric")

    # ---- SW1 is the Omron B3U-1000P (plan 11 C8, ADR-0026)
    def test_sw1_is_the_b3u_under_r58r8_and_the_tl3342_under_r58(self):
        import layout_full
        sym_lib, sym, fp, value = layout_full.build_parts(R8)["SW1"]
        self.assertEqual((sym_lib, sym, fp, value), ("Switch", "SW_Push", "Button_Switch_SMD:SW_SPST_B3U-1000P", "B3U-1000P"))
        self.assertEqual(layout_full.build_parts("r58")["SW1"][2:], ("Button_Switch_SMD:SW_SPST_TL3342", "Button"))

    def test_sw1_netlist_part_is_the_b3u_with_two_pads_on_the_button_nets(self):
        text = netlist_path(R8).read_text()
        self.assertIn("SW_SPST_B3U-1000P", text)
        self.assertNotIn("SW_SPST_TL3342", text)
        self.assertEqual({p for (r, p) in self.pin_net if r == "SW1"}, {"1", "2"})
        self.assertEqual(self.pin_net[("SW1", "2")], "GND")

    def test_sw1_sourcing_fields_reach_the_sheet(self):
        sw1 = next(s for s in self.sch.schematicSymbols if next(p.value for p in s.properties if p.key == "Reference") == "SW1")
        fields = {p.key: p.value for p in sw1.properties}
        self.assertEqual((fields["MPN"], fields["LCSC"]), ("B3U-1000P", "C231329"))

    # ---- MCU pins freed by the gate (owner decision 3: one-pin nets stay unnamed)
    def test_the_four_freed_gpio_pins_have_no_net_and_are_not_left_open(self):
        import layout_full
        text = netlist_path(R8).read_text()
        for gpio in ("GPIO3", "GPIO10", "GPIO20", "GPIO21"):
            pad = layout_full.pads("U9", gpio)[0]
            self.assertNotIn(("U9", pad), self.pin_net, gpio)
            self.assertRegex(text, r'unconnected-\(U9-%s[^"]*-Pad%s\)' % (gpio, pad), gpio)

    def test_every_gpio_in_use_is_listed(self):
        import layout_full
        used = {p for r, p in self.pin_net if r == "U9"} - set(layout_full.pads("U9", "GND")) - {"3"}
        self.assertEqual(used, {layout_full.pads("U9", n)[0] for n in (
            "GPIO0", "GPIO5", "GPIO6", "GPIO7", "GPIO18", "GPIO19", "GPIO9", "GPIO2", "GPIO8", "EN")})

    def test_no_named_net_has_a_single_pin(self):
        single = sorted(n for n, pins in self.nets.items() if not n.startswith("unconnected-") and len(pins) < 2)
        self.assertEqual(single, [], "owner decision 2026-12-05 (3): one-pin nets stay unnamed")

    # ---- what stays of the hold-off chain and the readback
    def test_gate_ok_readback_is_hold_ok_and_fault_n_on_gpio6(self):
        self.assertEqual({k for k, v in self.pin_net.items() if v == "HOLD_OK"}, {("U5", "1"), ("R6", "2"), ("U10", "2")})
        self.assertEqual({k for k, v in self.pin_net.items() if v == "FAULT_N"}, {("U7", "4"), ("R8", "2"), ("U10", "1"), ("TP7", "1")})
        self.assertEqual({k for k, v in self.pin_net.items() if v == "GATE_OK_RB"}, {("U10", "4"), ("U9", "20")})
        self.assertEqual(self.pin_net[("U9", "20")], "GATE_OK_RB")      # GPIO6 is pad 20

    def test_u2_output_reaches_gpio0_through_r23_and_tp9(self):
        members = {k for k, v in self.pin_net.items() if v == "CC_OK_1A5"}
        self.assertEqual({r for r, _ in members}, {"U2", "R23", "TP9"})
        self.assertIn(("U2", "4"), members)
        self.assertIn(("TP9", "1"), members)

    # ---- stored netlist
    def test_counts_of_the_stored_netlist(self):
        text = netlist_path(R8).read_text()
        self.assertEqual(len(re.findall(r"\(comp\b", text)), 133)
        self.assertEqual(len({n for n in self.nets if not n.startswith("unconnected-")}), 70)

    @unittest.skipUnless(HAVE_KICAD_CLI, "kicad-cli is not available")
    def test_regenerated_netlist_equals_the_stored_one(self):
        net = export_netlist(self.sch_path, Path(self.tmp.name) / "kicad.net")
        self.assertEqual(strip_design(net), strip_design(netlist_path(R8).read_text()))

    @unittest.skipUnless(HAVE_KICAD_CLI, "kicad-cli is not available")
    def test_strict_erc_has_no_error(self):
        import subprocess
        rpt = Path(self.tmp.name) / "erc.rpt"
        subprocess.run(["kicad-cli", "sch", "erc", "--format", "report", "--severity-error", "-o", str(rpt), str(self.sch_path)],
                       check=True, capture_output=True)
        self.assertEqual(re.findall(r"^\[(\w+)\]: (.*)$", rpt.read_text(), re.M), [])

    def test_two_builds_are_identical(self):
        with tempfile.TemporaryDirectory() as other:
            sch2, _ = build_sheet(R8, other)
            self.assertEqual(self.sch_path.read_bytes(), sch2.read_bytes())


if __name__ == "__main__":
    unittest.main()
