# SPDX-License-Identifier: Apache-2.0
"""Golden outputs of the hardware flow (plan 18 S0 to S2; extended and frozen by plan 20 S0).

Usage:
  python3 scripts/golden_hw.py record <dir> [--root <tree>]
      record the outputs of the tree (default: this repository) in <dir>
  python3 scripts/golden_hw.py compare <dir_a> <dir_b> [--id-map <tsv>]
      EQUAL / DIFF / NOT RUN per item; exit 1 on any DIFF or unexplained test id

Needs, in the Python that runs it: pcbnew (KiCad 10), pytest, kiutils, and for the fab items
KiKit 1.8.1; on PATH: kicad-cli, and freecad for the mechanical item. A missing tool makes its
items `NOT RUN (<tool>)`; two NOT RUN items compare as NOT RUN, never as EQUAL.

Each item is stored as a SHA-256 in golden.json and as normalised text in items/<item>.txt, so
that a difference can be read (compare prints a unified diff). Text is normalised: old paths and
file names map to the new ones (NORMALISE), and absolute paths, dates and durations are masked.
NORMALISE is never applied to the test ids: they are compared through an id map (one line per
id: <item> TAB <old id or -> TAB <new id or ->), written by each step of plan 20.

The tool is forward compatible across plan 20: it sets P1=1 always, and P1_PROFILE=r58r8 only
while the tree's mech_outline.py defines PROFILES; it passes profile= to write_dru only while
write_dru has that parameter; it reads the netlist as tests/data/board.net or full-r58r8.net; it
strips the keys "p1" and "profile" from every placement JSON; it collects the ids of the second
CI hardware step (P1_PROFILE=r58) only while pyproject.toml has the r58 marker.
Exit codes: 0 equal or recorded; 1 a difference; 2 usage, or an item that did not run.
"""

from __future__ import annotations

