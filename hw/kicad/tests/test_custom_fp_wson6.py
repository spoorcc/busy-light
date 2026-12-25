# SPDX-License-Identifier: Apache-2.0
"""Plan 34 (ADR-0043): the land pattern CUSTOM:WSON-6_DRV of the load switch TPS25200DRVR.

The expected numbers are written here from the TI drawing DRV0006A (SLVSCJ0F pages 29 and 30): six pads of 0.45 x 0.3 mm, pitch
0.65 mm, columns 1.95 mm apart, thermal pad 1.0 x 1.6 mm with two paste areas of 1.0 x 0.7 mm. They are not read from the
generator. No open via is in the thermal pad: the vias stand beside it (plan 34, L2)."""
import re
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "gen"))
import custom_fp  # noqa: E402

N = r"([-\d.]+)"
PAD = re.compile(rf'\(pad "(\w*)" (\w+) \w+ \(at {N} {N}\) \(size {N} {N}\).*?\(layers ([^)]*)\)')
WANT = {"1": (-0.975, -0.65, 0.45, 0.3), "2": (-0.975, 0.0, 0.45, 0.3), "3": (-0.975, 0.65, 0.45, 0.3),
        "4": (0.975, 0.65, 0.45, 0.3), "5": (0.975, 0.0, 0.45, 0.3), "6": (0.975, -0.65, 0.45, 0.3), "7": (0.0, 0.0, 1.0, 1.6)}


class Wson6Footprint(unittest.TestCase):
    def setUp(self):
        self.text = custom_fp.wson6_mod()
        self.pads = [(m[0], m[1], tuple(map(float, m[2:6])), m[6]) for m in PAD.findall(self.text)]

    def test_copper_pads_equal_the_drawing(self):
        self.assertEqual({n: box for n, _k, box, layers in self.pads if "F.Cu" in layers}, WANT)

    def test_paste_of_the_thermal_pad_is_two_areas(self):
        paste = [box for n, _k, box, layers in self.pads if "F.Paste" in layers and "F.Cu" not in layers]
        self.assertEqual(sorted(paste), [(0.0, -0.45, 1.0, 0.7), (0.0, 0.45, 1.0, 0.7)])
        self.assertTrue(all("F.Paste" not in layers for n, _k, _b, layers in self.pads if n == "7" and "F.Cu" in layers))

    def test_no_hole_in_the_footprint(self):
        self.assertEqual({kind for _n, kind, _b, _l in self.pads}, {"smd"})

    def test_courtyard_encloses_the_pads(self):
        m = re.search(rf'\(fp_rect \(start {N} {N}\) \(end {N} {N}\).*?"F\.CrtYd"', self.text)
        x0, y0, x1, y1 = map(float, m.groups())
        for x, y, w, h in WANT.values():
            self.assertTrue(x0 <= x - w / 2 and x + w / 2 <= x1 and y0 <= y - h / 2 and y + h / 2 <= y1)

    def test_library_holds_the_footprint(self):
        with tempfile.TemporaryDirectory() as t:
            self.assertTrue((custom_fp.write_library(t) / "WSON-6_DRV.kicad_mod").exists())


if __name__ == "__main__":
    unittest.main()
