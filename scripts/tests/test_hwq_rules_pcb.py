# SPDX-License-Identifier: Apache-2.0
"""One passing and one failing synthetic board per rule RQ-01 to RQ-07 (plan 12, S3)."""

import math
import tempfile
import unittest
from collections.abc import Callable
from pathlib import Path

from hwq import pcb, rules_pcb
from hwq.findings import Finding
from hwq.policy import Policy
from hwq.thresholds import DEFAULT, Thresholds
from hwq_fixtures import PcbBuilder, make_policy, write

Rule = Callable[[pcb.Board, Policy, Thresholds], list[Finding]]


def run(fn: Rule, b: PcbBuilder, **policy: object) -> list[Finding]:
    with tempfile.TemporaryDirectory() as tmp:
        board = pcb.load(write(Path(tmp) / "t.kicad_pcb", b.text()))
        return fn(board, make_policy(Path(tmp), **policy), DEFAULT)


def two_pads(b: PcbBuilder, net: str = "A", x1: float = 10.0, y1: float = 0.0) -> None:
    b.footprint("R1", 0, 0, [("1", 0, 0, net)])
    b.footprint("R2", x1, y1, [("1", 0, 0, net)])


class Rq01Tests(unittest.TestCase):
    def test_width_change_inside_a_run_fails(self) -> None:
        b = PcbBuilder()
        two_pads(b)
        b.segment("A", (0, 0), (5, 0), width=0.2)
        b.segment("A", (5, 0), (10, 0), width=0.45)
        f = run(rules_pcb.rq01_width_continuity, b)
        self.assertEqual([x.where for x in f], ["A@5.000,0.000"])

    def test_same_width_passes(self) -> None:
        b = PcbBuilder()
        two_pads(b)
        b.segment("A", (0, 0), (5, 0), width=0.2)
        b.segment("A", (5, 0), (10, 0), width=0.2)
        self.assertEqual(run(rules_pcb.rq01_width_continuity, b), [])

    def test_width_change_at_a_pad_or_via_passes(self) -> None:
        b = PcbBuilder()
        two_pads(b)
        b.footprint("C1", 5, 0, [("1", 0, 0, "A")])
        b.segment("A", (0, 0), (5, 0), width=0.2)
        b.segment("A", (5, 0), (10, 0), width=0.45)
        self.assertEqual(run(rules_pcb.rq01_width_continuity, b), [])
        b = PcbBuilder()
        two_pads(b)
        b.via("A", 5, 0)
        b.segment("A", (0, 0), (5, 0), width=0.2)
        b.segment("A", (5, 0), (10, 0), width=0.45)
        self.assertEqual(run(rules_pcb.rq01_width_continuity, b), [])

    def test_neck_down_into_a_pad_passes_and_a_long_neck_fails(self) -> None:
        for neck, expect in ((0.5, 0), (0.6, 0), (0.7, 1)):
            b = PcbBuilder()
            two_pads(b)
            b.segment("A", (0, 0), (neck, 0), width=0.15)
            b.segment("A", (neck, 0), (10, 0), width=0.4)
            self.assertEqual(len(run(rules_pcb.rq01_width_continuity, b)), expect, neck)

    def test_a_narrow_piece_that_does_not_end_in_a_pad_is_not_a_neck(self) -> None:
        b = PcbBuilder()
        two_pads(b)
        b.segment("A", (0, 0), (4.8, 0), width=0.4)
        b.segment("A", (4.8, 0), (5.0, 0), width=0.15)  # short, but both ends are free
        b.segment("A", (5.0, 0), (10, 0), width=0.4)
        self.assertEqual(len(run(rules_pcb.rq01_width_continuity, b)), 2)

    def test_an_smd_pad_does_not_join_a_track_on_the_other_layer(self) -> None:
        for layer, through, expect in (("B.Cu", False, 1), ("F.Cu", False, 0), ("B.Cu", True, 0)):
            b = PcbBuilder()
            b.footprint("C1", 5, 0, [("1", 0, 0, "A")], through=through)
            b.segment("A", (0, 0), (5, 0), width=0.2, layer=layer)
            b.segment("A", (5, 0), (10, 0), width=0.45, layer=layer)
            self.assertEqual(len(run(rules_pcb.rq01_width_continuity, b)), expect, (layer, through))

    def test_layers_are_separate_nodes(self) -> None:
        b = PcbBuilder()
        two_pads(b)
        b.segment("A", (0, 0), (5, 0), width=0.2, layer="F.Cu")
        b.segment("A", (5, 0), (10, 0), width=0.45, layer="B.Cu")
        self.assertEqual(run(rules_pcb.rq01_width_continuity, b), [])


