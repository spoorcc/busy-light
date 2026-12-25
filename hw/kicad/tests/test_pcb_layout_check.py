# SPDX-License-Identifier: Apache-2.0
"""Placement-rule check on a board file (pcb_layout_check.py; plan 08 sections 4.2 and 4.3; RV-016 rows 11 and 12).

A small in-memory board with known part positions: a centre-to-centre rule, a rule to the nearest pad of a net on a fixed
part ("J1:VBUS"), a miss, and a missing part."""
import sys
import tempfile
import unittest
import unittest.mock
from pathlib import Path

SRC = Path(__file__).resolve().parent.parent / "gen"
sys.path.insert(0, str(SRC))
from part_pins import U7_OUT  # noqa: E402

try:
    import pcbnew

    import pcb_full
    import pcb_layout_check as L
except ImportError:      # pragma: no cover
    pcbnew = None


def add_part(board, ref, pads):
    """A footprint with square 1 x 1 mm SMD pads at the given (number, x mm, y mm, net name) points."""
    fp = pcbnew.FOOTPRINT(board)
    fp.SetReference(ref)
    fp.SetPosition(pcb_full.vec(0, 0))
    for num, x, y, net in pads:
        p = pcbnew.PAD(fp)
        p.SetNumber(num)
        p.SetShape(pcbnew.PAD_SHAPE_RECT)
        p.SetAttribute(pcbnew.PAD_ATTRIB_SMD)
        ls = pcbnew.LSET()
        ls.AddLayer(pcbnew.F_Cu)
        p.SetLayerSet(ls)
        p.SetSize(pcb_full.vec(1.0, 1.0))
        p.SetPosition(pcb_full.vec(x, y))
        ni = board.FindNet(net)
        if ni is None:
            ni = pcbnew.NETINFO_ITEM(board, net)
            board.Add(ni)
        p.SetNet(ni)
        fp.Add(p)
    board.Add(fp)
    return fp


