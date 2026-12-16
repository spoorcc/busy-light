# SPDX-License-Identifier: Apache-2.0
"""Plan 22 S2b, ADR-0035: one four-channel ESD array U16 (TPD4E05U06DQAR) protects D+, D-, CC1 and CC2 of J1.

The expected pins are written here from the TI datasheet SLVSBO7O table 4-2 (pin 1 D1+, 2 D1-, 4 D2+, 5 D2-, 3 and 8 GND,
6, 7, 9 and 10 not connected inside) and from the receptacle pins of J1 (A5 CC1, B5 CC2, A6 and B6 D+, A7 and B7 D-)."""
import sys
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "gen"))
import layout_full  # noqa: E402

ARRAY = "U16"
OLD_REFS = ("U6", "TVS3", "TVS4")
CHANNELS = {"1": "USB_DP", "2": "USB_DN", "4": "CC1", "5": "CC2"}


class EsdArray(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.sch, cls.intent = layout_full.build()
        cls.pin_net = {p: n for n, pins in cls.intent.items() for p in pins}
        cls.nets = cls.intent

    def test_the_three_old_parts_are_gone(self):
        for ref in OLD_REFS:
            self.assertNotIn(ref, layout_full.PARTS)
            self.assertFalse([p for p in self.pin_net if p[0] == ref], ref)

    def test_part_is_the_ti_array_in_the_generated_footprint(self):
        part = layout_full.PARTS[ARRAY]
        self.assertEqual(part[2], "CUSTOM:USON-10_DQA")
        self.assertEqual(part[3], "TPD4E05U06DQAR")

    def test_symbol_is_named_esd_so_that_the_gate_classes_it_as_protection(self):
        self.assertEqual(layout_full.BOX_LIB[ARRAY], "ESD_TPD4E05U06")

    def test_each_signal_line_reaches_one_channel_pin(self):
        for pad, net in CHANNELS.items():
            self.assertEqual(self.pin_net[(ARRAY, pad)], net, pad)

    def test_the_lines_come_from_the_connector(self):
        for jpin, net in (("A5", "CC1"), ("B5", "CC2"), ("A6", "USB_DP"), ("B6", "USB_DP"), ("A7", "USB_DN"), ("B7", "USB_DN")):
            self.assertEqual(self.pin_net[("J1", jpin)], net, jpin)

    def test_cc_pins_are_on_the_connector_side_of_the_series_resistors(self):
        for net, ic, rs in (("CC1", "CC1_IC", "R24"), ("CC2", "CC2_IC", "R25")):
            self.assertNotEqual(net, ic)
            self.assertEqual({self.pin_net[(rs, "1")], self.pin_net[(rs, "2")]}, {net, ic})
            self.assertIn((ARRAY, "4" if net == "CC1" else "5"), self.nets[net])
            self.assertNotIn(ARRAY, {p[0] for p in self.nets[ic]})

    def test_the_cc_ic_sees_the_line_only_through_the_resistor(self):
        for net in ("CC1", "CC2"):
            self.assertFalse({p for p in self.nets[net] if p[0] == "U1"})

    def test_ground_pins(self):
        self.assertEqual(self.pin_net[(ARRAY, "3")], "GND")
        self.assertEqual(self.pin_net[(ARRAY, "8")], "GND")

    def test_each_line_passes_through_the_array(self):
        """RQ-11: the pad opposite each protected pad carries the same line."""
        for near, far in (("1", "10"), ("2", "9"), ("4", "7"), ("5", "6")):
            self.assertEqual(self.pin_net[(ARRAY, far)], self.pin_net[(ARRAY, near)], far)

    def test_the_array_has_no_vbus_connection(self):
        self.assertNotIn(ARRAY, {p[0] for p in self.nets["VBUS"]})

    def test_the_raw_data_nets_are_merged_with_the_usb_nets(self):
        self.assertNotIn("USB_DP_RAW", self.nets)
        self.assertNotIn("USB_DN_RAW", self.nets)

    def test_data_nets_join_the_connector_and_the_module(self):
        gpio = layout_full.pads("U9", "GPIO19")[0], layout_full.pads("U9", "GPIO18")[0]
        self.assertEqual({("J1", "A6"), ("J1", "B6"), (ARRAY, "1"), (ARRAY, "10"), ("U9", gpio[0])}, set(self.nets["USB_DP"]))
        self.assertEqual({("J1", "A7"), ("J1", "B7"), (ARRAY, "2"), (ARRAY, "9"), ("U9", gpio[1])}, set(self.nets["USB_DN"]))

    def test_there_is_exactly_one_esd_array(self):
        esd = [r for r, p in layout_full.PARTS.items() if "ESD" in (layout_full.BOX_LIB.get(r) or "").upper()]
        self.assertEqual(esd, [ARRAY])


if __name__ == "__main__":
    unittest.main()
