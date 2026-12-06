# SPDX-License-Identifier: Apache-2.0
"""PCB spike (ADR-0012 spike, exploratory): the generated board matches the schematic netlist, builds
deterministically, and keeps the placement rules. Needs KiCad's pcbnew module (system python3 on this machine);
without it the board tests are skipped and only the pure-Python rule tests run.

Run: cd hw/kicad/spike-gate && PYTHONPATH=src python3 -m unittest tests.test_pcb_full
"""
import json
import re
import math
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

import pytest

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "src"))
sys.path.insert(0, str(HERE))
from netlist_path import netlist_path  # noqa: E402
import led_cells as LC  # noqa: E402
import mech_outline  # noqa: E402
import pcb_rules  # noqa: E402

try:
    import pcbnew  # noqa: E402
    import pcb_check  # noqa: E402
    import pcb_full  # noqa: E402
except ImportError:           # venv python without KiCad
    pcbnew = None

NETLIST = netlist_path()


def led_ring_refs():
    """(LED, capacitor, position) of every cell of the active profile (led_cells.cell_refs; plan 08 section S item 3)."""
    return [(c.led, c.cap, c.pos) for c in LC.cell_refs()]


class Rules(unittest.TestCase):
    def test_ipc2221_widths(self):
        # 1 oz external, 10 K rise: about 0.53 mm at 1.5 A and 0.78 mm at 2.0 A
        self.assertAlmostEqual(pcb_rules.ipc2221_width_mm(1.5), 0.525, places=2)
        self.assertAlmostEqual(pcb_rules.ipc2221_width_mm(2.0), 0.781, places=2)

    def test_power_nets_cover_the_highest_current_limit(self):
        need = pcb_rules.ipc2221_width_mm(pcb_rules.I_TOP_STEP_MAX_A)       # about 0.56 mm
        self.assertGreater(need, pcb_rules.ipc2221_width_mm(1.5))
        self.assertGreaterEqual(pcb_rules.NET_WIDTH["VBUS_IC"], need)
        self.assertGreaterEqual(pcb_rules.NET_WIDTH["+5V"], need)


