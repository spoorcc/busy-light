# SPDX-License-Identifier: Apache-2.0
"""Pick the best of several routing runs (Freerouting is not deterministic, so runs differ).

Usage: python3 pcb_pick.py <out dir> --full <dir> --policy <file> --known-open <file> [--layers 4] <run dir> [<run dir> ...]
Each run dir holds a/final.kicad_pcb, a/drc_final.json and the other files of run_pcb.sh. The key of a run (plan 22 S3 item 10;
the lowest wins, the first listed run on a tie) is
  (gate_not_run, gate_failing_rules, strict_drc_count, power_fails, layout_misses, copper_fails, unconnected, tidiness...)
with `gate_not_run` and `gate_failing_rules` the numbers of rules with the status NOT RUN and FAIL in the JSON of
`scripts/hwq/gate.py --only sch --only pcb --only dq` on the run (a run with a NOT RUN rule is never picked while another
run has none), `strict_drc_count` the FAIL lines of `kicad_strict.py` for the profile stitched-<layers>l, and the others as
before (pcb_power_check.py, pcb_layout_check.py, DRC `unconnected_items`, the tidiness key of pcb_quality.py). On unfinished
runs DQ-06 and DQ-07 fail alike for every run, so they do not change the order. The files of the winner are copied to
<out dir>/best/ and a table of all runs is printed. Exit 0 when the winner has no NOT RUN rule, no strict finding and no
unconnected item, else 1.
"""
from __future__ import annotations

import argparse
import json
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
GATE = ROOT / "scripts" / "hwq" / "gate.py"
KEY_NAMES = ("gate not run", "gate rules failing", "strict FAIL", "power FAIL", "rule misses", "copper checks", "unconnected")


def unconnected(drc: dict) -> int:
    """Unconnected items of one DRC report (kicad-cli JSON)."""
    return len(drc.get("unconnected_items", []))


def strict_fails(board: Path, profile: str = "stitched-4l") -> int:
    """Number of FAIL lines of the strict gate (kicad_strict.py drc) for one board; the environment decides the mode."""
    import subprocess
    out = subprocess.run([sys.executable, str(Path(__file__).resolve().parent / "kicad_strict.py"), "drc", str(board), profile],
                         capture_output=True, text=True, check=False)
    return sum(1 for ln in (out.stdout + out.stderr).splitlines() if ln.lstrip().startswith("FAIL"))


def power_fails_from(text: str) -> int:
    """Number of power nets over their drop target in the output of pcb_power_check.py (an infinite drop counts), or whose
    current needs a track narrower than the full-width rule (`full_width_path` false, batch p1b7), or whose main path has a track narrower than
    the net's width (`nominal_width_path` false, VBUS and VBUS_IC, plan 08 R4 (e)); 99 when unreadable."""
    try:
        d = json.loads(text[text.index("{"):text.rindex("}") + 1])
        return sum(1 for v in d["nets"].values()
                   if not v["within_50mv"] or v.get("full_width_path") is False or v.get("nominal_width_path") is False)
    except (ValueError, KeyError, TypeError):
        return 99


def power_fails(board: Path) -> int:
    """Power-check failures of one board (pcb_power_check.py); the picker found ring15 run 1 without a +5V path before this existed."""
    import subprocess
    out = subprocess.run([sys.executable, str(Path(__file__).resolve().parent / "pcb_power_check.py"), str(board)],
                         capture_output=True, text=True, check=False)
    n = power_fails_from(out.stdout)
    if n == 99:
        print("power check not measured for %s" % board, file=sys.stderr)
    return n


_DOC_CACHE: dict = {}


