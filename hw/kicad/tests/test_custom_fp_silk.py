# SPDX-License-Identifier: Apache-2.0
"""Plan 22 S3 item 7 (DQ-04, DQ-07): the project copies of the footprints have no Fab reference text, a hidden Value field and silk that keeps
the strict clearances. Unit tests of the geometry, a list check against the generated netlist, and a strict DRC of a synthetic board
with one footprint of each type, spaced apart (kicad-cli and pcbnew needed; skipped visibly without them)."""
import json
import re
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
GEN = HERE.parent / "gen"
sys.path.insert(0, str(GEN))
sys.path.insert(0, str(HERE.parents[1] / "scripts"))
import custom_fp as C  # noqa: E402

try:
    import pcbnew
    import pcb_full as P
    import lib_tables as LT
except ImportError:
    pcbnew = None

FP_ROOT = Path("/usr/share/kicad/footprints")
NETLIST = HERE / "data" / "board-generated.net"
GOLDEN_FIXED = HERE / "data" / "golden-22-s0-fixed.json"
NOT_CLEANED = set()          # every stock footprint of the board has a cleaned copy (SW1 joined in plan 22 S5)


def stock(nick, name):
    p = FP_ROOT / f"{nick}.pretty" / f"{name}.kicad_mod"
    return p.read_text(encoding="utf-8") if p.exists() else None


class Geometry(unittest.TestCase):
    def test_clip_keeps_the_part_inside_the_keep_box_and_outside_the_cut_boxes(self):
        keep = (-5.0, -5.0, 5.0, 5.0)
        self.assertEqual(C.clip_segment((-8, 0), (8, 0), keep, []), [((-5.0, 0.0), (5.0, 0.0))])
        got = C.clip_segment((-4, 0), (4, 0), keep, [(-1.0, -1.0, 1.0, 1.0)])
        self.assertEqual(got, [((-4.0, 0.0), (-1.0, 0.0)), ((1.0, 0.0), (4.0, 0.0))])
        self.assertEqual(C.clip_segment((-4, 3), (4, 3), keep, [(-9, 2, 9, 4)]), [])                 # wholly inside a cut box
        self.assertEqual(C.clip_segment((-4, 7), (4, 7), keep, []), [])                              # wholly outside the keep box
        self.assertEqual(C.clip_segment((0, 0), (0.05, 0), None, []), [])                            # shorter than MIN_SEGMENT

    def test_a_line_outside_the_box_across_its_axis_is_moved_in_not_dropped(self):
        keep = (-1.0, -0.5, 1.0, 0.5)
        self.assertEqual(C._move_inside((-0.2, 0.6), (0.2, 0.6), keep), ((-0.2, 0.5), (0.2, 0.5)))
        self.assertEqual(C._move_inside((1.2, -0.2), (1.2, 0.2), keep), ((1.0, -0.2), (1.0, 0.2)))
        self.assertEqual(C._move_inside((-2, -2), (2, 2), keep), ((-2, -2), (2, 2)))               # a diagonal is only clipped

    def test_the_mark_search_moves_a_polygon_off_a_pad_and_gives_up_when_nothing_fits(self):
        tri = [(0.0, 0.0), (0.4, 0.0), (0.2, 0.3)]
        cuts = [(-0.5, -0.5, 0.5, 0.5)]
        got = C._fit_mark(tri, None, cuts)
        self.assertIsNotNone(got)
        self.assertTrue(C._mark_ok(got, None, cuts))
        self.assertIsNone(C._fit_mark(tri, (-0.1, -0.1, 0.1, 0.1), cuts))

    def test_floors_equal_the_gate_thresholds(self):
        from hwq import thresholds  # noqa: PLC0415
        f = thresholds.DEFAULT.floors
        self.assertEqual(C.SILK_CLEARANCE, f["min_silk_clearance"])
        self.assertEqual(C.MIN_TEXT_HEIGHT, f["min_text_height"])


