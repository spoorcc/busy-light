# SPDX-License-Identifier: Apache-2.0
"""PCB spike: the mechanical envelope table and the placer (pure Python, no KiCad needed)."""
import math
import sys
import unittest
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "gen"))
import mech_outline as MO  # noqa: E402
import pcb_place  # noqa: E402


class Placer(unittest.TestCase):
    def test_deterministic_and_overlap_free(self):
        parts = {"A": {"w": 2, "h": 1, "pads": {"1": (-1, 0), "2": (1, 0)}},
                 "B": {"w": 2, "h": 1, "pads": {"1": (-1, 0), "2": (1, 0)}},
                 "C": {"w": 2, "h": 1, "pads": {"1": (-1, 0), "2": (1, 0)}}}
        nets = {"n1": [("A", "2"), ("B", "1")], "n2": [("B", "2"), ("C", "1"), ("F", "1")]}
        fixed_pins = {("F", "1"): (5.0, 0.0)}

        def ok(side, x0, y0, x1, y1):
            return all(math.hypot(x, y) <= 10 for x in (x0, x1) for y in (y0, y1))
        r1 = pcb_place.place(parts, nets, fixed_pins, [], ok, seeds=(1,), iters=4000)
        r2 = pcb_place.place(parts, nets, fixed_pins, [], ok, seeds=(1,), iters=4000)
        self.assertEqual(r1[0], r2[0])
        self.assertEqual(r1[3], 0.0)



# ----------------------------------------------------------------------------- r58 profile (plan 08 section S, S1)
# Numbers marked "computed" in the plan were calculated with a throw-away script from the library footprints;
# every value below is a test value and wins over the plan text (the S1 closing commit lists the differences).
BOARD = "r58r8"   # plan 20 S1a: the geometry tests run on the board profile (the r58 record plus the SW1 courtyard)
GEOM_TOL = 1e-6


def _led_pad_polys(az, r):
    return [MO.rect_poly(*MO.polar_in_frame(az, r, dx, dy), hx=0.35, hy=0.35, rot=az - 90.0) for dx, dy in MO.LED_PADS_MM]


class R58Profile(unittest.TestCase):
    def test_the_profiles_are_r58_and_r58r8(self):
        """Since plan 08 S6b the 46 mm r46 profile is gone; plan 11 S1 adds r58r8 (see test_rev8_profile.py)."""
        self.assertEqual(set(MO.PROFILES), {"r58", "r58r8"})
        p = MO.PROFILES["r58"]
        self.assertEqual((p.r_pcb, p.r_ring, p.r_out, p.t_wall), (29.25, 26.0, 32.75, 1.6))
        self.assertEqual((p.n_arc, p.n_ring, p.n_centre, p.n_led), (16, 32, 4, 36))
        self.assertEqual((p.arc_first_deg, p.arc_span_deg), (24.5, 131.0))

    def test_profile_is_frozen(self):
        with self.assertRaises(AttributeError):
            MO.PROFILES["r58"].r_pcb = 30.0

    @pytest.mark.r58r8     # asserts the default profile name; since plan 11 S6 the default is r58r8
    def test_default_profile_is_r58r8_and_binds_the_module_constants(self):
        self.assertEqual(MO.P1_PROFILE, "r58r8")
        self.assertEqual((MO.R_PCB, MO.R_RING, MO.R_OUT, MO.N_LED), (29.25, 26.0, 32.75, 36))

    def test_unknown_profile_name_raises(self):
        with self.assertRaises(ValueError):
            MO.ring_azimuths("r99")

    def test_the_r46_helpers_of_the_old_board_are_gone(self):
        for name in ("led_azimuths", "led_cap_shift_mm", "slot_rect", "slot_segments", "in_slot", "tab_half_intersection",
                     "region_rect_ok", "R_MOVE_P1"):
            self.assertFalse(hasattr(MO, name), name)


