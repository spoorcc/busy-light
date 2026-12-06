# SPDX-License-Identifier: Apache-2.0
"""Pick the best of several routing runs (Freerouting is not deterministic, so runs differ).

Usage: python3 pcb_pick.py <out dir> <run dir> [<run dir> ...]
Each run dir holds a/final.kicad_pcb and a/drc_final.json (written by run_pcb.sh). The score of a run is
(unconnected items, FAIL lines of the strict gate, hard findings, failed copper checks (plan 11 S3; 0 under r58), placement-rule misses (RV-019 G6), power nets over target, then the tidiness key of pcb_quality.py); the lowest wins, the first listed run on a tie. The files of the
winner are copied to <out dir>/best/ and a table of all runs is printed. Exit 0 when the winner has no unconnected item,
no strict FAIL, no hard finding and no failed copper check, else 1.
"""
from __future__ import annotations

import json
import shutil
import sys
from pathlib import Path

HARD = ("clearance", "track_width", "via_dangling", "hole_clearance", "hole_to_hole", "copper_edge_clearance",
        "shorting_items", "isolated_copper", "min_through_hole", "annular_width", "starved_thermal")
TRACK = ("track_dangling", "track_not_centered_on_via")


def score(drc: dict) -> tuple[int, int, int]:
    """(unconnected items, hard findings, track findings) of one DRC report (kicad-cli JSON)."""
    kinds = [v["type"] for v in drc.get("violations", [])]
    return (len(drc.get("unconnected_items", [])), sum(k in HARD for k in kinds), sum(k in TRACK for k in kinds))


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
    """`copper_failed` of the document of pcb_layout_check.py; 0 when the key is absent (profile r58)."""
    return int(doc.get("copper_failed", 0))


def copper_fails(board: Path) -> int:
    """Failed copper checks (`strip`, `vias`) of one board; 99 when the document is unreadable. Under r58 the value is 0."""
    d = layout_doc(board)
    try:
        return copper_failed_from(d)
    except (TypeError, AttributeError, ValueError):
        print("copper checks not measured for %s" % board, file=sys.stderr)
        return 99


def pick(runs: list[Path], gate=None, tidy=None, power=None, layout=None, copper=None) -> tuple[Path | None, list[tuple[Path, tuple[int, int, int] | None]]]:
    rows = []
    for r in runs:
        f = r / "a" / "drc_final.json"
        sc = score(json.loads(f.read_text(encoding="utf-8"))) if f.exists() and (r / "a" / "final.kicad_pcb").exists() else None
        if sc is not None and gate is not None:                  # the strict gate decides between runs with the same open items
            sc = (sc[0], gate(r / "a" / "final.kicad_pcb"), sc[1])
        if sc is not None and copper is not None:                # a failed copper check ranks after the hard findings (index 3)
            sc = sc + (copper(r / "a" / "final.kicad_pcb"),)
        if sc is not None and layout is not None:                # a missed placement rule ranks after the gate and before the power nets
            sc = sc + (layout(r / "a" / "final.kicad_pcb"),)
        if sc is not None and power is not None:                 # a net over the drop target or without a path ranks after the gate
            sc = sc + (power(r / "a" / "final.kicad_pcb"),)
        if sc is not None and tidy is not None:                  # tidiness (pcb_quality.rank_key) breaks the remaining ties
            sc = sc + tuple(tidy(r / "a" / "final.kicad_pcb"))
        rows.append((r, sc))
    ok = [(s, i) for i, (_, s) in enumerate(rows) if s is not None]
    return (rows[min(ok)[1]][0] if ok else None), rows


def tidiness(board: Path) -> tuple:
    """Tie-break key of one board (pcb_quality.rank_key); needs pcbnew, so it is only used from main()."""
    try:
        import pcb_quality
        return pcb_quality.rank_key(pcb_quality.board_metrics(str(board)))
    except Exception as e:                                       # unreadable board: rank it last among equals, say so
        print("tidiness not measured for %s: %s" % (board, str(e)[:80]), file=sys.stderr)
        return (float("inf"),) * 4


def main(argv: list[str]) -> int:
    out, runs = Path(argv[1]), [Path(a) for a in argv[2:]]
    best, rows = pick(runs, gate=strict_fails, tidy=tidiness, power=power_fails, layout=layout_misses, copper=copper_fails)
    for r, s in rows:
        print("%-40s %s" % (r.name, "no result" if s is None else "unconnected %d, strict FAIL %d, hard %d, copper checks %d, rule misses %d, power FAIL %d" % s[:6] + (", tidy %s" % (s[6:],) if len(s) > 6 else "")))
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
    for f in (best / "a").glob("*-lib-table"):                      # fp-lib-table, sym-lib-table: the board needs them to find its libraries
        shutil.copy2(f, dst / f.name)
    for d in (best / "a").glob("*.pretty"):
        shutil.copytree(d, dst / d.name)
    (dst / "chosen_run.txt").write_text(best.name + "\n", encoding="utf-8")
    (dst / "chosen_path.txt").write_text(str(best) + "\n", encoding="utf-8")        # the run folder as given: batches reuse run1 to run4
    s = dict(rows)[best]
    print("best:", best, "->", dst)
    return 0 if s[0] == 0 and s[1] == 0 and s[2] == 0 and s[3] == 0 else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv))
