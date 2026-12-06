# SPDX-License-Identifier: Apache-2.0
"""Plan 08 section S item 3: every tool that reads a built board refuses a board of the other profile.

The profile of a board is in the busy_light_spike.placement.json next to it (pcb_rules.placement_profile); each tool compares it
with the P1_PROFILE of its own run and exits non-zero before it reads the board. The boards here are placeholders: the guard
must act before the file is opened. Container tests (the tools import pcbnew); the tests set the environment themselves."""
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
SRC = HERE.parent / "src"
sys.path.insert(0, str(SRC))

try:
    import pcbnew  # noqa: F401
except ImportError:  # venv python without KiCad
    pcbnew = None

# (tool file, argument list built from the board, the drc and the output path)
TOOLS = (
    ("pcb_ring.py", lambda b, d, o: [b, o]),
    ("pcb_fix.py", lambda b, d, o: [b, d, o]),
    ("pcb_fix.py", lambda b, d, o: ["auto", str(Path(b).parent)]),
    ("pcb_fix.py", lambda b, d, o: ["ripup", b, d, o]),
    ("pcb_stitch.py", lambda b, d, o: [b, d, o]),
    ("pcb_finish.py", lambda b, d, o: [b]),
    ("pcb_layout_check.py", lambda b, d, o: [b]),
    ("pcb_power_check.py", lambda b, d, o: [b]),
)


def run_tool(tool, make_args, board_profile, run_profile):
    with tempfile.TemporaryDirectory() as t:
        board = Path(t) / "final.kicad_pcb"
        board.write_text("(kicad_pcb)\n", encoding="utf-8")
        (Path(t) / "busy_light_spike.placement.json").write_text(json.dumps({"profile": board_profile}), encoding="utf-8")
        env = {k: v for k, v in os.environ.items() if k != "P1_PROFILE"}
        if run_profile != "r58r8":               # r58r8 is the default since plan 11 S6: left unset, so the default is tested
            env["P1_PROFILE"] = run_profile
        args = make_args(str(board), str(Path(t) / "drc.json"), str(Path(t) / "out.kicad_pcb"))
        return subprocess.run([sys.executable, str(SRC / tool)] + args, env=env, capture_output=True, text=True, check=False)


@unittest.skipIf(pcbnew is None, "pcbnew (KiCad Python) not available")
class Guards(unittest.TestCase):
    def test_a_board_of_the_old_46_mm_profile_is_refused_by_every_tool(self):
        for tool, make_args in TOOLS:
            for board_profile, run_profile in (("r46", "r58"),):          # a board of the 46 mm profile of before S6b is refused
                res = run_tool(tool, make_args, board_profile, run_profile)
                label = "%s board %s run %s" % (tool, board_profile, run_profile)
                self.assertNotEqual(res.returncode, 0, label)
                self.assertIn("profile mismatch", res.stderr, label)
                self.assertIn(board_profile, res.stderr, label)
                self.assertIn(run_profile, res.stderr, label)

    def test_an_r58_board_is_refused_under_r58r8_and_the_reverse(self):
        """Plan 11 S1: the two profiles share geometry constants today, so only the name keeps their boards apart."""
        for tool, make_args in TOOLS:
            for board_profile, run_profile in (("r58", "r58r8"), ("r58r8", "r58")):
                res = run_tool(tool, make_args, board_profile, run_profile)
                label = "%s board %s run %s" % (tool, board_profile, run_profile)
                self.assertNotEqual(res.returncode, 0, label)
                self.assertIn("profile mismatch", res.stderr, label)
                self.assertIn(board_profile, res.stderr, label)
                self.assertIn(run_profile, res.stderr, label)

    def test_a_board_of_the_same_profile_gets_past_the_guard(self):
        """The placeholder board is not a board, so every tool stops later: with another message, not the profile one."""
        for tool, make_args in TOOLS:
            for profile in ("r58", "r58r8"):
                res = run_tool(tool, make_args, profile, profile)
                self.assertNotIn("profile mismatch", res.stderr, "%s %s" % (tool, profile))

    def test_a_board_without_the_key_is_r46(self):
        with tempfile.TemporaryDirectory() as t:
            board = Path(t) / "final.kicad_pcb"
            board.write_text("(kicad_pcb)\n", encoding="utf-8")
            env = dict(os.environ, P1_PROFILE="r58")
            res = subprocess.run([sys.executable, str(SRC / "pcb_layout_check.py"), str(board)], env=env,
                                 capture_output=True, text=True, check=False)
        self.assertNotEqual(res.returncode, 0)
        self.assertIn("profile mismatch", res.stderr)
        self.assertIn("r46", res.stderr)


if __name__ == "__main__":
    unittest.main()