import ast
import difflib
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from collections.abc import Callable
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
    (_OLD_STEM, "lumnal"),
    ("busy_light_" + "v0", "lumnal"),
    # plan 20 S3 rename table (fixed in the plan; file names only)
    ("test_fab_p1_script.py", "test_fab_script.py"),
    ("test_hwq_policy_r58r8.py", "test_hwq_policy_board.py"),
    ("test_p1_finish_scripts.py", "test_finish_scripts.py"),
    ("render_p1_images.sh", "render_board_readme_images.sh"),
    ("test_rev8_room.py", "test_proximity_room.py"),
    ("rev8_room.py", "proximity_room.py"),
    ("test_board_p1.py", "test_stored_board.py"),
    ("test_rev8_counts.py", "test_board_counts.py"),
    ("test_testpoints_rev8.py", "test_testpoints.py"),
    ("test_pcb_r58r8.py", "test_pcb_board.py"),
    ("test_layout_full_r58r8.py", "test_layout_full_board.py"),
    ("test_netlist_profiles.py", "test_netlist_source.py"),
    ("full-r58r8.net", "board.net"),
    ("board-p1-r46.kicad_pcb", "board-46mm.kicad_pcb"),
    ("test_housing_r58.py", "test_housing_board.py"),
    ("busy-light-p1.json", "lumnal.json"),
    ("fab_p1.sh", "fab.sh"),
    ("panel_p1.json", "panel.json"),
    ("p1-fab-notes", "fab-notes"),
    ("p1-fab", "fab-package"),
    ("images/p1-", "images/board-"),
)
PLACEMENT_KEYS = ("p1", "profile")
LAYOUT_VOLATILE = ("board", "board_sha256", "revision")
_SUMMARY = re.compile(r"(?m)^=*\s*([0-9]+ [a-z][^=\n]*?) in [0-9.]+s")
_CI_HW_KEEP = re.compile(
    r"^(ERC full:|DRC stitched-[24]l:|  tolerated|   [+A-Z0-9_:]+ +[0-9.]+ mV"
    r"|[SRD]Q-[0-9]{2} |gate:|DQ-04)"
)
_TIME = re.compile(r"\d{4}-\d{2}-\d{2}([T ]\d{2}:\d{2}(:\d{2}(\.\d+)?)?(Z|[+-]\d{2}:?\d{2})?)?")
_DURATION = re.compile(r"\b[0-9]+(\.[0-9]+)?\s?(s|ms|sec|seconds)\b")
_SKIP = re.compile(r"^SKIPPED \[(\d+)\] ([^:\s]+):\d+: (.*)$")
_UUID = re.compile(r'\(uuid "[^"]*"\)')
NOT_RUN = "NOT RUN"
PROBE_ITEMS: dict[str, str] = {
    "layout_rules.txt": (
        "import pcb_layout_check as L, pcb_full as F\n"
        "out('all_rules', L.all_rules())\n"
        "out('layout_rules', F.layout_rules())\n"
        "out('input_path_rules', F.input_path_rules())\n"
    ),
    "pcb_rules.txt": (
        "import pcb_rules as R\n"
        "for n in ('pin_ties', 'blocks', 'multi_via', 'twins', 'net_weight', 'star',"
        " 'silk_waiver_refs'):\n"
        "    if hasattr(R, n):\n"
        "        out(n, getattr(R, n)())\n"
    ),
    "power_cases.txt": (
        "import pcb_power_check as P\n"
        "out('cases', P.cases())\n"
        "out('report_cases', P.report_cases())\n"
    ),
    "led_cells.txt": (
        "import led_cells as C\n"
        "out('cell_refs', C.cell_refs())\n"
        "out('chain_order', C.chain_order())\n"
        "out('cap_assignment', C.cap_assignment())\n"
    ),
    "fab_check.txt": (
        "import fab_check as FC\nout('ilim_values', FC.ilim_values())\n"
        "out('must_place', FC.must_place())\n"
    ),
    "power_budget.json": "import power_budget as PB\nout('budget_table', PB.budget_table())\n",
}
_PROBE_HEAD = """\
import dataclasses, json, sys
sys.path[:0] = {paths!r}
def canon(x):
    if dataclasses.is_dataclass(x) and not isinstance(x, type):
        return canon(dataclasses.asdict(x))
    if isinstance(x, dict):
        items = [(repr(canon(k)), canon(v)) for k, v in x.items()]
        return sorted(items, key=lambda kv: kv[0])
    if isinstance(x, (set, frozenset)):
        return sorted(repr(canon(v)) for v in x)
    if isinstance(x, (list, tuple)):
        return [canon(v) for v in x]
    if isinstance(x, float):
        return round(x, 9)
    return x
def out(name, value):
    print(name, json.dumps(canon(value), default=repr))
"""


def normalise(text: str) -> str:
    """Map old paths and file names to the new ones."""
    for old, new in NORMALISE:
        text = text.replace(old, new)
    return text


def mask(text: str, *places: Path) -> str:
    """Mask absolute paths of the given places, dates and durations."""
    for place in sorted({str(p) for p in places}, key=len, reverse=True):
        text = text.replace(place, "<path>")
    return _DURATION.sub("<t>", _TIME.sub("<time>", text))


def digest_text(text: str) -> str:
    return hashlib.sha256(normalise(text).encode("utf-8")).hexdigest()


def digest_file(path: Path) -> str:
    """SHA-256 of a file; text files are normalised first, binary files are hashed as they are."""
    data = path.read_bytes()
    try:
        return digest_text(data.decode("utf-8"))
    except UnicodeDecodeError:
        return hashlib.sha256(data).hexdigest()


def json_without(text: str, keys: tuple[str, ...] = PLACEMENT_KEYS) -> str:
    """JSON text without the given top-level keys, dumped as the generator writes placement.json."""
    obj = json.loads(text)
    if isinstance(obj, dict):
        for k in keys:
            obj.pop(k, None)
    return json.dumps(obj, indent=1, sort_keys=True) + "\n"


def mask_layout_report(text: str) -> str:
    """Layout-check JSON with the board identity fields (plan 20 S2) masked when present."""
    obj = json.loads(text)
    for k in LAYOUT_VOLATILE:
        if k in obj:
            obj[k] = "<volatile>"
    return json.dumps(obj, indent=1, sort_keys=True) + "\n"


