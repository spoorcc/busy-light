# SPDX-License-Identifier: Apache-2.0
"""scripts/ci_hw.sh checks on the stored board (plan 08 section 5 step 8; HW-008, HW-010).

The script needs KiCad; the CI job `hardware` runs it on every push and pull request. These
checks read its text. Plan 08 says ci_hw.sh runs pcb_fabcheck with --no-via-in-pad on the
stored board (owner answer 9; now hw/kicad/board); on 2026-11-20, when that board was first
stored, it ran only the strict ERC and DRC. The power check (full-width path rule of
2026-11-19) ran only in the order script and in tests/test_stored_board.py, which CI runs on main
only."""

import unittest
from pathlib import Path

import yaml

SCRIPT = Path(__file__).resolve().parents[1] / "ci_hw.sh"


class CiHwBoard(unittest.TestCase):
    text: str
    block: str

    @classmethod
    def setUpClass(cls) -> None:
        cls.text = SCRIPT.read_text(encoding="utf-8")
        start = cls.text.index('for f in "${pcb[@]}"; do')
        cls.block = cls.text[start : cls.text.index("\ndone\n", start)]

    def test_frozen_analysis_inputs_under_tests_data_are_not_stored_boards(self) -> None:
        """Plan 08 S6a: tests/data/board-46mm.kicad_pcb is the 46 mm board kept for the plan 09
        button analysis. CI run 46263839912 found it as a stored board and its strict DRC failed
        (815 findings): the glob over hw/kicad must drop test data."""
        glob = self.text.index("pcb=(hw/kicad/**/*.kicad_pcb)")
        drop = self.text.index("/tests/data/")
        none_found = self.text.index("NOT RUN - no .kicad_sch or .kicad_pcb file")
        loop = self.text.index('for f in "${pcb[@]}"; do')
        self.assertLess(glob, drop)
        self.assertLess(drop, none_found)
        self.assertLess(drop, loop)

    def test_fab_check_forbids_vias_in_smd_pads(self) -> None:
        calls = [ln for ln in self.block.splitlines() if "pcb_fabcheck.py" in ln]
        self.assertEqual(len(calls), 1)
        self.assertIn("--no-via-in-pad", calls[0])
        self.assertIn('"$f" == hw/kicad/board/*', self.block)

    def test_power_check_is_a_gate(self) -> None:
        self.assertIn("pcb_power_check.py", self.block)
        self.assertIn('v.get("full_width_path") is False', self.block)
        self.assertIn("within_50mv", self.block)

    def test_quality_gate_runs_after_the_power_check_on_the_board_only(self) -> None:
        """Plan 12: the hwq gate and the strict DRC are report-only steps of the stored board."""
        block = self.block
        branch = block.index('"$f" == hw/kicad/board/*')
        power = block.index("pcb_power_check.py")
        gate = [ln for ln in block.splitlines() if "scripts/hwq/gate.py" in ln]
        strict = [ln for ln in block.splitlines() if "scripts/hwq/drc_strict.py" in ln]
        self.assertEqual((len(gate), len(strict)), (1, 1))
        self.assertLess(branch, power)
        self.assertLess(power, block.index("scripts/hwq/gate.py"))
        self.assertLess(
            block.index("scripts/hwq/gate.py"), block.index("scripts/hwq/drc_strict.py")
        )
        self.assertLess(block.index("export netlist"), block.index("scripts/hwq/gate.py"))
        self.assertLess(block.index("scripts/hwq/drc_strict.py"), block.rindex("\n    fi"))
        for flag in ("--netlist", "--drc-report", "--known-open", "--policy", "--dru", "--pro"):
            self.assertIn(flag, block)

    def test_quality_gate_is_report_only_unless_blocking_is_set(self) -> None:
        """Plan 12 question 1 is open: the gate prints its result and keeps the exit code, and the
        job fails only with HWQ_BLOCKING=1. Every step runs first (no `set -e` abort)."""
        self.assertNotIn("HWQ_ADVISORY", self.text)
        self.assertIn("hwq_total=0", self.text)
        self.assertIn("gate_rc=0", self.block)
        self.assertGreaterEqual(self.block.count("|| gate_rc=$?"), 1)
        self.assertGreaterEqual(self.block.count("|| drc_rc=$?"), 1)
        self.assertNotIn('exit "$hwq_rc"', self.block)  # the loop never exits on the gate
        tail = self.text[self.text.index('echo "hw: reports in $OUT"') :]
        self.assertIn('"${HWQ_BLOCKING:-0}" == 1', tail)
        self.assertIn('exit "$hwq_total"', tail)
        self.assertIn("REPORT-ONLY", tail)

    def test_a_failed_netlist_export_does_not_abort_and_the_two_exit_codes_stay_apart(self) -> None:
        """The export is the first live run of `kicad-cli sch export netlist`; under `set -e` an
        unguarded failure would abort the script. A finding (1) must not be reported as exit 2."""
        export = [ln for ln in self.block.splitlines() if "export netlist" in ln]
        self.assertEqual(len(export), 1)
        self.assertTrue(export[0].lstrip().startswith("if kicad-cli"), export[0])
        self.assertIn("SQ-00 is NOT RUN", self.block)
        self.assertIn("gate.py exit $gate_rc, drc_strict.py exit $drc_rc", self.block)
        self.assertIn("hwq_worse", self.block)  # a finding outranks not run, no overwrite

    def test_quality_gate_runs_the_full_rule_set(self) -> None:
        """HW-019 acceptance: no `--only`, a netlist from this run, the DRC report of this run."""
        gate_args = self.block[self.block.index("scripts/hwq/gate.py") :]
        gate_args = gate_args[: gate_args.index("|| gate_rc=$?")]
        self.assertNotIn("--only", gate_args)
        self.assertIn("net_args", gate_args)
        self.assertIn('--netlist "$OUT/', self.block)
        self.assertIn("kicadsexpr", self.block)
        self.assertIn('drc_report="$OUT/$(basename "$f").drc.json"', self.block)
        for tool in ("gate.py", "drc_strict.py"):
            self.assertIn(f"python3 -I scripts/hwq/{tool}", self.block)

    def test_the_stored_board_report_is_the_first_fallback(self) -> None:
        """Plan 21 S2: without a DRC report of this run, the DRC of the board as stored comes
        before the
        newest finishing pass (drc_stored.json is written by store_board.sh on every store)."""
        stored = self.block.index("hw-drc/drc_stored.json")
        passes = self.block.index("hw-drc/drc_pass*.json")
        self.assertLess(stored, passes)

    def test_workflows_do_not_set_the_blocking_switch_before_the_owner_decides(self) -> None:
        for wf in (SCRIPT.parent.parent / ".github" / "workflows").glob("*.yml"):
            self.assertNotIn("HWQ_BLOCKING", wf.read_text(encoding="utf-8"), wf.name)

    def test_quality_gate_inputs_exist(self) -> None:
        root = SCRIPT.parent.parent
        for rel in (
            "scripts/hwq/gate.py",
            "scripts/hwq/drc_strict.py",
            "scripts/hwq/policy/busy-light.json",
            "scripts/hwq/rules/strict.kicad_dru",
            "hw/kicad/board/known-open-violations.json",
        ):
            self.assertTrue((root / rel).is_file(), rel)
            self.assertIn(
                rel.split("/", 2)[-1] if rel.startswith("scripts/hwq/policy") else rel, self.text
            )

    def test_ci_installs_the_power_check_packages(self) -> None:
        """The power check imports numpy and scipy; the kicad/kicad:10.0 image has neither, nor
        pip (checked 2026-11-20)."""
        wf = Path(__file__).resolve().parents[2] / ".github" / "workflows" / "ci.yml"
        steps = yaml.safe_load(wf.read_text(encoding="utf-8"))["jobs"]["hardware"]["steps"]
        runs = [s.get("run", "") for s in steps]
        hw = next(i for i, r in enumerate(runs) if "scripts/ci_hw.sh" in r)
        before = "\n".join(runs[:hw])
        self.assertRegex(before, r"apt-get install[^\n]*python3-pip")
        for req in ("scripts/requirements-fab.txt", "scripts/requirements-fab-test.txt"):
            self.assertIn(req, before)
        installs = [ln for ln in before.splitlines() if "pip install" in ln]
        self.assertTrue(installs)
        self.assertTrue(all("--require-hashes" in ln for ln in installs))
        # CI run 44827760397: pip could not uninstall Debian's typing_extensions
        self.assertTrue(all("--ignore-installed" in ln for ln in installs))


if __name__ == "__main__":
    unittest.main()