class R58Ring(unittest.TestCase):
    def test_arc_azimuths(self):
        az = MO.ring_azimuths(BOARD)
        self.assertEqual(len(az), 32)
        step = 131.0 / 15.0
        self.assertAlmostEqual(az[0], 24.5, places=9)
        self.assertAlmostEqual(az[15], 155.5, places=9)
        self.assertAlmostEqual(az[16], 204.5, places=9)
        self.assertAlmostEqual(az[31], 335.5, places=9)
        for k in (0, 1, 14, 16, 17, 30):
            self.assertAlmostEqual(az[k + 1] - az[k], step, places=9)

    def test_chord_pitch_and_end_chord(self):
        az = MO.ring_azimuths(BOARD)
        p = [MO.polar(26.0, a) for a in az]
        self.assertAlmostEqual(math.dist(p[0], p[1]), 3.959, places=3)
        self.assertAlmostEqual(math.dist(p[31], p[0]), 21.564, places=2)     # across the J1 gap
        self.assertAlmostEqual(math.dist(p[15], p[16]), 21.564, places=2)    # across the module gap
        self.assertAlmostEqual(abs(p[0][1]), 10.78, places=2)                # end LEDs at |y| 10.78

    def test_gaps_are_centred_on_the_j1_and_module_axes(self):
        az = MO.ring_azimuths(BOARD)
        self.assertAlmostEqual(az[0] + az[31] - 360.0, 0.0, places=9)        # symmetric about azimuth 0
        self.assertAlmostEqual(az[15] + az[16], 360.0, places=9)             # symmetric about azimuth 180

    def test_every_led_pad_is_inside_by_the_edge_clearance(self):
        import pcb_rules
        for a in MO.ring_azimuths(BOARD):
            for poly in _led_pad_polys(a, 26.0):
                self.assertLessEqual(max(math.hypot(*q) for q in poly), 29.25 - pcb_rules.EDGE_CLEARANCE)

    def test_centre_leds_order_and_radius(self):
        c = MO.centre_positions(BOARD)
        self.assertEqual([round(a) for _, _, a in c], [135, 225, 315, 45])
        for x, y, a in c:
            self.assertAlmostEqual(math.hypot(x, y), MO.PROFILES[BOARD].centre_r, places=9)
            self.assertAlmostEqual(math.degrees(math.atan2(y, x)) % 360.0, a, places=9)

    def test_centre_radius_is_the_smallest_on_a_tenth_grid_that_clears_sw1(self):
        """Computed 6.4 mm, clearance 0.0235 mm; the four LED courtyards overlap the SW1 courtyard from 5.8 to 6.3."""
        self.assertAlmostEqual(MO.PROFILES[BOARD].centre_r, 6.4, places=9)
        sw1 = MO.rect_poly(0.0, 0.0, 4.25, 3.0, 0.0)
        gaps = {}
        for r10 in (60, 61, 62, 63, 64):
            r = r10 / 10.0
            gaps[r] = min(MO.poly_distance(MO.led_court_poly(a, r), sw1) for a in (45.0, 135.0, 225.0, 315.0))
        print("centre LED to SW1 courtyard clearance by radius:", {k: round(v, 4) for k, v in gaps.items()})
        for r in (6.0, 6.1, 6.2, 6.3):
            self.assertEqual(gaps[r], 0.0)
        self.assertAlmostEqual(gaps[6.4], 0.0235, places=3)
        self.assertGreaterEqual(gaps[6.4], 0.02)

    def test_courtyard_sizes_are_the_library_file_coordinates(self):
        self.assertEqual(MO.LED_COURT_MM, (3.04, 2.50))
        self.assertEqual(MO.CAP_COURT_MM, (2.96, 1.46))
        self.assertEqual(MO.SW1_COURT_MM, (8.5, 6.0))
        self.assertEqual(MO.LED_PADS_MM, ((-0.915, -0.55), (-0.915, 0.55), (0.915, 0.55), (0.915, -0.55)))


