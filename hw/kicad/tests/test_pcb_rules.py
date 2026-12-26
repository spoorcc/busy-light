# SPDX-License-Identifier: Apache-2.0
"""Plan 06 G2: rule numbers live in pcb_rules.py (T4) and the generated .kicad_dru is loaded by KiCad (T11).

Pure-Python tests run anywhere. Tests that need pcbnew or kicad-cli are skipped visibly when it is missing.
Run: cd hw/kicad/ && PYTHONPATH=src:tests python3 -m unittest test_pcb_rules
"""
import json
import re
import shutil
import subprocess
import sys
import tempfile
import unittest

from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "gen"))
import pcb_rules as R  # noqa: E402
from part_pins import U7_IN  # noqa: E402

try:
    import pcbnew  # noqa: E402
    import pcb_full  # noqa: E402
    import pcb_stitch  # noqa: E402
except ImportError:  # venv python without KiCad
    pcbnew = None

# The values of write_project and the stitcher at the start of G2 (the current .kicad_pro). Nothing may be looser.
EXPECTED_FLOOR = {"clearance": 0.15, "track": 0.15, "via_diameter": 0.6, "through_hole": 0.2, "annular": 0.15,
                  "hole_clearance": 0.25, "hole_to_hole": 0.45, "edge": 0.3}
DRU_RULES = ("spike_clearance", "spike_track", "board_via", "board_annular", "board_hole_to_hole", "spike_edge")


class Constants(unittest.TestCase):
    def test_floor_is_the_values_found_at_g2(self):
        self.assertEqual(R.FLOOR, EXPECTED_FLOOR)

    def test_floor_equals_thresholds(self):
        """Plan 22 S3 item 2: FLOOR keeps literal values (the container does not import scripts/hwq) and equals the
        floors of the quality gate under the key map below."""
        sys.path.insert(0, str(HERE.parents[2] / "scripts"))
        try:
            from hwq import thresholds
        finally:
            sys.path.pop(0)
        key_map = {"clearance": "min_clearance", "track": "min_track_width", "via_diameter": "min_via_diameter",
                   "through_hole": "min_through_hole_diameter", "annular": "min_via_annular_width",
                   "hole_clearance": "min_hole_clearance", "hole_to_hole": "min_hole_to_hole",
                   "edge": "min_copper_edge_clearance"}
        floors = thresholds.DEFAULT.floors
        self.assertEqual(set(key_map), set(R.FLOOR))
        for mine, theirs in key_map.items():
            self.assertEqual(R.FLOOR[mine], floors[theirs], mine)

    def test_severity_keys_equal_the_gate_file(self):
        keys = [k.strip() for k in (HERE.parents[2] / "scripts" / "hwq" / "rules" / "drc_severity_keys.txt").read_text().splitlines()
                if k.strip() and not k.startswith("#")]
        self.assertEqual(list(R.DRC_SEVERITY_KEYS), keys)

    def test_no_minimum_is_looser_than_the_floor(self):
        for key, val in R.minimums().items():
            self.assertGreaterEqual(val, R.FLOOR[key], key)

    def test_base_values_fit_their_minimums(self):
        self.assertGreaterEqual(R.TRACK, R.MIN_TRACK)
        self.assertGreaterEqual(R.VIA_DIA, R.MIN_VIA_DIA)
        self.assertGreaterEqual((R.VIA_DIA - R.VIA_DRILL) / 2, R.ANNULAR)
        for n, w in R.NET_WIDTH.items():
            self.assertGreaterEqual(w, R.MIN_TRACK, n)

    def test_stitch_margin_and_plane_nets(self):
        self.assertEqual(R.STITCH_MARGIN, 0.06)
        self.assertEqual(R.PLANE_NETS, frozenset({"GND", "+5V"}))

    def test_stitch_width_rule(self):
        self.assertEqual(R.stitch_width("+5V"), R.NET_WIDTH["+5V"])
        self.assertEqual(R.stitch_width("GND"), R.STITCH_W["GND"])
        self.assertEqual(R.STITCH_W["GND"], 0.25)

    def test_net_class_widths(self):
        w = R.net_class_widths()
        self.assertEqual(w["Default"], R.TRACK)
        for n, width in R.NET_WIDTH.items():
            self.assertEqual(w["PWR_" + n.strip("+")], width)
        self.assertEqual(len(w), 1 + len(R.NET_WIDTH))