def layout_doc(board: Path) -> dict | None:
    """The JSON document of pcb_layout_check.py for one board (cached per file and modification time), or None."""
    import subprocess
    import tempfile
    try:
        key = (str(board), board.stat().st_mtime_ns)
    except OSError:
        key = (str(board), None)
    if key in _DOC_CACHE:
        return _DOC_CACHE[key]
    doc = None
    with tempfile.TemporaryDirectory() as t:
        js = Path(t) / "rules.json"
        subprocess.run([sys.executable, str(Path(__file__).resolve().parent / "pcb_layout_check.py"), str(board), "--json", str(js)],
                       capture_output=True, text=True, check=False)
        try:
            doc = json.loads(js.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            doc = None
    _DOC_CACHE[key] = doc
    return doc


def layout_misses(board: Path) -> int:
    """Placement rules missed or not measurable on one board (pcb_layout_check.py): a routed board that breaks a rule must not beat one
    that meets it (RV-019 G6: the picker ignored the rules, and run_pcb.sh routes a placement that missed them); 99 when unreadable.
    A missing copper item counts in `missing`."""
    d = layout_doc(board)
    try:
        return int(d["missed"]) + int(d["missing"])
    except (TypeError, KeyError, ValueError):
        print("placement rules not measured for %s" % board, file=sys.stderr)
        return 99


def copper_failed_from(doc: dict) -> int:
    """`copper_failed` of the document of pcb_layout_check.py; 0 when the key is absent (a document of before plan 20)."""
    return int(doc.get("copper_failed", 0))


def copper_fails(board: Path) -> int:
    """Failed copper checks (`strip`, `vias`) of one board; 99 when the document is unreadable."""
    d = layout_doc(board)
    try:
        return copper_failed_from(d)
    except (TypeError, AttributeError, ValueError):
        print("copper checks not measured for %s" % board, file=sys.stderr)
        return 99


def tidiness(board: Path) -> tuple:
    """Tie-break key of one board (pcb_quality.rank_key); needs pcbnew, so it is only used from main()."""
    try:
        import pcb_quality
        return pcb_quality.rank_key(pcb_quality.board_metrics(str(board)))
    except Exception as e:                                       # unreadable board: rank it last among equals, say so
        print("tidiness not measured for %s: %s" % (board, str(e)[:80]), file=sys.stderr)
        return (float("inf"),) * 4


def gate_counts(run: Path, full: Path, policy: Path, known_open: Path, layers: int) -> tuple[int, int]:
    """(rules NOT RUN, rules FAIL) of the quality gate on the board of one run (groups sch, pcb and dq); (99, 99) when the
    gate gives no report. The command is the one of plan 22 S3 item 10."""
    a = run / "a"
    out = a / "gate.json"
    out.unlink(missing_ok=True)
    cmd = [sys.executable, "-I", str(GATE), "--only", "sch", "--only", "pcb", "--only", "dq", "--policy", str(policy),
           "--sch", str(a / "busy_light.kicad_sch"), "--pcb", str(a / "final.kicad_pcb"), "--pro", str(a / "final.kicad_pro"),
           "--dru", str(a / "final.kicad_dru"), "--netlist", str(full / "kicad.net"), "--known-open", str(known_open),
           "--drc-profile", "stitched-%dl" % layers, "--drc-report", str(a / "drc_final.json"), "--out", str(out),
           "--root", str(ROOT)]
    subprocess.run(cmd, capture_output=True, text=True, check=False, cwd=str(ROOT))
    try:
        rules = json.loads(out.read_text(encoding="utf-8"))["rules"]
    except (OSError, ValueError, KeyError):
        print("gate not run for %s" % run, file=sys.stderr)
        return 99, 99
    return (sum(1 for r in rules.values() if r["status"] == "NOT RUN"), sum(1 for r in rules.values() if r["status"] == "FAIL"))


def pick(runs: list[Path], gate=None, strict=None, power=None, layout=None, copper=None, tidy=None):
    """Key of every run and the winner. `gate(run dir)` gives (not run, failing); `strict(board)`, `power(board)`, `layout(board)`
    and `copper(board)` give counts; `tidy(board)` the tidiness tuple; a missing callable counts 0. A run without a DRC report or
    board has no key (None)."""
    rows = []
    for r in runs:
        f = r / "a" / "drc_final.json"
        board = r / "a" / "final.kicad_pcb"
        if not (f.exists() and board.exists()):
            rows.append((r, None))
            continue
        not_run, failing = gate(r) if gate is not None else (0, 0)
        key = (not_run, failing, strict(board) if strict else 0, power(board) if power else 0, layout(board) if layout else 0,
               copper(board) if copper else 0, unconnected(json.loads(f.read_text(encoding="utf-8"))))
        if tidy is not None:
            key = key + tuple(tidy(board))
        rows.append((r, key))
    ok = [(s, i) for i, (_, s) in enumerate(rows) if s is not None]
    return (rows[min(ok)[1]][0] if ok else None), rows


def winner_ok(key: tuple[int, ...]) -> bool:
    """Exit rule: no NOT RUN rule, no strict DRC finding and no unconnected item."""
    return key[0] == 0 and key[2] == 0 and key[6] == 0


def parse(argv: list[str]) -> argparse.Namespace:
    ap = argparse.ArgumentParser(prog="pcb_pick.py", description="Pick the best of several routing runs (plan 22 S3 item 10).")
    ap.add_argument("out", type=Path, help="output folder; the winner goes to <out>/best")
    ap.add_argument("--full", type=Path, required=True, help="folder written by run_full.sh (kicad.net)")
    ap.add_argument("--policy", type=Path, required=True, help="quality gate policy file")
    ap.add_argument("--known-open", type=Path, required=True, dest="known_open", help="waiver file of the strict DRC")
    ap.add_argument("--layers", type=int, default=4, choices=(2, 4), help="copper layers (default 4)")
    ap.add_argument("runs", type=Path, nargs="+", help="run folders written by run_pcb.sh")
    return ap.parse_args(argv)


def main(argv: list[str]) -> int:
    args = parse(argv[1:])
    out, runs = args.out, args.runs
    profile = "stitched-%dl" % args.layers
    best, rows = pick(runs, gate=lambda r: gate_counts(r, args.full, args.policy, args.known_open, args.layers),
                      strict=lambda b: strict_fails(b, profile), tidy=tidiness, power=power_fails, layout=layout_misses,
                      copper=copper_fails)
    for r, s in rows:
        print("%-40s %s" % (r.name, "no result" if s is None else ", ".join("%s %d" % (n, v) for n, v in zip(KEY_NAMES, s))
                            + (", tidy %s" % (s[len(KEY_NAMES):],) if len(s) > len(KEY_NAMES) else "")))
    if best is None:
        print("no run finished")
        return 1
    dst = out / "best"
    shutil.rmtree(dst, ignore_errors=True)
    dst.mkdir(parents=True)
    for f in (best / "a").glob("final.*"):
        shutil.copy2(f, dst / f.name)
    for f in (best / "a").glob("drc_final.json"):
        shutil.copy2(f, dst / f.name)
    for f in (best / "a").glob("gate.json"):
        shutil.copy2(f, dst / f.name)
    for f in (best / "a").glob("*-lib-table"):                      # fp-lib-table, sym-lib-table: the board needs them to find its libraries
        shutil.copy2(f, dst / f.name)
    for d in (best / "a").glob("*.pretty"):
        shutil.copytree(d, dst / d.name)
    (dst / "chosen_run.txt").write_text(best.name + "\n", encoding="utf-8")
    (dst / "chosen_path.txt").write_text(str(best) + "\n", encoding="utf-8")        # the run folder as given: batches reuse run1 to run4
    s = dict(rows)[best]
    print("best:", best, "->", dst)
    return 0 if winner_ok(s) else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv))