class R58Module(unittest.TestCase):
    def test_module_offset_is_derived_from_the_circle(self):
        want = -math.sqrt(29.25 ** 2 - (MO.m("MOD_W") / 2.0) ** 2) + MO.m("MOD_L") / 2.0
        self.assertAlmostEqual(MO.PROFILES[BOARD].mod_off, want, places=9)
        self.assertAlmostEqual(MO.PROFILES[BOARD].mod_off, -20.196, places=3)

    def test_module_corners_are_on_the_circle(self):
        x0, y0, x1, y1 = MO.module_rect(BOARD)
        self.assertAlmostEqual(x0, -28.496, places=3)
        self.assertAlmostEqual(x1, -11.896, places=3)
        self.assertEqual((y0, y1), (-6.6, 6.6))
        for corner in ((x0, y0), (x0, y1)):
            self.assertAlmostEqual(math.hypot(*corner), 29.25, delta=GEOM_TOL)
        self.assertLess(math.hypot(x1, y1), 29.25)

    def test_antenna_strip_is_the_datasheet_length_at_the_board_edge(self):
        x0, y0, x1, y1 = MO.antenna_strip(BOARD)
        self.assertAlmostEqual(x1 - x0, 4.6, places=9)
        self.assertAlmostEqual(x0, -28.496, places=3)
        self.assertAlmostEqual(x1, -23.896, places=3)

    def test_vendor_keepout_is_a_sliver_on_the_board(self):
        """The vendor keep-out (15 mm beyond the antenna end) lies off the board: only a sliver of under 1 mm remains."""
        x0, y0, x1, y1 = MO.vendor_keepout_rect(BOARD)
        self.assertAlmostEqual(x1 - x0, 15.0, places=9)
        # part of the rectangle inside the circle R 29.25: its x extent at the module edge y = +-6.6
        width_on_board = x1 - max(x0, -29.25)           # widest at y = 0, where the circle reaches x -29.25
        self.assertLess(width_on_board, 1.0)
        print("vendor keep-out on the board: %.3f mm wide" % width_on_board)
        self.assertAlmostEqual(width_on_board, 0.754, places=2)

    def test_u9_courtyard_is_a_t_shape_in_the_footprint_frame(self):
        self.assertEqual((MO.U9_COURT_NECK, MO.U9_COURT_WIDE, MO.U9_BODY_AXIS0), ((-5.6, 5.85, 6.85), (-26.0, -5.6, 21.6), -11.0))
        poly = MO.u9_court_poly(BOARD)
        xs = [p[0] for p in poly]
        self.assertAlmostEqual(min(xs), -43.496, places=3)
        self.assertAlmostEqual(max(xs), -11.646, places=3)
        self.assertAlmostEqual(max(p[1] for p in poly), 21.6, places=9)
        self.assertEqual(len(poly), 8)

    def test_u9_courtyard_keepout_part_lies_beyond_the_land(self):
        wide_x1 = -28.496 + (-5.6 - MO.U9_BODY_AXIS0)
        self.assertAlmostEqual(wide_x1, -23.096, places=3)
        self.assertGreater(abs(wide_x1), MO.r_move(BOARD))

    def test_antenna_distances_are_pinned(self):
        """Computed: end LED D16 / D17 to the strip 2.40 mm courtyard, 2.71 mm pad, 2.95 mm package body; the ADR
        working value 3 mm is met by none. A regression guard (+-0.02 mm), not a pass criterion for the antenna."""
        strip = MO.box_poly(*MO.antenna_strip(BOARD))
        az = MO.ring_azimuths(BOARD)
        for k in (15, 16):
            court = MO.poly_distance(MO.led_court_poly(az[k], 26.0), strip)
            pad = min(MO.poly_distance(q, strip) for q in _led_pad_polys(az[k], 26.0))
            body = MO.poly_distance(MO.rect_poly(*MO.polar(26.0, az[k]), hx=1.0, hy=1.0, rot=az[k] - 90.0), strip)
            print("D%d to the strip: courtyard %.3f pad %.3f body %.3f" % (k + 1, court, pad, body))
            self.assertAlmostEqual(court, 2.40, delta=0.02)
            self.assertAlmostEqual(pad, 2.71, delta=0.02)
            self.assertAlmostEqual(body, 2.95, delta=0.02)
            self.assertGreaterEqual(court, 0.3)
            self.assertGreaterEqual(pad, 0.3)

    def test_wall_to_antenna_gap(self):
        p = MO.PROFILES[BOARD]
        self.assertAlmostEqual(p.r_out - p.t_wall - p.r_pcb, 1.90, places=9)   # wall inner face minus R_PCB, at the module corners
        x0 = MO.module_rect(BOARD)[0]
        self.assertAlmostEqual(p.r_out - p.t_wall + x0, 2.654, places=3)       # along the axis at the module end