class Octilinear(unittest.TestCase):
    """Plan 22 S3 item 3 (RQ-02, RQ-03): paths use the eight 45 degree directions, no corner below 90 degrees."""

    @staticmethod
    def directions_ok(pts):
        for p, q in zip(pts, pts[1:]):
            dx, dy = abs(q[0] - p[0]), abs(q[1] - p[1])
            if not (dx < 1e-9 or dy < 1e-9 or abs(dx - dy) < 1e-9):
                return False
        return True

    def test_straight_cases_are_one_segment(self):
        self.assertEqual(R.octilinear((0, 0), (3, 0), True), [(0, 0), (3, 0)])
        self.assertEqual(R.octilinear((0, 0), (0, -2), False), [(0, 0), (0, -2)])
        self.assertEqual(R.octilinear((1, 1), (3, 3), True), [(1, 1), (3, 3)])

    def test_two_segments_one_diagonal_one_axis(self):
        got = R.octilinear((0, 0), (3, 1), True)
        self.assertEqual(got, [(0, 0), (1, 1), (3, 1)])
        got = R.octilinear((0, 0), (3, 1), False)
        self.assertEqual(got, [(0, 0), (2, 0), (3, 1)])
        got = R.octilinear((0, 0), (-1, 3), False)
        self.assertEqual(got, [(0, 0), (0, 2), (-1, 3)])

    def test_every_direction_and_both_bends_are_octilinear_without_acute_corners(self):
        for dx in (-3.7, -1.0, 0.2, 2.9):
            for dy in (-2.2, -0.4, 1.0, 4.1):
                for bend in (True, False):
                    pts = R.octilinear((0.3, -0.7), (0.3 + dx, -0.7 + dy), bend)
                    self.assertTrue(self.directions_ok(pts), (dx, dy, bend, pts))
                    self.assertTrue(R.corners_ok(pts), (dx, dy, bend, pts))
                    self.assertEqual(pts[0], (0.3, -0.7))
                    self.assertAlmostEqual(pts[-1][0], 0.3 + dx)
                    self.assertAlmostEqual(pts[-1][1], -0.7 + dy)

    def test_corners_ok_rejects_a_45_degree_corner(self):
        self.assertFalse(R.corners_ok([(0, 0), (2, 0), (0, 2)]))        # 45 degrees interior
        self.assertTrue(R.corners_ok([(0, 0), (2, 0), (3, 1)]))         # 135 degrees
        self.assertTrue(R.corners_ok([(0, 0), (2, 0), (2, 2)]))         # 90 degrees

    def test_anchor_ends_moves_the_corners_not_the_directions(self):
        grid = [(0.0, 0.0), (1.0, 0.0), (2.0, 1.0)]                      # east, then north-east
        got = R.anchor_ends(grid, (0.02, 0.03), (2.01, 0.98))
        self.assertIsNotNone(got)
        self.assertEqual(got[0], (0.02, 0.03))
        self.assertEqual(got[-1], (2.01, 0.98))
        self.assertTrue(self.directions_ok(got), got)
        self.assertTrue(R.corners_ok(got))
        self.assertLess(max(abs(a - b) for p, q in zip(got[1:-1], grid[1:-1]) for a, b in zip(p, q)), 0.06)

    def test_anchor_ends_of_one_run_gets_a_bend(self):
        got = R.anchor_ends([(0.0, 0.0), (1.0, 1.0)], (0.02, 0.0), (1.0, 1.03))
        self.assertTrue(self.directions_ok(got), got)
        self.assertEqual((got[0], got[-1]), ((0.02, 0.0), (1.0, 1.03)))

    def test_anchor_ends_refuses_a_run_that_would_turn_round(self):
        grid = [(0.0, 0.0), (0.05, 0.0), (0.1, 0.05)]
        self.assertIsNone(R.anchor_ends(grid, (0.2, 0.0), (0.1, 0.05)))

    def test_snap_angle_helper_inputs_stay_on_the_grid(self):
        grid = [(0.0, 0.0), (0.5, 0.0), (0.5, 0.5), (1.5, 1.5)]
        got = R.anchor_ends(grid, (-0.01, 0.02), (1.52, 1.49))
        self.assertTrue(self.directions_ok(got), got)
        self.assertTrue(R.corners_ok(got))


class RunMeta(unittest.TestCase):
    """T16 (meta part): run_meta.json has exactly the specified keys; a missing key is an error."""

    FIELDS = dict(placed_board_sha256="a", dsn_sha256="b", kicad_version="10", jar_sha256="c", fr_passes=60,
                  fr_threads=4, java_version="21", wall_time_s=1.5, planes="none")

    def test_keys(self):
        import pcb_replay

        with tempfile.TemporaryDirectory() as t:
            p = Path(t) / "run_meta.json"
            pcb_replay.write_meta(str(p), **self.FIELDS)
            data = json.loads(p.read_text())
        self.assertEqual(sorted(data), sorted(pcb_replay.META_KEYS))
        self.assertIsInstance(data["fr_passes"], int)
        self.assertIsInstance(data["wall_time_s"], float)

    def test_missing_key_raises(self):
        import pcb_replay

        fields = dict(self.FIELDS)
        del fields["jar_sha256"]
        with self.assertRaises(ValueError):
            pcb_replay.write_meta("/nonexistent/x.json", **fields)


