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

from hwq import drc_strict, netlist, sch
from hwq.canary import make_canary
from hwq.sch import Nets

try:
    import pcbnew  # noqa: F401
except ImportError:  # pragma: no cover
    pcbnew = None

try:
    from kiutils.schematic import Schematic as KiSchematic
except ImportError:  # pragma: no cover
    KiSchematic = None

ROOT = Path(__file__).resolve().parents[3]
STORED = ROOT / "hw" / "kicad" / "board"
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
            self.assertIsNotNone(KiSchematic, "HWQ_CANARY_REQUIRED=1 but kiutils is missing")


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


def _strict_report(board: Path) -> dict[str, Any]:
    _rc, report = drc_strict._run_cli(KICAD_CLI or "", board, drc_strict.DEFAULT_DRU, None)
    return report


@needs_kicad
class ParityTests(unittest.TestCase):
    """(d) a flipped pad net shows up in the schematic parity check."""

    def test_d_flipped_pad_net_is_reported(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            flipped = Path(tmp) / "board"
            shutil.copytree(STORED, flipped)
            board = pcbnew.LoadBoard(str(flipped / "busy_light.kicad_pcb"))
            pad = next(
                p for p in board.FindFootprintByReference("R1").Pads() if p.GetNumber() == "1"
            )
            self.assertNotEqual(pad.GetNetname(), "GND")
            pad.SetNet(board.FindNet("GND"))
            pcbnew.SaveBoard(str(flipped / "busy_light.kicad_pcb"), board)
            stored = _strict_report(STORED / "busy_light.kicad_pcb")
            after = _strict_report(flipped / "busy_light.kicad_pcb")
        self.assertEqual(stored["schematic_parity"], [], "the stored board has parity findings")
        self.assertEqual([p["type"] for p in after["schematic_parity"]], ["net_conflict"])


def _kicad_netlist(schematic: Path, out: Path) -> dict[str, frozenset[tuple[str, str]]]:
    assert KICAD_CLI is not None
    rc = subprocess.run(  # noqa: S603
        [KICAD_CLI, "sch", "export", "netlist", "--format", "kicadsexpr", "-o", str(out)]
        + [str(schematic)],
        capture_output=True, text=True, check=False,
    ).returncode  # fmt: skip
    assert rc == 0, f"netlist export exit {rc}"
    return {k.removeprefix("/"): v for k, v in netlist.load_netlist(out).items()}


@needs_kicad
class NetlistTests(unittest.TestCase):
    """(f) the net model of hwq against KiCad's netlist; (g) the export runs on the stored sheet."""

    def test_g_and_f_the_export_runs_and_the_net_model_equals_it(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "stored.net"
            nets = _kicad_netlist(STORED / "busy_light.kicad_sch", out)
            self.assertGreater(len(nets), 50, "g: the export holds too few nets")
            model = Nets(sch.load(STORED / "busy_light.kicad_sch"))
            self.assertEqual(netlist.compare(model, netlist.load_netlist(out)), [])

    def test_f_a_schematic_saved_by_kicad_10_is_refused_or_equal(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            t = Path(tmp)
            before = _kicad_netlist(STORED / "busy_light.kicad_sch", t / "a.net")
            shutil.copytree(STORED, t / "up")
            upgraded = t / "up" / "busy_light.kicad_sch"
            assert KICAD_CLI is not None
            rc = subprocess.run(  # noqa: S603
                [KICAD_CLI, "sch", "upgrade", str(upgraded)], capture_output=True, check=False
            ).returncode
            self.assertEqual(rc, 0)
            self.assertNotEqual(
                upgraded.read_bytes(), (STORED / "busy_light.kicad_sch").read_bytes()
            )
            self.assertEqual(
                _kicad_netlist(upgraded, t / "b.net"), before, "KiCad's own sets differ"
            )
            try:
                loaded = sch.load(upgraded)
            except sch.UnsupportedVersionError:
                return  # the refusal stays: hwq does not read a file version it was not tested on
            self.assertEqual(netlist.compare(Nets(loaded), netlist.load_netlist(t / "b.net")), [])

    @unittest.skipIf(KiSchematic is None, "kiutils not available")
    def test_f_a_mirrored_symbol_gives_the_same_nets_as_kicad(self) -> None:
        assert KiSchematic is not None
        with tempfile.TemporaryDirectory() as tmp:
            t = Path(tmp)
            shutil.copytree(STORED, t / "m")
            path = t / "m" / "busy_light.kicad_sch"
            original = _kicad_netlist(path, t / "a.net")
            ks = KiSchematic.from_file(str(path))
            target = next(
                x for x in ks.schematicSymbols
                if any(p.key == "Reference" and p.value == "R6" for p in x.properties)
            )  # fmt: skip
            self.assertEqual(target.position.angle, 0)
            target.mirror = "x"
            ks.to_file(str(path))
            mirrored = _kicad_netlist(path, t / "b.net")
            self.assertNotEqual(mirrored, original, "mirroring R6 must change the connectivity")
            self.assertEqual(
                netlist.compare(Nets(sch.load(path)), netlist.load_netlist(t / "b.net")), []
            )


# Native KiCad constraints that could replace a quality rule (F of ADR-0029). `loaded` is what KiCad
# 10.0.8 does with a rule file holding the rule: True = the file is loaded (the sentinel fires).
# The unit suffix "deg" is rejected: KiCad wants a plain number for an angle.
NATIVE: dict[str, tuple[str, bool, str]] = {
    "RQ-02 track_angle (min 150)": ("(constraint track_angle (min 150))", True, "RQ-02"),
    "RQ-02 track_angle (min 150deg)": ("(constraint track_angle (min 150deg))", False, "RQ-02"),
    "RQ-04 track_segment_length": ("(constraint track_segment_length (min 20mm))", True, "RQ-04"),
    "RQ-06 length": ("(constraint length (max 1mm))", True, "RQ-06"),
    "RQ-06 skew": ("(constraint skew (max 0.1mm))", True, "RQ-06"),
    "RQ-06 via_count": ("(constraint via_count (max 0))", True, "RQ-06"),
    "RQ-06 diff_pair_gap": ("(constraint diff_pair_gap (min 5mm))", True, "RQ-06"),
    "RQ-06 diff_pair_uncoupled": ("(constraint diff_pair_uncoupled (max 0mm))", True, "RQ-06"),
}


@needs_kicad
class NativeConstraintTests(unittest.TestCase):
    """(e) which native constraint names KiCad loads (recorded; not a strict-file criterion)."""

    def test_e_native_constraint_names_are_loaded_or_rejected_as_recorded(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            board = make_canary.build_floor_board(Path(tmp) / "b")
            for label, (body, loaded, _rq) in NATIVE.items():
                with self.subTest(label):
                    dru = f'(version 1)\n(rule "native" {body} (condition "A.Type == \'Track\'"))\n'
                    report = _drc(board, dru + drc_strict.SENTINEL_RULE, Path(tmp) / "n.json")
                    _clean, sentinel = drc_strict.strip_sentinel(report)
                    self.assertEqual(sentinel > 0, loaded, f"{label}: KiCad changed its behaviour")


if __name__ == "__main__":
    unittest.main()
