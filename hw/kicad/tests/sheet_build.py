# SPDX-License-Identifier: Apache-2.0
"""Helpers that build and read the full-board schematic in tests (plan 20 S1a; moved from test_layout_full_r58.py).

`build_sheet` runs layout_full.py in its own process (`layout_full.PLACE` is mutated by a build, so one process builds
one sheet). Needs KiCad's Python package kiutils and, for the netlist export, kicad-cli.
"""
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
SRC = HERE.parent / "gen"

try:
    import kiutils  # noqa: F401
    from kiutils.schematic import Schematic
except ImportError:
    Schematic = None
HAVE_KICAD_CLI = shutil.which("kicad-cli") is not None
A2_MM = (594.0, 420.0)
A3_MM = (420.0, 297.0)
FRAME_MARGIN_MM = 10.0
LED_DOUT, LED_VSS, LED_DIN, LED_VDD = "1", "2", "3", "4"      # pins of the KiCad symbol LED:WS2812B-2020


def build_sheet(profile, out_dir):
    """Run layout_full.py (for `profile`, None: the default) in its own process; returns (schematic path, intent dict)."""
    env = {k: v for k, v in os.environ.items() if k != "P1_PROFILE"}
    if profile:
        env["P1_PROFILE"] = profile
    sch, intent = Path(out_dir) / "full.kicad_sch", Path(out_dir) / "intent.json"
    r = subprocess.run([sys.executable, str(SRC / "layout_full.py"), str(sch), str(intent)], env=env,
                       capture_output=True, text=True, cwd=str(HERE.parent))
    if r.returncode:
        raise AssertionError(r.stderr[-2000:])
    return sch, json.loads(intent.read_text())


def strip_design(text):
    """The netlist without its (design ...) header (absolute scratch path and date)."""
    i = text.index("(design")
    depth = 0
    for j in range(i, len(text)):
        depth += {"(": 1, ")": -1}.get(text[j], 0)
        if depth == 0:
            return text[:i] + text[j + 1:]
    raise ValueError("unbalanced netlist")


def export_netlist(sch, out):
    subprocess.run(["kicad-cli", "sch", "export", "netlist", "--format", "kicadsexpr", "-o", str(out), str(sch)],
                   check=True, capture_output=True)
    return Path(out).read_text()
