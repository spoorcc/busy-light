# SPDX-License-Identifier: Apache-2.0
"""Tests of the arc-end luminance model (ADR-0027, MECH-015 proposal)."""

import math

import light_edge as le
import pytest

TABLE_ROWS = 3  # header, absorbing, mirror
PLATEAU_TOLERANCE = 1.05  # the far end of the probe range is within 5 % of the plateau


def test_point_source_is_one_on_axis_and_falls_with_distance():
    assert le.point_source(0.0, 8.0) == pytest.approx(1.0 / 64.0)
    assert le.point_source(5.0, 8.0) < le.point_source(0.0, 8.0)


def test_led_positions_start_half_a_pitch_from_the_wall():
    assert le.led_positions(4, 5.0) == [2.5, 7.5, 12.5, 17.5]


@pytest.mark.parametrize(("n", "pitch"), [(3, 5.0), (12, 0.0), (12, -1.0)])
def test_led_positions_reject_degenerate_arcs(n, pitch):
    with pytest.raises(ValueError, match="at least"):
        le.led_positions(n, pitch)


def test_absorbing_wall_gives_half_the_plateau_at_the_wall():
    assert le.edge_ratio(0.0, 12, 5.2, "absorbing") == pytest.approx(0.50, abs=0.02)


def test_absorbing_wall_table_of_adr_0027():
    assert le.edge_ratio(2.6, 12, 5.2, "absorbing") == pytest.approx(0.71, abs=0.02)
    assert le.edge_ratio(5.2, 12, 5.2, "absorbing") == pytest.approx(0.84, abs=0.02)
    assert le.distance_to_fraction(0.9, 12, 5.2, "absorbing") == pytest.approx(7.0, abs=0.3)


def test_absorbing_ratio_rises_from_the_wall_to_the_plateau():
    ratios = [le.edge_ratio(s, 12, 5.2, "absorbing") for s in (0.0, 1.0, 2.6, 5.2, 7.8, 10.4)]
    assert ratios == sorted(ratios)
    assert ratios[-1] < PLATEAU_TOLERANCE


def test_mirror_wall_is_flat_up_to_the_wall():
    for s in le.PROBES_MM:
        assert le.edge_ratio(s, 12, 5.2, "mirror") == pytest.approx(1.0, abs=0.03)
    assert le.distance_to_fraction(0.9, 12, 5.2, "mirror") == 0.0


def test_edge_ratio_at_the_wall_does_not_depend_on_pitch_or_count():
    for n, pitch in ((12, 4.0), (12, 6.6), (24, 5.2)):
        assert le.edge_ratio(0.0, n, pitch, "absorbing") == pytest.approx(0.50, abs=0.03)


def test_table_has_a_row_per_wall():
    rows = le.table()
    assert len(rows) == TABLE_ROWS
    assert rows[1].startswith("absorbing")
    assert rows[2].startswith("mirror")


# --- Arc API (plan 08 section S, light-edge gate of ADR-0027 revision 7) -----------------------

GATE_LEDS = 16  # one arc of the round 58.5 mm board
GATE_PITCH_MM = 3.963  # arc pitch on R 26.0 (chord 3.959)
GATE_FIRST_MM = 2.607  # arc length from D1 to the plane of the wall face (|y| 8.36)
GATE_PROBE_MM = 1.0  # MECH-015 bracket: 1.0 mm inside the wall
GATE_LIMIT = 0.90  # at least 90 % of the plateau
GATE_VALUE = 0.9007  # computed at plan time; the gate passes with no margin
GATE_NIL_MARGIN = 0.001  # a margin below 0.1 percentage point is no margin


def test_arc_is_a_frozen_record_of_three_fields():
    arc = le.Arc(n=16, pitch_mm=3.963, first_mm=2.607)
    assert (arc.n, arc.pitch_mm, arc.first_mm) == (16, 3.963, 2.607)
    with pytest.raises(AttributeError):
        arc.n = 12  # type: ignore[misc]


def test_arc_length_is_two_firsts_plus_the_gaps_between_leds():
    assert le.Arc(4, 5.0, 2.5).length_mm == pytest.approx(20.0)
    assert le.Arc(16, 3.963, 2.607).length_mm == pytest.approx(2 * 2.607 + 15 * 3.963)