class R58Feet(unittest.TestCase):
    def test_four_feet_with_arc_inner_end(self):
        feet = MO.wall_foot_keepouts(BOARD)
        self.assertEqual(len(feet), 4)
        for name, poly in feet:
            self.assertTrue(name.startswith("foot_"), name)
            ys = [abs(p[1]) for p in poly]
            self.assertAlmostEqual(min(ys), 6.660, delta=0.002)
            self.assertAlmostEqual(max(ys), 8.860, delta=0.002)
            # inner end on the arc R 22.5 (not a straight edge at x 22.5): points on both y limits sit on the arc
            inner = [p for p in poly if abs(math.hypot(*p) - 22.5) < 1e-6]
            self.assertGreaterEqual(len(inner), 4)
            self.assertLessEqual(MO.arc_sagitta(poly, 22.5), 0.01)

    def test_face_is_the_largest_position_that_clears_the_end_led(self):
        self.assertAlmostEqual(MO.wall_face_y(BOARD), 8.360, places=9)
        self.assertAlmostEqual(MO.wall_face_y_continuous(BOARD), 8.3605, delta=0.0002)
        face = MO.wall_face_y(BOARD)
        self.assertAlmostEqual(face - 0.6, 7.760, places=9)                  # centre line
        az = MO.ring_azimuths(BOARD)
        led = MO.led_court_poly(az[0], 26.0)
        self.assertAlmostEqual(min(abs(q[1]) for q in led), 8.8805, delta=0.0002)
        foot = [poly for n, poly in MO.wall_foot_keepouts(BOARD) if n == "foot_0_pos"][0]
        gap = MO.poly_distance(led, foot)
        self.assertGreaterEqual(gap, 0.02 - 1e-6)
        self.assertAlmostEqual(gap, 0.02, delta=0.0006)

    def test_feet_clear_every_ring_led_by_the_gap(self):
        gap = min(MO.poly_distance(MO.led_court_poly(a, 26.0), poly) for a in MO.ring_azimuths(BOARD) for _, poly in MO.wall_foot_keepouts(BOARD))
        self.assertGreaterEqual(gap, 0.02 - 1e-6)

    def test_foot_inner_face_against_the_housing_window_and_the_module(self):
        """Open item for the plan 05 revision: 0.06 mm inside the housing window half width 7.1, 0.56 mm from the module."""
        face_in = MO.wall_face_y(BOARD) - 0.6 - 0.6
        self.assertAlmostEqual(face_in, 7.16, places=9)
        self.assertAlmostEqual(7.16 - 7.1, 0.06, places=9)
        self.assertAlmostEqual(7.16 - 6.6, 0.56, places=9)

    def test_end_led_courtyard_edge_is_the_datum_not_the_adr_figures(self):
        face = MO.wall_face_y(BOARD)
        self.assertNotAlmostEqual(face, 8.8, places=1)
        self.assertGreater(face, 8.3)
        self.assertLess(face, 8.4)

    def test_light_edge_gate_is_read_from_the_geometry(self):
        """Plan 08 section S: the inputs of the gate come from wall_foot_keepouts() and ring_azimuths(), not typed."""
        sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "mech" / "analysis"))
        import light_edge as le
        face = MO.wall_face_y(BOARD)
        az = MO.ring_azimuths(BOARD)
        r = 26.0
        # first LED: arc length from D1 to the plane of the wall face (|y| = face) on the ring
        cross = math.degrees(math.asin(face / r))
        first = r * math.radians(az[0] - cross)
        pitch = r * math.radians(az[1] - az[0])
        print("gate inputs: wall face |y| %.3f, crossing azimuth %.3f, first %.4f, arc pitch %.4f" % (face, cross, first, pitch))
        self.assertAlmostEqual(cross, 18.756, places=2)
        self.assertAlmostEqual(first, 2.607, places=2)
        self.assertAlmostEqual(pitch, 3.963, places=3)
        arc = le.Arc(16, pitch, first)
        ratio = le.edge_ratio_arc(1.0, arc, "mirror")
        print("light-edge gate: %.4f of the plateau at 1.0 mm (limit 0.90)" % ratio)
        self.assertGreaterEqual(ratio, 0.90)
        self.assertAlmostEqual(ratio, 0.9007, delta=0.0006)


