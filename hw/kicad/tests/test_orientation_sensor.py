# SPDX-License-Identifier: Apache-2.0
"""Plan 30 step 1 (HW-011): the orientation sensor U17 (LIS2DW12) in the generated netlist.

Written before the schematic change (CLAUDE.md rule 6). The expected pins are the datasheet pins read from
`hw/evidence/parts/lis2dw12.yaml` (claim locators), not typed from the plan. Sections 4.1 to 4.4 of
`docs/plans/30-orientation-sensor.md` give the nets, the straps, the decoupling and the pull-ups.

Regression: every net that has no sensor pin is the same as in `data/orientation-sensor-baseline-netgraph.json`
(the sheet before the change, taken from the commit that this change builds on).

Run: cd hw/kicad && ../../.venv/bin/python -m pytest tests/test_orientation_sensor.py
"""

import json
import re
import sys
import tempfile
import unittest
from pathlib import Path

import yaml

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(HERE.parent / "gen"))
sys.path.insert(0, str(ROOT / "scripts"))
from hwq import sch as hwq_sch  # noqa: E402
from sheet_build import build_sheet  # noqa: E402

EVIDENCE = ROOT / "hw" / "evidence" / "parts" / "lis2dw12.yaml"
BASELINE = HERE / "data" / "orientation-sensor-baseline-netgraph.json"

# the sensor's pins, by the names of the evidence claims (LIS2DW12.pin.<name>)
SIGNAL_PINS = {"scl": 1, "cs": 2, "sa0": 3, "sda": 4, "nc": 5, "res": 7, "int2": 11, "int1": 12}
# the supply pins are stated in the claim statements: "Pin 9 is the core supply VDD; pin 10 ... VDD_IO; pins 6 and 8 are GND"
VDD, VDD_IO, GND_PINS = 9, 10, (6, 8)

# the processor pads (ESP32-C3-MINI-1, layout_full.PAD) that the plan reconnects
U9_SDA, U9_SCL, U9_INT = "U9.18", "U9.13", "U9.6"          # GPIO4, GPIO1, GPIO3
SENSOR_REFS = ("U17", "R30", "R31", "C61", "C62", "C63", "TP15", "TP16", "TP17")


def evidence_pins():
    """Pin numbers from the LIS2DW12 pin claims (locator "... pin N") and the supply statement."""
    doc = yaml.safe_load(EVIDENCE.read_text(encoding="utf-8"))
    out = {}
    for c in doc["claims"]:
        if not c["id"].startswith("LIS2DW12.pin."):
            continue
        m = re.search(r"\bpin (\d+)$", c["source"].get("locator", ""))
        if m:
            out[c["id"].rsplit(".", 1)[1]] = int(m.group(1))
    supply = next(c for c in doc["claims"] if c["id"] == "LIS2DW12.pin.supply")
    vdd = re.search(r"Pin (\d+) is the core supply VDD; pin (\d+) is the I/O supply VDD_IO; pins (\d+) and (\d+) are GND",
                    supply["statement"])
    out["supply"] = tuple(int(g) for g in vdd.groups())
    return out


def model_nets(sch_path):
    """frozenset of "ref.pin" (no power symbols or flags) -> net name (None when the sheet names none)."""
    s = hwq_sch.load(Path(sch_path))
    n = hwq_sch.Nets(s)
    out = {}
    for nid in n.nets():
        pins = frozenset(f"{m.ref}.{m.pin}" for m in n.members(nid) if not m.ref.startswith("#"))
        out[pins] = n.name_of(nid)
    return out


def is_sensor_pin(pin):
    ref = pin.split(".")[0]
    return ref in SENSOR_REFS or pin in (U9_SDA, U9_SCL, U9_INT)


class EvidenceAgreesWithPlan(unittest.TestCase):
    def test_pin_numbers_are_the_datasheet_pins(self):
        got = evidence_pins()
        self.assertEqual({k: got[k] for k in SIGNAL_PINS}, SIGNAL_PINS)
        self.assertEqual(got["supply"], (VDD, VDD_IO, *GND_PINS))