@unittest.skipIf(pcbnew is None, "pcbnew (KiCad Python) not available")
class Measure(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        b = pcbnew.BOARD()
        # J1: two VBUS pads at x 0 and x 20, a GND pad at x 4 (must not count for "J1:VBUS")
        add_part(b, "J1", [("A4", 0.0, 0.0, "VBUS"), ("B4", 20.0, 0.0, "VBUS"), ("A1", 4.0, 0.0, "GND")])
        add_part(b, "TVS1", [("1", 4.0, 3.0, "VBUS"), ("2", 6.0, 3.0, "GND")])         # centre (5, 3)
        add_part(b, "U7", [("1", 30.0, 0.0, "VBUS_IC"), ("2", 32.0, 0.0, "GND")])      # centre (31, 0)
        cls.board = b

    def test_centre_to_centre_rule(self):
        (row,) = L.measure(self.board, [("TVS1", "U7", 30.0)])
        self.assertAlmostEqual(row["distance_mm"], round(((31 - 5) ** 2 + 3**2) ** 0.5, 2))
        self.assertIs(row["met"], True)

    def test_partner_is_the_nearest_pad_of_the_named_net(self):
        # TVS1 centre (5, 3): VBUS pads at (0, 0) -> 5.83 mm and (20, 0) -> 15.30 mm; the GND pad at (4, 0) is 3.16 mm
        (row,) = L.measure(self.board, [("TVS1", "J1:VBUS", 6.0)])
        self.assertAlmostEqual(row["distance_mm"], 5.83)
        self.assertIs(row["met"], True)

    def test_a_miss_is_reported_not_hidden(self):
        (row,) = L.measure(self.board, [("TVS1", "J1:VBUS", 5.0)])
        self.assertIs(row["met"], False)

    def test_a_missing_part_or_net_gives_no_verdict(self):
        rows = L.measure(self.board, [("R22", "J1:VBUS", 8.0), ("TVS1", "J1:VBUS_IC", 8.0)])
        self.assertEqual([(r["distance_mm"], r["met"]) for r in rows], [(None, None), (None, None)])

    def test_the_rule_set_holds_the_adr0016_and_input_path_rules(self):
        rules = L.all_rules()
        self.assertIn(("C1", "U5", 8.0), rules)
        self.assertIn(("TVS1", "J1:VBUS", 6.0), rules)
        self.assertIn(("R22", "U7", 6.0), rules)
        self.assertIn(("U16", "J1:VBUS", 4.0), rules)        # ADR-0035: the array in place of U6, TVS3 and TVS4
        self.assertEqual({a for a, _, _ in rules} & {"U6", "TVS3", "TVS4"}, set())
        stored = L.stored_all_rules()                       # the stored board is measured against its own parts until S5
        self.assertEqual(L.rules_for(self.board), stored)   # no U16 on the board: the old parts' rules (the fab flow reads the stored board)
        with_array = pcbnew.BOARD()
        add_part(with_array, "U16", [("1", 0.0, 0.0, "USB_DP")])
        self.assertEqual(L.rules_for(with_array), rules)    # U16 on the board: the rules of the array
        self.assertIn(("U6", "J1:VBUS", 4.0), stored)
        self.assertEqual(len(stored), len(rules))


if __name__ == "__main__":
    unittest.main()


# ---------------------------------------------------------------------------------- copper checks (plan 11 S3, C2 and C7)
def strip_rect():
    """Antenna strip in the board frame (x0, y0, x1, y1) mm, as pcb_stitch maps it (x = CX + mx, y = CY - my)."""
    ax0, ay0, ax1, ay1 = pcb_full.MO.antenna_strip()
    return (pcb_full.CX + ax0, pcb_full.CY - ay1, pcb_full.CX + ax1, pcb_full.CY - ay0)


def add_track(board, x0, y0, x1, y1, net, width=0.3, layer=None):
    t = pcbnew.PCB_TRACK(board)
    t.SetStart(pcb_full.vec(x0, y0))
    t.SetEnd(pcb_full.vec(x1, y1))
    t.SetWidth(pcbnew.FromMM(width))
    t.SetLayer(pcbnew.F_Cu if layer is None else layer)
    t.SetNet(board.FindNet(net))
    board.Add(t)
    return t


def add_via(board, x, y, net, dia=0.6):
    v = pcbnew.PCB_VIA(board)
    v.SetPosition(pcb_full.vec(x, y))
    v.SetWidth(pcbnew.FromMM(dia))
    v.SetDrill(pcbnew.FromMM(0.3))
    v.SetViaType(pcbnew.VIATYPE_THROUGH)
    v.SetNet(board.FindNet(net))
    board.Add(v)
    return v


def add_zone(board, net, layer, x0, y0, x1, y1):
    z = pcbnew.ZONE(board)
    z.SetLayer(layer)
    z.SetNet(board.FindNet(net))
    o = z.Outline()
    o.NewOutline()
    for x, y in ((x0, y0), (x1, y0), (x1, y1), (x0, y1)):
        o.Append(pcbnew.FromMM(x), pcbnew.FromMM(y))
    board.Add(z)
    return z


def net_board(*nets):
    b = pcbnew.BOARD()
    b.SetCopperLayerCount(4)
    for n in nets:
        b.Add(pcbnew.NETINFO_ITEM(b, n))
    return b


class Geometry(unittest.TestCase):
    """Pure gap arithmetic (no pcbnew object)."""

    def test_rect_gap(self):
        import pcb_layout_check as L2
        self.assertEqual(L2.rect_gap((0, 0, 2, 2), (5, 0, 7, 2)), 3.0)
        self.assertEqual(L2.rect_gap((0, 0, 2, 2), (1, 1, 3, 3)), 0.0)
        self.assertAlmostEqual(L2.rect_gap((0, 0, 1, 1), (4, 5, 6, 7)), 5.0)

    def test_segment_to_rect_gap(self):
        import pcb_layout_check as L2
        r = (0.0, 0.0, 10.0, 10.0)
        self.assertEqual(L2.seg_rect_gap((13, -5), (13, 15), r), 3.0)
        self.assertEqual(L2.seg_rect_gap((5, 5), (20, 5), r), 0.0)       # starts inside
        self.assertEqual(L2.seg_rect_gap((-5, 5), (15, 5), r), 0.0)      # crosses
        self.assertAlmostEqual(L2.seg_rect_gap((13, 14), (20, 14), r), 5.0)  # corner (10, 10) to (13, 14)


@unittest.skipIf(pcbnew is None, "pcbnew (KiCad Python) not available")
class StripCheck(unittest.TestCase):
    def row(self, build):
        b = net_board("+3V3", "GND")
        build(b, strip_rect())
        return L.strip_check(b)

    def test_track_edge_at_2_90_mm_fails_and_at_3_05_mm_passes(self):
        # a vertical track right of the strip: centre line gap 3.05 mm -> edge gap 2.90 mm (width 0.3)
        r = self.row(lambda b, s: add_track(b, s[2] + 3.05, s[1], s[2] + 3.05, s[3], "+3V3", 0.3))
        self.assertIs(r["met"], False)
        self.assertAlmostEqual(r["measured"], 2.90, places=2)
        r = self.row(lambda b, s: add_track(b, s[2] + 3.20, s[1], s[2] + 3.20, s[3], "+3V3", 0.3))
        self.assertIs(r["met"], True)
        self.assertAlmostEqual(r["measured"], 3.05, places=2)

    def test_exactly_3_mm_passes(self):
        r = self.row(lambda b, s: add_track(b, s[2] + 3.15, s[1], s[2] + 3.15, s[3], "+3V3", 0.3))
        self.assertIs(r["met"], True)

    def test_a_via_a_pad_and_the_back_layer_count(self):
        r = self.row(lambda b, s: add_via(b, s[2] + 3.0, s[1] + 2.0, "+3V3", 0.6))   # edge at 2.70
        self.assertIs(r["met"], False)
        self.assertAlmostEqual(r["measured"], 2.70, places=2)
        r = self.row(lambda b, s: add_track(b, s[2] + 2.5, s[1], s[2] + 2.5, s[3], "+3V3", 0.3, pcbnew.B_Cu))
        self.assertIs(r["met"], False)      # any layer, bottom included

    def test_a_pad_of_the_net_counts_and_a_pad_of_another_net_does_not(self):
        b = net_board("+3V3", "GND")
        s = strip_rect()
        add_part(b, "C55", [("1", s[2] + 3.30, s[1] + 3.0, "+3V3")])      # 1 x 1 mm pad, edge gap 2.80
        r = L.strip_check(b)
        self.assertIs(r["met"], False)
        self.assertAlmostEqual(r["measured"], 2.80, places=2)
        b = net_board("+3V3", "GND")
        add_part(b, "C1", [("1", s[2] + 3.30, s[1] + 3.0, "GND"), ("2", s[2] + 10.0, s[1] + 3.0, "+3V3")])
        self.assertIs(L.strip_check(b)["met"], True)

    def test_a_zone_of_the_net_counts(self):
        r = self.row(lambda b, s: add_zone(b, "+3V3", pcbnew.F_Cu, s[2] + 2.0, s[1], s[2] + 9.0, s[3]))
        self.assertIs(r["met"], False)
        self.assertAlmostEqual(r["measured"], 2.0, places=2)

    def test_no_3v3_net_or_no_3v3_copper_gives_no_verdict(self):
        self.assertIsNone(L.strip_check(pcbnew.BOARD())["met"])
        self.assertIsNone(self.row(lambda b, s: None)["met"])           # net exists, no copper

    def test_row_shape(self):
        r = self.row(lambda b, s: add_track(b, s[2] + 9.0, s[1], s[2] + 9.0, s[3], "+3V3"))
        self.assertEqual(set(r), {"name", "limit", "measured", "met"})
        self.assertEqual((r["name"], r["limit"]), ("strip", 3.0))


@unittest.skipIf(pcbnew is None, "pcbnew (KiCad Python) not available")
class ViaCheck(unittest.TestCase):
    """C7: at least 2 +5V vias on the main In2 +5V fill, reached from U7 pad 6 over F.Cu +5V tracks alone."""

    def board(self, vias, stub_net="+5V", other_pad_at=None, fill=True, fill_box=(0, 0, 60, 40)):
        b = net_board("+5V", "GND", "VBUS")
        add_part(b, "U7", [(U7_OUT, 30.0, 20.0, "+5V")])
        if other_pad_at:
            add_part(b, "R9", [("1", other_pad_at[0], other_pad_at[1], "+5V")])
        z = add_zone(b, "+5V", pcbnew.In2_Cu, *fill_box)
        for vx, vy in vias:
            add_track(b, 30.0, 20.0, vx, vy, stub_net, 0.6)
            add_via(b, vx, vy, "+5V")
        if fill:
            pcbnew.ZONE_FILLER(b).Fill(b.Zones())
        return b

    def test_one_via_fails_two_vias_pass(self):
        r = L.via_check(self.board([(32.0, 20.0)]))
        self.assertEqual((r["name"], r["limit"], r["measured"], r["met"]), ("vias", 2, 1, False))
        r = L.via_check(self.board([(32.0, 20.0), (30.0, 22.0)]))
        self.assertEqual((r["measured"], r["met"]), (2, True))

    def test_a_via_outside_the_main_fill_does_not_count(self):
        b = self.board([(32.0, 20.0), (70.0, 20.0)])       # second via at x 70: the fill ends at x 60
        self.assertEqual(L.via_check(b)["measured"], 1)

    def test_a_stub_of_another_net_is_not_followed(self):
        b = self.board([(32.0, 20.0), (30.0, 22.0)], stub_net="VBUS")
        self.assertEqual(L.via_check(b)["measured"], 0)

    def test_the_search_does_not_cross_another_pad(self):
        # R9 pad 1 sits on the first via's stub end; the second via hangs behind it
        b = net_board("+5V", "GND")
        add_part(b, "U7", [(U7_OUT, 30.0, 20.0, "+5V")])
        add_part(b, "R9", [("1", 33.0, 20.0, "+5V")])
        add_zone(b, "+5V", pcbnew.In2_Cu, 0, 0, 60, 40)
        add_track(b, 30.0, 20.0, 33.0, 20.0, "+5V", 0.6)
        add_track(b, 33.0, 20.0, 35.0, 20.0, "+5V", 0.6)
        add_via(b, 35.0, 20.0, "+5V")
        add_via(b, 30.0, 21.0, "+5V")
        add_track(b, 30.0, 20.0, 30.0, 21.0, "+5V", 0.6)
        pcbnew.ZONE_FILLER(b).Fill(b.Zones())
        self.assertEqual(L.via_check(b)["measured"], 1)

    def test_the_largest_fill_is_the_main_one_and_an_island_does_not_count(self):
        b = net_board("+5V", "GND")
        add_part(b, "U7", [(U7_OUT, 30.0, 20.0, "+5V")])
        add_zone(b, "+5V", pcbnew.In2_Cu, 0, 0, 60, 40)
        add_zone(b, "+5V", pcbnew.In2_Cu, 70, 0, 75, 5)      # a small separate +5V island
        for vx, vy in ((32.0, 20.0), (72.0, 2.0)):
            add_track(b, 30.0, 20.0, vx, vy, "+5V", 0.6)
            add_via(b, vx, vy, "+5V")
        pcbnew.ZONE_FILLER(b).Fill(b.Zones())
        self.assertEqual(L.via_check(b)["measured"], 1)

    def test_missing_pad_net_or_fill_gives_no_verdict(self):
        self.assertIsNone(L.via_check(pcbnew.BOARD())["met"])             # no U7
        b = net_board("+5V")
        add_part(b, "U7", [("1", 30.0, 20.0, "+5V")])                     # no pad 6
        self.assertIsNone(L.via_check(b)["met"])
        self.assertIsNone(L.via_check(self.board([(32.0, 20.0)], fill=False))["met"])   # no filled +5V polygon on In2


@unittest.skipIf(pcbnew is None, "pcbnew (KiCad Python) not available")
class CopperDocument(unittest.TestCase):
    def test_copper_checks_returns_both_rows_in_order(self):
        rows = L.copper_checks(pcbnew.BOARD())
        self.assertEqual([r["name"] for r in rows], ["strip", "vias"])

    def test_the_document_names_the_board_file_its_hash_and_the_revision(self):
        """HW-009 amendment criterion 4 (plan 20, owner decision D22): with no profile, the report names the board itself."""
        import hashlib
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / "b.kicad_pcb"
            path.write_text("(kicad_pcb)\n", encoding="utf-8")
            doc, _ = L.build_document(pcbnew.BOARD(), [], str(path))
            self.assertEqual(doc["board"], str(path))                   # outside the repository: as given
            self.assertEqual(doc["board_sha256"], hashlib.sha256(b"(kicad_pcb)\n").hexdigest())
            self.assertTrue(doc["revision"])
        stored = SRC.parent / "board" / "lumnal.kicad_pcb"
        ident = L.board_identity(str(stored))
        self.assertEqual(ident["board"], "hw/kicad/board/lumnal.kicad_pcb")
        doc, _ = L.build_document(pcbnew.BOARD(), [])
        self.assertEqual((doc["board"], doc["board_sha256"], doc["revision"]), (None, None, None))

    def test_the_revision_falls_back_to_unknown_without_git(self):
        with unittest.mock.patch("subprocess.run", side_effect=OSError("no git")):
            self.assertEqual(L.revision(), "unknown")

    def test_the_copper_checks_run_on_every_board(self):
        """HW-009 amendment criterion 3: no profile switch decides any more whether the copper checks run."""
        doc, _ = L.build_document(pcbnew.BOARD(), [])
        self.assertEqual([r["name"] for r in doc["copper"]], ["strip", "vias"])
        self.assertIn("copper_failed", doc)

    def test_the_document_adds_copper_and_a_failed_count(self):
        doc, _ = L.build_document(pcbnew.BOARD(), [])
        self.assertEqual([r["name"] for r in doc["copper"]], ["strip", "vias"])
        self.assertEqual(doc["copper_failed"], 0)

    def test_a_missing_copper_item_is_exit_2_and_counts_as_missing(self):
        b = pcbnew.BOARD()
        b.SetCopperLayerCount(4)
        doc, code = L.build_document(b, [])
        self.assertEqual((doc["missing"], code), (2, 2))
        self.assertEqual(doc["not_applicable"], [])

    def test_a_two_layer_board_has_no_plane_so_the_vias_row_is_not_applicable_and_not_missing(self):
        """Plan 22 S3 item 8: HW-018 (3) needs the In2 +5V plane; the row is reported apart from `missing` and `copper_failed`."""
        b = pcbnew.BOARD()
        b.SetCopperLayerCount(2)
        doc, code = L.build_document(b, [])
        vias = next(r for r in doc["copper"] if r["name"] == "vias")
        self.assertEqual((vias["met"], vias["not_applicable"]), (None, "no +5V plane"))
        self.assertEqual(doc["not_applicable"], [{"name": "vias", "reason": "no +5V plane"}])
        self.assertEqual(doc["missing"], 1)                    # the strip check still needs its +3V3 copper
        self.assertEqual(doc["copper_failed"], 0)
        # with the +3V3 copper far from the strip the board is clean: exit 0
        b = net_board("+3V3")
        b.SetCopperLayerCount(2)
        s = strip_rect()
        add_track(b, s[2] + 3.20, s[1], s[2] + 3.20, s[3], "+3V3")                 # the track edge is 3.05 mm from the strip
        doc, code = L.build_document(b, [])
        self.assertEqual((doc["missing"], doc["copper_failed"], code), (0, 0, 0))

    def test_the_layout_gate_labels_ignore_the_not_applicable_row(self):
        sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "scripts"))
        import layout_gate  # noqa: PLC0415
        b = net_board("+3V3")
        b.SetCopperLayerCount(2)
        s = strip_rect()
        add_track(b, s[2] + 3.20, s[1], s[2] + 3.20, s[3], "+3V3")
        doc, _ = L.build_document(b, [])
        self.assertEqual(layout_gate.labels(doc), [])

    def test_a_failed_copper_check_is_exit_1_and_counted_apart_from_the_rules(self):
        b = net_board("+3V3", "+5V")
        s = strip_rect()
        add_track(b, s[2] + 3.05, s[1], s[2] + 3.05, s[3], "+3V3")
        add_part(b, "U7", [(U7_OUT, 30.0, 20.0, "+5V")])
        add_zone(b, "+5V", pcbnew.In2_Cu, 0, 0, 60, 40)
        add_track(b, 30.0, 20.0, 32.0, 20.0, "+5V", 0.6)
        add_via(b, 32.0, 20.0, "+5V")
        pcbnew.ZONE_FILLER(b).Fill(b.Zones())
        doc, code = L.build_document(b, [])
        self.assertEqual((doc["missed"], doc["missing"], doc["copper_failed"], code), (0, 0, 2, 1))

    def test_a_missed_rule_alone_is_exit_1_on_the_board_profile(self):
        """Plan 20 S1a port of the old-profile test: on the board the copper checks always run, so the exit-code arithmetic of a
        missed or missing rule is shown with both copper checks met (copper_checks replaced by two met rows)."""
        met = [{"name": "strip", "met": True, "measured": 3.8, "limit": 3.0},
               {"name": "vias", "met": True, "measured": 2, "limit": 2}]
        with unittest.mock.patch.object(L, "copper_checks", return_value=met):
            doc, code = L.build_document(self.rules_board(), [("TVS1", "J1:VBUS", 5.0)])
            self.assertEqual((doc["missed"], doc["copper_failed"], code), (1, 0, 1))
            doc, code = L.build_document(self.rules_board(), [("R99", "J1:VBUS", 5.0)])
            self.assertEqual((doc["missing"], code), (1, 2))

    @staticmethod
    def rules_board():
        b = pcbnew.BOARD()
        add_part(b, "J1", [("A4", 0.0, 0.0, "VBUS")])
        add_part(b, "TVS1", [("1", 4.0, 3.0, "VBUS"), ("2", 6.0, 3.0, "GND")])
        return b