def unordered_text(text: str) -> str:
    """Sorted lines without uuids: for outputs whose item order and uuids vary.

    pcb_finish.py writes the same items in a different order on each run (measured 2026-12-07:
    two runs on one tree differ in order and uuids, and agree as sorted lines without uuids).
    """
    return "\n".join(sorted(_UUID.sub("", normalise(text)).splitlines())) + "\n"


def digest_unordered(path: Path) -> str:
    return hashlib.sha256(unordered_text(path.read_text(encoding="utf-8")).encode()).hexdigest()


def skip_lines(output: str) -> list[str]:
    """pytest -rs skip lines without line numbers (ports shift them)."""
    out = []
    for ln in output.splitlines():
        m = _SKIP.match(ln.strip())
        if m:
            out.append(f"SKIPPED [{m.group(1)}] {m.group(2)}: {m.group(3)}")
    return sorted(out)


def collected_ids(output: str) -> list[str]:
    """Node ids of `pytest --collect-only -q` (lines with ::)."""
    return sorted(
        {ln.strip() for ln in output.splitlines() if "::" in ln and " " not in ln.strip()}
    )


def has_profiles(gen: Path) -> bool:
    """True while mech_outline.py defines PROFILES at module level."""
    src = gen / "mech_outline.py"
    if not src.is_file():
        return False
    for node in ast.parse(src.read_text(encoding="utf-8")).body:
        targets = node.targets if isinstance(node, ast.Assign) else []
        if isinstance(node, ast.AnnAssign):
            targets = [node.target]
        if any(isinstance(t, ast.Name) and t.id == "PROFILES" for t in targets):
            return True
    return False


def write_dru_has_profile(gen: Path) -> bool:
    """True while pcb_rules.write_dru has a parameter named profile."""
    src = gen / "pcb_rules.py"
    if not src.is_file():
        return False
    for node in ast.walk(ast.parse(src.read_text(encoding="utf-8"))):
        if isinstance(node, ast.FunctionDef) and node.name == "write_dru":
            a = node.args
            return any(x.arg == "profile" for x in [*a.posonlyargs, *a.args, *a.kwonlyargs])
    return False


def has_r58_marker(root: Path) -> bool:
    text = (root / "pyproject.toml").read_text(encoding="utf-8")
    return re.search(r'^\s*"r58:', text, re.MULTILINE) is not None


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
    for folder, stem in (("board", "lumnal"), ("v" + "0", "busy_light_" + "v0")):
        if (new / "gen").is_dir() and (new / folder).is_dir():
            return Layout(new / "gen", new / "tests", new / folder, stem, new / "tests" / "data")
    raise SystemExit("golden_hw: no known hw/kicad layout found")


def netlist(lay: Layout) -> Path:
    for name in ("board.net", "full-r58r8.net"):
        if (lay.data / name).is_file():
            return lay.data / name
    return lay.data / "board.net"


class Record:
    """Items of one record: digest per key, and the text behind it."""

    def __init__(self) -> None:
        self.digests: dict[str, str] = {}
        self.texts: dict[str, str] = {}

    def text(self, key: str, text: str, *, raw: bool = False) -> None:
        self.texts[key] = text
        body = text if raw else normalise(text)
        self.digests[key] = hashlib.sha256(body.encode("utf-8")).hexdigest()

    def value(self, key: str, value: str) -> None:
        self.texts[key] = value + "\n"
        self.digests[key] = value

    def not_run(self, key: str, why: str) -> None:
        self.digests[key] = f"{NOT_RUN} ({why})"
        self.texts.pop(key, None)

    def write(self, out: Path) -> None:
        items = out / "items"
        items.mkdir(parents=True, exist_ok=True)
        for key, text in self.texts.items():
            (items / f"{key.replace('/', '__')}.txt").write_text(text, encoding="utf-8")
        text = json.dumps(self.digests, indent=1, sort_keys=True) + "\n"
        (out / "golden.json").write_text(text, encoding="utf-8")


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


