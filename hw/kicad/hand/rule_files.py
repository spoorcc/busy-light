# SPDX-License-Identifier: Apache-2.0
"""Write the project file and the rule file of the hand flow from the rule values (`gen/pcb_rules.py`, `gen/pcb_full.py`).

Usage: python3 rule_files.py <stem>      (writes <stem>.kicad_pro and <stem>.kicad_dru; needs pcbnew)
The flow took both files from `inputs/` before, so a changed rule value did not reach the board (plan 34 L3).
"""
from __future__ import annotations

import os
import sys
from pathlib import Path

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "gen"))

LAYERS = 4


def main(argv: list[str]) -> int:
    if len(argv) != 2:
        sys.exit(__doc__)
    import pcb_full  # noqa: PLC0415
    import pcb_rules  # noqa: PLC0415
    stem = Path(argv[1])
    pcb_full.write_project(f"{stem}.kicad_pro", "lumnal")
    pcb_rules.write_dru(f"{stem}.kicad_dru", LAYERS)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
