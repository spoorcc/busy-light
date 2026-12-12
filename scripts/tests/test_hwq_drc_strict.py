# SPDX-License-Identifier: Apache-2.0
"""Tests of the strict DRC runner with a fake `kicad-cli` on PATH (plan 12, S4).

No test here runs KiCad. They show the exit codes, the temporary copy and the rule file that the
runner hands to `kicad-cli`. Whether KiCad loads `strict.kicad_dru` is plan 12 step S6; the canary
(`scripts/hwq/canary/`) runs the real KiCad. Plan 22 S1b: KiCad ignores a rule file it rejects
without a word, so the runner appends a sentinel rule to its copy and needs the sentinel's finding
in the report (a report without it is NOT RUN); the sentinel findings are not counted.
"""

import contextlib
import io
import json
import os
import stat
import tempfile
import unittest
from pathlib import Path
from typing import Any
from unittest import mock

from hwq import drc_strict

BOARD_TEXT = (
    '(kicad_pcb\n\t(layers\n\t\t(0 "F.Cu" signal)\n\t\t(4 "In1.Cu" signal)\n'
    '\t\t(6 "In2.Cu" signal)\n\t\t(2 "B.Cu" signal)\n\t)\n)\n'
)

FAKE = """#!/bin/sh
# Records its arguments, copies the rule file next to the board, and writes $FAKE_REPORT.
all="$*"; out=""; board=""
while [ $# -gt 0 ]; do
  if [ "$1" = "-o" ]; then out="$2"; fi
  board="$1"; shift
done
echo "$board" > "$FAKE_LOG"
echo "$all" > "$FAKE_ARGS"
ls "$(dirname "$board")" > "$FAKE_LS"
cp "$(dirname "$board")/$(basename "$board" .kicad_pcb).kicad_dru" "$FAKE_DRU_SEEN"
if [ -z "$FAKE_NOWRITE" ]; then cp "$FAKE_REPORT" "$out"; fi
exit "${FAKE_EXIT:-0}"
"""
CLEAN: dict[str, Any] = {"violations": [], "unconnected_items": [], "schematic_parity": []}


def finding(typ: str, sev: str = "error") -> dict[str, str]:
    return {"type": typ, "severity": sev}


def sentinel(n: int = 2, rule: str = "load_sentinel") -> list[dict[str, Any]]:
    """What KiCad reports for the sentinel rule: one assertion failure per footprint."""
    return [
        {
            "type": "assertion_failure",
            "severity": "error",
            "description": f"Assertion failure (rule '{rule}')",
            "items": [{"description": f"Footprint R{i}"}],
        }
        for i in range(n)
    ]


class RunnerCase(unittest.TestCase):
    """Fake `kicad-cli` on PATH and a board folder; no tests here."""

    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.tmp = Path(self._tmp.name)
        self.bin = self.tmp / "bin"
        self.bin.mkdir()
        cli = self.bin / "kicad-cli"
        cli.write_text(FAKE, encoding="utf-8")
        cli.chmod(cli.stat().st_mode | stat.S_IXUSR)
        self.board_dir = self.tmp / "board"
        self.board_dir.mkdir()
        self.board = self.board_dir / "b.kicad_pcb"
        self.board.write_text(BOARD_TEXT, encoding="utf-8")
        (self.board_dir / "b.kicad_dru").write_text("(version 1) ; the loose original", "utf-8")
        self.report = self.tmp / "report.json"
        self.env = {
            "PATH": f"{self.bin}{os.pathsep}/usr/bin{os.pathsep}/bin",
            "FAKE_LOG": str(self.tmp / "log"),
            "FAKE_DRU_SEEN": str(self.tmp / "dru_seen"),
            "FAKE_ARGS": str(self.tmp / "args"),
            "FAKE_LS": str(self.tmp / "ls"),
            "FAKE_REPORT": str(self.report),
        }

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def run_main(
        self,
        report: object,
        extra_env: dict[str, str] | None = None,
        args: list[str] | None = None,
        with_sentinel: bool = True,
    ) -> tuple[int, str]:
        """Run the runner against a canned report. By default KiCad "loaded" the rule file, so
        the report holds the sentinel findings and the exit code is 5 (violations)."""
        if with_sentinel and isinstance(report, dict):
            report = {**report, "violations": [*report.get("violations", []), *sentinel()]}
        self.report.write_text(json.dumps(report), encoding="utf-8")
        out = io.StringIO()
        env = {**self.env, **({"FAKE_EXIT": "5"} if with_sentinel else {}), **(extra_env or {})}
        with mock.patch.dict(os.environ, env, clear=True), contextlib.redirect_stdout(out):
            code = drc_strict.main([str(self.board), *(args or [])])
        return code, out.getvalue()