class R58Outline(unittest.TestCase):
    def test_notch_is_in_the_middle_of_arc_a(self):
        az = MO.ring_azimuths(BOARD)
        self.assertAlmostEqual((az[7] + az[8]) / 2.0, MO.m("NOTCH_AZ"), places=9)

    def test_outline_is_closed_has_no_tab_and_stays_on_the_circle(self):
        seg = MO.outline_segments(profile=BOARD)
        pts = [(s[1], s[-1]) for s in seg]
        for a, b in zip(pts, pts[1:] + pts[:1]):
            self.assertAlmostEqual(a[1][0], b[0][0], places=6)
            self.assertAlmostEqual(a[1][1], b[0][1], places=6)
        self.assertEqual([s[0] for s in seg], ["arc", "arc", "arc"])         # no tab, no slot: no line segment; the circle in two halves + the notch
        for s in seg:
            for q in s[1:]:
                self.assertLessEqual(math.hypot(*q), 29.25 + 1e-6)
        r_pts = sorted(round(math.hypot(*q), 6) for s in seg for q in (s[1], s[-1]))
        self.assertEqual(set(r_pts), {29.25})

    def test_no_arc_of_the_outline_is_longer_than_180_degrees(self):
        """Plan 08 S4: KiKit builds an invalid outline polygon (self-intersection, panelization fails) from one arc of 354 degrees;
        with the circle in two arcs of 177 degrees it is valid."""
        for _, a, mid, b in MO.outline_segments(profile=BOARD):
            d = 2.0 * (a[0] * (mid[1] - b[1]) + mid[0] * (b[1] - a[1]) + b[0] * (a[1] - mid[1]))          # centre of the circle through a, mid, b
            ux = ((a[0]**2 + a[1]**2) * (mid[1] - b[1]) + (mid[0]**2 + mid[1]**2) * (b[1] - a[1]) + (b[0]**2 + b[1]**2) * (a[1] - mid[1])) / d
            uy = ((a[0]**2 + a[1]**2) * (b[0] - mid[0]) + (mid[0]**2 + mid[1]**2) * (a[0] - b[0]) + (b[0]**2 + b[1]**2) * (mid[0] - a[0])) / d
            ta, tm, tb = (math.degrees(math.atan2(q[1] - uy, q[0] - ux)) for q in (a, mid, b))
            ccw_to_b, ccw_to_mid = (tb - ta) % 360.0, (tm - ta) % 360.0
            sweep = ccw_to_b if ccw_to_mid < ccw_to_b else 360.0 - ccw_to_b          # the arc a to b through mid
            self.assertLessEqual(sweep, 180.0 + 1e-6, (a, mid, b))

    def test_inside_pcb_is_a_circle_minus_the_notch(self):
        self.assertTrue(MO.inside_pcb(0.0, 0.0, profile=BOARD))
        self.assertFalse(MO.inside_pcb(0.0, 29.25, profile=BOARD))             # the notch
        self.assertFalse(MO.inside_pcb(0.0, 29.25 - 1.0, profile=BOARD))       # inside the notch circle
        self.assertTrue(MO.inside_pcb(0.0, 29.25 - 1.5 - 0.5, profile=BOARD))  # 0.5 mm beside it
        self.assertFalse(MO.inside_pcb(30.0, 0.0, profile=BOARD))              # no tab at azimuth 0
        self.assertTrue(MO.inside_pcb(-28.0, 0.0, profile=BOARD))              # no slot at the antenna end

    def test_check6_notch_clearance(self):
        """Every pad and courtyard of the ring at least EDGE_CLEARANCE + 0.1 mm from the notch circle."""
        import pcb_rules
        need = pcb_rules.EDGE_CLEARANCE + 0.1
        ncx, ncy = MO.polar(29.25, MO.m("NOTCH_AZ"))
        worst_pad, worst_court = 1e9, 1e9
        for a in MO.ring_azimuths(BOARD):
            worst_court = min(worst_court, MO.poly_point_distance(MO.led_court_poly(a, 26.0), (ncx, ncy)) - MO.m("NOTCH_R"))
            for poly in _led_pad_polys(a, 26.0):
                worst_pad = min(worst_pad, MO.poly_point_distance(poly, (ncx, ncy)) - MO.m("NOTCH_R"))
        print("notch to nearest LED pad %.3f mm, to nearest courtyard %.3f mm" % (worst_pad, worst_court))
        self.assertGreaterEqual(worst_pad, need)
        self.assertGreaterEqual(worst_court, need)
        self.assertAlmostEqual(worst_pad, 0.96, delta=0.02)
        self.assertAlmostEqual(worst_court, 0.54, delta=0.02)

    def test_hook_and_post_follow_the_board(self):
        self.assertAlmostEqual(MO.r_post(BOARD), 29.25 - 2.0, places=9)
        self.assertEqual([h[0] for h in MO.hook_keepouts(BOARD)], [30.0, 150.0, 270.0])
        self.assertAlmostEqual(MO.hook_keepouts(BOARD)[0][1], 29.25 - MO.m("HOOK_OVERLAP"), places=9)
        self.assertAlmostEqual(MO.post_keepouts(BOARD)[0][1], 27.25 - 1.0, places=9)

    def test_panel_tab_boxes_reach_from_r_25_95_to_the_edge(self):
        boxes = MO.panel_tab_keepouts(BOARD)
        self.assertEqual(len(boxes), 4)
        for name, poly in boxes:
            self.assertTrue(name.startswith("tab_"))
            az = float(name[4:])
            ux, uy = math.cos(math.radians(az)), math.sin(math.radians(az))
            radial = [q[0] * ux + q[1] * uy for q in poly]
            self.assertAlmostEqual(min(radial), 25.95, places=9)               # R_PCB - (3.0 + 0.3)
            self.assertAlmostEqual(max(radial), 29.25 + 1.0, places=9)
            tang = [-q[0] * uy + q[1] * ux for q in poly]
            self.assertAlmostEqual(max(tang), 1.5 + 3.0 + 0.3, places=9)