class CleanUpHelpers(unittest.TestCase):
    def test_clamp_track_width(self):
        self.assertEqual(R.clamp_track_width(0.10), R.MIN_TRACK)
        self.assertEqual(R.clamp_track_width(0.12), R.MIN_TRACK)
        self.assertEqual(R.clamp_track_width(0.30), 0.30)

    def test_default_track_is_not_below_minimum(self):
        self.assertGreaterEqual(R.TRACK, R.MIN_TRACK)

    def test_hole_gap_ok_needs_hole_edge_distance(self):
        vias = [(0.0, 0.0, R.VIA_DIA, "GND")]
        need = R.VIA_DRILL + R.HOLE_TO_HOLE          # drill 0.2 each: centre distance 0.65 mm
        self.assertFalse(R.hole_gap_ok(need - 0.01, 0.0, vias))
        self.assertTrue(R.hole_gap_ok(need, 0.0, vias))
        self.assertTrue(R.hole_gap_ok(5.0, 5.0, vias))
        self.assertTrue(R.hole_gap_ok(0.0, 0.0, []))

    def test_hole_gap_ignores_nets(self):
        vias = [(0.0, 0.0, R.VIA_DIA, "+3V3")]
        self.assertFalse(R.hole_gap_ok(0.3, 0.0, vias))

    def test_dangling_via_positions_reads_only_vias(self):
        drc = {"violations": [
            {"type": "via_dangling", "items": [{"description": "Via [GND] on F.Cu - B.Cu", "pos": {"x": 1.0, "y": 2.0}}]},
            {"type": "via_dangling", "items": [{"description": "Track [GND]", "pos": {"x": 9.0, "y": 9.0}}]},
            {"type": "clearance", "items": [{"description": "Via [GND]", "pos": {"x": 7.0, "y": 7.0}}]}]}
        self.assertEqual(R.dangling_via_positions(drc), [(1.0, 2.0)])
        self.assertEqual(R.dangling_via_positions({}), [])

    def test_reuse_targets_nearest_first_same_net_only(self):
        vias = [(3.0, 0.0, 0.6, "GND"), (1.0, 0.0, 0.6, "GND"), (0.5, 0.0, 0.6, "+5V"), (9.0, 0.0, 0.6, "GND")]
        got = R.reuse_targets(0.0, 0.0, vias, "GND", 3.2)
        self.assertEqual([v[0] for v in got], [1.0, 3.0])
        self.assertEqual(R.reuse_targets(0.0, 0.0, vias, "GND", 0.5), [])


class ViaRemoval(unittest.TestCase):
    def test_joins_nothing_only_when_no_second_layer_is_needed(self):
        ends = [(1.0, 1.0, "F.Cu"), (5.0, 5.0, "F.Cu"), (5.0, 5.0, "B.Cu"), (7.0, 7.0, "F.Cu"), (7.0, 7.0, "F.Cu")]
        self.assertTrue(R.joins_nothing(9.0, 9.0, ends, []))            # no track end
        self.assertTrue(R.joins_nothing(1.0, 1.0, ends, []))            # one track end
        self.assertTrue(R.joins_nothing(7.0, 7.0, ends, []))            # two ends on one layer touch each other
        self.assertFalse(R.joins_nothing(5.0, 5.0, ends, []))           # a layer change
        self.assertFalse(R.joins_nothing(9.0, 9.0, [], [(8.0, 8.0, 10.0, 10.0)]))   # a pad is there


class ViaInPad(unittest.TestCase):
    """Plan 08 section 4.3 (HW-008, RV-014): no via may touch an SMD pad grown by 0.05 mm, whatever the net."""
    PAD = (0.0, 0.0, 1.0, 0.5, True)            # a 1.0 x 0.5 mm SMD pad box

    def test_grow_default_is_the_plan_value(self):
        self.assertEqual(R.VIA_IN_PAD_GROW, 0.05)

    def test_via_at_the_pad_centre_hits(self):
        self.assertTrue(R.via_hits_smd_pad(0.5, 0.25, 0.6, [self.PAD]))

    def test_via_partly_over_the_pad_edge_hits(self):
        # centre 0.2 mm right of the pad: the 0.3 mm radius reaches 0.1 mm into the pad
        self.assertTrue(R.via_hits_smd_pad(1.2, 0.25, 0.6, [self.PAD]))

    def test_the_grow_margin_counts(self):
        # edge gap 0.03 mm (centre 0.33 mm right of the pad): inside the 0.05 mm grow, so a hit; 0.07 mm gap is clear
        self.assertTrue(R.via_hits_smd_pad(1.33, 0.25, 0.6, [self.PAD]))
        self.assertFalse(R.via_hits_smd_pad(1.37, 0.25, 0.6, [self.PAD]))
        # the same 0.03 mm gap with no grow is clear
        self.assertFalse(R.via_hits_smd_pad(1.33, 0.25, 0.6, [self.PAD], grow=0.0))

    def test_corner_uses_the_disc_not_a_square(self):
        # centre diagonal from the grown corner (1.05, 0.55): 0.25 mm in x and y is 0.354 mm away, more than the radius 0.3
        self.assertFalse(R.via_hits_smd_pad(1.30, 0.80, 0.6, [self.PAD]))
        # 0.2 mm in x and y is 0.283 mm away: a hit
        self.assertTrue(R.via_hits_smd_pad(1.25, 0.75, 0.6, [self.PAD]))

    def test_via_diameter_sets_the_reach(self):
        # centre 0.4 mm right of the pad, 0.35 mm from the grown box: the 0.6 mm via is clear, a 0.9 mm via is not
        self.assertFalse(R.via_hits_smd_pad(1.4, 0.25, 0.6, [self.PAD]))
        self.assertTrue(R.via_hits_smd_pad(1.4, 0.25, 0.9, [self.PAD]))

    def test_pad_with_a_hole_is_ignored(self):
        self.assertFalse(R.via_hits_smd_pad(0.5, 0.25, 0.6, [(0.0, 0.0, 1.0, 0.5, False)]))

    def test_any_pad_of_the_list_counts_and_an_empty_list_never_hits(self):
        pads = [(5.0, 5.0, 6.0, 6.0, True), (0.0, 0.0, 1.0, 0.5, False), self.PAD]
        self.assertTrue(R.via_hits_smd_pad(0.5, 0.25, 0.6, pads))
        self.assertFalse(R.via_hits_smd_pad(3.0, 3.0, 0.6, pads))
        self.assertFalse(R.via_hits_smd_pad(0.5, 0.25, 0.6, []))

    def test_touching_is_not_a_hit(self):
        # no grow, centre exactly one radius from the right edge: the disc touches the pad only (values exact in binary)
        self.assertFalse(R.via_hits_smd_pad(1.25, 0.25, 0.5, [self.PAD], grow=0.0))
        self.assertTrue(R.via_hits_smd_pad(1.24, 0.25, 0.5, [self.PAD], grow=0.0))