class RunnerTests(RunnerCase):
    def test_the_load_is_proven_by_default_since_gate_g1(self) -> None:
        self.assertTrue(drc_strict.LOAD_PROVEN)
        code, out = self.run_main(CLEAN)
        self.assertEqual(code, 0)
        self.assertNotIn("not proven", out)

    def test_clean_report_is_not_run_while_the_load_is_not_proven(self) -> None:
        with mock.patch.object(drc_strict, "LOAD_PROVEN", False):
            code, out = self.run_main(CLEAN)
        self.assertEqual(code, 2)
        self.assertIn("NOT RUN", out)
        self.assertIn("rule file load not proven", out)

    def test_findings_still_fail_while_the_load_is_not_proven(self) -> None:
        with mock.patch.object(drc_strict, "LOAD_PROVEN", False):
            code, _ = self.run_main(
                {**CLEAN, "violations": [finding("clearance")]}, {"FAKE_EXIT": "5"}
            )
        self.assertEqual(code, 1)

    def test_kicad_cli_gets_the_strict_flags_and_the_whole_board_folder(self) -> None:
        (self.board_dir / "fp-lib-table").write_text("(fp_lib_table)", encoding="utf-8")
        (self.board_dir / "b.kicad_sch").write_text("(kicad_sch)", encoding="utf-8")
        (self.board_dir / "L.pretty").mkdir()
        self.run_main(CLEAN)
        args = (self.tmp / "args").read_text(encoding="utf-8").split()
        for flag in ("--severity-all", "--exit-code-violations", "--schematic-parity",
                     "--refill-zones", "--format", "json"):  # fmt: skip
            self.assertIn(flag, args)
        seen = (self.tmp / "ls").read_text(encoding="utf-8").split()
        for name in ("fp-lib-table", "b.kicad_sch", "L.pretty", "b.kicad_dru"):
            self.assertIn(name, seen)

    def test_finding_fails(self) -> None:
        code, out = self.run_main(
            {**CLEAN, "violations": [finding("clearance")]}, {"FAKE_EXIT": "5"}
        )
        self.assertEqual(code, 1)
        self.assertIn("FAIL error clearance: 1 > allowed 0", out)

    def test_warnings_unconnected_items_and_parity_items_count(self) -> None:
        report = {
            "violations": [finding("silk_overlap", "warning")],
            "unconnected_items": [finding("unconnected_items")],
            "schematic_parity": [finding("footprint_symbol_mismatch")],
        }
        code, out = self.run_main(report, {"FAKE_EXIT": "5"})
        self.assertEqual(code, 1)
        for typ in ("silk_overlap", "unconnected_items", "footprint_symbol_mismatch"):
            self.assertIn(typ, out)

    def test_ignored_checks_count(self) -> None:
        code, _ = self.run_main({**CLEAN, "ignored_checks": 2})
        self.assertEqual(code, 1)

    def test_parity_count_that_is_not_a_list_is_ignored(self) -> None:
        with mock.patch.object(drc_strict, "LOAD_PROVEN", True):
            code, _ = self.run_main({**CLEAN, "schematic_parity": 0})
        self.assertEqual(code, 0)

    def test_other_exit_codes_and_missing_report_are_not_run(self) -> None:
        code, out = self.run_main(CLEAN, {"FAKE_EXIT": "3"})
        self.assertEqual(code, 2)
        self.assertIn("NOT RUN", out)
        code, _ = self.run_main(CLEAN, {"FAKE_NOWRITE": "1"})
        self.assertEqual(code, 2)

    def test_unusable_report_is_not_run(self) -> None:
        self.report.write_text("not json", encoding="utf-8")
        out = io.StringIO()
        with mock.patch.dict(os.environ, self.env, clear=True), contextlib.redirect_stdout(out):
            # FAKE_REPORT is copied verbatim to the output path
            code = drc_strict.main([str(self.board)])
        self.assertEqual(code, 2)
        self.assertIn("report unusable", out.getvalue())

    def test_absent_kicad_cli_is_not_run(self) -> None:
        out = io.StringIO()
        env = {"PATH": str(self.tmp / "empty")}
        with mock.patch.dict(os.environ, env, clear=True), contextlib.redirect_stdout(out):
            code = drc_strict.main([str(self.board)])
        self.assertEqual(code, 2)
        self.assertIn("kicad-cli not found", out.getvalue())

    def test_missing_board_is_not_run(self) -> None:
        out = io.StringIO()
        with mock.patch.dict(os.environ, self.env, clear=True), contextlib.redirect_stdout(out):
            code = drc_strict.main([str(self.tmp / "none.kicad_pcb")])
        self.assertEqual(code, 2)

    def test_the_strict_rule_file_is_used_on_a_copy_and_the_original_is_untouched(self) -> None:
        self.run_main(CLEAN)
        seen = (self.tmp / "dru_seen").read_text(encoding="utf-8")
        strict = drc_strict.DEFAULT_DRU.read_text(encoding="utf-8")
        self.assertTrue(seen.startswith(strict), "the strict rule file is the start of the copy")
        self.assertEqual(seen[len(strict) :].strip(), drc_strict.SENTINEL_RULE.strip())
        ran_on = Path((self.tmp / "log").read_text(encoding="utf-8").strip())
        self.assertNotEqual(ran_on.parent, self.board_dir)
        self.assertEqual(
            (self.board_dir / "b.kicad_dru").read_text(encoding="utf-8"),
            "(version 1) ; the loose original",
        )

    def test_allowance_tolerates_up_to_the_ceiling_only(self) -> None:
        allow = self.tmp / "known.json"
        allow.write_text(
            json.dumps({"drc": {"p": {"strict_allow": {"courtyards_overlap": {"max": 2}}}}}),
            encoding="utf-8",
        )
        args = ["--allow", str(allow), "--drc-profile", "p"]
        two = {**CLEAN, "violations": [finding("courtyards_overlap")] * 2}
        three = {**CLEAN, "violations": [finding("courtyards_overlap")] * 3}
        other = {**CLEAN, "violations": [finding("clearance")]}
        with mock.patch.object(drc_strict, "LOAD_PROVEN", True):
            self.assertEqual(self.run_main(two, {"FAKE_EXIT": "5"}, args)[0], 0)
            self.assertEqual(self.run_main(three, {"FAKE_EXIT": "5"}, args)[0], 1)
            self.assertEqual(self.run_main(other, {"FAKE_EXIT": "5"}, args)[0], 1)

    def test_refs_any_allowance_needs_a_listed_ref_in_the_finding(self) -> None:
        allow = self.tmp / "known.json"
        entry = {"max": 14, "refs_any": ["U9"]}
        allow.write_text(
            json.dumps({"drc": {"p": {"strict_allow": {"courtyards_overlap": entry}}}}),
            encoding="utf-8",
        )
        args = ["--allow", str(allow), "--drc-profile", "p"]

        def overlap(a: str, b: str) -> dict[str, Any]:
            return {
                **finding("courtyards_overlap"),
                "items": [{"description": f"Footprint {a}"}, {"description": f"Footprint {b}"}],
            }

        with mock.patch.object(drc_strict, "LOAD_PROVEN", True):
            with_u9 = {**CLEAN, "violations": [overlap("U9", "D15")]}
            without = {**CLEAN, "violations": [overlap("D1", "D2")]}
            self.assertEqual(self.run_main(with_u9, {"FAKE_EXIT": "5"}, args)[0], 0)
            code, out = self.run_main(without, {"FAKE_EXIT": "5"}, args)
        self.assertEqual(code, 1)
        self.assertIn("refs not in the allow-list", out)

    def test_unusable_allowance_is_not_run(self) -> None:
        allow = self.tmp / "known.json"
        allow.write_text("{}", encoding="utf-8")
        code, out = self.run_main(CLEAN, args=["--allow", str(allow)])
        self.assertEqual(code, 2)
        self.assertIn("waiver file unusable", out)

    def test_no_note_once_the_load_is_proven_and_exit_is_zero(self) -> None:
        with mock.patch.object(drc_strict, "LOAD_PROVEN", True):
            code, out = self.run_main(CLEAN)
        self.assertEqual(code, 0)
        self.assertNotIn("not proven", out)


