# SPDX-License-Identifier: Apache-2.0
"""scripts/fab_p1.sh gates (plan 08 sections 4.3 and 4.6; HW-008, HW-010).

The script needs KiCad and KiKit; it runs end to end in the fab-release workflow. These checks
read its text: the no-via-in-pad flag of owner answer 9 and the power-check gate (batch p1b7,
2026-11-19: a board whose supply current ran through 0.15 mm track passed every gate of the
order script)."""

import json
import os
import subprocess
import tempfile
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[1] / "fab_p1.sh"


class FabP1Gates(unittest.TestCase):
    text: str

    @classmethod
    def setUpClass(cls) -> None:
        cls.text = SCRIPT.read_text(encoding="utf-8")

    def test_fab_check_forbids_vias_in_smd_pads(self) -> None:
        lines = self.text.splitlines()
        calls = [ln for ln in lines if ln.lstrip().startswith('python3 "$FABCHECK"')]
        self.assertEqual(len(calls), 1)
        self.assertIn("--no-via-in-pad", calls[0])

    def test_power_check_is_a_gate(self) -> None:
        self.assertIn('python3 "$POWER" "$board_rel" "$out/power_check.json"', self.text)
        self.assertIn('failed+=("power check")', self.text)
        self.assertIn('v.get("full_width_path") is False', self.text)
        self.assertIn("within_50mv", self.text)
        # HW-017 J1-to-U7 budget (owner, 2026-11-22)
        self.assertIn('if not ip["within_budget"]:', self.text)

    def test_placement_rules_are_a_gate(self) -> None:
        """RV-016 rows 11 and 12: board-p1 missed 9 placement rules and the order script passed."""
        self.assertIn('python3 "$LAYOUT" "$board_rel"', self.text)
        self.assertIn("pcb_layout_check.py", self.text)
        # plan 11 S3: the labels come from scripts/layout_gate.py (JSON in, labels out), so that
        # a copper failure is "copper checks" and a missed rule stays "placement rules"
        self.assertIn('python3 -I "$LAYOUT_GATE" < "$out/layout_rules.json"', self.text)
        self.assertIn('failed+=("$label")', self.text)
        self.assertNotIn('failed+=("placement rules")', self.text)

    def test_a_layout_failure_without_a_label_still_fails_the_package(self) -> None:
        """exit 1 of the checker and an empty label list (unreadable JSON) must not pass."""
        self.assertIn('((n_labels > 0)) || failed+=("layout check")', self.text)

    def test_fab_check_gets_the_owner_waivers(self) -> None:
        """RV-016 row 1: a must-place part passes only with an owner waiver; the file ships in the
        package and the manifest."""
        self.assertIn('--owner-waiver-file "$(rel "$OWNER_WAIVERS")"', self.text)
        self.assertIn('cp "$OWNER_WAIVERS" "$out/fab_owner_waivers.txt"', self.text)
        self.assertIn('--input "owner_waivers=', self.text)
        waivers = SCRIPT.parent / "fab_owner_waivers.txt"
        lines = waivers.read_text(encoding="utf-8").splitlines()
        given = [ln for ln in lines if ln.split("#")[0].strip()]
        self.assertEqual(given, [], "only the owner adds a waiver")

    def test_the_warnings_file_is_never_empty(self) -> None:
        # GitHub refuses an empty release asset (HTTP 400, publish job of fab-release run
        # 46269338258 on main, 2026-11-29): the file says so when KiKit warned of nothing.
        pattern = r'\[\[ -s "\$out/kikit_fab_warnings\.txt" \]\] \|\| echo '
        self.assertRegex(self.text, pattern)

    def test_the_profile_of_the_board_is_read_and_compared_with_p1_profile(self) -> None:
        """Plan 08 section S: a board of another profile than P1_PROFILE is refused first."""
        self.assertIn('pcb_rules.py" profile "$board"', self.text)
        self.assertIn('"${P1_PROFILE:-r58r8}"', self.text)
        self.assertIn("profile mismatch", self.text)
        # the check comes before the schematic is looked up: a wrong profile stops the script first
        self.assertLess(self.text.index("profile mismatch"), self.text.index('[[ -f "$sch" ]]'))

    def _run_on_placeholder(
        self, board_profile: str | None, run_profile: str | None
    ) -> tuple[int, str]:
        with tempfile.TemporaryDirectory() as t:
            board = Path(t) / "b.kicad_pcb"
            board.write_text("(kicad_pcb)\n", encoding="utf-8")
            if board_profile is not None:
                (Path(t) / "busy_light_spike.placement.json").write_text(
                    json.dumps({"profile": board_profile}), encoding="utf-8"
                )
            env = {k: v for k, v in os.environ.items() if k != "P1_PROFILE"}
            if run_profile is not None:
                env["P1_PROFILE"] = run_profile
            res = subprocess.run(
                ["bash", str(SCRIPT), str(board), str(Path(t) / "out")],
                capture_output=True,
                text=True,
                env=env,
                check=False,
            )
            return res.returncode, res.stderr

    def test_a_board_of_the_other_profile_stops_the_script_with_exit_2(self) -> None:
        for board_profile, run_profile in (
            ("r46", None),
            ("r58", None),
            ("r58r8", "r99"),
            (None, None),
        ):
            rc, err = self._run_on_placeholder(board_profile, run_profile)
            self.assertEqual(rc, 2, (board_profile, run_profile, err))
            self.assertIn("profile mismatch", err)

    def test_a_board_of_the_same_profile_gets_past_the_profile_check(self) -> None:
        for board_profile, run_profile in (("r58r8", None), ("r58r8", "r58r8"), ("r58", "r58")):
            rc, err = self._run_on_placeholder(board_profile, run_profile)
            self.assertNotIn("profile mismatch", err, (board_profile, run_profile))
            self.assertIn("schematic not found", err)


if __name__ == "__main__":
    unittest.main()