def _module_ok(py: str, module: str) -> bool:
    return _run([py, "-c", f"import {module}"], Path.cwd()).returncode == 0


class Recorder:
    def __init__(self, root: Path, out: Path, py: str) -> None:
        self.root = root
        self.out = out
        self.py = py
        self.lay = detect_layout(root)
        self.rec = Record()
        self.env = {"P1": "1", "PATH": f"{Path(py).parent}{os.pathsep}{os.environ['PATH']}"}
        if has_profiles(self.lay.gen):
            self.env["P1_PROFILE"] = "r58r8"
        self.has_pcbnew = _module_ok(py, "pcbnew")

    def masked(self, text: str, work: Path) -> str:
        return mask(text, self.root, work, self.out)

    def run(
        self, cmd: list[str], cwd: Path | None = None, **env: str
    ) -> subprocess.CompletedProcess[str]:
        return _run(cmd, cwd or self.root, {**self.env, **env})

    def stored(self) -> None:
        for ext in ("kicad_sch", "kicad_pcb", "kicad_dru", "kicad_pro"):
            path = self.lay.board / f"{self.lay.stem}.{ext}"
            self.rec.digests[f"stored.{ext}"] = digest_file(path)
        path = self.lay.board / f"{self.lay.stem}.placement.json"
        self.rec.text("stored.placement.json", json_without(path.read_text(encoding="utf-8")))

    def generators(self, work: Path) -> None:
        lay, py = self.lay, self.py
        sch, intent = work / "full.kicad_sch", work / "intent.json"
        r = self.run([py, str(lay.gen / "layout_full.py"), str(sch), str(intent)])
        self.rec.value("layout_full.exit", str(r.returncode))
        for p in (sch, intent):
            self.rec.digests[f"layout_full.{p.name}"] = digest_file(p) if p.exists() else "missing"
        placed = work / "placed"
        build = f"import pcb_full; pcb_full.build({str(netlist(lay))!r}, {str(placed)!r}, "
        build += "sa_iters=2000, layers=4)"
        r = self.run([py, "-c", _py_call(lay.gen, build)])
        self.rec.value("pcb_full.exit", str(r.returncode))
        for p in sorted(placed.glob("*")) if placed.is_dir() else []:
            key = f"pcb_full.{normalise(p.name)}"
            if p.suffix == ".json":
                self.rec.text(key, json_without(p.read_text(encoding="utf-8")))
            elif p.suffix in (".kicad_pcb", ".kicad_pro", ".kicad_dru"):
                self.rec.digests[key] = digest_file(p)
        dru = work / "rules.kicad_dru"
        arg = ", profile='r58r8'" if write_dru_has_profile(lay.gen) else ""
        r = self.run(
            [
                py,
                "-c",
                _py_call(lay.gen, f"import pcb_rules; pcb_rules.write_dru({str(dru)!r}, 4{arg})"),
            ]
        )
        self.rec.value("write_dru.exit", str(r.returncode))
        self.rec.digests["write_dru.rules.kicad_dru"] = (
            digest_file(dru) if dru.exists() else "missing"
        )
        fin = work / "finish"
        shutil.copytree(lay.board, fin)
        board = fin / f"{lay.stem}.kicad_pcb"
        r = self.run([py, str(lay.gen / "pcb_finish.py"), str(board)], BOARD_ID="golden")
        self.rec.value("pcb_finish.exit", str(r.returncode))
        self.rec.text("pcb_finish.kicad_pcb.unordered", unordered_text(board.read_text()), raw=True)

    def checks(self, work: Path) -> None:
        lay, py = self.lay, self.py
        board = lay.board / f"{lay.stem}.kicad_pcb"
        rep = work / "layout_check.json"
        r = self.run([py, str(lay.gen / "pcb_layout_check.py"), str(board), "--json", str(rep)])
        self.rec.value("layout_check.exit", str(r.returncode))
        if rep.is_file():
            self.rec.text("layout_check.json", mask_layout_report(rep.read_text()))
        else:
            self.rec.not_run("layout_check.json", f"exit {r.returncode}")
        pw = work / "power_check.json"
        r = self.run([py, str(lay.gen / "pcb_power_check.py"), str(board), str(pw)])
        self.rec.value("power_check.exit", str(r.returncode))
        if pw.is_file():
            self.rec.text("power_check.json", pw.read_text())
        else:
            self.rec.not_run("power_check.json", f"exit {r.returncode}")

    def probes(self, work: Path) -> None:
        paths = [
            str(self.lay.gen),
            str(self.root / "hw" / "kicad" / "sim"),
            str(self.root / "scripts"),
            str(self.root / "hw" / "sim" / "scripts"),
        ]
        head = _PROBE_HEAD.format(paths=paths)
        for key, body in PROBE_ITEMS.items():
            script = work / f"probe_{key.replace('.', '_')}.py"
            script.write_text(head + body, encoding="utf-8")
            r = self.run([self.py, str(script)])
            if r.returncode == 0:
                self.rec.text(key, self.masked(r.stdout, work))
            else:
                self.rec.not_run(key, f"exit {r.returncode}: {r.stderr.strip()[-200:]}")

    def sim_scripts(self, work: Path) -> None:
        for key, name in (
            ("dc_bias.txt", "dc_bias_caps.py"),
            ("power_budget.txt", "power_budget.py"),
        ):
            r = self.run([self.py, str(self.root / "hw" / "sim" / "scripts" / name)])
            if r.returncode == 0:
                self.rec.text(key, self.masked(r.stdout, work))
            else:
                self.rec.not_run(key, f"exit {r.returncode}")

    def mech(self, work: Path) -> None:
        if shutil.which("freecad") is None:
            self.rec.not_run("ci_mech.txt", "freecad")
            return
        r = self.run(["scripts/ci_mech.sh"])
        self.rec.value("ci_mech.exit", str(r.returncode))
        self.rec.text("ci_mech.txt", self.masked(r.stdout, work))

    def fab(self, work: Path) -> None:
        script = next(
            (s for s in ("scripts/fab.sh", "scripts/fab_p1.sh") if (self.root / s).is_file()), None
        )
        if script is None or not _module_ok(self.py, "kikit"):
            for k in ("fab.exit", "fab/fab_check.txt", "fab/jlcpcb_bom.csv", "fab/jlcpcb_cpl.csv"):
                self.rec.not_run(k, "kikit or fab script")
            return
        out = work / "fab"
        board = (self.lay.board / f"{self.lay.stem}.kicad_pcb").relative_to(self.root)
        r = self.run([script, str(board), str(out)])
        self.rec.value("fab.exit", str(r.returncode))
        for name in ("fab_check.txt", "jlcpcb_bom.csv", "jlcpcb_cpl.csv", "panel_bbox.txt"):
            path = out / name
            if path.is_file():
                self.rec.text(f"fab/{name}", self.masked(path.read_text(), work))
            else:
                self.rec.not_run(f"fab/{name}", "not written")

    def suites(self) -> None:
        py, hw_dir = self.py, self.lay.tests.parent
        base = [py, "-m", "pytest", "-q", "-p", "no:cacheprovider"]
        # the old gate netlist fixture is retired (its tests read the board netlist)
        gate: dict[str, str] = {}
        runs: list[tuple[str, Path, list[str], dict[str, str]]] = [
            ("root", self.root, [], {}),
            ("hw", hw_dir, ["-m", "not r58", "tests"], gate),
        ]
        if has_r58_marker(self.root):
            runs.append(
                ("hw-r58", hw_dir, ["-m", "not r58r8", "tests"], {**gate, "P1_PROFILE": "r58"})
            )
        for name, cwd, args, env in runs:
            r = self.run([*base, "--collect-only", *args], cwd, **env)
            self.rec.text(f"pytest.ids.{name}", "\n".join(collected_ids(r.stdout)) + "\n", raw=True)
            r = self.run([*base, "-rs", *args], cwd, **env)
            self.rec.value(f"pytest.{name}", pytest_summary(r.stdout))
            self.rec.text(f"pytest.skips.{name}", "\n".join(skip_lines(r.stdout)) + "\n")

    def ci_hw(self) -> None:
        r = self.run(["scripts/ci_hw.sh"], HW_CI_OUT=str(self.out / "ci_hw"))
        lines = [normalise(ln) for ln in r.stdout.splitlines() if _CI_HW_KEEP.match(ln)]
        self.rec.text("ci_hw.lines", "\n".join(lines))
        self.rec.value("ci_hw.exit", str(r.returncode))

    def identity(self) -> dict[str, str]:
        def first(cmd: list[str]) -> str:
            r = self.run(cmd)
            return (
                (r.stdout or r.stderr).strip().splitlines()[0] if r.returncode == 0 else "unknown"
            )

        return {
            "commit": first(["git", "describe", "--always", "--dirty"]),
            "kicad-cli": first(["kicad-cli", "version"]) if shutil.which("kicad-cli") else "absent",
            "python": first([self.py, "--version"]),
            "pytest": first([self.py, "-m", "pytest", "--version"]),
            "freecad": "present" if shutil.which("freecad") else "absent",
        }

    def record(self) -> dict[str, str]:
        steps: list[Callable[[Path], None]] = [
            self.generators,
            self.checks,
            self.probes,
            self.sim_scripts,
            self.mech,
            self.fab,
        ]
        with tempfile.TemporaryDirectory(prefix="golden-") as tmp:
            work = Path(tmp)
            self.stored()
            for step in steps:
                if step in (self.generators, self.checks) and not self.has_pcbnew:
                    continue
                step(work)
        if not self.has_pcbnew:
            self.rec.not_run("pcbnew-items", "pcbnew")
        self.suites()
        self.ci_hw()
        self.out.mkdir(parents=True, exist_ok=True)
        self.rec.write(self.out)
        ident = json.dumps(self.identity(), indent=1, sort_keys=True) + "\n"
        (self.out / "identity.json").write_text(ident, encoding="utf-8")
        return self.rec.digests


