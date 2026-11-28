# SPDX-License-Identifier: Apache-2.0
"""LED cells of the P1 board: references, data chain, capacitor candidates (plan 08 section S, S1; pure Python, no KiCad)."""
import ast
import math
import sys
import unittest
from pathlib import Path

SRC = Path(__file__).resolve().parent.parent / "src"
sys.path.insert(0, str(SRC))
import led_cells as LC  # noqa: E402
import mech_outline as MO  # noqa: E402

R58 = "r58"
FIXED_PAIRS = [("D15", "U9"), ("D16", "U9"), ("D17", "U9"), ("D18", "U9")]


class Refs(unittest.TestCase):
    def test_r46_cells_are_the_stored_ring(self):
        cells = LC.cell_refs("r46")
        self.assertEqual(cells, [LC.Cell("D%d" % (i + 1), "C%d" % (i + 8), "arc", i) for i in range(16)])

    def test_r58_has_36_cells_with_unique_references(self):
        cells = LC.cell_refs(R58)
        self.assertEqual(len(cells), 36)
        self.assertEqual(len({c.led for c in cells}), 36)
        self.assertEqual(len({c.cap for c in cells}), 36)
        self.assertEqual([c.led for c in cells], ["D%d" % i for i in range(1, 37)])

    def test_r58_references_follow_the_geometry(self):
        cells = LC.cell_refs(R58)
        self.assertEqual([c.cap for c in cells[:16]], ["C%d" % i for i in range(8, 24)])       # arc A: C8 to C23
        self.assertEqual([c.cap for c in cells[16:32]], ["C%d" % i for i in range(35, 51)])      # arc B: C35 to C50
        self.assertEqual([c.cap for c in cells[32:]], ["C51", "C52", "C53", "C54"])              # centre
        self.assertEqual({c.kind for c in cells[:32]}, {"arc"})
        self.assertEqual({c.kind for c in cells[32:]}, {"centre"})
        self.assertEqual([c.pos for c in cells[:32]], list(range(32)))        # index into ring_azimuths
        self.assertEqual([c.pos for c in cells[32:]], [0, 1, 2, 3])           # index into centre_positions

    def test_r58_positions_index_the_geometry_lists(self):
        self.assertEqual(len(MO.ring_azimuths(R58)), sum(c.kind == "arc" for c in LC.cell_refs(R58)))
        self.assertEqual(len(MO.centre_positions(R58)), sum(c.kind == "centre" for c in LC.cell_refs(R58)))

    def test_new_references_are_not_in_the_stored_netlist(self):
        net = (Path(__file__).resolve().parent / "data" / "full.net").read_text()
        for cell in LC.cell_refs(R58)[16:]:
            self.assertNotIn('(ref "%s")' % cell.led, net, cell.led)
            self.assertNotIn('(ref "%s")' % cell.cap, net, cell.cap)

    def test_cell_is_a_named_tuple_without_index_or_count_fields(self):
        self.assertEqual(LC.Cell._fields, ("led", "cap", "kind", "pos"))
        self.assertEqual(LC.Link._fields, ("src", "dst", "kind"))
        self.assertEqual(LC.CapPose._fields, ("side", "slide_mm", "inward_mm"))

    def test_unknown_profile_raises(self):
        with self.assertRaises(ValueError):
            LC.cell_refs("r99")


