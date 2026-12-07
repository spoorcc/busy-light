# SPDX-License-Identifier: Apache-2.0
"""scripts/ci_mech.sh must fail when a FreeCAD generator fails.

`freecad -c` exits 0 even when the script it reads raises (measured 2026-12-07 with an
`assert False`), so the generator runs inside scripts/mech_run_generator.py, which exits 1 on
any exception. The wrapper is plain Python, so it is tested here with python3.
"""

from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
WRAP = ROOT / "scripts" / "mech_run_generator.py"


def _run(tmp_path: Path, body: str) -> subprocess.CompletedProcess[str]:
    gen = tmp_path / "gen.py"
    gen.write_text(body)
    env = dict(os.environ, MECH_GEN=str(gen))
    return subprocess.run(
        [sys.executable, "-I", str(WRAP)], env=env, capture_output=True, text=True, check=False
    )


def test_a_failing_generator_exits_1(tmp_path: Path) -> None:
    r = _run(tmp_path, "assert False, 'model check failed'\n")
    assert r.returncode == 1
    assert "model check failed" in r.stderr


def test_a_passing_generator_exits_0_and_keeps_its_output(tmp_path: Path) -> None:
    r = _run(tmp_path, "print('housing OK')\n")
    assert r.returncode == 0
    assert "housing OK" in r.stdout


def test_the_generator_runs_as_main(tmp_path: Path) -> None:
    r = _run(tmp_path, "assert __name__ == '__main__'\n")
    assert r.returncode == 0


def test_ci_mech_uses_the_wrapper() -> None:
    sh = (ROOT / "scripts" / "ci_mech.sh").read_text()
    assert "mech_run_generator.py" in sh
    assert "exec(open('$f').read())" not in sh