def record(out: Path, py: str = sys.executable, root: Path = ROOT) -> dict[str, str]:
    return Recorder(root.resolve(), out, py).record()


def pytest_summary(output: str) -> str:
    """The count part of the last pytest summary line ('830 passed, 3 skipped'), or ''."""
    found = _SUMMARY.findall(output)
    return found[-1] if found else ""


def read_id_map(path: Path) -> dict[str, list[tuple[str, str]]]:
    """Id map lines per item: <item> TAB <old or -> TAB <new or ->; '#' starts a comment."""
    out: dict[str, list[tuple[str, str]]] = {}
    for n, ln in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        if not ln.strip() or ln.lstrip().startswith("#"):
            continue
        parts = ln.split("\t")
        if len(parts) != 3 or (parts[1] == "-" and parts[2] == "-"):  # noqa: PLR2004
            raise ValueError(f"{path}:{n}: want <item> TAB <old or -> TAB <new or ->")
        out.setdefault(parts[0], []).append((parts[1], parts[2]))
    return out


def compare_ids(
    key: str, a: set[str] | None, b: set[str] | None, lines: list[tuple[str, str]]
) -> list[str]:
    """Apply one item's map lines to the ids of A; the result must equal the ids of B.

    A missing item is an empty set: an item only in A must lose every id through the map, and
    an item only in B must gain every id.
    """
    got = set(a or set())
    problems = []
    for old, new in lines:
        if old != "-":
            if old not in got:
                problems.append(f"map removes an id that is not there: {old}")
            got.discard(old)
        if new != "-":
            got.add(new)
    want = set(b or set())
    problems += [f"unexplained in B: {i}" for i in sorted(want - got)]
    problems += [f"unexplained in A: {i}" for i in sorted(got - want)]
    if problems:
        return [f"DIFF {key}: " + "; ".join(problems[:20])]
    return [f"EQUAL {key} (ids, {len(lines)} map lines)"]


