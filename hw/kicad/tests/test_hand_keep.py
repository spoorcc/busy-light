# SPDX-License-Identifier: Apache-2.0
"""The guard of the hand flow: a clean-up pass must not turn a direct pad link into a detour (hand/keep_direct.py, RQ-13)."""
import sys
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "hand"))
sys.path.insert(0, str(HERE.parents[2] / "scripts"))

try:
    import pcbnew

    import keep_direct as K
    from test_hand_flow import new_board, smd, track, via
except ImportError:
    pcbnew = None


def board(path_points, other=()):
    """Three pads of net S (two 6 mm apart, a third far away, as RQ-13 reads nets of three pads or more)."""
    b = new_board()
    smd(b, "R1", 40, 40, [("1", 0, 0, "S")])
    smd(b, "R2", 46, 40, [("1", 0, 0, "S")])
    smd(b, "R3", 60, 40, [("1", 0, 0, "S")])
    for a, c in zip(path_points, path_points[1:]):
        track(b, *a, *c, "S", pcbnew.F_Cu)
    track(b, 46, 40, 60, 40, "S", pcbnew.F_Cu)
    for a, c, name in other:
        track(b, *a, *c, name, pcbnew.F_Cu)
    return b


DIRECT = [(40, 40), (46, 40)]
ROUND = [(40, 40), (40, 46), (46, 46), (46, 40)]


@unittest.skipIf(pcbnew is None, "pcbnew (KiCad Python) not available")
class KeepDirect(unittest.TestCase):
    def run_guard(self, before, after):
        with tempfile.TemporaryDirectory() as t:
            pcbnew.SaveBoard(t + "/a.kicad_pcb", before)
            pcbnew.SaveBoard(t + "/b.kicad_pcb", after)
            info = K.main(t + "/a.kicad_pcb", t + "/b.kicad_pcb", t + "/c.kicad_pcb")
            return info, K.detours(t + "/c.kicad_pcb")

    def test_a_net_that_gained_a_detour_gets_its_copper_back(self):
        info, left = self.run_guard(board(DIRECT), board(ROUND))
        self.assertEqual(info["restored"], ["S"])
        self.assertEqual(left, {})

    def test_vias_come_back_with_the_tracks(self):
        before = board(DIRECT)
        via(before, 46, 40, "S")
        info, _ = self.run_guard(before, board(ROUND))
        self.assertEqual(info["restored"], ["S"])
        self.assertEqual(info["vias"], 1)

    def test_a_net_without_a_new_detour_is_left_alone(self):
        info, left = self.run_guard(board(ROUND), board(ROUND))
        self.assertEqual(info["restored"], [])
        self.assertEqual(sum(left.values()), 1)

    def test_old_copper_that_leaves_a_pad_open_is_not_restored(self):
        before = board(DIRECT)
        for t in list(before.GetTracks()):
            if t.GetLength() > pcbnew.FromMM(10):      # the link to the third pad is missing before the pass
                before.Delete(t)
        info, _ = self.run_guard(before, board(ROUND))
        self.assertEqual((info["restored"], info["blocked"]), ([], ["S"]))

    def test_copper_of_another_net_in_the_way_keeps_the_new_route(self):
        blocker = [((43, 38), (43, 42), "OTHER")]
        info, left = self.run_guard(board(DIRECT), board(ROUND, blocker))
        self.assertEqual(info["restored"], [])
        self.assertEqual(info["blocked"], ["S"])
        self.assertEqual(sum(left.values()), 1)
