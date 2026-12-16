# SPDX-License-Identifier: Apache-2.0
"""Tests of the gate command: exit codes, NOT RUN, waivers and the JSON report (plan 12, S5)."""

import contextlib
import hashlib
import io
import json
import tempfile
import unittest
from pathlib import Path
from typing import Any
from unittest import mock

from hwq import gate, rules_dq, rules_pcb
from hwq import thresholds as thresholds_module
from hwq.thresholds import DEFAULT
from hwq_fixtures import (
    GOOD_FUNCTION,
    Field,
    PcbBuilder,
    SchBuilder,
    board_text,
    identity_project,
    policy_json,
    title_block,
    write,
)

EVIDENCE = "docs/verification/reports/trial.md"
STRICT_DRU = Path(__file__).resolve().parents[1] / "hwq" / "rules" / "strict.kicad_dru"
DEVIATIONS = """# Deviation Register

### DEV-001 Proposed one

- **Status:** Proposed (the owner decides)

### DEV-005 Approved one

- **Status:** Approved (owner, 2026-11-22)
- **Waives:** RQ-02 off-grid pad jog.

### DEV-008 Accepted one

- **Status:** **Accepted** as a record
- **Waives:** RQ-02 off-grid pad jog.

### DEV-009 Withdrawn one

- **Status:** **Withdrawn** (owner)

### DEV-010 No status line

- **Justification:** none
"""


class GateCase(unittest.TestCase):
    """A clean synthetic input set in a temporary root; tests change one file at a time."""

    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.root = Path(self._tmp.name)
        r = self.root
        (r / "docs" / "decisions").mkdir(parents=True)
        (r / "docs" / "decisions" / "ADR-0020-layers.md").write_text("x", encoding="utf-8")
        (r / "docs" / "standards").mkdir(parents=True)
        self.deviations = write(r / "docs" / "standards" / "deviations.md", DEVIATIONS)
        (r / "docs" / "verification" / "reports").mkdir(parents=True)
        trial = "two-layer trial of hw/kicad/board/busy_light.kicad_pcb"
        (r / EVIDENCE).write_text(trial, encoding="utf-8")
        self.policy_data = policy_json(
            layers={
                "count": 4,
                "adr": "ADR-0020",
                "board_file": "hw/kicad/board/busy_light.kicad_pcb",
                "two_layer_evidence": EVIDENCE,
            },
            # the synthetic module has no serial pins to bring out (SQ-10 has its own tests)
            mcu={
                "ref": "U9",
                "debug_pins": ["GPIO99"],
                "strap_pins": ["GPIO9"],
                "reserved_pins": {},
            },
        )
        self.sch = self._sch()
        self.pcb = write(r / "t.kicad_pcb", self._clean_board().text())
        self.netlist = write(r / "t.net", '(export (version "E") (nets))')
        self.pro = write(r / "t.kicad_pro", json.dumps(self._pro()))
        self.dru = write(r / "t.kicad_dru", STRICT_DRU.read_text(encoding="utf-8"))
        self.known = write(
            r / "known.json",
            json.dumps({"drc": {"p": {"strict_allow": {"clearance": {"max": 0, "reason": "x"}}}}}),
        )
        self.report = write(r / "drc.json", json.dumps({"violations": []}))
        self.policy = self._write_policy()

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def _write_policy(self) -> Path:
        return write(self.root / "policy.json", json.dumps(self.policy_data))

    def _sch(self) -> Path:
        b = SchBuilder()
        b.frame(0, 0, 100, 100)
        b.note("Controller", 2, 3)
        b.note("Function: runs the firmware of the light", 2, 20)
        b.symbol(
            "MCU:Module",
            "U9",
            "MODULE",
            50,
            50,
            fields={
                "Function": Field(GOOD_FUNCTION),
                "MPN": Field("ESP32-C3-MINI-1-N4X", hidden=True),
                "Manufacturer": Field("Espressif", hidden=True),
            },
        )
        b.parts.append(title_block())
        return write(self.root / "t.kicad_sch", b.text())

    @staticmethod
    def _clean_board() -> PcbBuilder:
        b = PcbBuilder()
        b.footprint("R1", 0, 0, [("1", 0, 0, "A")])
        b.footprint("R2", 10, 0, [("1", 0, 0, "A")])
        b.segment("A", (0, 0), (10, 0))
        b.parts += [title_block(), board_text()]
        return b

    @staticmethod
    def _pro() -> dict[str, Any]:
        return {
            **identity_project(),
            "board": {
                "design_settings": {
                    "rule_severities": dict.fromkeys(rules_dq.required_drc_keys(), "error"),
                    "rules": dict(DEFAULT.floors),
                }
            },
            "erc": {"rule_severities": {"pin_not_connected": "error"}},
        }

    def args(self, *extra: str) -> list[str]:
        return [
            "--policy", str(self.policy), "--sch", str(self.sch), "--pcb", str(self.pcb),
            "--pro", str(self.pro), "--dru", str(self.dru), "--netlist", str(self.netlist),
            "--known-open", str(self.known), "--drc-profile", "p", "--drc-report", str(self.report),
            "--root", str(self.root), *extra,
        ]  # fmt: skip

    def run_gate(self, argv: list[str] | None = None) -> tuple[int, str]:
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            code = gate.main(self.args() if argv is None else argv)
        return code, out.getvalue()