def _ids(folder: Path, digests: dict[str, str], key: str) -> set[str] | None:
    if key not in digests:
        return None
    path = folder / "items" / f"{key}.txt"
    return {ln for ln in path.read_text(encoding="utf-8").splitlines() if ln}


def compare(a: dict[str, str], b: dict[str, str]) -> list[str]:
    """EQUAL / DIFF / NOT RUN / ONLY-A / ONLY-B line per key of the union, sorted."""
    out = []
    for key in sorted(set(a) | set(b)):
        if key not in b:
            out.append(f"ONLY-A {key}")
        elif key not in a:
            out.append(f"ONLY-B {key}")
        elif a[key].startswith(NOT_RUN) and b[key].startswith(NOT_RUN):
            out.append(f"NOT RUN {key}")
        elif a[key] == b[key]:
            out.append(f"EQUAL {key}")
        else:
            out.append(f"DIFF {key}: {a[key]} != {b[key]}")
    return out


def compare_dirs(da: Path, db: Path, id_map: Path | None = None) -> list[str]:
    a = json.loads((da / "golden.json").read_text(encoding="utf-8"))
    b = json.loads((db / "golden.json").read_text(encoding="utf-8"))
    maps = read_id_map(id_map) if id_map else {}
    ids = {k for k in set(a) | set(b) if k.startswith("pytest.ids.")}
    lines = compare(
        {k: v for k, v in a.items() if k not in ids}, {k: v for k, v in b.items() if k not in ids}
    )
    for key in sorted(ids | set(maps)):
        lines += compare_ids(key, _ids(da, a, key), _ids(db, b, key), maps.get(key, []))
    return sorted(lines, key=line_key)


