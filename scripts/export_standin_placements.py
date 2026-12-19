# SPDX-License-Identifier: Apache-2.0
"""List the footprints whose 3D model is a VRML stand-in (hw/kicad/gen/render_models.py), as JSON.

Run (needs pcbnew): python3 -I scripts/export_standin_placements.py <models.kicad_pcb> <out.json>
The render script (scripts/render_pcb_photoreal.py) places these solids into the GLB, because
KiCad's GLB export leaves out VRML models. Positions are in KiCad mm (y down), the angle in
degrees as on the board.
The board file is only read.
"""

import json
import sys

import pcbnew

ARGC = 3  # program name, models.kicad_pcb, out.json


def main(argv: list[str]) -> int:
    if len(argv) != ARGC:
        print("usage: export_standin_placements.py <models.kicad_pcb> <out.json>", file=sys.stderr)
        return 2
    board = pcbnew.LoadBoard(argv[1])
    rows = []
    for fp in board.GetFootprints():
        for model in fp.Models():
            path = str(model.m_Filename)
            if not path.lower().endswith(".wrl"):
                continue
            pos = fp.GetPosition()
            rows.append(
                {
                    "ref": fp.GetReference(),
                    "model": path,
                    "x_mm": pcbnew.ToMM(pos.x),
                    "y_mm": pcbnew.ToMM(pos.y),
                    "angle_deg": fp.GetOrientationDegrees(),
                }
            )
    with open(argv[2], "w", encoding="utf-8") as fh:
        json.dump(rows, fh, indent=1)
    print(f"{len(rows)} stand-in placements")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