class R58Housing(unittest.TestCase):
    def test_j1_mouth_and_largest_dimension(self):
        self.assertAlmostEqual(MO.j1_mouth_r(BOARD), 31.65, places=9)
        self.assertAlmostEqual(MO.largest_dim_mm(MO.j1_mouth_r(BOARD), profile=BOARD), 65.5, places=9)
        self.assertLessEqual(MO.largest_dim_mm(MO.j1_mouth_r(BOARD), profile=BOARD), MO.MAX_DIM_SPIKE_MM)
        self.assertAlmostEqual(MO.largest_dim_mm(31.65 + 0.5, profile=BOARD), 66.0, places=9)   # the courtyard front is over the guard
        self.assertGreater(MO.largest_dim_mm(31.65 + 0.5, profile=BOARD), MO.MAX_DIM_SPIKE_MM)

    def test_j1_constants_give_the_documented_extents(self):
        self.assertEqual((MO.J1_FAB_FRONT_Y, MO.J1_AXIS_X, MO.J1_PAD_ROWS_Y), (8.61, 2.975, (0.0, 1.35)))
        self.assertEqual(MO.J1_COURT, (-2.3, 8.25, -1.06, 9.11))
        self.assertEqual(MO.J1_PAD_Y, (-0.35, 5.21))
        x0, x1 = MO.j1_courtyard_r_range(BOARD)
        self.assertAlmostEqual(x0, 21.98, places=2)
        self.assertAlmostEqual(x1, 32.15, places=2)
        self.assertAlmostEqual(MO.j1_courtyard_half_width(), 5.275, places=9)
        rows = MO.j1_pad_row_r(BOARD)
        self.assertAlmostEqual(rows[0], 23.04, places=2)
        self.assertAlmostEqual(rows[1], 24.39, places=2)
        self.assertAlmostEqual(MO.j1_pad_r_range(BOARD)[0], 22.69, places=2)    # rear pad edge, ADR-0027 "about 22.7"
        self.assertAlmostEqual(MO.j1_pad_r_range(BOARD)[1], 28.25, places=2)    # shell pin end

    def test_check7_j1_pads_inside_the_edge(self):
        """Every J1 pad at least 0.5 mm inside the edge (computed 0.6 mm, thin); the receptacle body is not a pad."""
        pads = _j1_pad_boxes()
        self.assertEqual(len(pads), 20)
        worst = 1e9
        for (fx, fy, w, h) in pads:
            mx, my = MO.j1_to_mech(fx, fy, BOARD)
            for sx in (-1, 1):
                for sy in (-1, 1):
                    # footprint x is lateral (mech y), footprint y is radial (mech x)
                    px, py = mx + sy * h / 2.0, my + sx * w / 2.0
                    worst = min(worst, 29.25 - math.hypot(px, py))
        print("J1 pads to the board edge: %.3f mm" % worst)
        self.assertGreaterEqual(worst, 0.5)
        self.assertAlmostEqual(worst, 0.6, delta=0.05)

    def test_led_courtyards_keep_out_of_the_strip_and_the_feet(self):
        strip = MO.box_poly(*MO.antenna_strip(BOARD))
        for a in MO.ring_azimuths(BOARD):
            poly = MO.led_court_poly(a, 26.0)
            self.assertGreater(MO.poly_distance(poly, strip), 0.3)
            for _, foot in MO.wall_foot_keepouts(BOARD):
                self.assertGreater(MO.poly_distance(poly, foot), 0.0)


def _j1_pad_boxes():
    """(x, y, w, h) of the pads of the stored J1 footprint (footprint frame, mm)."""
    import re
    path = Path(__file__).resolve().parent.parent / "board" / "CUSTOM.pretty" / "USB_C_Receptacle_GCT_USB4085_edge.kicad_mod"
    txt = path.read_text()
    return [tuple(float(v) for v in m) for m in re.findall(r'\(pad "\w+" \w+ \w+\s+\(at ([-\d.]+) ([-\d.]+)[^)]*\)\s+\(size ([-\d.]+) ([-\d.]+)\)', txt)]


