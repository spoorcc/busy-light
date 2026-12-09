# SPDX-License-Identifier: Apache-2.0
"""Plan 22 S3 item 11 (C3): the parts the housing fixes (J1, U9, SW1, D1 to D36), the outline and the tab cut-outs of any board
equal the golden record `tests/data/golden-22-s0-fixed.json` to 0.01 mm. Part heights are not checked: a KiCad footprint has
no height field and the housing has no height table (listed as not covered in the S3 report).

Command line: python3 tests/test_fixed_parts.py <board.kicad_pcb>   prints the differences, exit 1 when there are any."""
import copy
import json
import sys
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "gen"))
import golden_fixtures as GF  # noqa: E402

GOLDEN = json.loads((HERE / "data" / "golden-22-s0-fixed.json").read_text(encoding="utf-8"))
STORED = HERE.parent / "board" / "busy_light.kicad_pcb"


def check(board: Path) -> list[str]:
    return GF.diff_fixed(GF.fixed(board.read_text(encoding="utf-8")), GOLDEN)


class GoldenRecord(unittest.TestCase):
    def test_the_record_holds_the_fixed_parts_and_three_arcs(self):
        self.assertEqual(sorted(GOLDEN["footprints"]), sorted(GF.FIXED_REFS))
        self.assertEqual(len(GOLDEN["edge_cuts"]), 3)

    def test_the_stored_board_equals_the_record(self):
        self.assertEqual(check(STORED), [])

    def test_a_generated_board_equals_the_record(self):
        import board_build  # noqa: PLC0415  (builds one board per session)
        self.assertEqual(check(board_build.build() / "busy_light.kicad_pcb"), [])


class NegativeCases(unittest.TestCase):
    """The comparison must fail on each kind of change."""

    def changed(self, edit):
        rec = copy.deepcopy(GOLDEN)
        edit(rec)
        return GF.diff_fixed(rec, GOLDEN)

    def test_a_move_beyond_the_tolerance_is_found_and_one_inside_it_is_not(self):
        self.assertEqual(self.changed(lambda r: r["footprints"]["J1"].update(x=r["footprints"]["J1"]["x"] + 0.02)),
                         ["J1: x %s instead of %s" % (GOLDEN["footprints"]["J1"]["x"] + 0.02, GOLDEN["footprints"]["J1"]["x"])])
        self.assertEqual(self.changed(lambda r: r["footprints"]["J1"].update(x=r["footprints"]["J1"]["x"] + 0.005)), [])

    def test_a_rotation_a_side_a_missing_part_and_an_extra_part_are_found(self):
        self.assertTrue(self.changed(lambda r: r["footprints"]["U9"].update(rot=r["footprints"]["U9"]["rot"] + 90)))
        self.assertTrue(self.changed(lambda r: r["footprints"]["SW1"].update(side="B")))
        self.assertTrue(self.changed(lambda r: r["footprints"].pop("D7")))
        self.assertTrue(self.changed(lambda r: r["footprints"].update(D99=dict(r["footprints"]["D1"]))))

    def test_the_rotation_is_compared_modulo_360(self):
        self.assertEqual(self.changed(lambda r: r["footprints"]["D1"].update(rot=r["footprints"]["D1"]["rot"] + 360.0)), [])

    def test_an_outline_change_is_found(self):
        self.assertTrue(self.changed(lambda r: r["edge_cuts"][0]["mid"].__setitem__(0, r["edge_cuts"][0]["mid"][0] + 0.05)))
        self.assertTrue(self.changed(lambda r: r["edge_cuts"].pop()))
        self.assertTrue(self.changed(lambda r: r["edge_cuts"][1].update(kind="gr_line")))


if __name__ == "__main__":
    if len(sys.argv) == 2 and sys.argv[1].endswith(".kicad_pcb"):
        diffs = check(Path(sys.argv[1]))
        print("\n".join(diffs) if diffs else "fixed parts: equal to the golden record")
        sys.exit(1 if diffs else 0)
    unittest.main()
