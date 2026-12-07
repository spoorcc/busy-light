# SPDX-License-Identifier: Apache-2.0
"""One netlist fixture per profile (plan 08 section S): the tests read it through `netlist_path`."""

import contextlib
import os
import sys
from pathlib import Path

DATA = Path(__file__).resolve().parent / "data"
SRC = Path(__file__).resolve().parent.parent / "gen"
if str(SRC) not in sys.path:      # a test module may import this file before it has put src on the path (single-file runs)
    sys.path.insert(0, str(SRC))
NETLISTS = {"r58": DATA / "full-r58.net", "r58r8": DATA / "full-r58r8.net"}


def netlist_path(profile=None):
    """Path of the netlist of `profile` (None: the active P1_PROFILE of mech_outline)."""
    if profile is None:
        import mech_outline

        profile = mech_outline.P1_PROFILE
    if profile not in NETLISTS:
        raise ValueError("no netlist for profile %r: use one of %s" % (profile, sorted(NETLISTS)))
    return NETLISTS[profile]


@contextlib.contextmanager
def build_env(profile=None):
    """Environment for an in-process `pcb_full.build` under `profile` (None: the active P1_PROFILE of mech_outline): the r58 board
    is one-sided only and `pcb_full` raises without P1=1, so P1=1 is set for the build and restored afterwards."""
    if profile is None:
        import mech_outline

        profile = mech_outline.P1_PROFILE
    old = os.environ.get("P1")
    if profile in ("r58", "r58r8"):
        os.environ["P1"] = "1"
    try:
        yield
    finally:
        if old is None:
            os.environ.pop("P1", None)
        else:
            os.environ["P1"] = old
