# SPDX-License-Identifier: Apache-2.0
"""Tests for the best-of-N choice of routing runs (plan 22 S3 item 10: key order, exit rule and command line)."""
import io
import json
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "gen"))
import pcb_pick as K  # noqa: E402


def drc(unconnected=0, **kinds):
    return {"unconnected_items": [{}] * unconnected,
            "violations": [{"type": k} for k, n in kinds.items() for _ in range(n)]}


def make(tmp, name, report):
    a = Path(tmp, name, "a")
    a.mkdir(parents=True)
    (a / "final.kicad_pcb").write_text("x")
    if report is not None:
        (a / "drc_final.json").write_text(json.dumps(report))
    return a.parent


def by_name(table):
    """A callable on a run folder or a board path that reads `table[run name]`."""
    def f(p):
        p = Path(p)
        return table[p.name if p.name.startswith("r") else p.parent.parent.name]
    return f


class KeyOrder(unittest.TestCase):
    """(gate_not_run, gate_failing_rules, strict_drc_count, power_fails, layout_misses, copper_fails, unconnected, tidiness)."""

    def run_pick(self, **tables):
        with tempfile.TemporaryDirectory() as t:
            runs = [make(t, n, drc(tables.get("unc", {}).get(n, 0))) for n in ("r1", "r2", "r3")]
            kw = {k: by_name(v) for k, v in tables.items() if k != "unc"}
            best, rows = K.pick(runs, **kw)
            return best.name, {r.name: s for r, s in rows}

    def test_a_run_with_a_rule_not_run_loses_to_one_with_failing_rules(self):
        best, rows = self.run_pick(gate=dict(r1=(1, 0), r2=(0, 5), r3=(0, 7)))
        self.assertEqual(best, "r2")
        self.assertEqual(rows["r1"][:2], (1, 0))

    def test_failing_gate_rules_come_before_the_strict_count(self):
        best, _ = self.run_pick(gate=dict(r1=(0, 3), r2=(0, 2), r3=(0, 4)), strict=dict(r1=0, r2=9, r3=0))
        self.assertEqual(best, "r2")

    def test_strict_count_comes_before_power_layout_copper_unconnected_and_tidiness(self):
        best, rows = self.run_pick(gate=dict(r1=(0, 1), r2=(0, 1), r3=(0, 1)), strict=dict(r1=2, r2=1, r3=3),
                                   power=dict(r1=0, r2=9, r3=0), layout=dict(r1=0, r2=9, r3=0), copper=dict(r1=0, r2=9, r3=0),
                                   unc=dict(r2=40), tidy=dict(r1=(0,), r2=(9,), r3=(0,)))
        self.assertEqual(best, "r2")
        self.assertEqual(rows["r2"], (0, 1, 1, 9, 9, 9, 40, 9))

    def test_power_then_layout_then_copper_then_unconnected_then_tidiness(self):
        base = dict(gate=dict(r1=(0, 0), r2=(0, 0), r3=(0, 0)), strict=dict(r1=0, r2=0, r3=0))
        best, _ = self.run_pick(**base, power=dict(r1=1, r2=0, r3=0), layout=dict(r1=0, r2=2, r3=1))
        self.assertEqual(best, "r3")
        best, _ = self.run_pick(**base, power=dict(r1=0, r2=0, r3=0), layout=dict(r1=1, r2=1, r3=1), copper=dict(r1=1, r2=0, r3=1))
        self.assertEqual(best, "r2")
        best, _ = self.run_pick(**base, copper=dict(r1=0, r2=0, r3=0), unc=dict(r1=2, r2=1, r3=1), tidy=dict(r1=(0,), r2=(5,), r3=(3,)))
        self.assertEqual(best, "r3")

    def test_first_listed_run_wins_a_tie_and_a_run_without_a_report_has_no_key(self):
        with tempfile.TemporaryDirectory() as t:
            runs = [make(t, "r1", drc(0)), make(t, "r2", drc(0)), make(t, "r3", None)]
            best, rows = K.pick(runs)
            self.assertEqual(best.name, "r1")
            self.assertIsNone(dict(rows)[runs[2]])

    def test_no_run_finished(self):
        with tempfile.TemporaryDirectory() as t:
            best, _ = K.pick([make(t, "r1", None)])
            self.assertIsNone(best)


