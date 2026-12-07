# SPDX-License-Identifier: Apache-2.0
"""The stored netlist of the board: the tests read it through `netlist_path` (plan 08 section S; plan 20)."""

import sys
from pathlib import Path

DATA = Path(__file__).resolve().parent / "data"
SRC = Path(__file__).resolve().parent.parent / "gen"
if str(SRC) not in sys.path:      # a test module may import this file before it has put src on the path (single-file runs)
    sys.path.insert(0, str(SRC))
NETLIST = DATA / "full-r58r8.net"   # the stored netlist of the board (one board since plan 20)


def netlist_path():
    """Path of the stored netlist of the board."""
    return NETLIST