class Rq02Tests(unittest.TestCase):
    @staticmethod
    def _seg(angle: float, length: float) -> PcbBuilder:
        b = PcbBuilder()
        r = math.radians(angle)
        b.segment("A", (0, 0), (length * math.cos(r), length * math.sin(r)))
        return b

    def test_multiples_of_45_degrees_pass(self) -> None:
        for angle in (0, 45, 90, 135, 180):
            self.assertEqual(run(rules_pcb.rq02_angles, self._seg(angle, 2.0)), [], angle)

    def test_long_off_grid_segment_fails(self) -> None:
        f = run(rules_pcb.rq02_angles, self._seg(22.5, 1.0))
        self.assertEqual(len(f), 1)
        self.assertIn("22.5", f[0].message)

    def test_short_jog_passes_and_just_over_the_limit_fails(self) -> None:
        self.assertEqual(run(rules_pcb.rq02_angles, self._seg(22.5, 0.3)), [])
        self.assertEqual(len(run(rules_pcb.rq02_angles, self._seg(22.5, 0.31))), 1)

    def test_angle_tolerance(self) -> None:
        self.assertEqual(run(rules_pcb.rq02_angles, self._seg(0.4, 5.0)), [])
        self.assertEqual(len(run(rules_pcb.rq02_angles, self._seg(0.6, 5.0))), 1)

    def test_zero_length_segment_is_ignored(self) -> None:
        b = PcbBuilder()
        b.segment("A", (1, 1), (1, 1))
        self.assertEqual(run(rules_pcb.rq02_angles, b), [])


class Rq03Tests(unittest.TestCase):
    @staticmethod
    def _corner(deg: float) -> PcbBuilder:
        """Two segments meet at (5, 0) with the given interior angle."""
        b = PcbBuilder()
        b.segment("A", (0, 0), (5, 0))
        r = math.radians(180 - deg)
        b.segment("A", (5, 0), (5 + 3 * math.cos(r), 3 * math.sin(r)))
        return b

    def test_hairpin_fails(self) -> None:
        f = run(rules_pcb.rq03_acute_corners, self._corner(20))
        self.assertEqual(len(f), 1)
        self.assertIn("20.0", f[0].message)

    def test_right_angle_and_obtuse_corners_pass(self) -> None:
        for deg in (90, 135, 180):
            self.assertEqual(run(rules_pcb.rq03_acute_corners, self._corner(deg)), [], deg)

    def test_tolerance_around_ninety(self) -> None:
        self.assertEqual(run(rules_pcb.rq03_acute_corners, self._corner(89.6)), [])
        self.assertEqual(len(run(rules_pcb.rq03_acute_corners, self._corner(89.0))), 1)

    def test_a_branch_node_with_three_ends_is_not_a_corner(self) -> None:
        b = self._corner(20)
        b.segment("A", (5, 0), (5, -4))
        self.assertEqual(run(rules_pcb.rq03_acute_corners, b), [])


class Rq04Tests(unittest.TestCase):
    def test_two_collinear_segments_of_one_width_fail(self) -> None:
        b = PcbBuilder()
        b.segment("A", (0, 0), (5, 0))
        b.segment("A", (5, 0), (10, 0))
        f = run(rules_pcb.rq04_fragmentation, b)
        self.assertEqual([x.where for x in f], ["A@5.000,0.000"])

    def test_one_segment_passes(self) -> None:
        b = PcbBuilder()
        b.segment("A", (0, 0), (10, 0))
        self.assertEqual(run(rules_pcb.rq04_fragmentation, b), [])

    def test_a_corner_a_pad_a_via_and_a_width_change_pass(self) -> None:
        b = PcbBuilder()
        b.segment("A", (0, 0), (5, 0))
        b.segment("A", (5, 0), (5, 5))  # corner
        self.assertEqual(run(rules_pcb.rq04_fragmentation, b), [])
        b = PcbBuilder()
        b.footprint("C1", 5, 0, [("1", 0, 0, "A")])
        b.segment("A", (0, 0), (5, 0))
        b.segment("A", (5, 0), (10, 0))
        self.assertEqual(run(rules_pcb.rq04_fragmentation, b), [])
        b = PcbBuilder()
        b.via("A", 5, 0)
        b.segment("A", (0, 0), (5, 0))
        b.segment("A", (5, 0), (10, 0))
        self.assertEqual(run(rules_pcb.rq04_fragmentation, b), [])
        b = PcbBuilder()
        b.segment("A", (0, 0), (5, 0), width=0.2)
        b.segment("A", (5, 0), (10, 0), width=0.4)
        self.assertEqual(run(rules_pcb.rq04_fragmentation, b), [])

    def test_a_slight_bend_is_not_a_fragment(self) -> None:
        for bend, expect in ((10.0, 0), (0.05, 1)):
            b = PcbBuilder()
            b.segment("A", (0, 0), (5, 0))
            r = math.radians(bend)
            b.segment("A", (5, 0), (5 + 5 * math.cos(r), 5 * math.sin(r)))
            self.assertEqual(len(run(rules_pcb.rq04_fragmentation, b)), expect, bend)