class ExitRule(unittest.TestCase):
    def test_winner_ok_needs_no_not_run_no_strict_and_no_unconnected(self):
        self.assertTrue(K.winner_ok((0, 4, 0, 0, 0, 0, 0)))          # failing gate rules alone do not stop an unfinished board
        self.assertFalse(K.winner_ok((1, 0, 0, 0, 0, 0, 0)))
        self.assertFalse(K.winner_ok((0, 0, 1, 0, 0, 0, 0)))
        self.assertFalse(K.winner_ok((0, 0, 0, 0, 0, 0, 1)))

    def patches(self, gate, strict, unconnected):
        return (mock.patch.object(K, "gate_counts", lambda *a, **k: gate), mock.patch.object(K, "strict_fails", lambda b, p="x": strict),
                mock.patch.object(K, "tidiness", lambda b: (0,)), mock.patch.object(K, "power_fails", lambda b: 0),
                mock.patch.object(K, "layout_misses", lambda b: 0), mock.patch.object(K, "copper_fails", lambda b: 0))

    def main(self, gate, strict, unc):
        with tempfile.TemporaryDirectory() as t:
            runs = [make(t, "r1", drc(unc))]
            buf = io.StringIO()
            ps = self.patches(gate, strict, unc)
            with ps[0], ps[1], ps[2], ps[3], ps[4], ps[5], redirect_stdout(buf):
                rc = K.main(["x", t, "--full", t, "--policy", "p.json", "--known-open", "k.json", "--layers", "2"] + [str(r) for r in runs])
            return rc, buf.getvalue(), Path(t, "best", "chosen_run.txt").exists()

    def test_exit_codes(self):
        self.assertEqual(self.main((0, 0), 0, 0)[0], 0)
        self.assertEqual(self.main((0, 3), 0, 0)[0], 0)
        self.assertEqual(self.main((1, 0), 0, 0)[0], 1)
        self.assertEqual(self.main((0, 0), 2, 0)[0], 1)
        self.assertEqual(self.main((0, 0), 0, 1)[0], 1)

    def test_the_table_names_each_part_of_the_key_and_the_winner_is_copied(self):
        rc, out, copied = self.main((0, 3), 0, 0)
        for name in ("gate not run 0", "gate rules failing 3", "strict FAIL 0", "unconnected 0"):
            self.assertIn(name, out)
        self.assertTrue(copied)


class CommandLine(unittest.TestCase):
    def test_out_is_positional_and_runs_take_one_or_more_folders(self):
        a = K.parse(["out", "--full", "f", "--policy", "p", "--known-open", "k", "r1", "r2"])
        self.assertEqual((a.out, a.full, a.policy, a.known_open, a.layers, a.runs),
                         (Path("out"), Path("f"), Path("p"), Path("k"), 4, [Path("r1"), Path("r2")]))
        self.assertEqual(K.parse(["out", "--full", "f", "--policy", "p", "--known-open", "k", "--layers", "2", "r"]).layers, 2)

    def test_the_gate_inputs_are_required(self):
        for argv in (["out", "r1"], ["out", "--full", "f", "--policy", "p", "r1"], ["out", "--full", "f", "--policy", "p", "--known-open", "k"]):
            with self.assertRaises(SystemExit), redirect_stdout(io.StringIO()), mock.patch("sys.stderr", io.StringIO()):
                K.parse(argv)

    def test_a_layer_count_other_than_2_or_4_is_refused(self):
        with self.assertRaises(SystemExit), mock.patch("sys.stderr", io.StringIO()):
            K.parse(["out", "--full", "f", "--policy", "p", "--known-open", "k", "--layers", "6", "r"])

    def test_the_gate_command_is_the_one_of_the_plan(self):
        with tempfile.TemporaryDirectory() as t:
            run = Path(t, "run3")
            (run / "a").mkdir(parents=True)
            seen = []

            def fake_run(cmd, **kw):
                seen.append(cmd)
                Path(cmd[cmd.index("--out") + 1]).write_text(json.dumps({"rules": {"SQ-01": {"status": "PASS"}, "RQ-02": {"status": "FAIL"},
                                                                                   "DQ-06": {"status": "FAIL"}, "SQ-09": {"status": "NOT RUN"}}}))
            with mock.patch.object(K.subprocess, "run", fake_run):
                got = K.gate_counts(run, Path("/full"), Path("/pol.json"), Path("/ko.json"), 2)
        self.assertEqual(got, (1, 2))                                    # one NOT RUN, two FAIL
        cmd = seen[0]
        self.assertEqual(cmd[1], "-I")
        self.assertEqual([cmd[i + 1] for i, c in enumerate(cmd) if c == "--only"], ["sch", "pcb", "dq"])
        for flag, value in (("--policy", "/pol.json"), ("--known-open", "/ko.json"), ("--drc-profile", "stitched-2l"),
                            ("--netlist", "/full/kicad.net"), ("--sch", str(run / "a" / "busy_light.kicad_sch")),
                            ("--pcb", str(run / "a" / "final.kicad_pcb")), ("--pro", str(run / "a" / "final.kicad_pro")),
                            ("--dru", str(run / "a" / "final.kicad_dru")), ("--drc-report", str(run / "a" / "drc_final.json")),
                            ("--out", str(run / "a" / "gate.json"))):
            self.assertEqual(cmd[cmd.index(flag) + 1], value, flag)

    def test_a_gate_without_a_report_counts_99(self):
        with tempfile.TemporaryDirectory() as t:
            run = Path(t, "run1")
            (run / "a").mkdir(parents=True)
            with mock.patch.object(K.subprocess, "run", lambda *a, **k: None), mock.patch("sys.stderr", io.StringIO()):
                self.assertEqual(K.gate_counts(run, Path("/f"), Path("/p"), Path("/k"), 4), (99, 99))


