# SPDX-License-Identifier: Apache-2.0
"""Full-board layout (ADR-0012 spike): determinism, intent facts, HW-007 and the 5 V rule for the MCU."""
import sys
import unittest
from pathlib import Path


HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "gen"))
import layout_full  # noqa: E402
import part_pins  # noqa: E402


# pin numbers of the KiCad symbol LED:WS2812B-2020 (layout_full.LED_*)
L_DOUT, L_VSS, L_DIN, L_VDD = (layout_full.LED_DOUT, layout_full.LED_VSS, layout_full.LED_DIN, layout_full.LED_VDD)


class PinNet(dict):
    """Intent pin -> net, keyed by pad number; U1 and U9 pins may also be looked up by name (layout_full.PAD)."""

    @staticmethod
    def _k(k):
        return (k[0], layout_full.pads(*k)[0])

    def __getitem__(self, k):
        return super().__getitem__(self._k(k))

    def get(self, k, default=None):
        return super().get(self._k(k), default)

    def __contains__(self, k):
        return super().__contains__(self._k(k))


def pin_net_of(intent):
    return PinNet({p: n for n, pins in intent.items() for p in pins})


class FullBoard(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.sch, cls.intent = layout_full.build()
        cls.pin_net = pin_net_of(cls.intent)

    def test_two_builds_are_identical(self):
        out = []
        for i in range(2):
            sch, _ = layout_full.build()
            f = HERE / f"_tmp_full_{i}.kicad_sch"
            sch.to_file(str(f))
            out.append(f.read_bytes())
            f.unlink()
        self.assertEqual(out[0], out[1])

    def test_every_net_label_sits_above_its_wire(self):
        """HW-008: a label with no vertical alignment is centred on its wire, which then strikes through the name."""
        struck = sorted({lab.text for lab in self.sch.labels if lab.effects.justify.vertically != "bottom"})
        self.assertEqual(struck, [])

    def test_the_texts_of_r_ilim1_run_away_from_its_body(self):
        sym = next(s for s in self.sch.schematicSymbols if any(p.key == "Reference" and p.value == "R_ILIM1" for p in s.properties))
        for prop in sym.properties:
            if prop.key in ("Reference", "Value"):
                self.assertLess(prop.position.X, sym.position.X, prop.key)
                self.assertEqual(prop.effects.justify.horizontally, "right", prop.key)

    def test_every_led_has_a_5v_capacitor(self):
        for i in range(1, 17):
            self.assertEqual(self.pin_net[(f"D{i}", L_VDD)], "+5V")
            self.assertEqual(self.pin_net[(f"D{i}", L_VSS)], "GND")
            self.assertEqual(self.pin_net[(f"C{7 + i}", "1")], "+5V")
            self.assertEqual(self.pin_net[(f"C{7 + i}", "2")], "GND")

    def test_button_is_not_on_a_strapping_pin_hw007(self):
        # ADR-0023: no external pull-up (R13 removed); the firmware enables the GPIO5 internal pull-up
        self.assertNotIn("R13", layout_full.PARTS)
        self.assertEqual(self.pin_net[("R12", "1")], "BUTTON")
        self.assertEqual(self.pin_net[("U9", "GPIO5")], "BUTTON")
        for strap in ("GPIO2", "GPIO8", "GPIO9"):
            self.assertNotEqual(self.pin_net.get(("U9", strap)), "BUTTON")

    # a net that a part on a 5 V supply drives reaches the processor only through a series resistor (ADR-0043, SQ-21)
    READBACKS = (("CC_OUT1_N", "R23", "CC_IO_N", "GPIO0", "10k"), ("HOLD_OK", "R31", "HOLD_IO", "GPIO6", "1k"),
                 ("FAULT_N", "R32", "FAULT_IO", "GPIO10", "1k"))

    def test_each_open_drain_output_reaches_the_processor_through_a_series_resistor(self):
        for net, ref, io, gpio, value in self.READBACKS:
            self.assertEqual({self.pin_net[(ref, "1")], self.pin_net[(ref, "2")]}, {net, io}, ref)
            self.assertEqual(self.pin_net[("U9", gpio)], io)
            self.assertEqual(layout_full.PARTS[ref][3], value)
            self.assertNotIn("U9", {r for r, _ in self.intent[net]}, net)

    def test_each_open_drain_output_is_pulled_up_to_3v3_alone(self):
        """No divider and no 5 V pull-up is left (ADR-0036 is replaced by ADR-0043): the pin stays at or below 3.3 V."""
        for net, _ref, io, _gpio, _value in self.READBACKS:
            pulls = set()
            for n in (net, io):
                for r, p in self.intent[n]:
                    if r[0] == "R":
                        pulls.add(self.pin_net[(r, "2" if p == "1" else "1")])
            self.assertEqual(pulls - {net, io}, {"+3V3"}, net)

    def test_no_5v_net_reaches_an_mcu_pin(self):
        five_volt = {"VBUS_IC", "+5V", "CC_OUT1_N", "CC_OUT2_N", "HOLD_OK", "FAULT_N", "LED_BUF", "VDD_U1", "U7_EN", "ILIM"}
        for (ref, pin), net in self.pin_net.items():
            if ref == "U9":
                self.assertNotIn(net, five_volt, f"U9 {pin} on {net}")

    def test_cc_ic_is_sink_only_and_supplied_from_vbus(self):
        self.assertEqual(self.pin_net[("U1", "PORT")], "GND")
        self.assertEqual(self.pin_net[("U1", "VDD")], "VDD_U1")
        self.assertEqual(self.pin_net[("R1", "1")], "+3V3")        # ADR-0043: the pull-up of the processor side, never 5 V
        self.assertEqual((self.pin_net[("R_SU1", "1")], self.pin_net[("R_SU1", "2")]), ("+5V", "VDD_U1"))
        self.assertEqual(layout_full.PARTS["R_SU1"][3], "220")
        self.assertNotIn("R7", layout_full.PARTS)                  # OUT2 reading deleted (owner decision 2026-11-07)
        self.assertNotIn("U12", layout_full.PARTS)
        self.assertNotIn("CC_OK_3A", self.pin_net.values())
        self.assertEqual(self.pin_net[("R21", "2")], self.pin_net[("U1", "VBUS_DET")])

    def test_cc_ic_symbol_has_the_datasheet_pins(self):
        # TUSB321 datasheet SLLSEO6C section 4: 12 pins, no ADR pin; VCONN is a feature, not a pin.
        names = {pin.name for unit in layout_full.BOXES["U1"].units for pin in unit.pins}
        self.assertEqual(names, {"CC1", "CC2", "VDD", "GND", "PORT", "VBUS_DET", "OUT1_N", "OUT2_N",
                                 "CURRENT_MODE", "VCONN_FAULT", "ID", "DIR"})

    def test_switch_and_buffer_pins_follow_the_datasheets(self):
        """TPS25200 DRV (SLVSCJ0F tab. 4-1): 1 OUT, 2 ILIM, 3 FAULT, 4 EN, 5 GND, 6 IN, 7 thermal pad.
        SN74AHCT1G125 DBV (SCLS378P): 1 OE, 2 A, 3 GND, 4 Y, 5 VCC."""
        pn = self.pin_net
        self.assertEqual([pn[("U7", str(i))] for i in range(1, 8)],
                         ["+5V", "ILIM", "FAULT_N", "U7_EN", "GND", "VBUS_IC", "GND"])
        self.assertEqual([pn[("U11", str(i))] for i in (1, 2, 3, 4, 5)],
                         ["GND", "LED_DATA", "GND", "LED_BUF", "+5V"])
        self.assertEqual(layout_full.PARTS["U11"][2], "Package_TO_SOT_SMD:SOT-353_SC-70-5")      # SC-70 (ADR-0023), same pinout
        self.assertEqual(layout_full.PARTS["U7"][2], "CUSTOM:WSON-6_DRV")

    def test_no_mcu_net_is_pulled_to_5v_or_driven_by_a_5v_output(self):
        """Derived from the connections, not from net names: a pull-up resistor to a 5 V rail, or a
        output pin of a part that runs on 5 V (U1 7/8, U7 OUT and FAULT, U11 4) or watches it (U5 1) on the same net as an
        MCU pin. ADR-0043: no exception is left, each of these outputs has a series resistor."""
        rails = {"VBUS", "VBUS_IC", "+5V", "VDD_U1"}
        five_volt_outputs = {("U1", "7"), ("U1", "8"), ("U5", "1"), ("U7", part_pins.U7_FAULT), ("U7", part_pins.U7_OUT), ("U11", "4")}
        for (ref, pin), net in self.pin_net.items():
            if ref != "U9" or net in ("+3V3", "GND"):
                continue
            for (r2, p2) in self.intent[net]:
                if r2[0] == "R":
                    other = "2" if p2 == "1" else "1"
                    self.assertNotIn(self.pin_net[(r2, other)], rails, f"U9 {pin}: {r2} pulls {net} to 5 V")
                self.assertNotIn((r2, p2), five_volt_outputs, f"U9 {pin} on {net} shares a net with {r2} pin {p2}")

    def test_strapping_pins_have_defined_levels(self):
        """Module datasheet Tables 4-1 and 4-3: GPIO2 and GPIO8 float by default; both pulled up."""
        for pin, ref in (("GPIO2", "R16"), ("GPIO8", "R17")):
            net = self.pin_net[("U9", pin)]
            self.assertEqual(self.pin_net[(ref, "2")], net)
            self.assertEqual(self.pin_net[(ref, "1")], "+3V3")
            self.assertEqual({r for r, _ in self.intent[net]}, {"U9", ref})
        self.assertEqual(layout_full.PARTS["R16"][-1], "10k")

    def test_holdoff_capacitor_set(self):
        """ADR-0025 (owner 2026-11-24): one 68 nF C0G 5 % 1206 on SUP_CT replaces the six 100 nF of 2026-11-06."""
        P = layout_full.PARTS
        for gone in ("C27", "C28", "C29", "C30", "C31"):
            self.assertNotIn(gone, P)
        self.assertEqual(P["C1"][-1], "68n C0G 5% 50V")
        self.assertEqual(P["C1"][2], "Capacitor_SMD:C_1206_3216Metric")
        self.assertEqual(self.pin_net[("C1", "1")], "SUP_CT")
        self.assertEqual(self.pin_net[("C1", "2")], "GND")

    def test_supervisor_is_the_tps3808g01_on_the_protected_supply(self):
        """ADR-0025 option B. TPS3808G01DBV (SBVS050N table 5-1): 1 RESET, 2 GND, 3 MR, 4 CT, 5 SENSE, 6 VDD."""
        P, pn = layout_full.PARTS, self.pin_net
        self.assertEqual(P["U5"][2:], ("Package_TO_SOT_SMD:SOT-23-6", "TPS3808G01"))
        self.assertEqual([pn[("U5", str(i))] for i in (1, 2, 4, 5, 6)],
                         ["HOLD_OK", "GND", "SUP_CT", "SUP_SENSE", "+3V3"])
        self.assertNotIn(("U5", "3"), pn)             # MR open: 90 kohm pull-up to VDD inside the part
        self.assertEqual((pn[("R26", "1")], pn[("R26", "2")]), ("VDD_U1", "SUP_SENSE"))   # it watches the supply of U1
        self.assertEqual((pn[("R27", "1")], pn[("R27", "2")]), ("SUP_SENSE", "GND"))
        self.assertEqual((P["R26"][-1], P["R27"][-1]), ("910k 1%", "100k"))
        self.assertEqual((pn[("C33", "1")], pn[("C33", "2")]), ("+3V3", "GND"))      # 100 nF close to VDD (SBVS050N)
        self.assertEqual((pn[("C34", "1")], pn[("C34", "2")]), ("SUP_SENSE", "GND"))   # 1 nF on SENSE (SBVS050N 7.3.1)
        self.assertEqual((P["C33"][-1], P["C34"][-1]), ("100n", "1n"))

    def test_divider_thresholds_keep_the_release_below_the_vbus_minimum(self):
        """910 k / 100 k (931 k is not stocked): falling 3.915 to 4.271 V, release up to 4.399 V, below the 4.5 V of HW-010 criterion 5."""
        sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "sim"))
        import supervisor_options as so
        fall_lo, fall_hi, _, rel_hi = so.tps3808_divider(910.0, 100.0)
        self.assertAlmostEqual(fall_lo, 3.915, places=3)
        self.assertAlmostEqual(fall_hi, 4.271, places=3)
        self.assertAlmostEqual(rel_hi, 4.399, places=3)
        self.assertLess(rel_hi, 4.5)

    def test_no_uart_test_points(self):
        self.assertFalse({"UART_TX", "UART_RX"} & set(self.pin_net.values()))

    @staticmethod
    def _symbol_pins(ref):
        return {(pin.number, pin.name) for unit in layout_full.BOXES[ref].units for pin in unit.pins}

    def test_cc_ic_pin_numbers_are_the_datasheet_pads(self):
        """TUSB321 RWB, TI SLLSEO6C (Aug 2018) section 5 Pin Functions; schematic number = board pad number."""
        self.assertEqual(self._symbol_pins("U1"), {
            ("1", "CC1"), ("2", "CC2"), ("3", "CURRENT_MODE"), ("4", "PORT"), ("5", "VBUS_DET"),
            ("6", "VCONN_FAULT"), ("7", "OUT1_N"), ("8", "OUT2_N"), ("9", "ID"), ("10", "GND"), ("11", "DIR"),
            ("12", "VDD")})

    def test_module_pin_numbers_are_the_datasheet_pads(self):
        """ESP32-C3-MINI-1 datasheet v2.2 table 3-1 (p. 11): GND = 1, 2, 11, 14, 36 to 53 (49 = the 9 centre pads)."""
        pins = self._symbol_pins("U9")
        gnd = {n for n, name in pins if name == "GND"}
        self.assertEqual(gnd, {"1", "2", "11", "14"} | {str(i) for i in range(36, 54)})
        self.assertEqual({(n, name.split()[0]) for n, name in pins if name != "GND"}, {
            ("3", "3V3"), ("5", "GPIO2"), ("6", "GPIO3"), ("8", "EN"), ("12", "GPIO0"), ("13", "GPIO1"),
            ("16", "GPIO10"), ("18", "GPIO4"), ("19", "GPIO5"), ("20", "GPIO6"), ("21", "GPIO7"), ("22", "GPIO8"),
            ("23", "GPIO9"), ("26", "GPIO18"), ("27", "GPIO19"), ("30", "GPIO20"), ("31", "GPIO21")})

    def test_every_module_ground_pad_is_on_gnd(self):
        for p in layout_full.pads("U9", "GND"):
            self.assertEqual(dict.get(self.pin_net, ("U9", p)), "GND", p)

    def test_spare_footprints_are_dnp_and_not_in_the_bom(self):
        """HW-016: C4 and C32 are not fitted; the footprints are DNP and excluded from the BOM, the symbols must say the
        same (KiCad DRC footprint_symbol_mismatch, batch of 2026-11-18)."""
        spares = {p.value: y for y in self.sch.schematicSymbols for p in y.properties
                  if p.key == "Reference" and p.value in ("C4", "C32")}
        self.assertEqual(set(spares), {"C4", "C32"})
        for ref, y in spares.items():
            self.assertTrue(y.dnp, ref)
            self.assertIs(y.inBom, False, ref)

