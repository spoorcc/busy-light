# SPDX-License-Identifier: Apache-2.0
"""Plan 11 S1: the `r58r8` profile (HW-001 centre radius 6.4 mm, SW1 = Omron B3U-1000P courtyard 4.8 x 3.3 mm)."""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import led_cells  # noqa: E402
import mech_outline as MO  # noqa: E402
import netlist_path as NP  # noqa: E402

B3U_COURT = (4.8, 3.3)  # library file, plan 11 C8 (the file wins over the 4.0 x 3.5 of plan 09)
TL3342_COURT = (8.5, 6.0)


class ProfileRecord(unittest.TestCase):
    def test_both_profiles_exist(self):
        self.assertEqual(set(MO.PROFILES), {"r58", "r58r8"})

    def test_r58r8_is_a_copy_of_r58_except_the_switch(self):
        a, b = MO.PROFILES["r58"], MO.PROFILES["r58r8"]
        for f in a.__dataclass_fields__:
            if f != "sw1_court":
                self.assertEqual(getattr(a, f), getattr(b, f), f)
        self.assertEqual(a.sw1_court, TL3342_COURT)
        self.assertEqual(b.sw1_court, B3U_COURT)

    def test_centre_radius_is_the_literal_6_4_in_both(self):
        for name in ("r58", "r58r8"):
            self.assertEqual(MO.PROFILES[name].centre_r, 6.4)

    def test_derived_radius_for_the_b3u_is_4_2_and_for_the_tl3342_6_4(self):
        """Alternative C8 (b) of plan 11: the radius the old rule would give. It is not used."""
        self.assertAlmostEqual(MO._centre_radius(B3U_COURT, MO.FOOT_LED_GAP_MM), 4.2, places=9)
        self.assertAlmostEqual(MO._centre_radius(TL3342_COURT, MO.FOOT_LED_GAP_MM), 6.4, places=9)

    def test_centre_leds_clear_the_b3u_courtyard_by_the_foot_gap(self):
        box = MO.rect_poly(0.0, 0.0, B3U_COURT[0] / 2.0, B3U_COURT[1] / 2.0, 0.0)
        for a in (45.0, 135.0, 225.0, 315.0):
            self.assertGreaterEqual(MO.poly_distance(MO.led_court_poly(a, 6.4), box), 0.02)

    def test_sw1_box_reads_the_profile(self):
        for name, court in (("r58", TL3342_COURT), ("r58r8", B3U_COURT)):
            xs = [p[0] for p in led_cells._sw1_box(name)]
            ys = [p[1] for p in led_cells._sw1_box(name)]
            self.assertAlmostEqual(max(xs) - min(xs), court[0], places=9)
            self.assertAlmostEqual(max(ys) - min(ys), court[1], places=9)

    def test_sw1_box_default_is_the_active_profile(self):
        self.assertEqual(led_cells._sw1_box(), led_cells._sw1_box(MO.P1_PROFILE))

    def test_unknown_profile_still_raises(self):
        with self.assertRaises(ValueError):
            led_cells._sw1_box("r99")


class NetlistPath(unittest.TestCase):
    def test_r58r8_resolves_to_its_own_file(self):
        p = NP.netlist_path("r58r8")
        self.assertEqual(p.name, "full-r58r8.net")
        self.assertTrue(p.exists())

    def test_r58r8_netlist_is_a_copy_of_r58_until_s2(self):
        """S2 regenerates it. This test must be deleted or changed in the S2 change set."""
        self.assertEqual(NP.netlist_path("r58r8").read_bytes(), NP.netlist_path("r58").read_bytes())


if __name__ == "__main__":
    unittest.main()
