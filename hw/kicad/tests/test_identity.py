# SPDX-License-Identifier: Apache-2.0
"""Tests of identity.py, the writer of the board identity (plan 21 S2; HW-024, ADR-0034)."""
import json
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "gen"))
import identity as I  # noqa: E402

try:
    import pcbnew
except ImportError:      # pragma: no cover
    pcbnew = None

try:
    from kiutils.schematic import Schematic
except ImportError:      # pragma: no cover
    Schematic = None

BOARD = Path(__file__).resolve().parent.parent / "board" / "lumnal.kicad_pcb"


class Constants(unittest.TestCase):
    def test_the_reserve_is_the_widest_stamp(self):
        self.assertEqual(I.RESERVE_STRIP_TEXT, "busy-light 0000000-dirty")
        self.assertEqual(I.BOARD_TEXT, "lumnal " + I.REVISION)


class Project(unittest.TestCase):
    def test_apply_changes_only_the_variable_and_keeps_the_layout(self):
        with tempfile.TemporaryDirectory() as t:
            pro = Path(t) / "x.kicad_pro"
            data = {"meta": {"version": 3}, "text_variables": {}, "net_settings": {"classes": [1, 2]}}
            pro.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")
            self.assertTrue(I.apply_to_project(pro))
            data["text_variables"] = {"HW_REV": "unreleased"}
            self.assertEqual(pro.read_text(encoding="utf-8"), json.dumps(data, indent=2) + "\n")
            before = pro.read_bytes()
            self.assertFalse(I.apply_to_project(pro))           # a second call changes nothing
            self.assertEqual(pro.read_bytes(), before)

    def test_apply_adds_the_section_when_it_is_missing(self):
        with tempfile.TemporaryDirectory() as t:
            pro = Path(t) / "x.kicad_pro"
            pro.write_text('{"meta": {"version": 3}}\n', encoding="utf-8")
            I.apply_to_project(pro)
            self.assertEqual(json.loads(pro.read_text(encoding="utf-8"))["text_variables"], {"HW_REV": "unreleased"})


@unittest.skipIf(Schematic is None, "kiutils not available")
class SchematicTitleBlock(unittest.TestCase):
    def test_title_block_fields(self):
        sch = Schematic.create_new()
        I.apply_to_schematic(sch)
        tb = sch.titleBlock
        self.assertEqual((tb.title, tb.date, tb.revision, tb.company), ("lumnal", None, "${HW_REV}", "lumnal"))
        self.assertEqual(tb.comments, {1: I.COMMENT_1})


@unittest.skipIf(pcbnew is None, "pcbnew (KiCad Python) not available")
class StoredBoardResave(unittest.TestCase):
    def test_saving_the_stored_board_again_changes_nothing(self) -> None:
        # the version stamp of the order package loads and saves the board and refuses any other change (plan 21)
        import pcbnew  # noqa: PLC0415

        with tempfile.TemporaryDirectory() as tmp:
            for f in BOARD.parent.glob("lumnal.kicad_*"):
                shutil.copy2(f, tmp)
            copy = Path(tmp) / BOARD.name
            pcbnew.LoadBoard(str(copy)).Save(str(copy))
            self.assertEqual(copy.read_text(encoding="utf-8").splitlines(), BOARD.read_text(encoding="utf-8").splitlines())


class OnTheStoredBoard(unittest.TestCase):
    """On a copy of the stored board (the text of S2 is taken off and placed again)."""

    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        for f in BOARD.parent.iterdir():
            if f.is_file():
                shutil.copy(f, Path(cls.tmp.name) / f.name)
        cls.path = Path(cls.tmp.name) / BOARD.name
        cls.board = pcbnew.LoadBoard(str(cls.path))
        cls.ident = [d for d in cls.board.GetDrawings() if d.GetClass() == "PCB_TEXT" and d.GetText() == I.BOARD_TEXT]

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def test_bottom_obstacles_hold_the_designators_and_the_copper(self):
        """No bottom map any more (D63): the board holds only the identification text on B.SilkS. Plan 22 S5: the designator texts keep off
        tracks and vias. HW-008: every test point has a silkscreen text, because the hand flow reserves the room for it."""
        obstacles = I.bottom_obstacles(self.board, exclude=self.ident[0])
        texts = [d for d in self.board.GetDrawings() if d.GetClass() == "PCB_TEXT" and d.GetLayer() == pcbnew.B_SilkS]
        fields = [f for fp in self.board.GetFootprints() for f in fp.GetFields()
                  if f.IsVisible() and f.GetLayer() == pcbnew.B_SilkS]
        self.assertEqual(len(texts) - 1, 0)
        self.assertEqual(sorted(f.GetText() for f in fields), sorted("TP%d" % i for i in range(1, 15)))
        self.assertGreaterEqual(len(obstacles), 100)

    def test_the_led_arc_ends_and_the_ics_are_named_on_the_top_silkscreen(self):
        import pcb_finish as F
        for ref in ("D1", "D16", "D17", "D32", "D33", "D34", "D35", "D36", "U1", "U2", "U5", "U7", "U8", "U11", "U16", "DZ1", "TVS1", "R22", "R_ILIM1", "J1"):
            self.assertIn(ref, F.KEY_REFS)
            field = self.board.FindFootprintByReference(ref).Reference()
            self.assertTrue(field.IsVisible(), ref)
            self.assertEqual(field.GetLayer(), pcbnew.F_SilkS, ref)

    def test_every_test_point_label_clearly_belongs_to_its_own_pad(self):
        """HW-008: a label beside the wrong pad makes a technician probe the wrong point."""
        import pcb_finish as F
        pads = {f.GetReference(): (pcbnew.ToMM(f.GetPosition().x), pcbnew.ToMM(f.GetPosition().y))
                for f in self.board.GetFootprints() if f.GetReference().startswith("TP")}
        bad = [ref for ref, pos in pads.items()
               if not F.label_belongs(I._box(self.board.FindFootprintByReference(ref).Reference()), pos, [p for r, p in pads.items() if r != ref])]
        self.assertEqual(sorted(bad), [])

    def test_the_placed_text_has_room_for_every_stamp(self):
        """The reserved box (RESERVE_STRIP_TEXT at the text's centre) clears every other obstacle by the margin; every stamp
        (7 hex digits plus -dirty, the widest tag hw-99.99.99) is not wider than the reserve."""
        import pcb_finish as F
        t = self.ident[0]
        centre = (pcbnew.ToMM(t.GetPosition().x), pcbnew.ToMM(t.GetPosition().y))
        saved = F._measure
        self.addCleanup(setattr, F, "_measure", saved)   # a module global: other tests use the pure estimate
        F._measure = lambda s, h: F.measure_with_pcbnew(s, h, thickness=I.TEXT_STROKE_MM, board=self.board)
        reserve = F.text_box(I.RESERVE_STRIP_TEXT, centre, I.TEXT_H_MM)
        for o in I.bottom_obstacles(self.board, exclude=t):
            self.assertFalse(F.overlap(reserve, o, I.RESERVE_MARGIN_MM), o)
        width = reserve[2] - reserve[0]
        for stamp in ("lumnal 0000000-dirty", "lumnal ffffff0-dirty", "lumnal 9999999", "lumnal hw-99.99.99"):
            self.assertLessEqual(F.text_size(stamp, I.TEXT_H_MM)[0], width + 1e-6, stamp)


if __name__ == "__main__":
    unittest.main()