class SupplyReadback(unittest.TestCase):
    """ADR-0043: HOLD_OK (TPS3808 RESET with R6 to 3V3) goes through R31 to GPIO6; FAULT_N (TPS25200 FAULT with R8 to
    3V3) goes through R32 to GPIO10; CC_OUT1_N (TUSB321 OUT1 with R1 to 3V3) goes through R23 to GPIO0. No gate between them. GPIO4 and GPIO1 stay free for the sensor."""

    @classmethod
    def setUpClass(cls):
        cls.sch, cls.intent = layout_full.build()
        cls.pin_net = pin_net_of(cls.intent)

    def members(self, net):
        return {k for k, v in self.pin_net.items() if v == net}

    def test_the_gate_is_gone(self):
        for ref in ("U10", "C59"):
            self.assertNotIn(ref, layout_full.PARTS)
        self.assertNotIn("GATE_OK_RB", self.pin_net.values())

    def test_fault_node_has_the_3v3_pull_up_a_test_pad_and_gpio10(self):
        self.assertEqual(self.members("FAULT_N"), {("U7", part_pins.U7_FAULT), ("R8", "2"), ("TP7", "1"), ("R32", "2")})
        self.assertEqual(self.members("FAULT_IO"), {("R32", "1"), ("U9", layout_full.pads("U9", "GPIO10")[0])})
        self.assertEqual(self.pin_net[("R8", "1")], "+3V3")
        self.assertEqual(layout_full.PARTS["R8"][3], "100k")

    def test_hold_ok_reaches_gpio6_through_r31(self):
        self.assertEqual(self.members("HOLD_OK"), {("U5", "1"), ("R6", "2"), ("R31", "2")})
        self.assertEqual(self.members("HOLD_IO"), {("R31", "1"), ("U9", layout_full.pads("U9", "GPIO6")[0])})
        self.assertEqual(self.pin_net[("R6", "1")], "+3V3")
        self.assertEqual(layout_full.PARTS["R6"][3], "100k")

    def test_the_level_is_a_high_that_the_pin_takes(self):
        """Lowest high level of HOLD_IO with the leakage of U5 and of the pin: above 0.75 x 3.3 V (hw/sim load_switch.py has
        the full calculation). The pull-up supply is the supply of the processor, so the level is never above it."""
        lowest = 3.3 * 0.98 - (300e-9 + 50e-9) * 101e3
        self.assertGreater(lowest, 0.75 * 3.3 * 1.02)

    def test_gpio0_has_the_series_resistor_and_its_own_pull_up(self):
        """R28 pulls the processor side up, so an open R1 or an open R23 reads "not 1.5 A" (HW-021 (4))."""
        self.assertEqual(self.members("CC_IO_N"), {("U9", layout_full.pads("U9", "GPIO0")[0]), ("R23", "1"), ("R28", "2")})
        self.assertEqual(self.members("CC_OUT1_N"), {("U1", "7"), ("R1", "2"), ("R23", "2"), ("TP9", "1")})
        self.assertEqual((self.pin_net[("R1", "1")], self.pin_net[("R28", "1")]), ("+3V3", "+3V3"))
        self.assertEqual(layout_full.PARTS["R23"][3], "10k")

    def test_the_enable_pin_has_only_the_series_resistor(self):
        """SLVSCJ0F: an enable pin above 7 V needs a series resistor from IN (SQ-23)."""
        self.assertEqual(self.members("U7_EN"), {("U7", part_pins.U7_EN), ("R30", "2")})
        self.assertEqual((self.pin_net[("R30", "1")], layout_full.PARTS["R30"][3]), ("VBUS_IC", "300k"))

    def test_sensor_pins_are_unused(self):
        for pin in ("GPIO1", "GPIO4"):
            self.assertNotIn(("U9", pin), self.pin_net)


