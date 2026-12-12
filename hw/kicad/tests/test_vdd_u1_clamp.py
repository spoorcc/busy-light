# SPDX-License-Identifier: Apache-2.0
"""U5 stock fallback (2026-12-07): VDD_U1 level at the TVS1 hot-plug clamp against the supervisor ratings."""
import sys
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "sim"))
import vdd_u1_clamp as vc  # noqa: E402


class VddU1Clamp(unittest.TestCase):
    def test_no_clamp_current_below_the_zener(self):
        self.assertAlmostEqual(vc.vdd_u1(5.0), 5.0, places=6)

    def test_level_at_14_v(self):
        # 5.4 V at 5 mA plus 60 ohm times the extra current; R_SU1 470 ohm; solved in closed form
        self.assertAlmostEqual(vc.vdd_u1(14.0), 6.1075, places=3)

    def test_margins(self):
        m = vc.margins(14.0)
        self.assertAlmostEqual(m["TPS3808G01 abs max 7.0 V"], 0.892, places=2)
        self.assertAlmostEqual(m["TPS3808E abs max 6.5 V"], 0.392, places=2)
        self.assertLess(m["TPS3808E recommended 6.0 V"], 0.0)   # above the recommended row during the clamp

    def test_monotonic(self):
        self.assertLess(vc.vdd_u1(8.0), vc.vdd_u1(14.0))