class Rq05Tests(unittest.TestCase):
    def test_straight_route_passes(self) -> None:
        b = PcbBuilder()
        two_pads(b)
        b.segment("A", (0, 0), (10, 0))
        self.assertEqual(run(rules_pcb.rq05_detour, b), [])

    def test_detour_fails(self) -> None:
        b = PcbBuilder()
        two_pads(b)
        for a, c in (((0, 0), (0, 5)), ((0, 5), (10, 5)), ((10, 5), (10, 0))):
            b.segment("A", a, c)
        f = run(rules_pcb.rq05_detour, b)
        self.assertEqual([x.where for x in f], ["A"])
        self.assertIn("ratio 2.00", f[0].message)

    def test_short_pad_distance_rail_and_multi_pad_nets_are_skipped(self) -> None:
        b = PcbBuilder()
        two_pads(b, x1=2.0)
        for a, c in (((0, 0), (0, 5)), ((0, 5), (2, 5)), ((2, 5), (2, 0))):
            b.segment("A", a, c)
        self.assertEqual(run(rules_pcb.rq05_detour, b), [])
        b = PcbBuilder()
        two_pads(b, net="+5V")
        for a, c in (((0, 0), (0, 5)), ((0, 5), (10, 5)), ((10, 5), (10, 0))):
            b.segment("+5V", a, c)
        self.assertEqual(run(rules_pcb.rq05_detour, b), [])
        b = PcbBuilder()
        two_pads(b)
        b.footprint("R3", 5, 5, [("1", 0, 0, "A")])
        for a, c in (((0, 0), (0, 5)), ((0, 5), (10, 5)), ((10, 5), (10, 0))):
            b.segment("A", a, c)
        self.assertEqual(run(rules_pcb.rq05_detour, b), [])