class R58Land(unittest.TestCase):
    def test_r_move_is_derived_from_the_ring(self):
        want = 26.0 - 1.25 - 0.02 - 1.46 - 0.2 - 0.35
        self.assertAlmostEqual(MO.r_move(BOARD), want, places=9)
        self.assertAlmostEqual(MO.r_move(BOARD), 22.72, places=9)

    def test_land_is_the_annulus_minus_the_module(self):
        """Independent oracle: numerical integration in 0.05 mm cells (not a copy of the formula). Computed: annulus 1154 mm2,
        module 145.5 mm2 with the 0.3 mm margin, land about 1008 mm2 (before the J1 block, the feet and the keep-outs)."""
        step = 0.05
        r0, r1 = 12.2, MO.r_move(BOARD)
        mx0, my0, mx1, my1 = MO.module_rect(BOARD)
        n_ann = n_land = 0
        x = -r1
        while x < r1:
            y = -r1
            while y < r1:
                cx, cy = x + step / 2, y + step / 2
                if r0 <= math.hypot(cx, cy) <= r1:
                    n_ann += 1
                    if not (mx0 - 0.3 < cx < mx1 + 0.3 and my0 - 0.3 < cy < my1 + 0.3):
                        n_land += 1
                y += step
            x += step
        annulus, land = n_ann * step * step, n_land * step * step
        print("land: annulus %.1f mm2, module %.1f mm2 (margin 0.3), land %.1f mm2" % (annulus, annulus - land, land))
        self.assertAlmostEqual(annulus, math.pi * (r1 ** 2 - r0 ** 2), delta=1.0)
        self.assertAlmostEqual(annulus, 1154.0, delta=2.0)
        self.assertAlmostEqual(land, 1008.0, delta=2.0)

    def test_movable_region_on_synthetic_rectangles(self):
        ok = lambda *a, **k: MO.movable_region_ok(*a, profile=BOARD, **k)
        # inside the land on both sides
        self.assertTrue(ok(0.0, 14.0, 2.0, 15.0))
        self.assertTrue(ok(0.0, 14.0, 2.0, 15.0, side="B"))
        # beyond R_MOVE
        self.assertFalse(ok(0.0, 22.5, 2.0, 23.5))
        self.assertFalse(ok(0.0, 22.5, 2.0, 23.5, side="B"))
        # inside r 12.2: F only
        self.assertFalse(ok(-1.0, 6.0, 1.0, 7.0))
        self.assertTrue(ok(-1.0, 6.0, 1.0, 7.0, side="B"))
        # in a wall foot: the foot starts at R 22.5 and the land ends at R 22.72, so only a sliver of the foot is in the land
        self.assertFalse(ok(21.45, 6.95, 21.55, 7.05))
        self.assertTrue(ok(21.45, 6.95, 21.55, 7.05, side="B"))
        self.assertTrue(ok(21.0, 6.95, 21.1, 7.05))                                  # same y, before the arc R 22.5
        # in the module: F only
        self.assertFalse(ok(-20.0, -1.0, -18.0, 1.0))
        self.assertTrue(ok(-20.0, -1.0, -18.0, 1.0, side="B"))
        # in the antenna strip: both sides (the strip lies beyond R_MOVE, so this is also the land limit)
        self.assertFalse(ok(-26.0, -1.0, -25.0, 1.0))
        self.assertFalse(ok(-26.0, -1.0, -25.0, 1.0, side="B"))
        # in the J1 courtyard sliver (R 21.98 to 22.72, |y| up to 5.275 + 0.3): false on F, true on B
        self.assertFalse(ok(22.0, -1.0, 22.6, 1.0))
        self.assertTrue(ok(22.0, -1.0, 22.6, 1.0, side="B"))
        # 0.3 mm margin around the module (its y edge is 6.6, so 6.9 with the margin)
        self.assertFalse(ok(-15.0, 6.8, -14.0, 8.0))
        self.assertTrue(ok(-15.0, 6.95, -14.0, 8.0))

    def test_keepouts_of_notch_hook_and_tab_lie_beyond_the_land(self):
        r_land = MO.r_move(BOARD)
        self.assertGreater(29.25 - MO.m("HOOK_OVERLAP"), r_land)
        self.assertGreater(MO.r_post(BOARD) + 1.0, r_land)
        self.assertGreater(25.95, r_land)
        self.assertGreater(29.25 - MO.m("NOTCH_R"), r_land)


class ProfileSwitch(unittest.TestCase):
    """The profile is read once at import: tested in subprocesses with a scrubbed environment."""
    SRC = str(Path(__file__).resolve().parent.parent / "gen")

    def _run(self, env_extra, code):
        import os
        import subprocess
        env = {"PATH": os.environ.get("PATH", ""), "HOME": os.environ.get("HOME", "/tmp")}
        env.update(env_extra)
        code = "import sys; sys.path.insert(0, %r); %s" % (self.SRC, code)         # -I ignores PYTHONPATH
        return subprocess.run([sys.executable, "-I", "-c", code], env=env, capture_output=True, text=True)

    def test_unset_gives_r58r8(self):
        """Plan 11 S6: the default profile is r58r8 (the stored board-p1 is the revision-8 board, 58.5 mm)."""
        r = self._run({}, "import mech_outline as M; print(M.P1_PROFILE, M.R_PCB, M.R_OUT, M.N_LED)")
        self.assertEqual(r.stdout.split(), ["r58r8", "29.25", "32.75", "36"], r.stderr)

    def test_r46_is_not_a_profile_any_more(self):
        r = self._run({"P1_PROFILE": "r46"}, "import mech_outline")
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("P1_PROFILE", r.stderr)

    def test_r58_binds_the_constants(self):
        r = self._run({"P1_PROFILE": "r58"}, "import mech_outline as M; print(M.P1_PROFILE, M.R_PCB, M.R_OUT, M.N_LED, M.T_WALL)")
        self.assertEqual(r.stdout.split(), ["r58", "29.25", "32.75", "36", "1.6"], r.stderr)

    def test_empty_and_unknown_values_raise(self):
        for bad in ("", "r99", "R58"):
            r = self._run({"P1_PROFILE": bad}, "import mech_outline")
            self.assertNotEqual(r.returncode, 0, bad)
            self.assertIn("P1_PROFILE", r.stderr, bad)