@unittest.skipIf(pcbnew is None, "pcbnew (KiCad Python) not available")
class StoredBoard(unittest.TestCase):
    """The stored board (the hand-routed board of plan 22 S5, with U16) passes both copper checks and every rule. Before plan 11 S6 the
    same calls on the old board were the red run (strip gap below 1.0 mm, one connected via at U7 pad 6; plan 11 S3)."""
    PCB = Path(__file__).resolve().parent.parent / "board" / "lumnal.kicad_pcb"

    @classmethod
    def setUpClass(cls):
        cls.board = pcbnew.LoadBoard(str(cls.PCB))

    def test_strip_is_green_on_the_stored_board(self):
        r = L.strip_check(self.board)
        self.assertIs(r["met"], True)
        self.assertGreaterEqual(r["measured"], 3.0)

    def test_vias_is_green_on_the_stored_board(self):
        r = L.via_check(self.board)
        self.assertGreaterEqual(r["measured"], 2)    # two vias at U7 pad 6 on the main In2 fill
        self.assertIs(r["met"], True)

    def test_the_stored_board_meets_the_rules_and_both_copper_checks(self):
        doc, code = L.build_document(self.board, L.rules_for(self.board))
        self.assertEqual(len(doc["rules"]), 20)
        self.assertEqual((doc["missed"], doc["missing"], doc["copper_failed"], code), (0, 0, 0, 0))


