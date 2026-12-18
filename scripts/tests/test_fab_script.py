# SPDX-License-Identifier: Apache-2.0
"""scripts/fab.sh gates (plan 08 sections 4.3 and 4.6; HW-008, HW-010).

The script needs KiCad and KiKit; it runs end to end in the fab-release workflow. These checks
read its text: the no-via-in-pad flag of owner answer 9 and the power-check gate (batch p1b7,
2026-11-19: a board whose supply current ran through 0.15 mm track passed every gate of the
order script)."""

import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[1] / "fab.sh"


class FabGates(unittest.TestCase):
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
        """RV-016 rows 11 and 12: the first stored board missed 9 rules; the order script passed."""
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
        waivers = SCRIPT.parents[1] / "sourcing" / "waivers" / "fab_owner_waivers.txt"
        lines = waivers.read_text(encoding="utf-8").splitlines()
        given = [ln for ln in lines if ln.split("#")[0].strip()]
        self.assertEqual(given, [], "only the owner adds a waiver")

    def test_the_warnings_file_is_never_empty(self) -> None:
        # GitHub refuses an empty release asset (HTTP 400, publish job of fab-release run
        # 46269338258 on main, 2026-11-29): the file says so when KiKit warned of nothing.
        pattern = r'\[\[ -s "\$out/kikit_fab_warnings\.txt" \]\] \|\| echo '
        self.assertRegex(self.text, pattern)


class FabIdentity(unittest.TestCase):
    """Plan 21 S3 (HW-024 (2), TC-221): the revision is stamped into a work copy before the out dir
    exists."""

    text: str

    @classmethod
    def setUpClass(cls) -> None:
        cls.text = SCRIPT.read_text(encoding="utf-8")

    def pos(self, needle: str) -> int:
        self.assertIn(needle, self.text)
        return self.text.index(needle)

    def test_usage_takes_an_optional_release_tag(self) -> None:
        self.assertIn('if [[ "${1:-}" == "--release-tag" ]]; then', self.text)
        self.assertIn('release_tag="${FAB_RELEASE_TAG:-}"', self.text)

    def test_tool_check_revision_and_stamp_come_before_the_out_dir(self) -> None:
        mkdir = self.pos('mkdir -p "$2"')
        for step in ("for tool in kicad-cli python3 git", 'work="$(mktemp -d)"',
                     "fab_identity.py revision", "fab_identity.py stamp"):  # fmt: skip
            self.assertLess(self.pos(step), mkdir, step)
        self.assertIn('|| die "the board could not be stamped', self.text)
        self.assertIn('|| die "the revision could not be read', self.text)

    def test_the_gates_read_the_stored_board_and_the_panel_the_stamped_one(self) -> None:
        self.assertIn('python3 "$POWER" "$board_rel"', self.text)
        self.assertIn('python3 "$LAYOUT" "$board_rel"', self.text)
        self.assertIn('drc "$board_rel" "stitched-${layers}l" --out "$out/drc.json"', self.text)
        self.assertIn(
            'drc "$stamped" "stitched-${layers}l" --out "$out/drc_stamped.json"', self.text
        )
        self.assertIn('layers="$(python3 -I scripts/hwq/boardlayers.py "$board_rel")"', self.text)
        self.assertNotIn("stitched-4l", self.text)
        self.assertIn('python3 scripts/panel_tabs.py "$stamped"', self.text)
        self.assertIn('cp "${stamped%.kicad_pcb}.$ext" "$work/tabbed/"', self.text)
        self.assertIn('cp "$stamped" "$out/stamped_$stem.kicad_pcb"', self.text)

    def test_parity_and_panel_checks_fail_or_block_the_package(self) -> None:
        self.assertIn("fab_identity.py drc-parity", self.text)
        self.assertIn('failed+=("stamped DRC")', self.text)
        self.assertIn('blocked+=("stamped DRC")', self.text)
        self.assertIn("fab_identity.py check-panel", self.text)
        self.assertIn('failed+=("panel identity")', self.text)

    def test_the_package_holds_a_top_and_a_bottom_assembly_drawing(self) -> None:
        """Plan 22 S3 item 7 (D63): top and bottom drawings; each failure blocks."""
        self.assertIn("--layers F.Fab,F.SilkS,Edge.Cuts", self.text)
        self.assertIn("--layers B.Fab,B.SilkS,Edge.Cuts", self.text)
        self.assertIn('-o "$out/assembly.pdf"', self.text)
        self.assertIn('-o "$out/assembly-bottom.pdf"', self.text)
        self.assertIn('blocked+=("assembly PDF")', self.text)
        self.assertIn('blocked+=("assembly PDF bottom")', self.text)

    def test_no_kicad_cli_call_gets_a_variable(self) -> None:
        self.assertNotIn("--define-var", self.text)
        self.assertNotIn(" -D ", self.text)

    def test_every_failed_or_blocked_step_makes_the_package_not_orderable(self) -> None:
        self.assertIn(
            'for step in "${failed[@]}"; do reasons+=("gate failed: $step"); done', self.text
        )
        self.assertIn(
            'for step in "${blocked[@]}"; do reasons+=("not made: $step"); done', self.text
        )
        self.assertLess(
            self.pos("fab_package.py not-for-order"), self.pos("fab_package.py manifest")
        )
        self.assertIn('--revision "$work/revision.json" --orderable "$orderable"', self.text)


if __name__ == "__main__":
    unittest.main()
