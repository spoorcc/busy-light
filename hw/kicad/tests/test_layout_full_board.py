# SPDX-License-Identifier: Apache-2.0
"""Plan 11 S2 = plan 13 S4: the schematic generator for the board (no gate, R28, C55, C56, TP8 to TP12, the Kelvin R22).

The sheet is built in its own process (`layout_full.PLACE` is mutated by a build), so the tests run under any
profile of the test process. Facts that the netlist can show are read from `tests/data/board-generated.net`; this file is
compared with a regenerated one when kicad-cli is present.
"""
import re
import sys
import tempfile
import unittest
from pathlib import Path


HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "gen"))
sys.path.insert(0, str(HERE))
import custom_fp  # noqa: E402
import part_pins  # noqa: E402
import led_cells as LC  # noqa: E402
from sheet_build import (A2_MM, FRAME_MARGIN_MM, HAVE_KICAD_CLI, LED_DIN, LED_DOUT, LED_VDD, LED_VSS,  # noqa: E402
                         Schematic, build_sheet, export_netlist, strip_design)


GENERATED = HERE / "data" / "board-generated.net"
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
class Sheet(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.sch_path, cls.intent = build_sheet(cls.tmp.name)
        cls.pin_net = {tuple(p): n for n, pins in cls.intent.items() for p in pins}
        cls.sch = Schematic.from_file(str(cls.sch_path))
        cls.refs = [next(p.value for p in s.properties if p.key == "Reference") for s in cls.sch.schematicSymbols]
        cls.nets = netlist_nets(GENERATED.read_text())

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
        for ref in ("R28", "C55", "C61", "R30", "R31", "R32", "TP8", "TP9", "TP10", "TP11", "TP12", "TP15", "TP16"):
            self.assertIn(ref, self.refs)
        for ref in ("C57", "C58"):
            self.assertNotIn(ref, self.refs)       # plan 11 C3: the references stay unassigned
        for ref in ("U2", "C56", "DZ1", "R29"):
            self.assertNotIn(ref, self.refs)       # plan 34: removed by the owner

    def test_the_sheet_is_a2_and_every_symbol_and_label_lies_inside_the_frame(self):
        self.assertEqual(self.sch.paper.paperSize, "A2")
        w, h = A2_MM
        items = [(s.position.X, s.position.Y) for s in self.sch.schematicSymbols]
        items += [(lb.position.X, lb.position.Y) for lb in self.sch.labels]
        for x, y in items:
            self.assertTrue(FRAME_MARGIN_MM <= x <= w - FRAME_MARGIN_MM and FRAME_MARGIN_MM <= y <= h - FRAME_MARGIN_MM, (x, y))

    # ---- R_ILIM1 (plan 13)
    def test_r_ilim1_is_the_only_ilim_resistor(self):
        self.assertEqual({k for k, v in self.pin_net.items() if v == "ILIM"}, {("U7", part_pins.U7_ILIM), ("R_ILIM1", "1")})
        self.assertEqual(self.pin_net[("R_ILIM1", "2")], "GND")
        import layout_full
        self.assertEqual(layout_full.ILIM1_VALUE, "61.9k 0.1%")

    # ---- R28 (plan 11 C1)
    def test_the_processor_side_has_a_pull_up_with_one_resistor_open(self):
        """ADR-0043: R1 pulls /CC_OUT1_N up and R28 pulls /CC_IO_N up, with R23 between them. With one of the three open, the
        processor pin still has a pull-up to 3V3 and reads "not 1.5 A"."""
        def pulled_up(removed):
            io, cc, rail = ([p for p in self.nets[n] if p[0].startswith("R")] for n in ("/CC_IO_N", "/CC_OUT1_N", "+3V3"))
            return joined(io, rail, removed) or (joined(io, cc, removed) and joined(cc, rail, removed))
        for gone in ((), ("R1",), ("R23",), ("R28",), ("R1", "R23")):
            self.assertTrue(pulled_up(gone), gone)
        for gone in (("R28", "R1"), ("R28", "R23")):
            self.assertFalse(pulled_up(gone), gone)

    def test_the_connectivity_helper_fails_a_single_resistor_netlist(self):
        """The test above must be able to fail: with only R1 on the net, removing R1 breaks the pull-up."""
        cc = [p for p in self.nets["/CC_OUT1_N"] if p[0] != "R28"]
        rail = [p for p in self.nets["+3V3"] if p[0] != "R28"]
        self.assertTrue(joined(cc, rail, removed=()))
        self.assertFalse(joined(cc, rail, removed=("R1",)))

    # ---- bypass capacitors (plan 11 C2, C3)
    def test_the_bypass_capacitors_are_on_3v3_and_gnd(self):
        for ref in ("C55", "C33"):
            self.assertEqual((self.pin_net[(ref, "1")], self.pin_net[(ref, "2")]), ("+3V3", "GND"), ref)

    def test_the_led_buffer_has_its_bypass_capacitor(self):
        self.assertEqual((self.pin_net[("C60", "1")], self.pin_net[("C60", "2")]), ("+5V", "GND"))

    # ---- test points (plan 11 C6)
    def test_test_point_nets(self):
        want = {"TP8": "VBUS_IC", "TP9": "CC_OUT1_N", "TP10": "GND", "TP11": "VBUS_KS", "TP12": "VBUS_IC_KS",
                "TP15": "VDD_U1", "TP16": "GND"}
        for ref, net in want.items():
            self.assertEqual(self.pin_net[(ref, "1")], net, ref)

    def test_test_points_are_not_in_the_bom(self):
        tps = [s for s in self.sch.schematicSymbols if any(p.key == "Reference" and p.value.startswith("TP") for p in s.properties)]
        self.assertEqual(len(tps), 16)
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
        self.assertEqual(layout_full.build_parts()["R22"][2:], ("CUSTOM:R_1206_Kelvin", "5m 1% 1W"))

    # ---- SW1 is the Omron B3U-1000P (plan 11 C8, ADR-0026)
    def test_sw1_is_the_b3u(self):
        import layout_full
        sym_lib, sym, fp, value = layout_full.build_parts()["SW1"]
        self.assertEqual((sym_lib, sym, fp, value), ("Switch", "SW_Push", "Button_Switch_SMD:SW_SPST_B3U-1000P", "B3U-1000P"))

    def test_sw1_netlist_part_is_the_b3u_with_two_pads_on_the_button_nets(self):
        text = GENERATED.read_text()
        self.assertIn("SW_SPST_B3U-1000P", text)
        self.assertNotIn("SW_SPST_TL3342", text)
        self.assertEqual({p for (r, p) in self.pin_net if r == "SW1"}, {"1", "2"})
        self.assertEqual(self.pin_net[("SW1", "2")], "GND")

    def test_sw1_sourcing_fields_reach_the_sheet(self):
        sw1 = next(s for s in self.sch.schematicSymbols if next(p.value for p in s.properties if p.key == "Reference") == "SW1")
        fields = {p.key: p.value for p in sw1.properties}
        self.assertEqual((fields["MPN"], fields["LCSC"]), ("B3U-1000P", "C231329"))

    # ---- MCU pins freed by the gate (owner decision 3: one-pin nets stay unnamed)
    def test_uart0_reaches_its_test_points(self):
        import layout_full
        for gpio, net, tp in (("GPIO21", "/UART_TXD", "TP13"), ("GPIO20", "/UART_RXD", "TP14")):
            self.assertEqual(set(self.nets[net]), {("U9", layout_full.pads("U9", gpio)[0]), (tp, "1")}, net)

    def test_the_freed_gpio_pins_have_no_net_and_are_not_left_open(self):
        import layout_full
        text = GENERATED.read_text()
        for gpio in ("GPIO3",):
            pad = layout_full.pads("U9", gpio)[0]
            self.assertNotIn(("U9", pad), self.pin_net, gpio)
            self.assertRegex(text, r'unconnected-\(U9-%s[^"]*-Pad%s\)' % (gpio, pad), gpio)

    def test_every_gpio_in_use_is_listed(self):
        import layout_full
        used = {p for r, p in self.pin_net if r == "U9"} - set(layout_full.pads("U9", "GND")) - {"3"}
        self.assertEqual(used, {layout_full.pads("U9", n)[0] for n in (
            "GPIO0", "GPIO5", "GPIO6", "GPIO10", "GPIO7", "GPIO18", "GPIO19", "GPIO9", "GPIO2", "GPIO8", "EN", "GPIO20", "GPIO21")})

    def test_no_named_net_has_a_single_pin(self):
        single = sorted(n for n, pins in self.nets.items() if not n.startswith("unconnected-") and len(pins) < 2)
        self.assertEqual(single, [], "owner decision 2026-12-05 (3): one-pin nets stay unnamed")

    # ---- what stays of the hold-off chain and the readback
    def test_hold_ok_and_fault_n_have_their_own_pins(self):
        def members(net):
            return {k for k, v in self.pin_net.items() if v == net}
        self.assertEqual(members("HOLD_OK"), {("U5", "1"), ("R6", "2"), ("R31", "2")})
        self.assertEqual(members("HOLD_IO"), {("R31", "1"), ("U9", "20")})
        self.assertEqual(members("FAULT_N"), {("U7", part_pins.U7_FAULT), ("R8", "2"), ("TP7", "1"), ("R32", "2")})
        self.assertEqual(members("FAULT_IO"), {("R32", "1"), ("U9", "16")})
        self.assertNotIn("GATE_OK_RB", self.pin_net.values())

    def test_the_output_of_u1_reaches_gpio0_through_r23_and_has_tp9(self):
        """ADR-0043: no inverter. OUT1 (pad 7) is low at 1.5 A or 3 A, and the firmware reads the pin as active low."""
        members = {k for k, v in self.pin_net.items() if v == "CC_OUT1_N"}
        self.assertEqual(members, {("U1", "7"), ("R1", "2"), ("R23", "2"), ("TP9", "1")})
        self.assertNotIn("CC_OK_1A5", self.pin_net.values())

    # ---- plan 20 S1a: ported from the old-profile sheet tests (the LED chain is the same 36-LED chain on the board)
    def test_there_are_36_leds_and_36_led_capacitors(self):
        refs = [r for r in self.refs if not r.startswith("#")]
        self.assertEqual(sum(1 for r in refs if re.fullmatch(r"D\d+", r)), 36)          # SYS-001: 32 ring and 4 centre LEDs
        for cell in LC.cell_refs():
            self.assertIn(cell.led, refs)
            self.assertIn(cell.cap, refs)

    def test_chain_follows_chain_links(self):
        for link in LC.chain_links():
            if link.src == "INPUT":
                self.assertEqual(self.pin_net[("R10", "2")], self.pin_net[(link.dst, LED_DIN)])
                continue
            self.assertEqual(self.pin_net[(link.src, LED_DOUT)], self.pin_net[(link.dst, LED_DIN)], link)

    def test_chain_end_has_no_data_link(self):
        self.assertNotIn(("D36", LED_DOUT), self.pin_net)
        nets_of_d36_in = self.pin_net[("D36", LED_DIN)]
        self.assertEqual([p for p in self.intent[nets_of_d36_in] if p[1] == LED_DOUT and p[0] != "D35"], [])

    def test_every_led_and_capacitor_is_on_5v_and_ground(self):
        for cell in LC.cell_refs():
            self.assertEqual(self.pin_net[(cell.led, LED_VDD)], "+5V", cell.led)
            self.assertEqual(self.pin_net[(cell.led, LED_VSS)], "GND", cell.led)
            self.assertEqual(self.pin_net[(cell.cap, "1")], "+5V", cell.cap)
            self.assertEqual(self.pin_net[(cell.cap, "2")], "GND", cell.cap)

    def test_the_led_block_is_four_rows_of_nine_in_chain_order(self):
        """layout_full.SHEET of the board: 9 LEDs per row, 4 rows (190, 223, 268, 301 mm, snapped to the 1.27 mm grid of
        the sheet): 33 mm apart, except 45 mm between rows 2 and 3 (plan 22 S2a: room for the boundary of the two ring
        frames, SQ-05)."""
        pos = {next(p.value for p in s.properties if p.key == "Reference"): (s.position.X, s.position.Y)
               for s in self.sch.schematicSymbols}
        order = [c.led for c in LC.chain_order()]
        rows = sorted({round(pos[d][1], 3) for d in order})
        self.assertEqual(len(rows), 4)
        import layout_full
        expected = [b - a for a, b in zip(layout_full.SHEET["rows"], layout_full.SHEET["rows"][1:])]
        self.assertEqual(expected, [33.0, 45.0, 33.0])
        for a, b, want in zip(rows, rows[1:], expected):
            self.assertAlmostEqual(b - a, want, delta=1.3)
        for k, d in enumerate(order[:-1]):
            if (k + 1) % 9:
                self.assertEqual(pos[d][1], pos[order[k + 1]][1], d)
                self.assertGreater(pos[order[k + 1]][0], pos[d][0])
            else:
                self.assertGreater(pos[order[k + 1]][1], pos[d][1], d)

    def test_wrap_nets_exist_for_each_row_end(self):
        names = {n for n in self.intent if n.startswith("LED_ROW")}
        self.assertEqual(names, {"LED_ROW2", "LED_ROW3", "LED_ROW4"})

    # ---- plan 20 S1a: ported from the old-profile tests of test_layout_full.py (the parts that stay on the board)
    def test_u8_regulates_5v_to_3v3_and_r_ilim1_is_on_ilim(self):
        self.assertEqual(self.pin_net[("U8", "1")], "+5V")
        self.assertEqual(self.pin_net[("U8", "5")], "+3V3")
        self.assertEqual(self.pin_net[("U7", part_pins.U7_ILIM)], "ILIM")
        self.assertEqual(self.pin_net[("R_ILIM1", "1")], "ILIM")

    def test_the_cc_ic_supply_pin_is_protected(self):
        """ADR-0043: U1, a 6 V part, gets its supply behind the clamp of U7 (at most 5.55 V) through R_SU1, with C26 on the
        node. No pin of U1 except the 28 V tolerant VBUS_DET (behind R21) and the CC pins is on the raw side."""
        self.assertEqual((self.pin_net[("R_SU1", "1")], self.pin_net[("R_SU1", "2")]), ("+5V", "VDD_U1"))
        self.assertEqual({p for p, n in self.pin_net.items() if p[0] == "U1" and n in ("VBUS", "VBUS_IC")}, set())
        self.assertEqual(self.pin_net[("U1", "12")], "VDD_U1")
        self.assertEqual((self.pin_net[("C26", "1")], self.pin_net[("C26", "2")]), ("VDD_U1", "GND"))

    def test_the_hold_off_node_has_the_pull_up_on_the_protected_supply(self):
        """ADR-0043: R6 pulls HOLD_OK up to 3V3, the supply of the processor and of U5 (the members are asserted above)."""
        self.assertEqual((self.pin_net[("R6", "1")], self.pin_net[("U5", "6")]), ("+3V3", "+3V3"))

    def test_switch_side_members(self):
        """HW-017: R22 between VBUS and VBUS_IC. On the board the switch side holds the input of U7, C2 and C61, R21,
        R30 (enable of U7) and the test point TP8 (plan 11 C6, TP_VBUS_IC). No supply of a chip is on this side."""
        members = {k for k, v in self.pin_net.items() if v == "VBUS_IC"}
        expected = {("U7", part_pins.U7_IN), ("C2", "1"), ("C61", "1"), ("R21", "1"), ("R30", "1"), ("R22", "2"), ("TP8", "1")}
        self.assertEqual(members, expected)

    # ---- stored netlist
    def test_counts_of_the_generated_netlist(self):
        """Plan 34: U2, C56, DZ1 and R29 go; C61, R30, R31, R32, TP15 and TP16 come. `test_board_counts.py` counts the stored board."""
        text = GENERATED.read_text()
        self.assertEqual(len(re.findall(r"\(comp\b", text)), 135)
        self.assertEqual(len({n for n in self.nets if not n.startswith("unconnected-")}), 71)

    @unittest.skipUnless(HAVE_KICAD_CLI, "kicad-cli is not available")
    def test_regenerated_netlist_equals_the_generated_one(self):
        """Plan 22 S2a: `board-generated.net` is the netlist of the generator, `board.net` that of the stored
        files (they differ from S2a until S5 stores the regenerated board and both are equal again)."""
        net = export_netlist(self.sch_path, Path(self.tmp.name) / "kicad.net")
        generated = HERE / "data" / "board-generated.net"
        self.assertEqual(strip_design(net), strip_design(generated.read_text()))

    @unittest.skipUnless(HAVE_KICAD_CLI, "kicad-cli is not available")
    def test_strict_erc_has_no_error(self):
        import subprocess
        rpt = Path(self.tmp.name) / "erc.rpt"
        subprocess.run(["kicad-cli", "sch", "erc", "--format", "report", "--severity-error", "-o", str(rpt), str(self.sch_path)],
                       check=True, capture_output=True)
        self.assertEqual(re.findall(r"^\[(\w+)\]: (.*)$", rpt.read_text(), re.M), [])

    def test_two_builds_are_identical(self):
        with tempfile.TemporaryDirectory() as other:
            sch2, _ = build_sheet(other)
            self.assertEqual(self.sch_path.read_bytes(), sch2.read_bytes())


if __name__ == "__main__":
    unittest.main()