@unittest.skipIf(pcbnew is None, "pcbnew (KiCad Python) not available")
class RuleMisses(unittest.TestCase):
    """RV-016 row 11: the placer keeps its best seed when no seed meets the rules; pcb_full records the misses."""
    def test_a_miss_is_listed_with_its_distance(self):
        st = {"C1": (0.0, 0.0, 0, "F"), "U5": (6.0, 8.0, 0, "F"), "R2": (0.0, 0.0, 0, "F"), "U14": (3.0, 0.0, 0, "F")}
        self.assertEqual(pcb_full.rule_misses(st, (("C1", "U5", 8.0), ("R2", "U14", 6.0), ("X9", "U5", 1.0))),
                         [["C1", "U5", 8.0, 10.0]])

    def test_a_fixed_partner_counts_its_nearest_point(self):
        st = {"TVS1": (5.0, 3.0, 0, "F")}
        pts = ((0.0, 0.0), (20.0, 0.0))
        self.assertEqual(pcb_full.rule_misses(st, (("TVS1", pts, 6.0),)), [])
        self.assertEqual(pcb_full.rule_misses(st, (("TVS1", pts, 5.0),)), [["TVS1", "fixed", 5.0, 5.83]])

    def test_input_path_rules_resolve_to_the_j1_vbus_pads(self):
        """RV-016 row 12: the plan 08 input-path rules reach the placer; "J1:VBUS" becomes J1's VBUS pad points."""
        nets = {"VBUS": [("J1", "A4"), ("J1", "B9"), ("TVS1", "1"), ("R22", "1")], "GND": [("J1", "A1")]}
        fixed_pins = {("J1", "A4"): (1.0, 2.0), ("J1", "B9"): (3.0, 4.0), ("J1", "A1"): (9.0, 9.0)}
        comps = {r: None for r in ("J1", "TVS1", "U6", "R22", "U7")}
        rules = pcb_full.resolve_rules(pcb_full.input_path_rules(), nets, fixed_pins, comps)
        self.assertIn(("TVS1", ((1.0, 2.0), (3.0, 4.0)), 6.0), rules)
        self.assertIn(("R22", "U7", 6.0), rules)
        self.assertEqual(len(rules), 4)
        self.assertEqual(pcb_full.resolve_rules(pcb_full.input_path_rules(), nets, fixed_pins, {"J1": None}), [])

    def test_cc_protection_rules_resolve_to_the_j1_cc_pads(self):
        """ADR-0024 (owner decision 4, P3): the CC ESD diodes sit within 6 mm of the connector pad of their line."""
        nets = {"/CC1": [("J1", "A5"), ("TVS3", "1"), ("R24", "1")], "/CC2": [("J1", "B5"), ("TVS4", "1"), ("R25", "1")]}
        fixed_pins = {("J1", "A5"): (1.0, 2.0), ("J1", "B5"): (1.0, 4.5)}
        comps = {r: None for r in ("J1", "TVS3", "TVS4")}
        rules = pcb_full.resolve_rules(pcb_full.input_path_rules(), nets, fixed_pins, comps)
        self.assertIn(("TVS3", ((1.0, 2.0),), 6.0), rules)
        self.assertIn(("TVS4", ((1.0, 4.5),), 6.0), rules)
        self.assertEqual(len(rules), 2)

    def test_every_input_path_partner_net_exists_in_the_real_netlist(self):
        """RV-019 G1: the CC rules named "J1:CC1" while the netlist net is "/CC1": the placer dropped TVS3 and TVS4 silently and
        pcb_layout_check could not measure them (exit 2). Every "REF:NET" partner must name a net of the real netlist that
        has a pad of REF."""
        _, nets = pcb_full.read_netlist(NETLIST)
        for a, b, _lim in pcb_full.input_path_rules():
            if ":" not in b:
                continue
            ref, net = b.split(":", 1)
            self.assertIn(net, nets, "%s: net %s is not in the netlist" % (a, net))
            self.assertTrue([r for r, _ in nets[net] if r == ref], "%s has no pad on %s" % (ref, net))

    def test_all_input_path_rules_resolve_on_the_real_netlist(self):
        """Six rules (TVS1, U6, R22 to J1:VBUS, R22 to U7, TVS3, TVS4) must all reach the placer."""
        comps, nets = pcb_full.read_netlist(NETLIST)
        fixed = {(r, p): (1.0, 2.0) for r, p in sum((v for v in nets.values()), []) if r == "J1"}
        rules = pcb_full.resolve_rules(pcb_full.input_path_rules(), nets, fixed, comps)
        self.assertEqual(len(rules), len(pcb_full.input_path_rules()))

    def test_hw016_rule_keeps_the_spare_pads_within_10_mm(self):
        """7.0 mm part centres + 1.48 mm (U7 pad 6 from its origin) + 1.475 mm (1206 pad centre) <= 10 mm (HW-016)."""
        lim = {(a, b): v for a, b, v in pcb_full.layout_rules()}
        for ref in ("C4", "C32"):
            self.assertLessEqual(lim[(ref, "U7")] + 1.48 + 1.475, 10.0)


