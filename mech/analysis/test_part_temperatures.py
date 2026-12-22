# SPDX-License-Identifier: Apache-2.0
"""part_temperatures.py: part ratings against the closed-housing estimate (HW-013). Not a
measurement."""

import part_temperatures as pt
import thermal_lumped as tl

ROOM_C = 35.0
CASES = 4
ABOVE_EVERY_SHELL_C = 200.0


def test_the_air_in_the_housing_is_taken_no_colder_than_the_shell_at_35_degc():
    shells = sorted(c.shell_c for c in tl.cases() if c.level == "HIGH" and c.t_amb == ROOM_C)
    assert pt.shells_c("HIGH") == shells
    assert len(shells) == CASES


def test_a_rating_below_every_shell_is_exceeded_in_every_case():
    assert pt.exceeded(rating_c=0.0, level="DEFAULT") == CASES
    assert pt.exceeded(rating_c=ABOVE_EVERY_SHELL_C, level="HIGH") == 0


def test_the_load_switch_junction_is_above_the_air_around_it():
    row = pt.junctions("HIGH")["U7"]
    assert all(tj > shell for tj, shell in zip(row, pt.shells_c("HIGH"), strict=True))