class Helpers(unittest.TestCase):
    def test_unconnected_counts_the_items(self):
        self.assertEqual(K.unconnected(drc(2, clearance=1)), 2)

    def test_power_fails_counts_nets_over_target_and_an_infinite_drop(self):
        out = '{"nets": {"a": {"within_50mv": true}, "b": {"within_50mv": false, "drop_mv": Infinity}}}'
        self.assertEqual(K.power_fails_from(out), 1)
        self.assertEqual(K.power_fails_from("no json"), 99)

    def test_power_fails_counts_a_path_through_thin_track(self):
        out = '{"nets": {"a": {"within_50mv": true, "full_width_path": false}, "b": {"within_50mv": true}}}'
        self.assertEqual(K.power_fails_from(out), 1)

    def test_nominal_width_path_failure_counts_as_a_power_failure(self):
        out = json.dumps({"nets": {"VBUS": {"within_50mv": True, "full_width_path": True, "nominal_width_path": False},
                                   "+5V": {"within_50mv": True, "full_width_path": True}}})
        self.assertEqual(K.power_fails_from(out), 1)

    def test_layout_misses_and_copper_fails_are_99_when_unreadable(self):
        self.assertEqual(K.layout_misses(Path("/nonexistent/board.kicad_pcb")), 99)
        self.assertEqual(K.copper_fails(Path("/nonexistent/board.kicad_pcb")), 99)

    def test_copper_failed_from_reads_the_document(self):
        self.assertEqual(K.copper_failed_from({"copper_failed": 2}), 2)
        self.assertEqual(K.copper_failed_from({"rules": [], "missed": 0, "missing": 0}), 0)

    def test_chosen_path_is_the_run_folder_so_two_batches_do_not_clash(self):
        with tempfile.TemporaryDirectory() as t:
            c1, c2 = Path(t, "c1"), Path(t, "c2")
            c1.mkdir()
            c2.mkdir()
            runs = [make(str(c1), "run1", drc(3)), make(str(c2), "run1", drc(0))]
            ps = ExitRule().patches((0, 0), 0, 0)
            with ps[0], ps[1], ps[2], ps[3], ps[4], ps[5], redirect_stdout(io.StringIO()):
                K.main(["x", t, "--full", t, "--policy", "p", "--known-open", "k"] + [str(r) for r in runs])
            self.assertEqual(Path(t, "best", "chosen_path.txt").read_text().strip(), str(runs[1]))

    def test_the_winner_files_are_copied_with_the_libraries_and_the_gate_report(self):
        with tempfile.TemporaryDirectory() as t:
            run = make(t, "r1", drc(0))
            Path(run, "a", "CUSTOM.pretty").mkdir()
            Path(run, "a", "CUSTOM.pretty", "x.kicad_mod").write_text("x")
            Path(run, "a", "fp-lib-table").write_text("x")
            Path(run, "a", "gate.json").write_text("{}")
            ps = ExitRule().patches((0, 0), 0, 0)
            with ps[0], ps[1], ps[2], ps[3], ps[4], ps[5], redirect_stdout(io.StringIO()):
                K.main(["x", t, "--full", t, "--policy", "p", "--known-open", "k", str(run)])
            for f in ("CUSTOM.pretty/x.kicad_mod", "fp-lib-table", "gate.json", "final.kicad_pcb"):
                self.assertTrue(Path(t, "best", f).exists(), f)


if __name__ == "__main__":
    unittest.main()
