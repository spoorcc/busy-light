# SPDX-License-Identifier: Apache-2.0
"""Plan 22 S2b (ADR-0035): the land pattern CUSTOM:USON-10_DQA of the ESD array TPD4E05U06DQAR.

The expected numbers are written here from the TI drawing DQA0010A "Example board layout" (SLVSBO7O page 29): ten pads
0.565 mm wide, eight of them 0.2 mm high and the two ground pads 0.4 mm high, pitch 0.5 mm, outer pad edges 0.835 mm
from the centre line. They are not read from the generator."""
import re
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "gen"))
import custom_fp  # noqa: E402


def _pads(text):
    out = {}
    for m in re.finditer(r'\(pad "(\w+)" smd \w+ \(at ([-\d.]+) ([-\d.]+)\) \(size ([-\d.]+) ([-\d.]+)\)', text):
        out[m.group(1)] = tuple(float(v) for v in m.groups()[1:])
    return out


class Uson10Footprint(unittest.TestCase):
    def setUp(self):
        self.text = custom_fp.uson10_mod()
        self.pads = _pads(self.text)

    def test_name(self):
        self.assertEqual(custom_fp.USON10_NAME, "USON-10_DQA")
        self.assertIn('(footprint "USON-10_DQA"', self.text)

    def test_ten_pads_numbered_counter_clockwise_from_top_left(self):
        self.assertEqual(sorted(self.pads, key=int), [str(n) for n in range(1, 11)])
        for n, y in zip(("1", "2", "3", "4", "5"), (-1.0, -0.5, 0.0, 0.5, 1.0)):
            self.assertEqual(self.pads[n][:2], (-0.5525, y), n)       # left column, top to bottom
        for n, y in zip(("6", "7", "8", "9", "10"), (1.0, 0.5, 0.0, -0.5, -1.0)):
            self.assertEqual(self.pads[n][:2], (0.5525, y), n)        # right column, bottom to top

    def test_pad_sizes(self):
        for n, (x, y, w, h) in self.pads.items():
            self.assertAlmostEqual(w, 0.565, 6, n)
            self.assertAlmostEqual(h, 0.4 if n in ("3", "8") else 0.2, 6, n)

    def test_outer_edge_of_the_pads_is_0_835_from_the_centre(self):
        for n, (x, y, w, h) in self.pads.items():
            self.assertAlmostEqual(abs(x) + w / 2, 0.835, 6, n)

    def test_pads_do_not_touch(self):
        """Neighbouring pads of one column leave at least 0.3 mm (pitch 0.5 minus the 0.2 mm pad)."""
        ys = sorted(y for n, (x, y, w, h) in self.pads.items() if x < 0)
        for a, b in zip(ys, ys[1:]):
            self.assertGreaterEqual(b - a - 0.2, 0.3 - 1e-9)

    def test_courtyard_encloses_the_pads(self):
        m = re.search(r'\(fp_rect \(start ([-\d.]+) ([-\d.]+)\) \(end ([-\d.]+) ([-\d.]+)\).*?"F\.CrtYd"', self.text)
        self.assertIsNotNone(m)
        x0, y0, x1, y1 = (float(v) for v in m.groups())
        for n, (x, y, w, h) in self.pads.items():
            self.assertLessEqual(x0, x - w / 2, n)
            self.assertGreaterEqual(x1, x + w / 2, n)
            self.assertLessEqual(y0, y - h / 2, n)
            self.assertGreaterEqual(y1, y + h / 2, n)

    def test_deterministic(self):
        self.assertEqual(self.text, custom_fp.uson10_mod())

    def test_library_holds_the_footprint(self):
        with tempfile.TemporaryDirectory() as t:
            pretty = custom_fp.write_library(t)
            self.assertTrue((pretty / "USON-10_DQA.kicad_mod").exists())


if __name__ == "__main__":
    unittest.main()