class MainPathSplit(unittest.TestCase):
    def test_main_path_pads(self):
        # HW-017 (plan 08): the 1.5 A path runs J1 -> VBUS -> R22 -> VBUS_IC -> U7 input pad
        self.assertTrue(R.is_main_path_pad("VBUS", "J1", "A4"))
        self.assertTrue(R.is_main_path_pad("VBUS", "TVS1", "1"))
        self.assertTrue(R.is_main_path_pad("VBUS", "R22", "1"))
        self.assertFalse(R.is_main_path_pad("VBUS", "U16", "1"))          # the ESD array carries signals, no supply current
        self.assertTrue(R.is_main_path_pad("VBUS_IC", "R22", "2"))
        self.assertTrue(R.is_main_path_pad("VBUS_IC", "U7", U7_IN))
        self.assertTrue(R.is_main_path_pad("VBUS_IC", "C2", "1"))
        self.assertTrue(R.is_main_path_pad("VBUS_IC", "C61", "1"))
        self.assertFalse(R.is_main_path_pad("VBUS_IC", "R30", "1"))       # enable resistor: microamps
        self.assertFalse(R.is_main_path_pad("VBUS_IC", "R21", "1"))
        self.assertTrue(R.is_main_path_pad("GND", "R1", "2"))             # other nets are not split

    def test_both_main_path_nets_are_wide_outer_and_first(self):
        for n in ("VBUS", "VBUS_IC"):
            self.assertIn(n, R.MAIN_PATH_NETS)
            self.assertIn(n, R.ROUTE_FIRST)
            self.assertIn(n, R.OUTER_ONLY)
            self.assertEqual(R.NET_WIDTH[n], 0.65)

    def test_branch_width_is_a_legal_narrow_track(self):
        self.assertGreaterEqual(R.BRANCH_WIDTH, R.MIN_TRACK)
        self.assertLess(R.BRANCH_WIDTH, R.NET_WIDTH["VBUS_IC"])

    def test_main_path_pins_exist_in_the_main_net_table(self):
        self.assertEqual(R.MAIN_PATH_NETS, ("VBUS", "VBUS_IC"))
        self.assertIn("J1", R.MAIN_PATH_PADS["VBUS"])
        self.assertIn("U7", R.MAIN_PATH_PADS["VBUS_IC"])


class RouteFirst(unittest.TestCase):
    def test_key_nets_are_exact_names_and_not_plane_nets(self):
        self.assertTrue(R.is_key_net("VBUS_IC"))
        self.assertFalse(R.is_key_net("GND"))
        self.assertFalse(R.is_key_net("+5V"))
        self.assertFalse(R.is_key_net("vbus_ic"))
        self.assertTrue(set(R.ROUTE_FIRST).isdisjoint(R.PLANE_NETS))

    def test_the_two_pad_nets_of_rq05_are_routed_first_with_the_netlist_spellings(self):
        for n in ("/CC1_IC", "/CC2_IC", "Net-(U9-GPIO8_(strap))"):
            self.assertIn(n, R.ROUTE_FIRST)
            self.assertTrue(R.is_key_net(n))
            self.assertTrue(R.is_main_path_pad(n, "U9", "1"))        # a net outside MAIN_PATH_NETS keeps every pad in stage 1
        self.assertFalse(set(R.ROUTE_FIRST) & set(R.MAIN_PATH_NETS) - {"VBUS", "VBUS_IC"})

    def test_the_usb_pair_table(self):
        self.assertEqual(R.USB_PAIR, ("/USB_DP", "/USB_DN"))
        self.assertEqual(R.USB_J1_PADS, {"/USB_DP": ("A6", "B6"), "/USB_DN": ("A7", "B7")})
        self.assertEqual({R.USB_TIE_LAYER[n] for n in R.USB_PAIR}, {"F.Cu", "B.Cu"})      # the ties cross: opposite layers

    def test_vbus_path_width_covers_the_top_current_step(self):
        self.assertGreaterEqual(R.NET_WIDTH["VBUS_IC"], R.ipc2221_width_mm(R.I_TOP_STEP_MAX_A) - 0.01)

    def test_vbus_width_at_least_ipc(self):
        """Plan 22 S3 item 6 (HW-020 note 3): VBUS and VBUS_IC carry the HW-020 maximum, 1.76 A, at 10 K rise (0.655 mm by the
        formula; the tolerance of 0.01 mm is below the reading accuracy of the IPC-2221 chart)."""
        for n in ("VBUS", "VBUS_IC"):
            self.assertGreaterEqual(R.NET_WIDTH[n], R.ipc2221_width_mm(R.I_TOP_STEP_MAX_A) - 0.01, n)

    def test_3v3_width_covers_the_regulator_rating(self):
        self.assertGreaterEqual(R.NET_WIDTH["+3V3"], R.ipc2221_width_mm(1.0) - 0.01)     # TLV757P: 1 A

    def test_vbus_path_has_a_placement_weight(self):
        self.assertGreater(R.NET_WEIGHT["VBUS_IC"], 1.0)


