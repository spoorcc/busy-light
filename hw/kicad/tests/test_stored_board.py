# SPDX-License-Identifier: Apache-2.0
"""Requirement checks on the stored board `hw/kicad/board/` (plan 08 section 5; HW-008, HW-016, HW-017; TC-216, TC-217 board part).

These read the committed board file, the round 58.5 mm board of plan 08 section S since S6a. The strict gate (DRC and ERC) runs in `scripts/ci_hw.sh` and `scripts/fab.sh`, the fab
check and the power check in `scripts/fab.sh` (the power check since 2026-11-19); this file holds the checks that no gate
makes (sides, the spare footprints at the output of U7, the damping link nets, the panel tab clearance) and runs the power
check too, so the spike test suite fails on a thin supply path. Skipped without pcbnew or without the board."""
import json
import math
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
BOARD = HERE.parent / "board" / "lumnal.kicad_pcb"
sys.path.insert(0, str(HERE.parent / "gen"))

try:
    import pcbnew
except ImportError:      # pragma: no cover
    pcbnew = None


@unittest.skipIf(pcbnew is None or not BOARD.exists(), "pcbnew or the stored board missing")
class StoredBoard(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.board = pcbnew.LoadBoard(str(BOARD))
        cls.fps = {f.GetReference(): f for f in cls.board.GetFootprints()}
        cls.info = json.loads(BOARD.with_suffix(".placement.json").read_text(encoding="utf-8"))

    def pad(self, ref, num):
        p = [q for q in self.fps[ref].Pads() if q.GetNumber() == num][0]
        return pcbnew.ToMM(p.GetPosition().x), pcbnew.ToMM(p.GetPosition().y)

    def test_built_with_no_overlap(self):
        """The placement record of the stored board: no part overlap (the hand flow, plan 22 S5, writes no `p1` key)."""
        self.assertEqual(self.info["overlap_mm2"], 0.0)

    def test_the_stored_board_record(self):
        """Plan 11 S6 and plan 22 S5: 58.5 mm, 36 LEDs, no tab and no slot (ADR-0027, ADR-0028). 133 parts since the design
        review (HW-019): U10 and C59 are gone (ADR-0036), C60, R29, TP13 and TP14 are new."""
        self.assertEqual((self.info["r_pcb"], self.info["n_led"], self.info["tab_r"]), (29.25, 36, None))
        parts = [r for r in self.fps if not r.startswith("FID")]
        self.assertEqual(len(parts), 133)                          # the finisher adds the fiducials FID1 and up
        radii = {round(pcbnew.ToMM(d.GetRadius()), 3) for d in self.board.GetDrawings()
                 if d.GetLayer() == pcbnew.Edge_Cuts and d.GetShape() == pcbnew.SHAPE_T_ARC}
        self.assertIn(29.25, radii)

    def test_every_key_part_has_its_name_on_the_silkscreen(self):
        """HW-008: `pcb_finish.py` hides a name that has no room; the names of the key parts may not go that way."""
        import pcb_finish  # noqa: PLC0415
        silk = {r for r, f in self.fps.items()
                if f.Reference().IsVisible() and f.Reference().GetLayer() in (pcbnew.F_SilkS, pcbnew.B_SilkS)}
        self.assertEqual(sorted({r for r in pcb_finish.KEY_REFS if r in self.fps} - silk), [])

    def test_every_assembled_part_is_on_top(self):
        """HW-008 (owner answer 6): one-sided assembly. On the bottom: test points, the not-fitted spares, fiducials."""
        bottom_ok = ("TP", "FID")
        dnp_bottom = ("C4", "C32")      # HW-016 spares, do-not-populate (RV-016 row 41: no other DNP part may sit on B)
        bad = [r for r, f in self.fps.items() if f.IsFlipped() and not r.startswith(bottom_ok) and r not in dnp_bottom]
        self.assertEqual(bad, [])
        self.assertTrue(all(self.fps[r].IsDNP() for r in dnp_bottom))

    def test_hw016_spares_at_the_output_of_the_load_switch(self):
        """HW-016 acceptance: two 1206 footprints on +5V and GND, do-not-populate and out of the BOM, every pad centre within
        [10] mm of the output pad of U7. Batch p1b3 (the first stored board) failed this with C4 at 24.8 mm."""
        import part_pins
        out = self.pad("U7", part_pins.U7_OUT)
        for ref in ("C4", "C32"):
            f = self.fps[ref]
            self.assertEqual(str(f.GetFPID().GetLibItemName()), "C_1206_3216Metric", ref)
            self.assertEqual({p.GetNumber(): p.GetNetname() for p in f.Pads()}, {"1": "+5V", "2": "GND"}, ref)
            self.assertTrue(f.IsDNP() and f.IsExcludedFromBOM(), ref)
            for num in ("1", "2"):
                self.assertLessEqual(math.dist(self.pad(ref, num), out), 10.0, (ref, num))

    def test_hw017_link_between_vbus_and_vbus_ic(self):
        f = self.fps["R22"]
        # plan 11 C5: R22 is the four-pad Kelvin footprint; pads 3 and 4 are the sense pads (test points TP11, TP12)
        self.assertEqual({p.GetNumber(): p.GetNetname() for p in f.Pads()},
                         {"1": "VBUS", "2": "VBUS_IC", "3": "/VBUS_KS", "4": "/VBUS_IC_KS"})
        self.assertEqual(str(f.GetFPID().GetLibItemName()), "R_1206_Kelvin")
        self.assertFalse(f.IsFlipped())

    def test_supply_drops_and_full_width_paths(self):
        """pcb_power_check on the stored board: every supply case within the analyst's 50 mV and without a thin track in its
        current path (batch p1b7: a board whose +5V current ran through 0.15 mm track passed every other check)."""
        res = subprocess.run([sys.executable, str(HERE.parent / "gen" / "pcb_power_check.py"), str(BOARD)],
                             capture_output=True, text=True, check=True)
        nets = json.loads(res.stdout[res.stdout.index("{"):])["nets"]
        for net, v in nets.items():
            self.assertTrue(v["within_50mv"], (net, v["drop_mv"]))
            # a ring case (key "<net>:<ref>") has no full-width path: the plane carries the current (plan 08 S2 item 4)
            self.assertIs(v["full_width_path"], None if ":" in net else True, net)
        ip = json.loads(res.stdout[res.stdout.index("{"):])["input_path"]
        self.assertIs(ip["within_budget"], True, ip)              # HW-017: J1 to U7 <= 100 mV at 1.5 A, R22 at 10 mohm

    def test_panel_tabs_keep_3_mm_from_every_capacitor(self):
        """Plan 08 section 4.5: scripts/panel_tabs.py with the tab azimuths (the order script default) passes."""
        import pcb_rules
        az = ",".join("%g" % a for a in pcb_rules.TAB_AZIMUTHS)
        with tempfile.TemporaryDirectory() as t:
            res = subprocess.run([sys.executable, str(ROOT / "scripts" / "panel_tabs.py"), str(BOARD), t + "/tabs.kicad_pcb",
                                  "--azimuths", az, "--min-cap-mm", str(pcb_rules.TAB_CAP_MM), "--check-only"],
                                 capture_output=True, text=True, check=False)
        doc = json.loads(res.stdout[res.stdout.index("{"):])
        self.assertEqual((res.returncode, doc["failures"]), (0, []))

    def test_housing_size_within_mech001(self):
        """MECH-001 (amended 2026-11-22 to 60 mm, 2026-11-27 to 65 mm, 2026-11-28 to 66 mm; RV-016 row 22: the 59.24 mm was not reported against the limit)."""
        import mech_outline
        self.assertLessEqual(self.info["largest_dim_mm"], mech_outline.m("MAX_DIM_MECH001"))
        self.assertEqual(mech_outline.m("MAX_DIM_MECH001"), 66.0)

    def test_known_u9_courtyard_overlaps_only(self):
        """The strict DRC tolerates 14 courtyard overlaps with U9 (DEV-004) and checks only that U9 takes part. The library
        courtyard of U9 (a T shape, owner decision 2026-11-28) meets exactly the four LEDs D15 to D18 on the board, the set that
        `led_cells.u9_courtyard_pairs` predicts from the geometry alone; a movable part in the courtyard must fail (RV-016 row 20)."""
        import kicad_strict
        import led_cells
        with tempfile.TemporaryDirectory() as t:
            out = Path(t) / "drc.json"
            kicad_strict.run_cli("drc", BOARD, out)
            report = json.loads(out.read_text(encoding="utf-8"))
        pairs = [kicad_strict.item_refs(v) for v in report.get("violations", []) if v["type"] == "courtyards_overlap"]
        self.assertTrue(all("U9" in p and len(p) == 2 for p in pairs), pairs)
        expected = {led for led, _ in led_cells.u9_courtyard_pairs()}
        self.assertEqual(expected, {"D15", "D16", "D17", "D18"})
        self.assertEqual(sorted(r for p in pairs for r in p - {"U9"}), sorted(expected))

    def test_placement_rules_met(self):
        """Plan 08 section 4.3 placement gate: every ADR-0016 proximity rule and every input-path rule of section 4.2 met
        (pcb_layout_check.py). The board before S6a missed nine rules (RV-016 rows 11 and 12); the rule set follows the parts
        on the board (U16: plan 22 S5 board)."""
        import pcb_layout_check
        missed = [r for r in pcb_layout_check.measure(self.board, pcb_layout_check.rules_for(self.board)) if r["met"] is not True]
        self.assertGreaterEqual(len(pcb_layout_check.rules_for(self.board)), 20)
        self.assertEqual(missed, [])

    def test_board_carries_identification_text_and_fiducials(self):
        """Plan 08 R4 (i), RV-019 pass 2 finding 8 (RV-016 row 18): the board identification on B.SilkS and at least three
        fiducials. Plan 21 S2 (HW-024): exactly one text "lumnal ${HW_REV}", mirrored, 1.0 mm high."""
        ident = [d for d in self.board.GetDrawings() if d.GetClass() == "PCB_TEXT" and d.GetText() == "lumnal ${HW_REV}"]
        self.assertEqual(len(ident), 1)
        self.assertEqual(ident[0].GetLayer(), pcbnew.B_SilkS)
        self.assertTrue(ident[0].IsMirrored())
        self.assertAlmostEqual(pcbnew.ToMM(ident[0].GetTextHeight()), 1.0)
        fids = sorted(r for r in self.fps if r.startswith("FID"))
        self.assertGreaterEqual(len(fids), 3, fids)

    def test_title_blocks_and_project_variable_carry_no_revision(self):
        """Plan 21 S2 (HW-024 (3)): both title blocks name the revision ${HW_REV}; the project defines it as unreleased."""
        tb = self.board.GetTitleBlock()
        self.assertEqual((tb.GetTitle(), tb.GetRevision(), tb.GetDate()), ("lumnal", "${HW_REV}", ""))
        sch = BOARD.with_suffix(".kicad_sch").read_text(encoding="utf-8")
        self.assertIn('(title "lumnal")', sch)
        self.assertIn('(rev "${HW_REV}")', sch)
        self.assertNotIn("spike", sch[: sch.index("(lib_symbols")])
        pro = json.loads(BOARD.with_suffix(".kicad_pro").read_text(encoding="utf-8"))
        self.assertEqual(pro["text_variables"].get("HW_REV"), "unreleased")

    def test_every_project_symbol_library_exists(self):
        """Plan 21 S2: every ${KIPRJMOD} library of the stored sym-lib-table is a file in the board folder."""
        table = (BOARD.parent / "sym-lib-table").read_text(encoding="utf-8")
        uris = re.findall(r'\(uri "\$\{KIPRJMOD\}/([^"]+)"\)', table)
        self.assertTrue(uris)
        for u in uris:
            self.assertTrue((BOARD.parent / u).is_file(), u)

    def test_main_path_is_0_6_mm_wide(self):
        """Plan 08 step 9 and TC-217: the J1-R22-U7 main path has a copper path of tracks at least 0.6 mm wide
        (pcb_rules.STORED_NET_WIDTH, the table of the stored board: plan 22 S3 item 6 raised NET_WIDTH to 0.65 mm, the stored board follows in S5) on
        both nets (the board before S6a had 0.45 mm segments on VBUS and VBUS_IC, RV-016 row 13)."""
        import pcb_power_check as P
        import pcb_rules
        ras = P.Raster(self.board)
        layers = [self.board.GetLayerName(lid) for lid in self.board.GetEnabledLayers().CuStack()]
        thin = []
        for net in ("VBUS", "VBUS_IC"):
            src, dst = P.CASES[net][0], P.CASES[net][1]
            r = P.effective_resistance(self.board, ras, net, src, dst, layers, pcb_rules.STORED_NET_WIDTH[net] - 0.001)
            if r is None or r == float("inf"):
                thin.append(net)
        self.assertEqual(thin, [])



class StoredBoardText(unittest.TestCase):
    """Text checks of the stored board; no pcbnew needed."""

    def test_no_producer_group_is_stored(self):
        # plan 22 S1 item 4: prod_tags.py groups live in work folders only; run_finish.sh strips them
        self.assertNotIn('(group "prod:', BOARD.read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