class SensorNets(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls._tmp = tempfile.TemporaryDirectory()
        sch, _intent = build_sheet(cls._tmp.name)
        cls.model = model_nets(sch)
        cls.by_pin = {pin: pins for pins in cls.model for pin in pins}

    @classmethod
    def tearDownClass(cls):
        cls._tmp.cleanup()

    def net_of(self, pin):
        self.assertIn(pin, self.by_pin, f"{pin} is not on any net")
        return self.by_pin[pin]

    def test_i2c_and_interrupt_nets(self):
        p = SIGNAL_PINS
        self.assertEqual(self.net_of(f"U17.{p['sda']}"),
                         frozenset({U9_SDA, f"U17.{p['sda']}", "R30.1", "TP15.1"}))
        self.assertEqual(self.net_of(f"U17.{p['scl']}"),
                         frozenset({U9_SCL, f"U17.{p['scl']}", "R31.1", "TP16.1"}))
        self.assertEqual(self.net_of(f"U17.{p['int1']}"),
                         frozenset({U9_INT, f"U17.{p['int1']}", "TP17.1"}))

    def test_pull_ups_go_to_the_io_supply(self):
        vdd_io = self.net_of(f"U17.{VDD_IO}")
        self.assertIn("R30.2", vdd_io)
        self.assertIn("R31.2", vdd_io)

    def test_straps(self):
        # CS high (I2C), SA0 low (address 0x18), RES and NC low, pins 6 and 8 on GND
        self.assertIn(f"U17.{SIGNAL_PINS['cs']}", self.net_of(f"U17.{VDD_IO}"))
        for name in ("sa0", "res", "nc"):
            self.assertIn(f"U17.{SIGNAL_PINS[name]}", self.net_of(f"U17.{GND_PINS[0]}"),
                          f"{name} is not tied to GND")
        self.assertIn(f"U17.{GND_PINS[1]}", self.net_of(f"U17.{GND_PINS[0]}"))

    def test_int2_is_not_connected(self):
        # a no-connect flag leaves the pin on a net of its own
        self.assertEqual(self.net_of(f"U17.{SIGNAL_PINS['int2']}"), frozenset({f"U17.{SIGNAL_PINS['int2']}"}))

    def test_decoupling(self):
        self.assertIn("C61.1", self.net_of(f"U17.{VDD}"))
        self.assertIn("C62.1", self.net_of(f"U17.{VDD}"))
        self.assertIn("C63.1", self.net_of(f"U17.{VDD_IO}"))
        for c in ("C61.2", "C62.2", "C63.2"):
            self.assertIn(c, self.net_of(f"U17.{GND_PINS[0]}"))

    def test_the_sensor_is_not_on_the_processor_no_connect_list(self):
        for pin in (U9_SDA, U9_SCL, U9_INT):
            self.assertGreater(len(self.net_of(pin)), 1, f"{pin} is still unconnected")


class NothingElseChanges(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls._tmp = tempfile.TemporaryDirectory()
        sch, _intent = build_sheet(cls._tmp.name)
        cls.model = model_nets(sch)

    @classmethod
    def tearDownClass(cls):
        cls._tmp.cleanup()

    def test_nets_without_sensor_pins_are_unchanged(self):
        base = json.loads(BASELINE.read_text(encoding="utf-8"))
        before = {frozenset(p for p in e["pins"] if not is_sensor_pin(p)) for e in base}
        before.discard(frozenset())
        after = {frozenset(p for p in pins if not is_sensor_pin(p)) for pins in self.model}
        after.discard(frozenset())
        # a net of one pin left after the sensor pins are removed is not a net; compare partitions of two or more
        before = {s for s in before if len(s) > 1}
        after = {s for s in after if len(s) > 1}
        self.assertEqual(sorted(map(sorted, after - before)), [], "nets that gained a non-sensor pin")
        self.assertEqual(sorted(map(sorted, before - after)), [], "nets that lost a non-sensor pin")


if __name__ == "__main__":
    unittest.main()