@unittest.skipIf(pcbnew is None, "pcbnew (KiCad Python) not available")
class ProjectSeverities(unittest.TestCase):
    """Plan 22 S3 item 1 (DQ-01): every DRC and ERC severity the gate reads is `error` in the written project file."""

    @classmethod
    def setUpClass(cls):
        with tempfile.TemporaryDirectory() as t:
            p = Path(t) / "x.kicad_pro"
            pcb_full.write_project(str(p), "x")
            cls.pro = json.loads(p.read_text())

    def test_every_drc_key_of_the_gate_is_stated_as_error(self):
        keys = [k.strip() for k in (HERE.parents[2] / "scripts" / "hwq" / "rules" / "drc_severity_keys.txt").read_text().splitlines()
                if k.strip() and not k.startswith("#")]
        sev = self.pro["board"]["design_settings"]["rule_severities"]
        self.assertGreater(len(keys), 40)
        self.assertEqual({k: sev.get(k) for k in keys}, {k: "error" for k in keys})
        self.assertEqual(set(sev.values()), {"error"})

    def test_every_erc_key_is_error(self):
        sev = self.pro["erc"]["rule_severities"]
        self.assertTrue(sev)
        self.assertEqual(set(sev.values()), {"error"})
        for k in ("single_global_label", "four_way_junction", "simulation_model_issue", "footprint_filter"):
            self.assertEqual(sev.get(k), "error", k)


class Dru(unittest.TestCase):
    def test_no_rule_ignores_a_finding(self):
        """Plan 22 S3 item 2 (A24): the silk waiver rules of DEV-006 (Withdrawn) are gone; no rule has `severity ignore`."""
        with tempfile.TemporaryDirectory() as t:
            p = Path(t) / "x.kicad_dru"
            R.write_dru(str(p), 4)
            text = p.read_text()
        self.assertNotIn("severity", text)
        self.assertNotIn("silk_waiver", text)
        self.assertFalse(hasattr(R, "silk_waiver_refs"))
        self.assertFalse(hasattr(R, "SILK_WAIVER_REFS"))

    def test_write_dru_is_deterministic_and_complete(self):
        with tempfile.TemporaryDirectory() as t:
            a, b = Path(t) / "a.kicad_dru", Path(t) / "b.kicad_dru"
            R.write_dru(str(a), 4)
            R.write_dru(str(b), 4)
            self.assertEqual(a.read_bytes(), b.read_bytes())
            text = a.read_text()
        self.assertTrue(text.startswith("(version 1)"))
        for name in DRU_RULES:
            self.assertIn('(rule "%s"' % name, text)
        got = dict(re.findall(r"\(constraint (\w+) \(min ([0-9.]+)mm\)\)", text))
        self.assertEqual(float(got["clearance"]), R.CLEARANCE)
        self.assertEqual(float(got["track_width"]), R.MIN_TRACK)
        self.assertEqual(float(got["via_diameter"]), R.MIN_VIA_DIA)
        self.assertEqual(float(got["annular_width"]), R.ANNULAR)
        self.assertEqual(float(got["hole_to_hole"]), R.HOLE_TO_HOLE)
        self.assertEqual(float(got["edge_clearance"]), R.EDGE_CLEARANCE)

    def test_dru_values_not_looser_than_floor(self):
        with tempfile.TemporaryDirectory() as t:
            p = Path(t) / "x.kicad_dru"
            R.write_dru(str(p), 4)
            vals = [float(v) for v in re.findall(r"\(min ([0-9.]+)mm\)", p.read_text())]
        self.assertEqual(len(vals), 6)
        self.assertGreaterEqual(min(vals), min(EXPECTED_FLOOR.values()))