@unittest.skipIf(pcbnew is None, "pcbnew (KiCad Python) not available")
class BandSetup(unittest.TestCase):
    """pcb_full hands the placer the +3V3 band: the strip grown by 3.0 mm in the SA frame, and the +3V3 pad rectangles."""

    def test_the_band_is_the_strip_grown_by_3_mm(self):
        (r,) = pcb_full.band_rects()
        ax0, ay0, ax1, ay1 = pcb_full.MO.antenna_strip()
        self.assertEqual(tuple(round(v, 6) for v in r),
                         tuple(round(v, 6) for v in (ax0 - 3.0, -(ay1 + 3.0), ax1 + 3.0, -(ay0 - 3.0))))

    def test_the_band_width_is_the_strip_limit_of_the_check(self):
        self.assertEqual(pcb_full.BAND_MM, L.STRIP_LIMIT_MM)

    def test_band_pads_are_the_net_pads_relative_to_the_extent_centre(self):
        b = pcbnew.BOARD()
        fp = add_part(b, "C55", [("1", 0.0, 0.0, "+3V3"), ("2", 2.0, 0.0, "GND")])
        x0, y0, x1, y1 = pcb_full.pad_extent_mm(fp, pcb_full.MARGIN_EXT)
        ox, oy = (x0 + x1) / 2, (y0 + y1) / 2
        rects = pcb_full.band_pads(fp, ox, oy, {("C55", "1")})
        self.assertEqual(len(rects), 1)
        dx0, dy0, dx1, dy1 = rects[0]
        self.assertAlmostEqual(dx0, -0.5 - ox, places=3)
        self.assertAlmostEqual(dx1, 0.5 - ox, places=3)
        self.assertAlmostEqual(dy1 - dy0, 1.0, places=3)
        self.assertEqual(pcb_full.band_pads(fp, ox, oy, set()), [])