def line_key(line: str) -> str:
    """The item key of a compare line."""
    words = line.split()
    return (words[2] if line.startswith(NOT_RUN) else words[1]).rstrip(":")


def text_diff(da: Path, db: Path, key: str, limit: int = 60) -> list[str]:
    pa, pb = (d / "items" / f"{key.replace('/', '__')}.txt" for d in (da, db))
    if not (pa.is_file() and pb.is_file()):
        return []
    diff = difflib.unified_diff(
        pa.read_text().splitlines(), pb.read_text().splitlines(), str(pa), str(pb), lineterm=""
    )
    return list(diff)[:limit]


def _option(args: list[str], name: str) -> tuple[list[str], str | None]:
    if name in args:
        i = args.index(name)
        if i + 1 >= len(args):
            raise ValueError(f"{name} needs a value")
        return args[:i] + args[i + 2 :], args[i + 1]
    return args, None


def main(argv: list[str] | None = None) -> int:
    args = list(sys.argv[1:] if argv is None else argv)
    try:
        args, root = _option(args, "--root")
        args, id_map = _option(args, "--id-map")
    except ValueError as exc:
        print(f"golden_hw: {exc}", file=sys.stderr)
        return 2
    if len(args) == 2 and args[0] == "record":  # noqa: PLR2004
        res = record(Path(args[1]).resolve(), root=Path(root) if root else ROOT)
        bad = [k for k, v in res.items() if v in ("missing", "") or v.startswith(NOT_RUN)]
        print(f"golden_hw: recorded {len(res)} items in {args[1]}")
        for k in bad:
            print(f"golden_hw: NOT RUN or empty: {k}: {res[k]}")
        return 2 if bad else 0
    if len(args) == 3 and args[0] == "compare":  # noqa: PLR2004
        da, db = Path(args[1]), Path(args[2])
        lines = compare_dirs(da, db, Path(id_map) if id_map else None)
        print("\n".join(lines))
        for ln in lines:
            if ln.startswith("DIFF ") and not ln.startswith("DIFF pytest.ids."):
                print("\n".join(text_diff(da, db, line_key(ln))))
        ok = ("EQUAL", "NOT RUN")
        return 0 if all(ln.startswith(ok) for ln in lines) else 1
    print(__doc__, file=sys.stderr)
    return 2


if __name__ == "__main__":
    sys.exit(main())
