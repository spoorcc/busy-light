# SPDX-License-Identifier: Apache-2.0
"""thermal_lumped.py: the closed-housing estimate of MECH-005 and HW-013 (RV-027 finding A3).
Model checks, not a measurement."""

import math
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import housing_params as hp  # noqa: E402
import thermal_lumped as tl  # noqa: E402


class Model(unittest.TestCase):
    def test_area_is_that_of_a_closed_cylinder(self):
        face = math.pi * 0.0655**2 / 4.0
        side = math.pi * 0.0655 * 0.01645
        self.assertAlmostEqual(tl.area_m2(65.5, 16.45, faces=2), side + 2 * face, places=9)
        self.assertAlmostEqual(tl.area_m2(65.5, 16.45, faces=1), side + face, places=9)

    def test_without_radiation_the_rise_is_power_over_h_times_area(self):
        self.assertAlmostEqual(
            tl.rise_k(2.0, 0.01, h_conv=10.0, eps=0.0, t_amb=25.0), 20.0, places=6
        )

    def test_the_rise_closes_the_energy_balance(self):
        a, dt = 0.01, tl.rise_k(6.75, 0.01, h_conv=10.0, eps=0.9, t_amb=35.0)
        hr = tl.h_rad(35.0 + dt, 35.0, 0.9)
        self.assertAlmostEqual((10.0 + hr) * a * dt, 6.75, places=4)

    def test_allowed_power_is_the_inverse_of_the_rise(self):
        p = tl.allowed_w(19.0, 0.01, h_conv=10.0, eps=0.9, t_amb=35.0)
        self.assertAlmostEqual(tl.rise_k(p, 0.01, h_conv=10.0, eps=0.9, t_amb=35.0), 19.0, places=4)


class Inputs(unittest.TestCase):
    def test_the_housing_size_and_the_current_limits_come_from_the_repository(self):
        self.assertEqual(tl.housing_size_mm(), (hp.D_OUT, hp.Z_LID_TOP))
        self.assertEqual(sorted(tl.limits_ma()), ["DEFAULT", "HIGH", "HIGH_LOCKED"])

    def test_every_case_is_listed_once(self):
        rows = tl.cases()
        self.assertEqual(len(rows), len({(r.level, r.faces, r.h_conv, r.t_amb) for r in rows}))
        self.assertEqual(len(rows), 3 * 2 * 2 * 2)


if __name__ == "__main__":
    unittest.main()