class Rq06Tests(unittest.TestCase):
    PAIR = {"diff_pairs": [{"p": "P", "n": "N"}]}

    def _pair(self, n_end: float = 10.0, n_layer: str = "F.Cu", n_vias: int = 0) -> PcbBuilder:
        b = PcbBuilder()
        b.footprint("J1", -1, 0, [("1", 0, 0, "P"), ("2", 0, 1, "N")])
        b.segment("P", (0, 0), (10, 0))
        b.segment("N", (0, 1), (n_end, 1), layer=n_layer)
        for i in range(n_vias):
            b.via("N", 1 + i, 1)
        return b

    def test_matched_pair_passes(self) -> None:
        self.assertEqual(run(rules_pcb.rq06_diff_pair, self._pair(), **self.PAIR), [])

    def test_skew_fails_and_the_limit_is_inclusive(self) -> None:
        f = run(rules_pcb.rq06_diff_pair, self._pair(n_end=10.7), **self.PAIR)
        self.assertEqual(len(f), 1)
        self.assertIn("skew 0.70", f[0].message)
        self.assertEqual(run(rules_pcb.rq06_diff_pair, self._pair(n_end=10.5), **self.PAIR), [])

    def test_via_count_and_layer_set_must_match(self) -> None:
        f = run(rules_pcb.rq06_diff_pair, self._pair(n_vias=2), **self.PAIR)
        self.assertEqual(len(f), 1)
        self.assertIn("via count 0 against 2", f[0].message)
        f = run(rules_pcb.rq06_diff_pair, self._pair(n_layer="B.Cu"), **self.PAIR)
        self.assertEqual(len(f), 1)
        self.assertIn("layers", f[0].message)

    def test_a_chain_of_nets_counts_as_one_leg(self) -> None:
        b = PcbBuilder()
        b.footprint("J1", -1, 0, [("1", 0, 0, "P1"), ("2", 0, 1, "N1")])
        b.footprint("U6", 4, 0, [("1", 0, 0, "P1"), ("6", 0, 0.5, "P2")])
        b.footprint("U7", 3, 1, [("3", 0, 0, "N1"), ("4", 0, 0.5, "N2")])
        b.segment("P1", (0, 0), (4, 0))
        b.segment("P2", (4, 0), (10, 0))
        b.segment("N1", (0, 1), (3, 1))
        b.segment("N2", (3, 1), (10, 1))
        chain = {"diff_pairs": [{"p": ["P1", "P2"], "n": ["N1", "N2"]}]}
        self.assertEqual(run(rules_pcb.rq06_diff_pair, b, **chain), [])
        b.segment("N2", (10, 1), (11, 1))  # 1 mm more on the N leg
        f = run(rules_pcb.rq06_diff_pair, b, **chain)
        self.assertEqual([x.where for x in f], ["P1+P2/N1+N2"])

    def test_a_listed_net_without_a_pad_is_a_finding(self) -> None:
        # plan 22 S1 item 3: a renamed net counted as 0 mm hid half of the chain
        b = self._pair()
        f = run(rules_pcb.rq06_diff_pair, b, diff_pairs=[{"p": ["P", "P_OLD"], "n": "N"}])
        self.assertIn("P_OLD: not on the board", [x.message for x in f])

    def test_no_pairs_no_findings(self) -> None:
        self.assertEqual(run(rules_pcb.rq06_diff_pair, self._pair(n_end=14)), [])


class Rq07Tests(unittest.TestCase):
    def _board(self, dist: float) -> PcbBuilder:
        b = PcbBuilder()
        b.footprint("J1", 0, 0, [("A5", 0, 0, "CC1")], through=True)
        b.footprint("TVS3", dist, 0, [("1", 0, 0, "CC1"), ("2", 0, 1, "GND")])
        return b

    def test_close_protection_passes(self) -> None:
        f = run(rules_pcb.rq07_protection_distance, self._board(5.0), protection_refs=["TVS3"])
        self.assertEqual(f, [])

    def test_far_protection_fails(self) -> None:
        f = run(rules_pcb.rq07_protection_distance, self._board(12.0), protection_refs=["TVS3"])
        self.assertEqual([x.where for x in f], ["TVS3"])
        self.assertIn("12.0 mm", f[0].message)

    def test_limit_is_inclusive(self) -> None:
        f = run(rules_pcb.rq07_protection_distance, self._board(10.0), protection_refs=["TVS3"])
        self.assertEqual(f, [])

    def test_ground_pads_are_not_measured(self) -> None:
        b = self._board(5.0)
        b.footprint("J2", 0, -20, [("S1", 0, 0, "GND")], through=True)
        b.footprint("TVS5", 5, 0, [("1", 0, 0, "CC1"), ("2", 0, 20, "GND")])
        f = run(
            rules_pcb.rq07_protection_distance, b, protection_refs=["TVS5"], connectors=["J1", "J2"]
        )
        self.assertEqual(f, [])

    def test_listed_part_missing_from_the_board_fails(self) -> None:
        f = run(rules_pcb.rq07_protection_distance, self._board(5.0), protection_refs=["TVS9"])
        self.assertEqual([x.where for x in f], ["TVS9"])

    def test_part_without_a_connector_net_is_left_to_sq09(self) -> None:
        b = PcbBuilder()
        b.footprint("J1", 0, 0, [("A5", 0, 0, "CC1")], through=True)
        b.footprint("TVS2", 30, 0, [("1", 0, 0, "BUTTON"), ("2", 0, 1, "GND")])
        self.assertEqual(run(rules_pcb.rq07_protection_distance, b, protection_refs=["TVS2"]), [])


class RegistryTests(unittest.TestCase):
    def test_every_rule_is_registered(self) -> None:
        self.assertEqual(sorted(rules_pcb.RULES), [f"RQ-{i:02d}" for i in range(1, 15)])


if __name__ == "__main__":
    unittest.main()