class CcProtection(unittest.TestCase):
    """Owner decision 4 of 2026-11-22 (P3, ADR-0024): 100 ohm in series to the CC IC. Plan 22 S2b (ADR-0035): the ESD diodes
    TVS3 and TVS4 are replaced by the array U16 (`test_esd_array.py` states the array pins); the resistors stay."""

    @classmethod
    def setUpClass(cls):
        cls.sch, cls.intent = layout_full.build()
        cls.pin_net = pin_net_of(cls.intent)

    def test_each_line_has_a_series_resistor_and_an_array_channel(self):
        for jp, up, net, ic, rs, pad in (("A5", "CC1", "CC1", "CC1_IC", "R24", "4"), ("B5", "CC2", "CC2", "CC2_IC", "R25", "5")):
            self.assertEqual(self.pin_net[("J1", jp)], net)
            self.assertEqual(self.pin_net[("U1", up)], ic)
            self.assertEqual({self.pin_net[(rs, "1")], self.pin_net[(rs, "2")]}, {net, ic})
            self.assertEqual(self.pin_net[("U16", pad)], net)
            self.assertEqual(layout_full.PARTS[rs][3], "100")

    def test_the_cc_ic_sees_the_line_only_through_the_resistor(self):
        for net in ("CC1", "CC2"):
            self.assertFalse({k for k, v in self.pin_net.items() if v == net and k[0] == "U1"})


class DampingLink(unittest.TestCase):
    """HW-017 (Approved 2026-11-17, amended 2026-11-22): R22, a 5 mohm 1206 current-sense link, between the connector side VBUS and
    VBUS_IC."""

    @classmethod
    def setUpClass(cls):
        cls.sch, cls.intent = layout_full.build()
        cls.pin_net = pin_net_of(cls.intent)

    def test_r22_in_series(self):
        # pin 1 on the connector side: pcb_rules.MAIN_PATH_PADS depends on this order
        self.assertEqual((self.pin_net[("R22", "1")], self.pin_net[("R22", "2")]), ("VBUS", "VBUS_IC"))

    def test_connector_side_members(self):
        members = {k for k, v in self.pin_net.items() if v == "VBUS"}
        expected = {("J1", p) for p in ("A4", "A9", "B4", "B9")} | {("TVS1", "1")}
        self.assertEqual(members - {("R22", "1"), ("R22", "2")}, expected)

if __name__ == "__main__":
    unittest.main()