class CleanedCopies(unittest.TestCase):
    def test_each_cleaned_type_has_no_reference_text_a_hidden_value_and_silk_clear_of_its_pads(self):
        seen = 0
        for nick, name in C.CLEANED_STOCK:
            text = stock(nick, name)
            if text is None:
                continue
            seen += 1
            out, rep = C.silk_clean(text)
            self.assertNotIn("${REFERENCE}", out, name)
            self.assertEqual(rep["hidden_value"], 1, name)
            value = next(out[a:b] for a, b in C._top_blocks(out) if out[a:b].startswith('(property "Value"'))
            self.assertIn("(hide yes)", value, name)
            blocks = C._top_blocks(out)
            pads = C._pad_boxes(out)
            for a, b in blocks:
                blk = out[a:b]
                if C._layer(blk) in C.SILK_LAYERS and blk.startswith("(fp_line"):
                    w = C._stroke(blk)
                    cuts = [C._grow(p, C.SILK_CLEARANCE + w / 2) for p in pads]
                    s0, e0 = C._nums(blk, "start"), C._nums(blk, "end")
                    self.assertEqual(C.clip_segment(tuple(s0), tuple(e0), None, cuts, min_len=0.0), [(tuple(s0), tuple(e0))], (name, blk))
        self.assertGreater(seen, 10)

    def test_the_polarity_and_pin_1_marks_of_the_ics_and_the_test_point_ring_are_kept(self):
        for name in ("SOT-23-5", "SOT-23-6", "SOT-353_SC-70-5", "SOT-666", "Texas_R-PDSO_G5_DCK-5".replace("PDSO_G5", "PDSO-G5")):
            nick = "Package_TO_SOT_SMD"
            text = stock(nick, name)
            if text is None:
                continue
            out, rep = C.silk_clean(text)
            self.assertEqual(rep["marks_dropped"], 0, name)
            self.assertIn("(fp_poly", out, name)
        out, rep = C.silk_clean(stock("TestPoint", "TestPoint_Pad_D1.5mm") or "")
        if rep:
            self.assertEqual(rep["marks_dropped"], 0)

    def test_the_led_copy_has_no_silk(self):
        text = stock("LED_SMD", "LED_WS2812B-2020_PLCC4_2.0x2.0mm")
        if text is None:
            self.skipTest("stock LED footprint not installed")
        with tempfile.TemporaryDirectory() as t:
            led = (C.write_library(t) / "LED_WS2812B-2020_PLCC4_2.0x2.0mm.kicad_mod").read_text(encoding="utf-8")
        self.assertEqual([b for b in C._top_blocks(led) if C._layer(led[b[0]:b[1]]) in C.SILK_LAYERS and not led[b[0]:b[1]].startswith("(property")], [])
        self.assertIn("LED_WS2812B-2020_PLCC4_2.0x2.0mm", C.NO_SILK)

    def test_the_text_is_unchanged_when_there_is_nothing_to_clean(self):
        once, _ = C.silk_clean(stock("Capacitor_SMD", "C_0603_1608Metric") or "(footprint)")
        twice, rep = C.silk_clean(once)
        self.assertEqual(once, twice)
        self.assertEqual(rep["removed_fab_text"] + rep["hidden_value"], 0)

    def test_the_library_holds_a_copy_of_every_cleaned_type_and_the_table_points_there(self):
        with tempfile.TemporaryDirectory() as t:
            pretty = C.write_library(t)
            names = {p.stem for p in pretty.glob("*.kicad_mod")}
            self.assertTrue({n for _, n in C.CLEANED_STOCK if stock(_, n) is not None} <= names)
            table = LT.fp_lib_table(["Capacitor_SMD", "CUSTOM", "Button_Switch_SMD", "Package_DFN_QFN"])
        self.assertIn('(name "Capacitor_SMD")(type "KiCad")(uri "${KIPRJMOD}/CUSTOM.pretty")', table)
        self.assertIn('(name "Button_Switch_SMD")(type "KiCad")(uri "${KIPRJMOD}/CUSTOM.pretty")', table)
        self.assertIn('(name "Package_DFN_QFN")(type "KiCad")(uri "${KICAD10_FOOTPRINT_DIR}/Package_DFN_QFN.pretty")', table)

    def test_every_stock_footprint_of_the_generated_netlist_is_cleaned_or_listed_as_unchanged(self):
        names = set(re.findall(r'\(footprint "([^":]+:[^"]+)"\)', NETLIST.read_text(encoding="utf-8")))
        self.assertGreater(len(names), 10)
        cleaned = {f"{n}:{m}" for n, m in C.CLEANED_STOCK}
        for spec in names:
            nick = spec.split(":")[0]
            if nick in C.CLEANED_NICKS:
                self.assertIn(spec, cleaned, "a library redirected to CUSTOM.pretty must hold every footprint the board uses from it")
            elif nick not in ("CUSTOM", "Fiducial") and spec not in NOT_CLEANED:
                self.fail("footprint %s has no cleaned copy and is not listed as unchanged" % spec)


