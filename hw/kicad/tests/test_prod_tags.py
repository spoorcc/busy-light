# SPDX-License-Identifier: Apache-2.0
"""prod_tags.py (plan 22 S1 item 4): new tracks grouped per producer; strip removes the groups only.

Needs pcbnew (the KiCad image); skipped visibly without it.
"""

import sys
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "gen"))
try:
    import pcbnew
except ImportError:  # pragma: no cover
    pcbnew = None
import prod_tags  # noqa: E402


def _track(board, x0, x1):
    t = pcbnew.PCB_TRACK(board)
    t.SetStart(pcbnew.VECTOR2I(pcbnew.FromMM(x0), 0))
    t.SetEnd(pcbnew.VECTOR2I(pcbnew.FromMM(x1), 0))
    t.SetWidth(pcbnew.FromMM(0.2))
    t.SetLayer(pcbnew.F_Cu)
    board.Add(t)
    return t


@unittest.skipIf(pcbnew is None, "pcbnew (KiCad Python) not available")
class ProdTagsTests(unittest.TestCase):
    def test_tag_new_tracks_then_strip(self):
        with tempfile.TemporaryDirectory() as tmp:
            before, after = str(Path(tmp) / "a.kicad_pcb"), str(Path(tmp) / "b.kicad_pcb")
            b = pcbnew.BOARD()
            _track(b, 0, 1)
            pcbnew.SaveBoard(before, b)
            _track(b, 2, 3)
            _track(b, 4, 5)
            pcbnew.SaveBoard(after, b)
            self.assertEqual(prod_tags.main(["tag", before, after, "stitch"]), 0)
            text = Path(after).read_text(encoding="utf-8")
            self.assertIn('(group "prod:stitch"', text)
            board = pcbnew.LoadBoard(after)
            groups = [g for g in board.Groups() if g.GetName() == "prod:stitch"]
            self.assertEqual(len(groups), 1)
            self.assertEqual(len(list(groups[0].GetItems())), 2)
            self.assertEqual(prod_tags.main(["strip", after]), 0)
            board = pcbnew.LoadBoard(after)
            self.assertEqual([g.GetName() for g in board.Groups()], [])
            self.assertEqual(len(board.GetTracks()), 3)

    def test_already_grouped_tracks_are_not_moved_and_bad_usage_exits_2(self):
        b = pcbnew.BOARD()
        _track(b, 0, 1)
        self.assertEqual(prod_tags.tag(b, set(), "ring"), 1)
        self.assertEqual(prod_tags.tag(b, set(), "fix"), 0)
        self.assertEqual(prod_tags.main(["tag", "a", "b", "unknown"]), 2)



class WiringTests(unittest.TestCase):
    """run_pcb.sh tags after each producer; run_finish.sh strips before the stored files are made."""

    def test_run_pcb_tags_each_producer(self):
        text = (HERE.parent / "gen" / "run_pcb.sh").read_text(encoding="utf-8")
        for producer in ("ring", "usb", "router", "stitch", "fix"):
            self.assertRegex(text, rf'prod_tags\.py" tag "[^"]+" "[^"]+" {producer}\b', producer)

    def test_run_finish_strips_before_finishing(self):
        text = (HERE.parent / "gen" / "run_finish.sh").read_text(encoding="utf-8")
        self.assertLess(text.index('prod_tags.py" strip "$B"'), text.index('cp "$B" "$W/unfinished.kicad_pcb"'))


if __name__ == "__main__":
    unittest.main()