@unittest.skipIf(pcbnew is None, "pcbnew (KiCad Python) not available")
class SharedSource(unittest.TestCase):
    def test_pcb_full_reads_pcb_rules(self):
        for name in ("CLEARANCE", "TRACK", "VIA_DIA", "VIA_DRILL", "EDGE_CLEARANCE", "NET_WIDTH", "NET_TRACK"):
            self.assertEqual(getattr(pcb_full, name), getattr(R, name), name)

    def test_stitcher_reads_pcb_rules(self):
        self.assertEqual((pcb_stitch.VIA_D, pcb_stitch.VIA_DRILL), (R.VIA_DIA, R.VIA_DRILL))
        self.assertAlmostEqual(pcb_stitch.CLR, R.CLEARANCE + R.STITCH_MARGIN)
        self.assertEqual(pcb_stitch.stitch_width("+5V"), R.NET_WIDTH["+5V"])
        self.assertEqual(pcb_stitch.stitch_width("GND"), R.STITCH_W["GND"])

    def test_project_file_carries_the_rules(self):
        with tempfile.TemporaryDirectory() as t:
            p = Path(t) / "x.kicad_pro"
            pcb_full.write_project(str(p), "x")
            pro = json.loads(p.read_text())
        self.assertEqual(pro["text_variables"], {"HW_REV": "unreleased"})   # plan 21: the board text uses ${HW_REV}
        rules = pro["board"]["design_settings"]["rules"]
        self.assertEqual(rules["min_clearance"], R.CLEARANCE)
        self.assertEqual(rules["min_track_width"], R.MIN_TRACK)
        self.assertEqual(rules["min_via_diameter"], R.MIN_VIA_DIA)
        self.assertEqual(rules["min_through_hole_diameter"], R.MIN_THROUGH_HOLE)
        self.assertEqual(rules["min_via_annular_width"], R.ANNULAR)
        self.assertEqual(rules["min_hole_clearance"], R.HOLE_CLEARANCE)
        self.assertEqual(rules["min_hole_to_hole"], R.HOLE_TO_HOLE)
        self.assertEqual(rules["min_copper_edge_clearance"], R.EDGE_CLEARANCE)
        self.assertEqual(rules["min_silk_clearance"], 0.15)      # plan 22 S3 item 2: the floors of DQ-02
        self.assertEqual(rules["min_text_height"], 1.0)
        self.assertEqual(rules["min_text_thickness"], 0.15)
        widths = {c["name"]: c["track_width"] for c in pro["net_settings"]["classes"]}
        self.assertEqual(widths, R.net_class_widths())


def add_outline(b):
    mm = pcbnew.FromMM
    for (x0, y0, x1, y1) in ((0, 0, 20, 0), (20, 0, 20, 20), (20, 20, 0, 20), (0, 20, 0, 0)):
        s = pcbnew.PCB_SHAPE(b)
        s.SetShape(pcbnew.SHAPE_T_SEGMENT)
        s.SetStart(pcbnew.VECTOR2I(mm(x0), mm(y0)))
        s.SetEnd(pcbnew.VECTOR2I(mm(x1), mm(y1)))
        s.SetLayer(pcbnew.Edge_Cuts)
        b.Add(s)


def canary_board(path, track_w=0.25):
    """Small board built by pcbnew calls: 4 layers, an outline, one track of width track_w on net N1."""
    b = pcbnew.BOARD()
    b.SetCopperLayerCount(4)
    net = pcbnew.NETINFO_ITEM(b, "N1")
    b.Add(net)
    mm = pcbnew.FromMM
    add_outline(b)
    t = pcbnew.PCB_TRACK(b)
    t.SetStart(pcbnew.VECTOR2I(mm(5), mm(10)))
    t.SetEnd(pcbnew.VECTOR2I(mm(15), mm(10)))
    t.SetWidth(mm(track_w))
    t.SetLayer(pcbnew.F_Cu)
    t.SetNet(net)
    b.Add(t)
    pcbnew.SaveBoard(str(path), b)


class RouterZoneSelection(unittest.TestCase):
    """Plan 06 A-8: which zones the router sees for each `planes` setting (pure function, no pcbnew)."""

    def test_none_keeps_no_zone(self):
        for lay, net in (("F", "GND"), ("B", "GND"), ("In1", "GND"), ("In2", "+5V")):
            self.assertFalse(R.router_keeps_zone("none", lay, net), (lay, net))

    def test_inner_keeps_only_inner_gnd(self):
        self.assertTrue(R.router_keeps_zone("inner", "In1", "GND"))
        self.assertFalse(R.router_keeps_zone("inner", "In2", "+5V"), "the +5V plane stays out of the router view")
        self.assertFalse(R.router_keeps_zone("inner", "F", "GND"))
        self.assertFalse(R.router_keeps_zone("inner", "B", "GND"))

    def test_setting_is_case_insensitive(self):
        self.assertTrue(R.router_keeps_zone("INNER", "In1", "GND"))
        self.assertFalse(R.router_keeps_zone("NONE", "In1", "GND"))

    def test_outer_settings_keep_listed_outer_layers_and_inner_zones(self):
        self.assertTrue(R.router_keeps_zone("B", "B", "GND"))
        self.assertFalse(R.router_keeps_zone("B", "F", "GND"))
        self.assertTrue(R.router_keeps_zone("FB", "F", "GND"))
        self.assertTrue(R.router_keeps_zone("B", "In1", "GND"), "behaviour before A-8 is unchanged")

    def test_unknown_setting_is_an_error(self):
        with self.assertRaises(ValueError):
            R.router_keeps_zone("inner2", "In1", "GND")


