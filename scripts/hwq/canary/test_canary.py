# SPDX-License-Identifier: Apache-2.0
"""Canary of the strict DRC: does KiCad really load `rules/strict.kicad_dru`? (plan 12 S6, plan 22)

Runs the real `kicad-cli` and `pcbnew` of the KiCad image. Items (a) to (g) of plan 12 step S6; the
report of a run is `docs/verification/reports/plan-22-canary.md`. Without pcbnew or kicad-cli the
tests skip, except when `HWQ_CANARY_REQUIRED=1` (CI): then the guard test fails instead.
"""

from __future__ import annotations

import contextlib
import io
import json
import os
import re
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path
from typing import Any

from hwq import drc_strict
from hwq.canary import make_canary

try:
    import pcbnew  # noqa: F401
except ImportError:  # pragma: no cover
    pcbnew = None

ROOT = Path(__file__).resolve().parents[3]
KICAD_CLI = shutil.which("kicad-cli")
AVAILABLE = pcbnew is not None and KICAD_CLI is not None
REQUIRED = os.environ.get("HWQ_CANARY_REQUIRED") == "1"
needs_kicad = unittest.skipUnless(AVAILABLE, "pcbnew or kicad-cli not available")


def _drc(board: Path, dru_text: str, out: Path) -> dict[str, Any]:
    """`kicad-cli pcb drc` on a copy of the board folder with `dru_text` as its rule file."""
    with tempfile.TemporaryDirectory() as tmp:
        work = Path(tmp) / "b"
        shutil.copytree(board.parent, work)
        (work / (board.stem + ".kicad_dru")).write_text(dru_text, encoding="utf-8")
        assert KICAD_CLI is not None
        subprocess.run(  # noqa: S603
            [KICAD_CLI, "pcb", "drc", "--format", "json", "--severity-all", "--schematic-parity",
             "-o", str(out), str(work / board.name)],
            capture_output=True, text=True, check=False,
        )  # fmt: skip
    report: dict[str, Any] = json.loads(out.read_text(encoding="utf-8"))
    return report


def _types(report: dict[str, Any]) -> dict[str, int]:
    out: dict[str, int] = {}
    for key in drc_strict.REPORT_LISTS:
        for v in report.get(key) or []:
            out[v.get("type", "")] = out.get(v.get("type", ""), 0) + 1
    return out


class GuardTests(unittest.TestCase):
    def test_kicad_is_present_when_the_canary_is_required(self) -> None:
        if REQUIRED:
            self.assertTrue(AVAILABLE, "HWQ_CANARY_REQUIRED=1 but pcbnew or kicad-cli is missing")


@needs_kicad
class FloorTests(unittest.TestCase):
    """(a) one known violation per floor constraint; (b) a case stricter than the net class."""

    _tmp: tempfile.TemporaryDirectory[str]
    tmp: Path
    board: Path
    loose: dict[str, int]
    strict: dict[str, int]

    @classmethod
    def setUpClass(cls) -> None:
        cls._tmp = tempfile.TemporaryDirectory()
        cls.tmp = Path(cls._tmp.name)
        cls.board = make_canary.build_floor_board(cls.tmp / "floor")
        cls.loose = _types(_drc(cls.board, "(version 1)\n", cls.tmp / "loose.json"))
        _rc, report = drc_strict._run_cli(
            KICAD_CLI or "", cls.board, drc_strict.DEFAULT_DRU, cls.tmp / "strict.json"
        )
        cls.strict = _types(report)

    @classmethod
    def tearDownClass(cls) -> None:
        cls._tmp.cleanup()

    def test_a_the_strict_rule_file_reports_every_floor_and_the_loose_project_none(self) -> None:
        for constraint, (kind, _why) in make_canary.FLOOR_CASES.items():
            with self.subTest(constraint=constraint):
                self.assertGreaterEqual(self.strict.get(kind, 0), 1, f"strict: no {kind}")
                self.assertEqual(
                    self.loose.get(kind, 0), 0, f"loose project already reports {kind}"
                )

    def test_a_every_constraint_of_the_strict_file_has_a_case(self) -> None:
        text = drc_strict.DEFAULT_DRU.read_text(encoding="utf-8")
        used = set(re.findall(r"\(constraint (\w+)", text))
        self.assertEqual(
            used,
            set(make_canary.FLOOR_CASES),
            "a strict rule without a canary case, or the reverse",
        )

    def test_b_stricter_than_the_net_class(self) -> None:
        board = make_canary.build_netclass_board(self.tmp / "netclass")
        loose = _types(_drc(board, "(version 1)\n", self.tmp / "nl-loose.json"))
        _rc, report = drc_strict._run_cli(
            KICAD_CLI or "", board, drc_strict.DEFAULT_DRU, self.tmp / "nl-strict.json"
        )
        self.assertEqual(
            loose.get("clearance", 0), 0, "the net class allows 0.10 mm and the gap is 0.12 mm"
        )
        self.assertGreaterEqual(_types(report).get("clearance", 0), 1)


@needs_kicad
class RejectedRuleFileTests(unittest.TestCase):
    """(c) KiCad ignores a rule file it rejects; the runner must not call that a clean run."""

    def _run_main(self, board: Path, dru_text: str) -> tuple[int, str]:
        dru = board.parent / "given.kicad_dru"
        dru.write_text(dru_text, encoding="utf-8")
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            code = drc_strict.main([str(board), "--dru", str(dru)])
        return code, out.getvalue()

    def test_c_bad_constraint_name_and_syntax_error_are_not_run(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            board = make_canary.build_floor_board(Path(tmp) / "b")
            for label, text in (
                (
                    "bad name",
                    '(version 1)\n(rule "bad" (constraint no_such_constraint (min 1mm)))\n',
                ),
                ("syntax", '(version 1)\n(rule "bad" (constraint clearance (min 1mm))\n'),
            ):
                with self.subTest(label):
                    code, out = self._run_main(board, text)
                    self.assertEqual(code, 2, out)
                    self.assertIn("sentinel", out)

    def test_c_the_real_strict_file_is_loaded(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            board = make_canary.build_floor_board(Path(tmp) / "b")
            code, out = self._run_main(board, drc_strict.DEFAULT_DRU.read_text(encoding="utf-8"))
        self.assertEqual(code, 1, out)  # findings, not "not run": the sentinel fired
        self.assertNotIn("sentinel", out)


if __name__ == "__main__":
    unittest.main()