def test_arc_positions_start_at_first_and_step_by_pitch():
    assert le.arc_positions(le.Arc(4, 5.0, 1.0)) == [1.0, 6.0, 11.0, 16.0]


@pytest.mark.parametrize(
    "arc", [le.Arc(3, 5.0, 2.5), le.Arc(12, 0.0, 2.5), le.Arc(12, 5.0, 0.0), le.Arc(12, 5.0, -1.0)]
)
def test_arc_positions_reject_degenerate_arcs(arc):
    with pytest.raises(ValueError, match="at least"):
        le.arc_positions(arc)


@pytest.mark.parametrize("wall", ["absorbing", "mirror"])
@pytest.mark.parametrize("s", [0.0, 1.0, 2.6, 7.8])
def test_wrappers_equal_the_arc_functions_with_half_a_pitch(wall, s):
    arc = le.Arc(12, 5.2, 2.6)
    assert le.luminance(s, 12, 5.2, wall) == pytest.approx(le.luminance_arc(s, arc, wall))
    assert le.plateau(12, 5.2, wall) == pytest.approx(le.plateau_arc(arc, wall))
    assert le.edge_ratio(s, 12, 5.2, wall) == pytest.approx(le.edge_ratio_arc(s, arc, wall))


def test_distance_wrapper_equals_the_arc_function():
    arc = le.Arc(12, 5.2, 2.6)
    assert le.distance_to_fraction(0.9, 12, 5.2, "absorbing") == pytest.approx(
        le.distance_to_fraction_arc(0.9, arc, "absorbing")
    )


def test_adr_table_is_reproduced_through_the_arc_functions():
    arc = le.Arc(12, 5.2, 2.6)
    assert le.edge_ratio_arc(0.0, arc, "absorbing") == pytest.approx(0.50, abs=0.02)
    assert le.edge_ratio_arc(2.6, arc, "absorbing") == pytest.approx(0.71, abs=0.02)
    assert le.edge_ratio_arc(5.2, arc, "absorbing") == pytest.approx(0.84, abs=0.02)


def test_a_first_led_further_from_the_wall_darkens_the_wall_end():
    near = le.edge_ratio_arc(0.0, le.Arc(16, 3.963, 1.9815), "absorbing")
    far = le.edge_ratio_arc(0.0, le.Arc(16, 3.963, 2.607), "absorbing")
    assert far < near


def test_light_edge_gate_of_the_58_mm_board_passes_with_the_mirror_wall():
    arc = le.Arc(GATE_LEDS, GATE_PITCH_MM, GATE_FIRST_MM)
    ratio = le.edge_ratio_arc(GATE_PROBE_MM, arc, "mirror")
    print(f"light-edge gate: {ratio:.4f} of the plateau at {GATE_PROBE_MM} mm")
    assert ratio >= GATE_LIMIT
    assert ratio == pytest.approx(GATE_VALUE, abs=0.0005)


def test_light_edge_gate_has_no_margin_against_the_wall_face_position():
    # Wall face at |y| 8.36 on the ring R 26.0 (computed in mech_outline, pinned by the spike-gate
    # test): the first LED is 2.6065 mm along the arc from the plane of the face. A face 0.01 mm
    # nearer to the gap axis (8.35) moves the first LED 0.0105 mm further and the gate fails
    # (0.8991): the pass is a pass without margin and is reported as that.
    ring_r, step_deg, first_deg = 26.0, 131.0 / 15.0, 24.5

    def first_mm(face_y: float) -> float:
        return ring_r * math.radians(first_deg - math.degrees(math.asin(face_y / ring_r)))

    pitch = ring_r * math.radians(step_deg)

    def ratio(face_y: float) -> float:
        arc = le.Arc(GATE_LEDS, pitch, first_mm(face_y))
        return le.edge_ratio_arc(GATE_PROBE_MM, arc, "mirror")

    assert first_mm(8.36) == pytest.approx(GATE_FIRST_MM, abs=0.001)
    assert ratio(8.36) >= GATE_LIMIT
    assert ratio(8.35) < GATE_LIMIT
    assert ratio(8.36) - GATE_LIMIT < GATE_NIL_MARGIN