@unittest.skipIf(pcbnew is None, "pcbnew (KiCad Python) not available")
class NetClassesInDsn(unittest.TestCase):
    """T4 (DSN part): the router classes come from the PWR_* net classes of the project file."""

    def test_dsn_carries_the_net_widths(self):
        with tempfile.TemporaryDirectory() as t:
            pcb = Path(t) / "x.kicad_pcb"
            nets = sorted(R.NET_WIDTH)
            b = pcbnew.BOARD()
            b.SetCopperLayerCount(4)
            add_outline(b)
            fp = pcbnew.FOOTPRINT(b)
            fp.SetReference("T1")
            for i, n in enumerate(nets):
                net = pcbnew.NETINFO_ITEM(b, n)
                b.Add(net)
                pad = pcbnew.PAD(fp)
                pad.SetNumber(str(i + 1))
                pad.SetShape(pcbnew.PAD_SHAPE_RECT)
                pad.SetAttribute(pcbnew.PAD_ATTRIB_SMD)
                pad.SetLayerSet(pcbnew.PAD.SMDMask())
                pad.SetSize(pcbnew.VECTOR2I(pcbnew.FromMM(1), pcbnew.FromMM(1)))
                pad.SetPosition(pcbnew.VECTOR2I(pcbnew.FromMM(5 + 3 * i), pcbnew.FromMM(-10)))
                pad.SetNet(net)
                fp.Add(pad)
            b.Add(fp)
            pcbnew.SaveBoard(str(pcb), b)
            pcb_full.write_project(str(pcb.with_suffix(".kicad_pro")), "x")
            dsn = Path(t) / "x.dsn"
            # a fresh process: pcbnew caches the project of a path it has already saved, so it would not see the new file
            code = "import sys, pcbnew; b = pcbnew.LoadBoard(sys.argv[1]); sys.exit(0 if pcbnew.ExportSpecctraDSN(b, sys.argv[2]) else 1)"
            res = subprocess.run([sys.executable, "-c", code, str(pcb), str(dsn)], capture_output=True, text=True, check=False)
            self.assertEqual(res.returncode, 0, res.stderr)
            text = dsn.read_text()
        for n, w in R.NET_WIDTH.items():
            cls = "PWR_" + n.strip("+")
            m = re.search(r"\(class %s\b.*?\(width ([0-9.]+)\)" % re.escape(cls), text, re.S)
            self.assertIsNotNone(m, cls)
            self.assertAlmostEqual(float(m.group(1)) / 1000.0, w, places=3, msg=cls)  # DSN unit is um here


@unittest.skipIf(pcbnew is None or shutil.which("kicad-cli") is None, "pcbnew or kicad-cli not available")
class DruCanary(unittest.TestCase):
    """T11: a track under the DRU minimum gives a track_width finding that cites the rule `spike_track`."""

    def drc(self, pcb):
        out = pcb.with_suffix(".json")
        subprocess.run(["kicad-cli", "pcb", "drc", "--format", "json", "--severity-all", "-o", str(out), str(pcb)],
                       check=False, capture_output=True)
        return json.loads(out.read_text())

    def test_dru_is_loaded(self):
        with tempfile.TemporaryDirectory() as t:
            pcb = Path(t) / "c.kicad_pcb"
            canary_board(pcb, track_w=0.25)
            clean = [v for v in self.drc(pcb)["violations"] if v["type"] == "track_width"]
            self.assertEqual(clean, [])
            dru = pcb.with_suffix(".kicad_dru")
            R.write_dru(str(dru), 4)
            text = dru.read_text().replace("(constraint track_width (min %smm))" % R.MIN_TRACK,
                                           "(constraint track_width (min 0.5mm))")
            self.assertIn("0.5mm", text)
            dru.write_text(text)
            hits = [v for v in self.drc(pcb)["violations"] if v["type"] == "track_width"]
        self.assertTrue(hits, "no track_width finding: KiCad did not load the .kicad_dru")
        self.assertIn("spike_track", json.dumps(hits))


if __name__ == "__main__":
    unittest.main()


class OuterOnly(unittest.TestCase):
    def test_layers_allowed(self):
        L = ["F.Cu", "In1.Cu", "In2.Cu", "B.Cu"]
        self.assertEqual(R.layers_allowed("VBUS_IC", L), ["F.Cu", "B.Cu"])
        self.assertEqual(R.layers_allowed("+3V3", L), ["F.Cu", "B.Cu"])
        self.assertEqual(R.layers_allowed("/ILIM", L), ["F.Cu", "In2.Cu", "B.Cu"])
        self.assertEqual(R.layers_allowed("+5V", L), ["F.Cu", "In2.Cu", "B.Cu"])
        self.assertEqual(R.layers_allowed("GND", L), L)

    def test_dsn_outer_rule(self):
        import subprocess
        import sys
        import tempfile
        from pathlib import Path

        dsn = ("(pcb x (network (class kicad_default /A (circuit (use_via V))) (class PWR_VBUS_IC VBUS_IC\\n      (circuit\\n        (use_via V)\\n      )"
               "\\n      (rule (width 600))) (class PWR_3V3 +3V3 (circuit (use_via V)) (rule (width 300)))))")
        with tempfile.TemporaryDirectory() as t:
            a, b = Path(t, "a.dsn"), Path(t, "b.dsn")
            a.write_text(dsn)
            subprocess.run([sys.executable, str(Path(__file__).resolve().parent.parent / "gen" / "pcb_dsn.py"), "outer", str(a), str(b)],
                           check=True, capture_output=True)
            out = b.read_text()
        self.assertEqual(out.count("(use_layer F.Cu B.Cu)"), 2)
        self.assertEqual(out.count("(use_layer F.Cu In2.Cu B.Cu)"), 1)
        self.assertLess(out.index("kicad_default"), out.index("use_layer F.Cu In2.Cu B.Cu"))
        self.assertLess(out.index("use_layer F.Cu In2.Cu B.Cu"), out.index("PWR_VBUS_IC"))   # the default class got the In2 rule


