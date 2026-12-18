# SPDX-License-Identifier: Apache-2.0
"""Full-board layout (ADR-0012 spike): determinism, intent facts, HW-007 and the 5 V rule for the MCU."""
import sys
import unittest
from pathlib import Path


HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "gen"))
import layout_full  # noqa: E402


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

    def divided_to_pin_level(self, net):
        """True when `net` is pulled up to the 5 V CC IC supply and down to ground by resistors that hold it at 3.6 V or less,
        with 1 % resistors and USB VBUS at 5.5 V (ADR-0036). No other exception to the two rules below."""
        ohm = lambda v: float(v.rstrip("kM")) * {"k": 1e3, "M": 1e6}.get(v[-1], 1.0)  # noqa: E731
        up, down = [], []
        for ref, pad in self.intent[net]:
            if ref[0] == "R":
                other = self.pin_net[(ref, "2" if pad == "1" else "1")]
                if other == "VDD_U1":
                    up.append(ohm(layout_full.PARTS[ref][3]))
                elif other == "GND":
                    down.append(ohm(layout_full.PARTS[ref][3]))
        if len(up) != 1 or len(down) != 1:
            return False
        return 5.5 * (down[0] * 1.01) / (up[0] * 0.99 + down[0] * 1.01) <= 3.6

    def test_the_divider_exception_holds_for_hold_ok_only(self):
        self.assertTrue(self.divided_to_pin_level("HOLD_OK"))
        for net in ("FAULT_N", "CC_OUT1_N", "LED_BUF"):
            self.assertFalse(self.divided_to_pin_level(net), net)

    def test_no_5v_net_reaches_an_mcu_pin(self):
        five_volt = {"VBUS_IC", "+5V", "CC_OUT1_N", "CC_OUT2_N", "HOLD_OK", "LED_BUF", "VDD_U1"}
        if self.divided_to_pin_level("HOLD_OK"):
            five_volt.discard("HOLD_OK")
        for (ref, pin), net in self.pin_net.items():
            if ref == "U9":
                self.assertNotIn(net, five_volt, f"U9 {pin} on {net}")

    def test_cc_ic_is_sink_only_and_supplied_from_vbus(self):
        self.assertEqual(self.pin_net[("U1", "PORT")], "GND")
        self.assertEqual(self.pin_net[("U1", "VDD")], "VDD_U1")
        self.assertEqual(self.pin_net[("R1", "1")], "VBUS_IC")     # pull-up on the IC supply, not 3V3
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
        """TPS2553 DBV (SLVS841G tab. 5-1): 1 IN, 2 GND, 3 EN, 4 FAULT, 5 ILIM, 6 OUT.
        SN74AHCT1G125 DBV (SCLS378P): 1 OE, 2 A, 3 GND, 4 Y, 5 VCC."""
        pn = self.pin_net
        self.assertEqual([pn[("U7", str(i))] for i in (1, 2, 3, 4, 5, 6)],
                         ["VBUS_IC", "GND", "VBUS_IC", "FAULT_N", "ILIM", "+5V"])        # FAULT_N on its own net again (ADR-0024)
        self.assertEqual([pn[("U11", str(i))] for i in (1, 2, 3, 4, 5)],
                         ["GND", "LED_DATA", "GND", "LED_BUF", "+5V"])
        self.assertEqual(layout_full.PARTS["U11"][2], "Package_TO_SOT_SMD:SOT-353_SC-70-5")      # SC-70 (ADR-0023), same pinout
        self.assertEqual(layout_full.PARTS["U7"][2], "Package_TO_SOT_SMD:SOT-23-6")

    def test_no_mcu_net_is_pulled_to_5v_or_driven_by_a_5v_output(self):
        """Derived from the connections, not from net names: a pull-up resistor to a 5 V rail, or a
        output pin of a part that runs on 5 V (U1 7/8, U5 1, U7 4 and 6, U11 4) on the same net as an MCU pin."""
        rails = {"VBUS", "VBUS_IC", "+5V", "VDD_U1"}
        five_volt_outputs = {("U1", "7"), ("U1", "8"), ("U5", "1"), ("U7", "4"), ("U7", "6"), ("U11", "4")}
        for (ref, pin), net in self.pin_net.items():
            if ref != "U9" or net in ("+3V3", "GND"):
                continue
            divided = self.divided_to_pin_level(net)
            for (r2, p2) in self.intent[net]:
                if r2[0] == "R" and not divided:
                    other = "2" if p2 == "1" else "1"
                    self.assertNotIn(self.pin_net[(r2, other)], rails, f"U9 {pin}: {r2} pulls {net} to 5 V")
                # open drain outputs only pull low: U5 RESET on the divided node, U7 FAULT on a node pulled to 3V3 alone
                if (divided and (r2, p2) == ("U5", "1")) or ((r2, p2) == ("U7", "4") and net == "FAULT_N"):
                    continue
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
                         ["HOLD_OK", "GND", "SUP_CT", "SUP_SENSE", "VDD_U1"])
        self.assertNotIn(("U5", "3"), pn)             # MR open: 90 kohm pull-up to VDD inside the part
        self.assertEqual((pn[("R26", "1")], pn[("R26", "2")]), ("VBUS_IC", "SUP_SENSE"))
        self.assertEqual((pn[("R27", "1")], pn[("R27", "2")]), ("SUP_SENSE", "GND"))
        self.assertEqual((P["R26"][-1], P["R27"][-1]), ("910k 1%", "100k"))
        self.assertEqual((pn[("C33", "1")], pn[("C33", "2")]), ("VDD_U1", "GND"))      # 100 nF close to VDD (SBVS050N)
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
    """ADR-0036: HOLD_OK (TPS3840 RESET with R6 to VDD_U1, R29 to ground) goes to GPIO6; FAULT_N (TPS2553 FAULT with R8 to
    3V3) goes to GPIO10. No gate between them. GPIO4 and GPIO1 stay free for the sensor."""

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
        self.assertEqual(self.members("FAULT_N"), {("U7", "4"), ("R8", "2"), ("TP7", "1"), ("U9", layout_full.pads("U9", "GPIO10")[0])})
        self.assertEqual(self.pin_net[("R8", "1")], "+3V3")
        self.assertEqual(layout_full.PARTS["R8"][3], "100k")

    def test_hold_ok_reaches_gpio6_through_the_divider(self):
        self.assertEqual(self.members("HOLD_OK"), {("U5", "1"), ("R6", "2"), ("R29", "1"), ("U9", layout_full.pads("U9", "GPIO6")[0])})
        self.assertEqual(self.pin_net[("R29", "2")], "GND")
        self.assertEqual((layout_full.PARTS["R6"][3], layout_full.PARTS["R29"][3]), ("100k", "180k"))

    def test_the_divided_level_is_a_high_that_the_pin_takes(self):
        """VDD_U1 from 4.0 V to 5.4 V, nominal resistors: above 0.75 x 3.3 V and below 3.6 V (ADR-0036)."""
        ratio = 180 / (100 + 180)
        self.assertGreater(4.0 * ratio, 0.75 * 3.3)
        self.assertLess(5.4 * ratio, 3.6)

    def test_gpio0_has_the_series_resistor(self):
        self.assertEqual((self.pin_net[("R23", "1")], self.pin_net[("R23", "2")]), ("CC_OK_RB", "CC_OK_1A5"))
        self.assertEqual(layout_full.PARTS["R23"][3], "10k")
        self.assertEqual(self.members("CC_OK_RB"), {("U9", layout_full.pads("U9", "GPIO0")[0]), ("R23", "1")})

    def test_sensor_pins_are_on_the_sensor_nets(self):
        """Plan 30 step 1: the I2C pins and the interrupt pin are on their nets."""
        self.assertEqual(self.pin_net[("U9", "GPIO4")], "I2C_SDA")
        self.assertEqual(self.pin_net[("U9", "GPIO1")], "I2C_SCL")
        self.assertEqual(self.pin_net[("U9", "GPIO3")], "ORI_INT1")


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
