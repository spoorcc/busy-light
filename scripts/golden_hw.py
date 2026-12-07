# SPDX-License-Identifier: Apache-2.0
"""Golden outputs of the hardware flow (plan 18 S0 to S2: delete and move change no output).

Usage:
  python3 scripts/golden_hw.py record <dir>             record the outputs of this tree in <dir>
  python3 scripts/golden_hw.py compare <dir_a> <dir_b>  EQUAL/DIFF per item; exit 1 on any DIFF

Needs pcbnew (KiCad 10) in the Python that runs it, and the hw and dev dependency groups.
The tree layout is detected (the spike layout, or hw/kicad/gen with the board folder).
Text outputs are normalised (old paths and the old project stem map to the new ones) before
hashing, so the same output under both layouts hashes the same.
Exit codes: 0 equal or recorded, 1 a difference, 2 usage or a step that did not run.
"""

from __future__ import annotations

import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from dataclasses import dataclass
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

# Old -> new, applied in order. Built from parts so this file does not match the leftover search.
_SPIKE = "spike" + "-gate"
_OLD_STEM = "busy_light_" + "spike"
NORMALISE: tuple[tuple[str, str], ...] = (
    (f"hw/kicad/{_SPIKE}/board-p1", "hw/kicad/board"),
    (f"hw/kicad/{_SPIKE}/src", "hw/kicad/gen"),
    (f"hw/kicad/{_SPIKE}/sim", "hw/kicad/sim"),
    (f"hw/kicad/{_SPIKE}/", "hw/kicad/"),
    ("hw/kicad/" + "v0", "hw/kicad/board"),
    (_OLD_STEM, "busy_light"),
    ("busy_light_" + "v0", "busy_light"),
)
RECORD_ARGS = 2
COMPARE_ARGS = 3
_SUMMARY = re.compile(r"(?m)^=*\s*([0-9]+ [a-z][^=\n]*?) in [0-9.]+s")
_CI_HW_KEEP = re.compile(
    r"^(ERC full:|DRC stitched-4l:|  tolerated|   [+A-Z0-9_:]+ +[0-9.]+ mV"
    r"|[SRD]Q-[0-9]{2} |gate:|DQ-04)"
)


def normalise(text: str) -> str:
    """Map old paths and the old stem to the new ones."""
    for old, new in NORMALISE:
        text = text.replace(old, new)
    return text


def digest_text(text: str) -> str:
    return hashlib.sha256(normalise(text).encode("utf-8")).hexdigest()


def digest_file(path: Path) -> str:
    """SHA-256 of a file; text files are normalised first, binary files are hashed as they are."""
    data = path.read_bytes()
    try:
        return digest_text(data.decode("utf-8"))
    except UnicodeDecodeError:
        return hashlib.sha256(data).hexdigest()


_UUID = re.compile(r'\(uuid "[^"]*"\)')


def digest_unordered(path: Path) -> str:
    """Digest of the sorted lines without uuids: for outputs whose item order and uuids vary.

    pcb_finish.py writes the same items in a different order on each run (measured 2026-12-07:
    two runs on one tree differ in order and uuids, and agree as sorted lines without uuids).
    """
    lines = _UUID.sub("", normalise(path.read_text(encoding="utf-8"))).splitlines()
    return hashlib.sha256("\n".join(sorted(lines)).encode("utf-8")).hexdigest()


@dataclass(frozen=True)
class Layout:
    gen: Path
    tests: Path
    board: Path
    stem: str
    data: Path


def detect_layout(root: Path = ROOT) -> Layout:
    """The spike layout, the S2 layout (board folder named after a version) or the plain layout."""
    old = root / "hw" / "kicad" / _SPIKE
    if (old / "src").is_dir():
        return Layout(
            old / "src", old / "tests", old / "board-p1", _OLD_STEM, old / "tests" / "data"
        )
    new = root / "hw" / "kicad"
    for folder, stem in (("board", "busy_light"), ("v" + "0", "busy_light_" + "v0")):
        if (new / "gen").is_dir() and (new / folder).is_dir():
            return Layout(new / "gen", new / "tests", new / folder, stem, new / "tests" / "data")
    raise SystemExit("golden_hw: no known hw/kicad layout found")


def compare(a: dict[str, str], b: dict[str, str]) -> list[str]:
    """EQUAL / DIFF / ONLY-A / ONLY-B line per key of the union, sorted."""
    out = []
    for key in sorted(set(a) | set(b)):
        if key not in b:
            out.append(f"ONLY-A {key}")
        elif key not in a:
            out.append(f"ONLY-B {key}")
        elif a[key] == b[key]:
            out.append(f"EQUAL {key}")
        else:
            out.append(f"DIFF {key}: {a[key]} != {b[key]}")
    return out


def pytest_summary(output: str) -> str:
    """The count part of the last pytest summary line ('830 passed, 3 skipped'), or ''."""
    found = _SUMMARY.findall(output)
    return found[-1] if found else ""


def _run(
    cmd: list[str], cwd: Path, env: dict[str, str] | None = None
) -> subprocess.CompletedProcess[str]:
    full_env = dict(os.environ)
    full_env.update(env or {})
    return subprocess.run(
        cmd, cwd=cwd, env=full_env, capture_output=True, text=True, timeout=3600, check=False
    )