@unittest.skipIf(pcbnew is None or shutil.which("kicad-cli") is None, "pcbnew or kicad-cli not available")
class StrictDrcOfEveryType(unittest.TestCase):
    """The strict rules of scripts/hwq on one footprint of each type, spaced apart: no silk, text, clearance or edge finding. The
    harness has no nets (no `unconnected_items`) and hides the references (the finishing pass places them)."""
    CUSTOM_TYPES = ("ESP32-C3-MINI-1", "R_1206_Kelvin", "USB_C_Receptacle_GCT_USB4085_edge", "X2QFN-12_RWB", "USON-10_DQA")
    IGNORED = {"ignored_checks", "courtyards_overlap"}                 # harness artefacts: minimal project file, a crowded grid

    @staticmethod
    def build(out, specs, poses=None, cleaned=True):
        out.mkdir(parents=True, exist_ok=True)
        if cleaned:
            C.write_library(out)
            P.derive_u9_footprint(str(out))
        P.CUSTOM_DIR = str(out)
        board = pcbnew.BOARD()
        board.SetCopperLayerCount(2)
        x, y, bx = 10.0, 70.0, 10.0
        for k, spec in enumerate(specs):
            if cleaned:
                fp = P.load_fp(spec)
            else:
                fp = P._IO.FootprintLoad(str(FP_ROOT / (spec.split(":")[0] + ".pretty")), spec.split(":")[1])
            fp.SetFPID(pcbnew.LIB_ID(*spec.split(":", 1)))
            fp.SetReference("X%d" % k)
            fp.Reference().SetVisible(False)
            if poses and spec in poses:
                px, py, rot = poses[spec]
                fp.SetOrientationDegrees(rot)
                fp.SetPosition(P.vec(px, py))
            elif "MINI" in spec or "USB_C" in spec:            # the big parts in a row of their own
                fp.SetPosition(P.vec(bx, 30.0))
                bx += 45.0
            else:
                fp.SetPosition(P.vec(x, y))
                x += 12.0
                if x > 120:
                    x, y = 10.0, y + 14.0
            board.Add(fp)
        edge = pcbnew.PCB_SHAPE(board)
        edge.SetShape(pcbnew.SHAPE_T_RECT)
        edge.SetStart(P.vec(0, 0))
        edge.SetEnd(P.vec(140, 120))
        edge.SetLayer(pcbnew.Edge_Cuts)
        board.Add(edge)
        pcbnew.SaveBoard(str(out / "busy_light.kicad_pcb"), board)
        nicks = sorted({str(f.GetFPID().GetLibNickname()) for f in board.GetFootprints()})
        LT.write_text(out / "fp-lib-table", LT.fp_lib_table(nicks) if cleaned else LT.fp_lib_table(nicks, custom=set()))
        (out / "busy_light.kicad_pro").write_text(json.dumps({"meta": {"filename": "busy_light.kicad_pro", "version": 3}}))
        return out / "busy_light.kicad_pcb"

    def findings(self, board):
        from hwq import drc_strict  # noqa: PLC0415
        _, report = drc_strict._run_cli(shutil.which("kicad-cli"), board, drc_strict.DEFAULT_DRU, None)
        return [(v["type"], v["description"][-60:], [i["description"][:50] for i in v["items"]]) for v in report["violations"]
                if v["type"] not in self.IGNORED]

    def test_cleaned_copies_have_no_finding_and_the_stock_footprints_have_many(self):
        stock_types = [f"{n}:{m}" for n, m in C.CLEANED_STOCK if stock(n, m) is not None]
        specs = stock_types + ["CUSTOM:" + n for n in self.CUSTOM_TYPES]
        with tempfile.TemporaryDirectory() as t:
            self.assertEqual(self.findings(self.build(Path(t) / "clean", specs)), [])
            before = self.findings(self.build(Path(t) / "stock", stock_types, cleaned=False))
        self.assertGreater(len(before), 20)                          # the negative control: the strict rules do see the stock silk
        self.assertTrue({"silk_overlap", "text_height"} <= {f[0] for f in before})

    def test_u9_and_the_leds_next_to_it_at_their_stored_positions_have_no_silk_finding(self):
        """Plan 5.1 item 8: U9 (its project copy clipped) and D15 to D18 at the positions of the golden record."""
        poses = json.loads(GOLDEN_FIXED.read_text(encoding="utf-8"))["footprints"]
        led = "LED_SMD:LED_WS2812B-2020_PLCC4_2.0x2.0mm"
        specs = ["CUSTOM:ESP32-C3-MINI-1"] + [led] * 4
        with tempfile.TemporaryDirectory() as t:
            out = Path(t) / "b"
            board = self.build(out, [specs[0]], poses={"CUSTOM:ESP32-C3-MINI-1": (poses["U9"]["x"], poses["U9"]["y"], poses["U9"]["rot"])})
            b = pcbnew.LoadBoard(str(board))
            for ref in ("D15", "D16", "D17", "D18"):
                fp = P.load_fp(led)
                fp.SetFPID(pcbnew.LIB_ID(*led.split(":", 1)))
                fp.SetReference(ref)
                fp.Reference().SetVisible(False)
                fp.SetOrientationDegrees(poses[ref]["rot"])
                fp.SetPosition(P.vec(poses[ref]["x"], poses[ref]["y"]))
                b.Add(fp)
            pcbnew.SaveBoard(str(board), b)
            LT.write_text(out / "fp-lib-table", LT.fp_lib_table(["CUSTOM", "LED_SMD"]))
            got = [f for f in self.findings(board) if f[0] in ("silk_overlap", "silk_over_copper", "text_height", "text_thickness")]
        self.assertEqual(got, [])


if __name__ == "__main__":
    unittest.main()