class ClipSegmentToDisc(unittest.TestCase):
    """Plan 08 S4: the silkscreen outline of U9 crosses the round board edge at its antenna-end corners (DRC silk_edge_clearance);
    the part of each line inside a disc is kept."""

    C = (40.0, 40.0)

    def test_a_segment_inside_is_unchanged(self):
        self.assertEqual(MO.clip_segment_to_disc((41.0, 40.0), (45.0, 42.0), self.C, 10.0), ((41.0, 40.0), (45.0, 42.0)))

    def test_a_segment_across_the_edge_ends_on_the_circle(self):
        q0, q1 = MO.clip_segment_to_disc((30.0, 40.0), (60.0, 40.0), self.C, 10.0)
        self.assertAlmostEqual(q0[0], 30.0, places=9)           # the start is on the circle already
        self.assertAlmostEqual(q1[0], 50.0, places=9)           # the end is cut back from 60 to 50
        self.assertAlmostEqual(q1[1], 40.0, places=9)

    def test_both_ends_outside_keeps_the_chord(self):
        q0, q1 = MO.clip_segment_to_disc((20.0, 43.0), (60.0, 43.0), self.C, 5.0)
        self.assertAlmostEqual(q0[0], 40.0 - 4.0, places=9)     # 3-4-5 triangle: half chord 4
        self.assertAlmostEqual(q1[0], 40.0 + 4.0, places=9)

    def test_a_segment_outside_or_zero_length_outside_is_removed(self):
        self.assertIsNone(MO.clip_segment_to_disc((60.0, 40.0), (70.0, 41.0), self.C, 10.0))
        self.assertIsNone(MO.clip_segment_to_disc((40.0, 60.0), (40.0, 60.0), self.C, 10.0))

    def test_a_zero_length_segment_inside_is_kept(self):
        self.assertEqual(MO.clip_segment_to_disc((41.0, 41.0), (41.0, 41.0), self.C, 10.0), ((41.0, 41.0), (41.0, 41.0)))


if __name__ == "__main__":
    unittest.main()


@pytest.mark.r58r8
class BoardCentre(unittest.TestCase):
    """Plan 20 S1a: the board facts of test_rev8_profile.py (plan 11 S1, C8; ADR-0026)."""

    B3U_COURT = (4.8, 3.3)  # Button_Switch_SMD:SW_SPST_B3U-1000P F.CrtYd, library file (plan 11 C8)

    def test_the_centre_radius_is_the_literal_6_4(self):
        """HW-001 centre radius 6.4 mm."""
        self.assertEqual(MO.prof().centre_r, 6.4)

    def test_sw1_is_the_b3u_courtyard_of_the_library_file(self):
        self.assertEqual(MO.B3U_COURT_MM, self.B3U_COURT)
        self.assertEqual(MO.prof().sw1_court, self.B3U_COURT)

    def test_the_rule_would_give_4_2_for_the_b3u_and_is_not_used(self):
        """Alternative C8 (b) of plan 11: the radius the old rule would give for the B3U; the board keeps 6.4."""
        self.assertAlmostEqual(MO._centre_radius(self.B3U_COURT, MO.FOOT_LED_GAP_MM), 4.2, places=9)

    def test_centre_leds_clear_the_b3u_courtyard_by_the_foot_gap(self):
        box = MO.rect_poly(0.0, 0.0, self.B3U_COURT[0] / 2.0, self.B3U_COURT[1] / 2.0, 0.0)
        for a in (45.0, 135.0, 225.0, 315.0):
            self.assertGreaterEqual(MO.poly_distance(MO.led_court_poly(a, 6.4), box), 0.02)

    def test_the_sw1_box_of_led_cells_is_the_b3u_courtyard(self):
        import led_cells
        xs = [p[0] for p in led_cells._sw1_box()]
        ys = [p[1] for p in led_cells._sw1_box()]
        self.assertAlmostEqual(max(xs) - min(xs), self.B3U_COURT[0], places=9)
        self.assertAlmostEqual(max(ys) - min(ys), self.B3U_COURT[1], places=9)