class ExitCodeTests(GateCase):
    def test_clean_set_exits_0(self) -> None:
        code, out = self.run_gate()
        self.assertEqual(code, 0, out)
        self.assertIn("gate: 0 rule(s) fail, 0 not run, 35 pass", out)

    def test_a_failing_rule_exits_1(self) -> None:
        b = self._clean_board()
        b.segment("A", (10, 0), (13, 2))
        write(self.pcb, b.text())
        code, out = self.run_gate()
        self.assertEqual(code, 1)
        self.assertRegex(out, r"RQ-02 +FAIL")

    def test_a_missing_input_is_not_run_and_exits_2(self) -> None:
        argv = [a for a in self.args() if a not in ("--pcb", str(self.pcb))]
        code, out = self.run_gate(argv)
        self.assertEqual(code, 2)
        self.assertIn("NOT RUN", out)
        self.assertIn("no --pcb", out)
        for n in range(1, 8):
            self.assertRegex(out, rf"RQ-0{n} +NOT RUN")

    def test_missing_schematic_leaves_every_sq_rule_not_run(self) -> None:
        argv = [a for a in self.args() if a not in ("--sch", str(self.sch))]
        code, out = self.run_gate(argv)
        self.assertEqual(code, 2)
        for n in range(0, 11):
            self.assertRegex(out, rf"SQ-{n:02d} +NOT RUN")

    def test_no_netlist_leaves_sq00_not_run(self) -> None:
        argv = [a for a in self.args() if a not in ("--netlist", str(self.netlist))]
        code, out = self.run_gate(argv)
        self.assertEqual(code, 2)
        self.assertRegex(out, r"SQ-00 +NOT RUN")

    def test_failure_outranks_not_run(self) -> None:
        b = self._clean_board()
        b.segment("A", (10, 0), (13, 2))
        write(self.pcb, b.text())
        argv = [a for a in self.args() if a not in ("--netlist", str(self.netlist))]
        self.assertEqual(self.run_gate(argv)[0], 1)

    def test_unreadable_file_exits_2(self) -> None:
        argv = self.args()
        argv[argv.index("--sch") + 1] = str(self.root / "none.kicad_sch")
        self.assertEqual(self.run_gate(argv)[0], 2)

    def test_old_board_version_exits_2(self) -> None:
        write(self.pcb, PcbBuilder(version=20221018).text())
        code, out = self.run_gate()
        self.assertEqual(code, 2)
        self.assertIn("tested versions", out)

    def test_a_hierarchical_schematic_leaves_every_sq_rule_not_run(self) -> None:
        text = (
            self.sch.read_text(encoding="utf-8").rstrip().removesuffix(")") + "(sheet (at 0 0)))\n"
        )
        write(self.sch, text)
        code, out = self.run_gate()
        self.assertEqual(code, 2)
        self.assertEqual(out.count("NOT RUN"), 13, out)  # SQ-00 to SQ-10, SQ-19 and SQ-20
        self.assertIn("'sheet'", out)

    def test_a_schematic_element_that_can_join_nets_does_not_stop_the_board_rules(self) -> None:
        text = (
            self.sch.read_text(encoding="utf-8").rstrip().removesuffix(")") + "(bus (pts))" + ")\n"
        )
        write(self.sch, text)
        _, out = self.run_gate()
        self.assertRegex(out, r"RQ-02 +PASS")

    def test_bad_policy_exits_2(self) -> None:
        self.policy_data["surprise"] = 1
        self._write_policy()
        code, out = self.run_gate()
        self.assertEqual(code, 2)
        self.assertIn("unknown", out)

    def test_a_checker_crash_is_not_run_not_pass_and_not_a_finding(self) -> None:
        def boom(*_a: object) -> list[object]:
            raise KeyError("x")

        with mock.patch.dict(rules_pcb.RULES, {"RQ-01": boom}):
            code, out = self.run_gate()
        self.assertEqual(code, 2)
        self.assertRegex(out, r"RQ-01 +NOT RUN +0 +internal error")

    def test_only_sch_runs_no_routing_or_settings_rule(self) -> None:
        code, out = self.run_gate(self.args("--only", "sch"))
        self.assertEqual(code, 0, out)
        self.assertNotIn("RQ-", out)
        self.assertNotIn("DQ-", out)

    def test_only_limits_the_groups(self) -> None:
        code, out = self.run_gate(self.args("--only", "pcb"))
        self.assertEqual(code, 0)
        self.assertNotIn("SQ-", out)
        self.assertNotIn("DQ-", out)
        self.assertIn("RQ-07", out)