class Chain(unittest.TestCase):
    def test_r46_chain_is_d1_to_d16_in_order(self):
        links = LC.chain_links("r46")
        self.assertEqual(links, [LC.Link("D%d" % i, "D%d" % (i + 1), "laid") for i in range(1, 16)])

    def test_r58_chain_order(self):
        links = LC.chain_links(R58)
        self.assertEqual(len(links), 36)
        self.assertEqual(links[0], LC.Link("INPUT", "D17", "input"))
        self.assertEqual(links[16], LC.Link("D32", "D1", "long"))
        self.assertEqual(links[32], LC.Link("D16", "D33", "long"))
        chain = [links[0].dst] + [lk.dst for lk in links[1:]]
        want = ["D%d" % i for i in range(17, 33)] + ["D%d" % i for i in range(1, 17)] + ["D%d" % i for i in range(33, 37)]
        self.assertEqual(chain, want)
        for a, b in zip(links[1:], links[2:]):
            self.assertEqual(a.dst, b.src)

    def test_chain_order_lists_the_cells_in_chain_order(self):
        self.assertEqual([c.led for c in LC.chain_order("r46")], ["D%d" % i for i in range(1, 17)])
        order = [c.led for c in LC.chain_order(R58)]
        self.assertEqual(order, ["D%d" % i for i in (*range(17, 33), *range(1, 17), *range(33, 37))])
        self.assertEqual(order[1:], [lk.dst for lk in LC.chain_links(R58)][1:])
        self.assertEqual(order[0], LC.chain_links(R58)[0].dst)

    def test_r58_link_kinds(self):
        kinds = [lk.kind for lk in LC.chain_links(R58)]
        self.assertEqual(kinds.count("laid"), 33)
        self.assertEqual(kinds.count("long"), 2)
        self.assertEqual(kinds.count("input"), 1)
        laid = {(lk.src, lk.dst) for lk in LC.chain_links(R58) if lk.kind == "laid"}
        self.assertEqual(len(laid), 33)
        self.assertIn(("D17", "D18"), laid)
        self.assertIn(("D31", "D32"), laid)
        self.assertIn(("D1", "D2"), laid)
        self.assertIn(("D35", "D36"), laid)

    def test_r58_every_led_is_a_destination_once_and_d36_is_the_end(self):
        links = LC.chain_links(R58)
        self.assertEqual(sorted(lk.dst for lk in links), sorted("D%d" % i for i in range(1, 37)))
        sources = [lk.src for lk in links if lk.src != "INPUT"]
        self.assertEqual(len(set(sources)), 35)
        self.assertNotIn("D36", sources)

    def test_every_link_between_leds_runs_counter_clockwise_or_is_long(self):
        """Within a group the chain runs counter-clockwise (ascending azimuth): the tangent rule of led_rotation_deg."""
        pos = {c.led: (c.kind, c.pos) for c in LC.cell_refs(R58)}
        az_ring = MO.ring_azimuths(R58)
        az_centre = [a for _, _, a in MO.centre_positions(R58)]
        for lk in LC.chain_links(R58):
            if lk.kind != "laid":
                continue
            (ka, ia), (kb, ib) = pos[lk.src], pos[lk.dst]
            self.assertEqual(ka, kb)
            azs = az_ring if ka == "arc" else az_centre
            if ka == "arc":
                self.assertEqual(ib, ia + 1)
                self.assertGreater(azs[ib], azs[ia])
            else:
                self.assertEqual(ib, ia + 1)


class Imports(unittest.TestCase):
    def test_led_cells_imports_no_kicad_module_and_mech_outline_does_not_import_it(self):
        def imports(path):
            tree = ast.parse(path.read_text())
            names = set()
            for node in ast.walk(tree):
                if isinstance(node, ast.Import):
                    names |= {a.name.split(".")[0] for a in node.names}
                elif isinstance(node, ast.ImportFrom) and node.module:
                    names.add(node.module.split(".")[0])
            return names
        self.assertFalse(imports(SRC / "led_cells.py") & {"pcbnew", "kiutils", "wx"})
        self.assertIn("mech_outline", imports(SRC / "led_cells.py"))
        self.assertNotIn("led_cells", imports(SRC / "mech_outline.py"))

    def test_foot_gap_of_mech_outline_equals_the_cap_gap(self):
        self.assertEqual(MO.FOOT_LED_GAP_MM, LC.LED_CAP_GAP)
        self.assertEqual(LC.LED_CAP_GAP, 0.02)
        self.assertEqual(LC.CAP_SLIDE_MAX_MM, 1.5)


