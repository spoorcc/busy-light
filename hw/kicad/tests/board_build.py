# SPDX-License-Identifier: Apache-2.0
"""One `pcb_full.build` of the board per test session, shared by the test files (plan 20 S1a).

The board is built in its own process from the stored netlist with one annealing iteration: the
poses of the fixed parts, the outline, the pour and the stamp are tested, not the placement of the
movable parts. `build()` returns the output folder; the folder is removed when the process exits.
`run_build` (moved here from test_pcb_full_r58.py) builds any netlist into any folder.
"""

import atexit
import functools
import os
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
SRC = HERE.parent / "gen"
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))
from netlist_path import netlist_path  # noqa: E402

# The environment of the board until plan 20 S2 removes the profile and the P1 switch.
BOARD_ENV = {"P1_PROFILE": "r58r8", "P1": "1"}


def run_build(netlist, out, env_extra, sa_iters=1, layers=4):
    code = ("import sys; sys.path.insert(0, %r); import pcb_full; pcb_full.build(%r, %r, sa_iters=%d, layers=%d)"
            % (str(SRC), str(netlist), str(out), sa_iters, layers))
    env = {k: v for k, v in os.environ.items() if k not in ("P1", "P1_PROFILE")}
    env.update(env_extra)
    return subprocess.run([sys.executable, "-c", code], env=env, capture_output=True, text=True, check=False)


@functools.cache
def build() -> Path:
    """Folder with busy_light.kicad_pcb and busy_light.placement.json of the board (built once)."""
    tmp = tempfile.TemporaryDirectory(prefix="board-build-")
    atexit.register(tmp.cleanup)
    out = Path(tmp.name) / "board"
    res = run_build(netlist_path("r58r8"), out, BOARD_ENV)
    if res.returncode:
        raise RuntimeError("board build failed:\n" + res.stderr[-3000:])
    return out
