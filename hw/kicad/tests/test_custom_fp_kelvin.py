# SPDX-License-Identifier: Apache-2.0
"""Plan 11 S1 (C5, HW-017): the Kelvin footprint CUSTOM:R_1206_Kelvin and the R22 pin table."""
import re
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "gen"))
import custom_fp  # noqa: E402
import pcb_rules  # noqa: E402

STOCK = Path("/usr/share/kicad/footprints/Resistor_SMD.pretty/R_1206_3216Metric.kicad_mod")
needs_stock = unittest.skipUnless(STOCK.exists(), "KiCad footprint library not present")


def _pads(text):
    """{number: (x, y, w, h)} of the pads of a .kicad_mod text, from the generated one-line or the library form."""
    out = {}
    for m in re.finditer(r'\(pad "(\w+)" smd \w+\s*\(at ([-\d.]+) ([-\d.]+)\)\s*\(size ([-\d.]+) ([-\d.]+)\)', text):
        out[m.group(1)] = tuple(float(v) for v in m.groups()[1:])
    return out


class KelvinFootprint(unittest.TestCase):
    def setUp(self):
        self.text = custom_fp.kelvin_mod(STOCK.read_text(encoding="utf-8")) if STOCK.exists() else ""
        self.pads = _pads(self.text)

    @needs_stock
    def test_name_and_four_pads(self):
        self.assertEqual(custom_fp.KELVIN_NAME, "R_1206_Kelvin")
        self.assertIn(f'(footprint "{custom_fp.KELVIN_NAME}"', self.text)
        self.assertEqual(sorted(self.pads), ["1", "2", "3", "4"])

    @needs_stock
    def test_pads_are_the_library_terminals_cut_in_two(self):
        # library: 1.125 x 1.75 at x = +-1.4625; the cut gives 1.125 x 0.80 with a 0.15 mm gap (1.75 = 2 * 0.80 + 0.15)
        for n, (x, y, w, h) in self.pads.items():
            self.assertAlmostEqual(abs(x), 1.4625, 6, n)
            self.assertAlmostEqual(w, 1.125, 6, n)
            self.assertAlmostEqual(h, 0.80, 6, n)
        self.assertAlmostEqual(self.pads["3"][1] - self.pads["1"][1], 0.95, 6)

    @needs_stock
    def test_current_pads_on_minus_y_sense_pads_beside_them(self):
        p = self.pads
        self.assertLess(p["1"][1], 0)
        self.assertLess(p["2"][1], 0)
        self.assertGreater(p["3"][1], 0)
        self.assertGreater(p["4"][1], 0)
        self.assertEqual((p["1"][0], p["2"][0]), (-p["2"][0], -p["1"][0]))
        self.assertEqual(p["3"][0], p["1"][0])      # 3 beside 1
        self.assertEqual(p["4"][0], p["2"][0])      # 4 beside 2

    @needs_stock
    def test_gap_is_at_least_the_default_clearance(self):
        p = self.pads
        gap = (p["3"][1] - p["3"][3] / 2) - (p["1"][1] + p["1"][3] / 2)
        self.assertGreaterEqual(gap + 1e-9, pcb_rules.CLEARANCE)

    @needs_stock
    def test_outline_lines_of_the_library_part_are_kept(self):
        for layer in ('"F.CrtYd"', '"F.Fab"', '"F.SilkS"'):
            self.assertIn(layer, self.text)
        self.assertIn("-2.28 -1.13", re.sub(r"\s+", " ", self.text))

    @needs_stock
    def test_generation_is_deterministic(self):
        self.assertEqual(self.text, custom_fp.kelvin_mod(STOCK.read_text(encoding="utf-8")))


class PinTable(unittest.TestCase):
    def test_table_rows(self):
        self.assertEqual(custom_fp.R22_KELVIN_PINS, (
            ("1", "1", "VBUS"), ("2", "2", "VBUS_IC"), ("3", "3", "/VBUS_KS"), ("4", "4", "/VBUS_IC_KS")))

    @needs_stock
    def test_pin_table_matches_footprint_pads(self):
        pads = _pads(custom_fp.kelvin_mod(STOCK.read_text(encoding="utf-8")))
        self.assertEqual(sorted(r[1] for r in custom_fp.R22_KELVIN_PINS), sorted(pads))

    def test_existing_current_path_tables_do_not_change(self):
        # plan 11 C5: pads 1 and 2 keep the numbers the power check and the main-path rules use
        import pcb_power_check
        self.assertEqual(pcb_power_check.CASES["VBUS"][1], ("R22", "1"))
        self.assertEqual(pcb_power_check.CASES["VBUS_IC"][0], ("R22", "2"))
        self.assertEqual(pcb_rules.MAIN_PATH_PADS["VBUS"]["R22"], ("1",))
        self.assertEqual(pcb_rules.MAIN_PATH_PADS["VBUS_IC"]["R22"], ("2",))

    def test_library_is_written(self):
        import tempfile
        with tempfile.TemporaryDirectory() as t:
            pretty = custom_fp.write_library(t)
            if STOCK.exists():
                self.assertTrue((pretty / f"{custom_fp.KELVIN_NAME}.kicad_mod").exists())


if __name__ == "__main__":
    unittest.main()