class WaiverTests(GateCase):
    def _bad_board(self) -> str:
        b = self._clean_board()
        b.segment("A", (10, 0), (13, 2))
        write(self.pcb, b.text())
        return "A@10.000,0.000"

    def _waive(self, dev: str, where: str, reason: str = "because", rule: str = "RQ-02") -> None:
        self.policy_data["waivers"] = [{"rule": rule, "where": where, "dev": dev, "reason": reason}]
        self._write_policy()

    def test_waiver_with_an_approved_deviation_hides_nothing_and_does_not_fail(self) -> None:
        where = self._bad_board()
        report = self.root / "report.json"
        self._waive("DEV-005", where)
        code, out = self.run_gate(self.args("--out", str(report)))
        self.assertEqual(code, 0, out)
        self.assertRegex(out, r"RQ-02 +PASS +0 +\(1 waived\)")
        data = json.loads(report.read_text(encoding="utf-8"))
        self.assertEqual(len(data["rules"]["RQ-02"]["waived"]), 1)

    def test_accepted_status_counts_as_approved(self) -> None:
        where = self._bad_board()
        self._waive("DEV-008", where)
        self.assertEqual(self.run_gate()[0], 0)

    def test_unknown_proposed_withdrawn_and_status_less_deviations_are_refused(self) -> None:
        where = self._bad_board()
        for dev in ("DEV-777", "DEV-001", "DEV-009", "DEV-010"):
            self._waive(dev, where)
            code, out = self.run_gate()
            self.assertEqual(code, 2, dev)
            self.assertIn("not an approved deviation", out)

    def test_waiver_without_a_reason_is_refused(self) -> None:
        where = self._bad_board()
        self._waive("DEV-005", where, reason="  ")
        self.assertEqual(self.run_gate()[0], 2)

    def test_waiver_with_another_where_does_not_hide_the_finding(self) -> None:
        self._bad_board()
        self._waive("DEV-005", "A@1.000,1.000")
        code, out = self.run_gate()
        self.assertEqual(code, 1)
        self.assertIn("waiver unused", out)

    def test_waiver_of_a_rule_that_did_not_run_is_not_called_unused(self) -> None:
        self._waive("DEV-005", "A@1.000,1.000")
        argv = [a for a in self.args() if a not in ("--pcb", str(self.pcb))]
        code, out = self.run_gate(argv)
        self.assertEqual(code, 2)
        self.assertNotIn("waiver unused", out)

    def test_unused_waiver_is_listed_and_fails(self) -> None:
        self._waive("DEV-005", "A@1.000,1.000")
        code, out = self.run_gate()
        self.assertEqual(code, 1)
        self.assertIn("waiver unused: RQ-02 at A@1.000,1.000 (DEV-005)", out)

    def test_waiver_of_a_rule_that_does_not_exist_is_refused(self) -> None:
        self._waive("DEV-005", "x", rule="SQ-99")
        code, out = self.run_gate()
        self.assertEqual(code, 2)
        self.assertIn("does not exist", out)

    def test_deviation_that_does_not_name_the_rule_is_refused(self) -> None:
        where = self._bad_board()
        self._waive("DEV-005", where, rule="RQ-01")
        code, out = self.run_gate()
        self.assertEqual(code, 2)
        self.assertIn("does not name RQ-01", out)


class ReportTests(GateCase):
    def test_json_report_has_inputs_with_hashes_thresholds_and_rules(self) -> None:
        report = self.root / "report.json"
        code, _ = self.run_gate(self.args("--out", str(report)))
        self.assertEqual(code, 0)
        data = json.loads(report.read_text(encoding="utf-8"))
        self.assertEqual(
            data["inputs"][str(self.pcb)], hashlib.sha256(self.pcb.read_bytes()).hexdigest()
        )
        for p in (self.sch, self.pro, self.dru, self.netlist, self.policy, self.known, self.report):
            self.assertIn(str(p), data["inputs"])
        tool_files = {Path(k).name: v for k, v in data["tool_files"].items()}
        self.assertEqual(
            tool_files["thresholds.py"],
            hashlib.sha256(Path(thresholds_module.__file__).read_bytes()).hexdigest(),
        )
        for name in ("strict.kicad_dru", "deviations.md"):
            self.assertIn(name, tool_files)
        self.assertEqual(data["thresholds"]["neck_max_mm"], DEFAULT.neck_max_mm)
        self.assertEqual(data["rules"]["SQ-01"]["status"], "PASS")
        self.assertEqual(len(data["rules"]), 35)


class DeviationParserTests(unittest.TestCase):
    def test_only_approved_and_accepted_entries(self) -> None:
        self.assertEqual(gate.approved_deviations(DEVIATIONS), {"DEV-005", "DEV-008"})

    def test_the_stored_register_has_three_approved_entries(self) -> None:
        text = (Path(__file__).resolve().parents[2] / "docs/standards/deviations.md").read_text(
            "utf-8"
        )
        self.assertTrue({"DEV-005", "DEV-007"} <= gate.approved_deviations(text))
        self.assertNotIn("DEV-009", gate.approved_deviations(text))  # withdrawn


if __name__ == "__main__":
    unittest.main()
