# SPDX-License-Identifier: Apache-2.0
"""N4: the parallel C0G hold-off set must keep tD inside 200 to 600 ms. Uses the netlist for the value present."""
import os
import re
import sys
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "sim"))
import holdoff_cap as hc  # noqa: E402


class HoldoffCap(unittest.TestCase):
    def test_temperature_term(self):
        self.assertAlmostEqual(hc.temp_frac(), 0.003, places=6)      # 30 ppm x 100 K

    def test_recommended_set(self):
        p = hc.SETS["470+150 (2 parts)"]
        self.assertAlmostEqual(hc.c_window(p)[2], 620e-9, delta=1e-12)
        a, b = hc.td_window(p)
        self.assertAlmostEqual(a * 1e3, 620e-9 * 357.6e3 * (1 - 0.053) * 1e3, delta=0.01)
        self.assertGreater(a, 0.200)
        self.assertLess(b, 0.600)
        self.assertTrue(hc.fits(p, 0.006))                           # also with the earlier 0.6 % allowance

    def test_all_sets_match_earlier_table(self):
        # earlier N4 table (0.6 % temperature): 4-part sets in window, 3x220 nF over
        self.assertTrue(hc.fits(hc.SETS["220+220+150+33 (4 parts)"], 0.006))
        self.assertTrue(hc.fits(hc.SETS["220+220+100+68 (4 parts)"], 0.006))
        self.assertFalse(hc.fits(hc.SETS["3x220 (3 parts)"], 0.006))

    def test_tolerance_matters(self):
        p = [(620e-9, .10, "x")]
        self.assertFalse(hc.fits(p))

    def test_selected_set_window(self):
        p = hc.SETS["6x100 (6 parts)"]       # owner decision 2026-11-06; HW-010 revision approved 2026-11-07
        self.assertAlmostEqual(hc.c_window(p)[2], 600e-9, delta=1e-12)
        a, b = hc.td_window(p)
        self.assertAlmostEqual(a * 1e3, 203.2, delta=0.3)
        self.assertAlmostEqual(b * 1e3, 553.2, delta=0.3)
        self.assertTrue(hc.fits(p))

    def test_netlist_set_is_the_selected_set(self):
        """The hold-off capacitors in the netlist (C1, C27, C28, C29) are the set the window was computed for."""
        net = Path(os.environ.get("GATE_NET", HERE / "data" / "gate.net"))
        txt = net.read_text()
        vals = {}
        for ref in ("C1", "C27", "C28", "C29", "C30", "C31"):
            blk = txt[txt.index('(ref "%s")' % ref):][:400]
            m = re.search(r'\(value "(\d+)n C0G 5% (\d+)V"\)', blk)
            self.assertIsNotNone(m, ref)
            vals[ref] = int(m.group(1)) * 1e-9
            self.assertIn("C_1206", blk)
        self.assertEqual(sorted(round(v * 1e9) for v in vals.values()), [100] * 6)
        parts = [(c, .05, ref) for ref, c in vals.items()]
        self.assertTrue(hc.fits(parts))
        self.assertNotIn('(ref "C27")\n      (value "150n', txt)


if __name__ == "__main__":
    unittest.main()


class Tps3808Option(unittest.TestCase):
    """ADR-0025 option B: TPS3808G01 with one 68 nF C0G 5 % on CT (SBVS050N section 6.6 and figure 7-2)."""

    def test_ratios_from_the_180nf_row(self):
        self.assertAlmostEqual(hc.TPS3808_RATIO[0], 0.6019, places=4)
        self.assertAlmostEqual(hc.TPS3808_RATIO[1], 1.3981, places=4)

    def test_68nf_fits_the_window(self):
        a, b = hc.tps3808_window(68.0, 0.05)
        self.assertAlmostEqual(a * 1e3, 221.8, delta=0.2)   # 5 % and 0.3 % C0G temperature term
        self.assertAlmostEqual(b * 1e3, 572.7, delta=0.2)
        self.assertGreater(a, hc.T_MIN)
        self.assertLess(b, hc.T_MAX)

    def test_neighbouring_values_do_not(self):
        self.assertLess(hc.tps3808_window(56.0, 0.05)[0], hc.T_MIN)     # too short at the minimum
        self.assertGreater(hc.tps3808_window(82.0, 0.05)[1], hc.T_MAX)  # too long at the maximum
        self.assertGreater(hc.tps3808_window(100.0, 0.05)[1], hc.T_MAX)  # the 100 nF part on the BOM does not fit alone


class Tps3808eOption(unittest.TestCase):
    """U5 stock fallback (2026-12-07): TPS3808EG01 (SNVSCE0B, hw/evidence/parts/tps3808e.yaml) with the same 68 nF on CT.
    The only toleranced capacitor row is CT = 130 pF (0.75 / 1.25 / 1.75 ms); its ratios are applied to 68 nF (assumption)."""

    def test_ratios_from_the_130pf_row(self):
        self.assertAlmostEqual(hc.TPS3808E_RATIO[0], 0.6, places=6)
        self.assertAlmostEqual(hc.TPS3808E_RATIO[1], 1.4, places=6)

    def test_68nf_fits_the_window(self):
        a, b = hc.tps3808e_window(68.0, 0.05)
        self.assertAlmostEqual(a * 1e3, 221.1, delta=0.2)
        self.assertAlmostEqual(b * 1e3, 573.5, delta=0.2)
        self.assertGreater(a, hc.T_MIN)
        self.assertLess(b, hc.T_MAX)

    def test_neighbouring_values_do_not(self):
        self.assertLess(hc.tps3808e_window(56.0, 0.05)[0], hc.T_MIN)
        self.assertGreater(hc.tps3808e_window(82.0, 0.05)[1], hc.T_MAX)