class SentinelTests(RunnerCase):
    """Plan 22 S1b: a rule file that KiCad rejects must not look like a clean run."""

    def test_the_sentinel_rule_is_an_assertion_on_footprints(self) -> None:
        rule = drc_strict.SENTINEL_RULE
        self.assertIn('(rule "load_sentinel"', rule)
        self.assertIn('(constraint assertion "false")', rule)
        self.assertIn("A.Type == 'Footprint'", rule)

    def test_a_report_without_the_sentinel_is_not_run_even_when_the_load_is_proven(self) -> None:
        with mock.patch.object(drc_strict, "LOAD_PROVEN", True):
            code, out = self.run_main(CLEAN, {"FAKE_EXIT": "0"}, with_sentinel=False)
        self.assertEqual(code, 2)
        self.assertIn("sentinel", out)
        self.assertIn("NOT RUN", out)

    def test_findings_of_a_rejected_file_do_not_pass_either(self) -> None:
        report = {**CLEAN, "violations": [finding("clearance")]}
        code, out = self.run_main(report, {"FAKE_EXIT": "5"}, with_sentinel=False)
        self.assertEqual(code, 2)
        self.assertIn("sentinel", out)

    def test_an_assertion_of_another_rule_is_not_the_sentinel(self) -> None:
        report = {**CLEAN, "violations": sentinel(rule="somebody_else")}
        code, out = self.run_main(report, {"FAKE_EXIT": "5"}, with_sentinel=False)
        self.assertEqual(code, 2)
        self.assertIn("sentinel", out)

    def test_sentinel_findings_are_not_counted(self) -> None:
        with mock.patch.object(drc_strict, "LOAD_PROVEN", True):
            code, out = self.run_main(CLEAN)
        self.assertEqual(code, 0)
        self.assertIn("DQ-04 PASS 0 finding(s)", out)

    def test_other_findings_still_fail_next_to_the_sentinel(self) -> None:
        code, out = self.run_main({**CLEAN, "violations": [finding("clearance")]})
        self.assertEqual(code, 1)
        self.assertIn("FAIL error clearance: 1 > allowed 0", out)
        self.assertNotIn("assertion_failure", out)

    def test_the_written_report_has_no_sentinel_findings_and_counts_them(self) -> None:
        dest = self.tmp / "out.json"
        code, _ = self.run_main(
            {**CLEAN, "violations": [finding("clearance")]}, args=["--out", str(dest)]
        )
        self.assertEqual(code, 1)
        written = json.loads(dest.read_text(encoding="utf-8"))
        self.assertEqual([v["type"] for v in written["violations"]], ["clearance"])
        self.assertEqual(written["load_sentinel_findings"], 2)

    def test_exit_0_with_sentinel_findings_in_the_report_is_not_run(self) -> None:
        code, out = self.run_main(CLEAN, {"FAKE_EXIT": "0"})
        self.assertEqual(code, 2)
        self.assertIn("disagree", out)


class TallyTests(unittest.TestCase):
    def test_tally_counts_severity_and_type(self) -> None:
        report = {"violations": [finding("a"), finding("a"), finding("a", "warning")]}
        c = drc_strict.tally(report)
        self.assertEqual(c[("error", "a")], 2)
        self.assertEqual(c[("warning", "a")], 1)


if __name__ == "__main__":
    unittest.main()