class PlacementWeights(unittest.TestCase):
    """The gate and bypass rules are enforced by weights in the annealer, not left to chance."""

    def test_rule_tables(self):
        self.assertGreater(pcb_rules.NET_WEIGHT["/ILIM_STEP3_EN"], 1.0)
        rev8 = pcb_full.MO.P1_PROFILE == "r58r8"
        bypass = {"tie:C55-U9", "tie:C56-U2", "tie:C59-U10"} if rev8 else {"tie:C24-U14", "tie:C25-U15"}   # plan 11 S2: the switches are gone
        regulator = {"tie:C5-U8", "tie:C6-U8"}              # TLV757P: input capacitor at pin 1, output capacitor at pin 5
        paths = {"tie:J1A4-U7", "tie:J1B9-U7", "tie:C2-U7", "tie:U8-U9"}      # current paths of the power check
        spares = {"tie:C4-U7", "tie:C32-U7"}                                    # HW-016: spares at U7 pin 6
        self.assertEqual(set(pcb_rules.pin_ties()), bypass | regulator | paths | spares)
        for name in spares:
            self.assertEqual(pcb_rules.pin_ties()[name][1], ("U7", "6"))
        for name, (a, b, w) in pcb_rules.pin_ties().items():
            if name in bypass:
                # TMUX1101 pin 5 = VDD (r58); r58r8: U9 pad 3 = 3V3, U2 and U10 pin 5 = VCC
                self.assertEqual(b[1], "3" if name == "tie:C55-U9" else "5")
            if name in regulator:
                self.assertEqual((a[0], b[0]), (name[4:6], "U8"))
                self.assertIn(b[1], ("1", "5"))
            self.assertGreater(w, 1.0)

    def test_blocks_and_twins_name_real_parts_of_the_same_kind(self):
        comps, _ = pcb_full.read_netlist(str(NETLIST))
        anchors = {a for a, _, _ in pcb_rules.blocks()}
        self.assertTrue(anchors <= set(comps), anchors - set(comps))
        for a, m, rad in pcb_rules.blocks():
            self.assertIn(m, comps, m)
            self.assertGreater(rad, 0.0)
            self.assertNotEqual(a, m)
        self.assertEqual(len({(a, m) for a, m, _ in pcb_rules.blocks()}), len(pcb_rules.blocks()))     # no repeats
        for a, b in pcb_rules.twins():
            self.assertEqual(comps[a][1], comps[b][1], (a, b))       # same footprint

    def test_families_group_movable_parts_by_kind(self):
        comps, _ = pcb_full.read_netlist(str(NETLIST))
        fams = pcb_full.part_families(comps, fixed={"U9", "J1", "SW1"})
        flat = [r for f in fams for r in f]
        self.assertEqual(len(flat), len(set(flat)))                  # a part is in one family only
        self.assertFalse({"U9", "J1", "SW1"} & set(flat))
        self.assertFalse([r for r in flat if r.startswith("TP")])
        for f in fams:
            self.assertGreaterEqual(len(f), 2)
            self.assertEqual(len({(comps[r][1], re.match("[A-Z]+", r).group(0)) for r in f}), 1)

    def test_ic_families_and_the_test_point_row(self):
        comps, _ = pcb_full.read_netlist(str(NETLIST))
        fixed = {"U9", "J1", "SW1"}
        ics = pcb_full.ic_families(comps, fixed)
        self.assertTrue(ics)
        self.assertTrue(all(r.startswith("U") for f in ics for r in f))
        if pcb_full.MO.P1_PROFILE == "r58":
            self.assertTrue(any({"U14", "U15"} <= set(f) for f in ics))     # same footprint family (U11 joins it in SC-70, ADR-0023)
        else:
            self.assertFalse([r for f in ics for r in f if r in ("U14", "U15")])
        self.assertTrue(all(len({comps[r][1] for r in f}) == 1 for f in ics))
        row = pcb_full.test_point_row(comps, fixed)
        self.assertEqual(len(row), 1)
        # r58: TP1 to TP7 (TP7 = FAULT_N, ADR-0024); r58r8: TP1 to TP12 (plan 11 C6)
        self.assertEqual(len(row[0]), 12 if pcb_full.MO.P1_PROFILE == "r58r8" else 7)
        self.assertEqual(pcb_full.test_point_row({"TP1": ("", "")}), [])

    def test_strict_ic_rule_is_a_switch_and_ics_stay_in_the_soft_families_without_it(self):
        comps, _ = pcb_full.read_netlist(str(NETLIST))
        fixed = {"U9", "J1", "SW1"}
        soft, strict = pcb_full.orientation_families(comps, fixed, strict_ics=False)
        self.assertEqual(strict, [])
        self.assertTrue(any(f[0].startswith("U") for f in soft))      # the ring12 setup
        soft2, strict2 = pcb_full.orientation_families(comps, fixed, strict_ics=True)
        self.assertTrue(strict2)
        self.assertFalse(any(f[0].startswith("U") for f in soft2))
        self.assertEqual(sorted(soft + strict), sorted(soft2 + strict2))      # same parts, other rule

    def test_weight_scales_the_wire_length_cost(self):
        import pcb_place
        parts = {"A": {"w": 1, "h": 1, "pads": {"1": (0, 0)}}, "B": {"w": 1, "h": 1, "pads": {"1": (0, 0)}}}
        nets = {"n": [("A", "1"), ("B", "1")]}
        plain = pcb_place.Placer(parts, nets, {}, [], lambda *a: True)
        heavy = pcb_place.Placer(parts, nets, {}, [], lambda *a: True, weights={"n": 4.0})
        for pl in (plain, heavy):
            pl.state = {"A": (0, 0, 0, "F"), "B": (3, 4, 0, "F")}
        self.assertAlmostEqual(heavy.cost_of("A", plain.state["A"], 0.0), 4 * plain.cost_of("A", plain.state["A"], 0.0))