class CapRule(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.cands = LC.led_cap_candidates(R58)

    def test_every_cell_has_a_free_position(self):
        refs = [c.led for c in LC.cell_refs(R58)]
        self.assertEqual(sorted(self.cands, key=lambda r: int(r[1:])), refs)
        counts = {ref: len(v) for ref, v in self.cands.items()}
        print("cap candidates per LED:", counts)
        for ref, n in counts.items():
            self.assertGreaterEqual(n, 1, ref)

    def test_nominal_inside_position_clears_own_led_and_neighbour_caps(self):
        """Computed: radially inside the LED (cap courtyard R 23.27 to 24.73 at the nominal radius 24.00); neighbour caps 0.59 mm apart."""
        self.assertAlmostEqual(LC.cap_nominal_r(R58, "inside"), 24.0, places=9)
        self.assertAlmostEqual(LC.cap_nominal_r(R58, "outside"), 28.0, places=9)
        az = MO.ring_azimuths(R58)
        led0 = MO.led_court_poly(az[4], 26.0)
        nominal = LC.CapPose("inside", 0.0, 0.0)
        own = MO.poly_distance(LC.cap_court_poly(R58, 4, nominal), led0)
        self.assertAlmostEqual(own, 0.02, places=6)
        gap = MO.poly_distance(LC.cap_court_poly(R58, 4, nominal), LC.cap_court_poly(R58, 5, nominal))
        print("neighbour cap gap, inside nominal: %.3f mm" % gap)
        self.assertAlmostEqual(gap, 0.59, delta=0.02)
        out = LC.CapPose("outside", 0.0, 0.0)
        gap_out = MO.poly_distance(LC.cap_court_poly(R58, 4, out), LC.cap_court_poly(R58, 5, out))
        print("neighbour cap gap, outside nominal: %.3f mm" % gap_out)
        self.assertAlmostEqual(gap_out, 1.2, delta=0.05)

    def test_inside_cap_pad_copper_reaches_r_23_53(self):
        """Computed: the pad copper of the nominal inside cap starts at R 23.53 (24.00 - 0.475)."""
        az = MO.ring_azimuths(R58)[4]
        ux, uy = math.cos(math.radians(az)), math.sin(math.radians(az))
        pads = LC.cap_pad_polys(R58, 4, LC.CapPose("inside", 0.0, 0.0))
        self.assertEqual(len(pads), 2)
        self.assertAlmostEqual(min(q[0] * ux + q[1] * uy for pad in pads for q in pad), 23.525, places=6)

    def test_radius_is_adjusted_not_fixed(self):
        """With the radius fixed at the nominal value the end LEDs have only a few positions; the inward shift gives more."""
        fixed = {r: sum(1 for p in v if p.inward_mm == 0.0) for r, v in self.cands.items()}
        shifted = {r: len(v) for r, v in self.cands.items()}
        print("end LEDs, fixed radius -> adjusted radius:", {r: (fixed[r], shifted[r]) for r in ("D1", "D16", "D17", "D32")})
        for r in ("D1", "D16", "D17", "D32"):
            self.assertLess(fixed[r], shifted[r], r)
            self.assertGreaterEqual(shifted[r], 11, r)       # the lowest count of the reviewers' models

    def test_inward_shift_stays_within_the_limit_and_slide_within_its_limit(self):
        for ref, poses in self.cands.items():
            for p in poses:
                self.assertLessEqual(p.inward_mm, 0.2 + 1e-9, ref)
                self.assertLessEqual(abs(p.slide_mm), 1.5 + 1e-9, ref)
                self.assertIn(p.side, ("inside", "outside"), ref)

    def test_centre_caps_sit_radially_outward(self):
        for cell in LC.cell_refs(R58)[32:]:
            self.assertEqual({p.side for p in self.cands[cell.led]}, {"outside"})

    def test_candidates_clear_the_obstacles_independent_of_the_placed_board(self):
        obstacles = LC.fixed_obstacles(R58)
        names = {n for n, _, _ in obstacles}
        self.assertTrue({"foot_0_pos", "foot_180_neg", "notch", "u9_courtyard", "u9_strip"} <= names)
        self.assertTrue(any(n.startswith("hook_") for n in names) and any(n.startswith("tab_") for n in names))
        cells = LC.cell_refs(R58)
        for idx, cell in enumerate(cells):
            for pose in self.cands[cell.led]:
                poly = LC.cap_court_poly(R58, idx, pose)
                for name, ob, gap in obstacles:
                    self.assertGreaterEqual(MO.poly_distance(poly, ob), gap - 1e-6, (cell.led, pose, name))

    def test_candidates_clear_the_own_and_neighbour_leds(self):
        cells = LC.cell_refs(R58)
        for idx, cell in enumerate(cells):
            for pose in self.cands[cell.led]:
                poly = LC.cap_court_poly(R58, idx, pose)
                for j in LC.led_neighbours(R58, idx) + [idx]:
                    d = MO.poly_distance(poly, LC.led_court(R58, j))
                    self.assertGreaterEqual(d, LC.LED_CAP_GAP - 1e-6, (cell.led, pose, cells[j].led))

    def test_every_candidate_is_at_least_1_mm_from_the_j1_courtyard(self):
        """The J1 courtyard ends at |y| 5.28 and the feet start at 6.66, so J1 cannot bind a ring cap (the placer adds J1)."""
        j1 = MO.j1_court_poly(R58)
        worst = min(
            MO.poly_distance(LC.cap_court_poly(R58, idx, pose), j1)
            for idx, cell in enumerate(LC.cell_refs(R58))
            for pose in self.cands[cell.led]
        )
        print("smallest candidate to J1 courtyard distance: %.3f mm" % worst)
        self.assertGreaterEqual(worst, 1.0)

    def test_cap_pads_stay_inside_the_board_by_the_edge_clearance(self):
        import pcb_rules
        cells = LC.cell_refs(R58)
        for idx, cell in enumerate(cells):
            for pose in self.cands[cell.led]:
                for pad in LC.cap_pad_polys(R58, idx, pose):
                    self.assertLessEqual(max(math.hypot(*q) for q in pad), 29.25 - pcb_rules.EDGE_CLEARANCE + 1e-9, (cell.led, pose))

    def test_a_non_overlapping_assignment_exists_for_every_arc_and_the_centre(self):
        chosen = LC.cap_assignment(R58)
        self.assertEqual(len(chosen), 36)
        cells = LC.cell_refs(R58)
        for idx, cell in enumerate(cells):
            for j in LC.led_neighbours(R58, idx):
                if j > idx:
                    d = MO.poly_distance(LC.cap_court_poly(R58, idx, chosen[cell.led]), LC.cap_court_poly(R58, j, chosen[cells[j].led]))
                    self.assertGreaterEqual(d, LC.LED_CAP_GAP - 1e-6, (cell.led, cells[j].led))

    def test_perturbation_of_courtyards_by_a_tenth_of_a_millimetre(self):
        """LED and cap courtyards grown and shrunk by 0.1 mm per side; the nominal radius is derived from the perturbed courtyards."""
        for grow in (0.1, -0.1):
            cands = LC.led_cap_candidates(R58, grow_mm=grow)
            lows = {r: len(v) for r, v in cands.items()}
            print("grow %+.1f: fewest candidates %d at %s" % (grow, min(lows.values()), min(lows, key=lows.get)))
            for ref, n in lows.items():
                self.assertGreaterEqual(n, 1, (grow, ref))
            self.assertAlmostEqual(LC.cap_nominal_r(R58, "inside", grow), 26.0 - (1.25 + 0.02 + 0.73 + 2 * grow), places=9)

    def test_keepout_edge_at_9_9_gives_no_end_led_position_and_9_3_fewer_than_the_computed_foot(self):
        """The two readings of the ADR figure: the centre-line reading (keep-out edge at |y| 9.9) leaves no cap position for
        the end LEDs; the face reading (9.3) fewer than the computed foot."""
        base = {r: len(v) for r, v in self.cands.items()}
        none = LC.led_cap_candidates(R58, foot_edge_y=9.9)
        some = LC.led_cap_candidates(R58, foot_edge_y=9.3)
        for r in ("D1", "D16", "D17", "D32"):
            print("%s: computed foot %d, edge 9.3 %d, edge 9.9 %d" % (r, base[r], len(some[r]), len(none[r])))
            self.assertEqual(len(none[r]), 0, r)
            self.assertLess(len(some[r]), base[r], r)
            self.assertGreaterEqual(len(some[r]), 1, r)


class CapCentre(unittest.TestCase):
    """`cap_centre_mm` is the centre that `cap_court_poly` and `cap_pad_polys` are drawn around (plan 08 section S item 3:
    pcb_full places the footprint at this point)."""

    def test_centre_is_the_centre_of_the_courtyard_for_every_assigned_cap(self):
        assign = LC.cap_assignment("r58")
        cells = LC.cell_refs("r58")
        self.assertEqual(len(assign), 36)
        for idx, cell in enumerate(cells):
            pose = assign[cell.led]
            poly = LC.cap_court_poly("r58", idx, pose)
            cx = sum(x for x, _ in poly) / len(poly)
            cy = sum(y for _, y in poly) / len(poly)
            x, y = LC.cap_centre_mm("r58", idx, pose)
            self.assertAlmostEqual(x, cx, places=9, msg=cell.cap)
            self.assertAlmostEqual(y, cy, places=9, msg=cell.cap)

    def test_inside_cap_is_nearer_the_axis_than_its_led(self):
        pose = LC.CapPose("inside", 0.0, 0.0)
        x, y = LC.cap_centre_mm("r58", 0, pose)
        self.assertAlmostEqual(math.hypot(x, y), 24.0, places=6)          # nominal inside radius, ring R 26.0

    def test_r46_has_no_cap_centre(self):
        with self.assertRaises(ValueError):
            LC.cap_centre_mm("r46", 0, LC.CapPose("inside", 0.0, 0.0))


class U9Pairs(unittest.TestCase):
    def test_the_courtyard_of_u9_meets_exactly_four_led_courtyards(self):
        self.assertEqual(LC.u9_courtyard_pairs(R58), FIXED_PAIRS)

    def test_no_cap_and_no_other_part_meets_it_at_the_nominal_position(self):
        pairs = LC.u9_courtyard_pairs(R58)
        self.assertTrue(all(a.startswith("D") for a, _ in pairs))
        self.assertEqual(len(pairs), 4)           # the waiver of courtyards_overlap is 14 and is not extended


if __name__ == "__main__":
    unittest.main()