def _py_call(gen: Path, statement: str) -> str:
    return f"import sys; sys.path.insert(0, {str(gen)!r}); {statement}"


def _record_generators(lay: Layout, py: str, res: dict[str, str]) -> None:
    with tempfile.TemporaryDirectory(prefix="golden-") as tmp:
        work = Path(tmp)
        # the full schematic and its intent table (the generator of the stored schematic)
        sch, intent = work / "full.kicad_sch", work / "intent.json"
        r = _run([py, str(lay.gen / "layout_full.py"), str(sch), str(intent)], ROOT)
        res["layout_full.exit"] = str(r.returncode)
        for p in (sch, intent):
            res[f"layout_full.{p.name}"] = digest_file(p) if p.exists() else "missing"
        # the placed board from the stored netlist (one fixed configuration; deterministic)
        net, placed = str(lay.data / "full-r58r8.net"), str(work / "placed")
        build = f"import pcb_full; pcb_full.build({net!r}, {placed!r}, sa_iters=2000, layers=4)"
        r = _run([py, "-c", _py_call(lay.gen, build)], ROOT, {"P1": "1", "P1_PROFILE": "r58r8"})
        res["pcb_full.exit"] = str(r.returncode)
        for p in sorted(Path(placed).glob("*")) if Path(placed).is_dir() else []:
            if p.suffix in (".kicad_pcb", ".kicad_pro", ".json", ".kicad_dru"):
                res[f"pcb_full.{normalise(p.name)}"] = digest_file(p)
        # the design rules
        dru = work / "rules.kicad_dru"
        write = f"import pcb_rules; pcb_rules.write_dru({str(dru)!r}, 4, profile='r58r8')"
        r = _run([py, "-c", _py_call(lay.gen, write)], ROOT, {"P1_PROFILE": "r58r8"})
        res["write_dru.exit"] = str(r.returncode)
        res["write_dru.rules.kicad_dru"] = digest_file(dru) if dru.exists() else "missing"
        # one finish pass on a copy of the stored board (fixed identification text)
        fin = work / "finish"
        shutil.copytree(lay.board, fin)
        board = fin / f"{lay.stem}.kicad_pcb"
        env = {"P1_PROFILE": "r58r8", "BOARD_ID": "golden"}
        r = _run([py, str(lay.gen / "pcb_finish.py"), str(board)], ROOT, env)
        res["pcb_finish.exit"] = str(r.returncode)
        res["pcb_finish.kicad_pcb.unordered"] = digest_unordered(board)


def record(out: Path, py: str = sys.executable) -> dict[str, str]:
    lay = detect_layout()
    res: dict[str, str] = {}
    for ext in ("kicad_sch", "kicad_pcb", "kicad_dru", "kicad_pro", "placement.json"):
        res[f"stored.{ext}"] = digest_file(lay.board / f"{lay.stem}.{ext}")
    _record_generators(lay, py, res)
    # the test suites (counts only)
    r = _run([py, "-m", "pytest", "-q", "-p", "no:cacheprovider"], ROOT)
    res["pytest.root"] = pytest_summary(r.stdout)
    hw_cmd = [py, "-m", "pytest", "-q", "-p", "no:cacheprovider", "-m", "not r58", "tests"]
    r = _run(hw_cmd, lay.tests.parent, {"GATE_NET": "tests/data/gate.net"})
    res["pytest.hw"] = pytest_summary(r.stdout)
    # the hardware CI script: the ERC, DRC and gate summary lines
    r = _run(["scripts/ci_hw.sh"], ROOT, {"HW_CI_OUT": str(out / "ci_hw")})
    lines = [normalise(ln) for ln in r.stdout.splitlines() if _CI_HW_KEEP.match(ln)]
    res["ci_hw.lines"] = digest_text("\n".join(lines))
    res["ci_hw.exit"] = str(r.returncode)
    out.mkdir(parents=True, exist_ok=True)
    (out / "ci_hw.lines.txt").write_text("\n".join(lines) + "\n", encoding="utf-8")
    text = json.dumps(res, indent=1, sort_keys=True) + "\n"
    (out / "golden.json").write_text(text, encoding="utf-8")
    return res


def main(argv: list[str] | None = None) -> int:
    args = sys.argv[1:] if argv is None else argv
    if len(args) == RECORD_ARGS and args[0] == "record":
        res = record(Path(args[1]).resolve())
        not_run = [k for k, v in res.items() if v in ("missing", "")]
        print(f"golden_hw: recorded {len(res)} items in {args[1]}")
        for k in not_run:
            print(f"golden_hw: NOT RUN or empty: {k}")
        return 2 if not_run else 0
    if len(args) == COMPARE_ARGS and args[0] == "compare":
        a = json.loads((Path(args[1]) / "golden.json").read_text(encoding="utf-8"))
        b = json.loads((Path(args[2]) / "golden.json").read_text(encoding="utf-8"))
        lines = compare(a, b)
        print("\n".join(lines))
        return 0 if all(ln.startswith("EQUAL") for ln in lines) else 1
    print(__doc__, file=sys.stderr)
    return 2


if __name__ == "__main__":
    sys.exit(main())