class ProfileVariable(unittest.TestCase):
    """Plan 22 S3 item 2: the SPIKE_PROFILE=fine branch is gone; a set SPIKE_PROFILE stops the tools with exit 2."""

    def run_py(self, env):
        import os
        e = dict(os.environ)
        e.pop("SPIKE_PROFILE", None)
        e.update(env)
        return subprocess.run([sys.executable, "-c", "import json, pcb_rules as R; print(json.dumps([R.CLEARANCE, R.MIN_TRACK, R.VIA_DIA, R.VIA_DRILL, R.ANNULAR]))"],
                              cwd=str(Path(__file__).resolve().parent.parent / "gen"), env=e, capture_output=True, text=True, check=False)

    def test_default_values(self):
        out = self.run_py({})
        self.assertEqual(out.returncode, 0, out.stderr)
        self.assertEqual(json.loads(out.stdout), [0.15, 0.15, 0.6, 0.2, 0.15])

    def test_a_set_variable_stops_the_import_with_exit_2(self):
        for value in ("fine", "", "anything"):
            out = self.run_py({"SPIKE_PROFILE": value})
            self.assertEqual(out.returncode, 2, (value, out.stderr))
            self.assertIn("SPIKE_PROFILE", out.stderr)



class ReadSegments(unittest.TestCase):
    """pcb_rules.read_segments (batch p1b5, 2026-11-18): every segment, locked or not, in any field order."""

    TEXT = """
\t(segment
\t\t(start 1 2)
\t\t(end 3 4.5)
\t\t(width 0.25)
\t\t(locked yes)
\t\t(layer "F.Cu")
\t\t(net "/LED_ROW2")
\t\t(uuid "a")
\t)
\t(segment
\t\t(start -1.5 2)
\t\t(end 3 4)
\t\t(width 0.15)
\t\t(layer "In2.Cu")
\t\t(net "+5V")
\t\t(uuid "b")
\t)
\t(via
\t\t(at 5 5)
\t\t(size 0.6)
\t\t(net "GND")
\t\t(uuid "c")
\t)
"""

    def test_locked_and_unlocked(self):
        self.assertEqual(R.read_segments(self.TEXT), [(1.0, 2.0, 3.0, 4.5, 0.25, "F.Cu", "/LED_ROW2"),
                                                       (-1.5, 2.0, 3.0, 4.0, 0.15, "In2.Cu", "+5V")])

    def test_vias_and_arcs_are_not_segments(self):
        arc = '(arc (start 0 0) (mid 1 1) (end 2 0) (width 0.2) (layer "F.Cu") (net "GND") (uuid "d"))'
        self.assertEqual(R.read_segments(arc + self.TEXT.split("\t(segment", 1)[0]), [])


@unittest.skipIf(pcbnew is None, "pcbnew (KiCad Python) not available")
class BoardRuleTables(unittest.TestCase):
    """Plan 20 S1a: the board content of test_profile_rules.py (plan 11 S2 = plan 13 S4), without profile arguments."""

    @classmethod
    def setUpClass(cls):
        import layout_full
        import pcb_layout_check
        cls.gate = set(layout_full.GATE_PARTS)
        cls.all_rules = pcb_layout_check.all_rules()

    def test_16_layout_and_6_input_path_rules(self):
        """Plan 11 S2: 16 - 8 gate rules + 7 new = 15; C59 to U10 left with the gate (ADR-0036) = 14;
        plan 34: C56 to U2 left, C61, C2 and R30 to U7 are new = 16, plus 6 input-path rules."""
        self.assertEqual((len(pcb_full.layout_rules()), len(pcb_full.input_path_rules())), (16, 6))
        self.assertEqual(len(self.all_rules), 22)

    def test_the_rules_name_no_gate_part_and_the_new_rules_exist(self):
        for a, b, _ in self.all_rules:
            self.assertNotIn(a, self.gate)
            self.assertNotIn(b.split(":")[0], self.gate)
        rules = {(a, b): lim for a, b, lim in self.all_rules}
        for key, lim in ((("U8", "U9:+3V3"), 8.0), (("C6", "U9:+3V3"), 6.0), (("C55", "U9:+3V3"), 4.0), (("C61", "U7"), 3.0), (("C2", "U7"), 6.0), (("R30", "U7"), 5.0),
                         (("TP11", "R22"), 6.0), (("TP12", "R22"), 6.0), (("U16", "J1:VBUS"), 4.0)):
            self.assertEqual(rules.get(key), lim, key)

    def test_ties_blocks_twins_weights_and_star(self):
        ties, blocks = R.pin_ties(), R.blocks()
        self.assertNotIn("tie:C24-U14", ties)
        self.assertNotIn("tie:C25-U15", ties)
        self.assertEqual(ties["tie:C55-U9"], (("C55", "1"), ("U9", "3"), 4.0))
        self.assertEqual(ties["tie:C61-U7"], (("C61", "1"), ("U7", U7_IN), 4.0))
        self.assertNotIn("tie:C56-U2", ties)
        for anchor, member, _ in blocks:
            self.assertNotIn(anchor, self.gate)
            self.assertNotIn(member, self.gate)
        self.assertIn(("U9", "R28"), {b[:2] for b in blocks})
        self.assertEqual(R.twins(), ())
        self.assertNotIn("/ILIM_STEP2_EN", R.net_weight())
        self.assertEqual(R.star(), {})

    def test_pin_ties_returns_a_copy(self):
        ties = R.pin_ties()
        ties.clear()
        self.assertTrue(R.pin_ties())