@unittest.skipIf(pcbnew is None, "pcbnew (KiCad Python) not available")
class Stitch(unittest.TestCase):
    def test_segment_distance(self):
        import pcb_stitch
        self.assertAlmostEqual(pcb_stitch.seg_dist(1, 1, 0, 0, 2, 0), 1.0)
        self.assertAlmostEqual(pcb_stitch.seg_dist(-3, 0, 0, 0, 2, 0), 3.0)

    def test_unconnected_pad_parser(self):
        import pcb_stitch
        with tempfile.TemporaryDirectory() as d:
            f = Path(d) / "drc.json"
            f.write_text(json.dumps({"unconnected_items": [{"items": [
                {"description": "Pad 3 [GND] of U11 on F.Cu"}, {"description": "Zone [GND] on B.Cu, priority 1"}]},
                {"items": [{"description": "PTH pad A5 [/CC1] of J1"}, {"description": "Pad 1 [+5V] of C8 on B.Cu"}]}]}))
            got = pcb_stitch.unconnected_pads(str(f), ("GND", "+5V"))
        self.assertEqual(got, {("U11", "3"): ("GND", "F.Cu"), ("C8", "1"): ("+5V", "B.Cu")})


class P1Switch(unittest.TestCase):
    """Plan 08 section 4.2 (HW-008): the P1 switch and the pure geometry of the LED capacitor search."""

    def test_switch_is_read_from_the_environment_and_off_by_default(self):
        self.assertFalse(pcb_full.p1_enabled({}))
        self.assertFalse(pcb_full.p1_enabled({"P1": "0"}))
        self.assertTrue(pcb_full.p1_enabled({"P1": "1"}))

    def test_sides_of_movable_parts(self):
        """One-sided assembly: test points and the do-not-populate spares on the bottom, every other part on the top."""
        self.assertEqual(pcb_full.part_sides("TP1"), "B")
        self.assertEqual(pcb_full.part_sides("C4"), "B")
        self.assertEqual(pcb_full.part_sides("C32"), "B")
        self.assertEqual(pcb_full.part_sides("R1"), "F")

    def test_convex_clear(self):
        a = pcb_full.rect_poly(0, 0, 1, 1)
        self.assertTrue(pcb_full.convex_clear(a, pcb_full.rect_poly(1.1, 0, 2, 1), 0.05))
        self.assertFalse(pcb_full.convex_clear(a, pcb_full.rect_poly(1.03, 0, 2, 1), 0.05))   # closer than the gap
        self.assertFalse(pcb_full.convex_clear(a, pcb_full.rect_poly(0.5, 0.5, 2, 2)))       # overlap
        diamond = [(2.0, 0.5), (2.5, 1.0), (2.0, 1.5), (1.5, 1.0)]                         # rotated square, 0.5 mm away
        self.assertTrue(pcb_full.convex_clear(a, diamond, 0.4))
        self.assertFalse(pcb_full.convex_clear(a, diamond, 0.6))


@unittest.skipIf(pcbnew is None, "needs KiCad pcbnew")
class MillimetresToNanometres(unittest.TestCase):
    """Plan 08 S4: pcbnew.FromMM truncates (16.4885 mm gave 16488499 nm), while the Freerouting session import rounds (16488500 nm).
    A via made by the generator then sat 1 nm off the end of the router's track, KiCad reported track_not_centered_on_via, and the
    clean-up of pcb_fix.py removed the via with the locked ring stub on it (six open +5V links on the batch c1 boards)."""

    def test_rounds_to_the_nearest_nanometre(self):
        self.assertEqual(pcb_full.mm(16.4885), 16488500)
        self.assertEqual(pcb_full.mm(-16.4885), -16488500)
        self.assertEqual(pcb_full.mm(28.15), 28150000)
        self.assertEqual(pcb_full.mm(0.0), 0)
        self.assertEqual(pcb_full.mm(3), 3000000)                      # integers are accepted

    def test_a_value_on_the_router_grid_stays_on_it(self):
        """The DSN resolution is 0.1 um (`(resolution um 10)`): 100 nm. Every multiple of it must convert to a multiple of 100."""
        bad = [k for k in range(0, 600000, 7) if pcb_full.mm(k * 1e-4) != k * 100]
        self.assertEqual(bad[:5], [])

    def test_vec_uses_the_same_rounding(self):
        v = pcb_full.vec(28.15, 16.4885)
        self.assertEqual((v.x, v.y), (28150000, 16488500))
