#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Copy a board (or panel) and give every assembled footprint a 3D model, for the README renders only (HW-008).

Usage: render_models.py <board.kicad_pcb> <out.kicad_pcb>

The stored board is not written. KiCad's libraries have no model for some footprints: two have a stand-in of the same
package in the library, three get a model written here as VRML next to <out.kicad_pcb>. Body size and height are those of
the part; the surface detail is drawn for the look of it. They are not vendor models and not a fit check.
"""

import math
import os
import sys
from pathlib import Path

LIB = "${KICAD10_3DMODEL_DIR}/"
STAND_IN = {  # footprint name -> KiCad library model of the same package
    "Texas_R-PDSO-G5_DCK-5": "Package_TO_SOT_SMD.3dshapes/SOT-353_SC-70-5.step",
    "USON-10_DQA": "Package_SON.3dshapes/USON-10_2.5x1.0mm_P0.5mm.step",
}
NO_BODY = ("TestPoint", "Fiducial")  # bare copper
NO_BODY_REF = "FID"  # the fiducials KiKit puts on the panel rails have no footprint name

WHITE, LENS, DARK = (0.90, 0.90, 0.88), (0.86, 0.76, 0.38), (0.10, 0.10, 0.11)
DIE, CHIP, RED, GREEN, BLUE = (
    (0.78, 0.68, 0.30),
    (0.20, 0.19, 0.17),
    (0.75, 0.20, 0.15),
    (0.25, 0.65, 0.25),
    (0.15, 0.30, 0.75),
)
PCB_BLACK, METAL, MARK = (0.05, 0.08, 0.07), (0.56, 0.57, 0.58), (0.17, 0.17, 0.18)
TRACE, GOLD = (0.30, 0.26, 0.12), (0.80, 0.64, 0.25)


def box(x0, y0, x1, y1, z0, z1, colour):
    """A solid: (outline as (x, y) points, clockwise on screen with y down, bottom, top, colour), in mm."""
    return ([(x0, y1), (x1, y1), (x1, y0), (x0, y0)], z0, z1, colour)


def disc(cx, cy, radius, z0, z1, colour, sides=32):
    points = [
        (
            cx + radius * math.cos(2 * math.pi * i / sides),
            cy - radius * math.sin(2 * math.pi * i / sides),
        )
        for i in range(sides)
    ]
    return (points, z0, z1, colour)


def led():
    """2.2 x 2.0 x 0.84 mm (hw/evidence/parts/ws2812b-2020-v6.yaml): white body, round lens, the dies under it."""
    return [
        box(-1.1, -1.0, 1.1, 1.0, 0.0, 0.80, WHITE),
        disc(0.0, 0.0, 0.82, 0.80, 0.815, DIE),
        disc(0.0, 0.0, 0.72, 0.815, 0.825, LENS),
        box(-0.40, -0.25, 0.02, 0.25, 0.825, 0.835, CHIP),
        box(0.16, -0.36, 0.34, -0.18, 0.825, 0.835, RED),
        box(0.16, -0.09, 0.34, 0.09, 0.825, 0.835, GREEN),
        box(0.16, 0.18, 0.34, 0.36, 0.825, 0.835, BLUE),
    ]


# 5 rows from the top, 3 or 5 pixels wide, for the marking of the module shield
_GLYPHS = {
    "E": "111100110100111",
    "S": "011100010001110",
    "P": "110101110100100",
    "3": "110001010001110",
    "2": "110001010100111",
    "-": "000000111000000",
    "C": "011100100100011",
    "M": "1000111011101011000110001",
    "I": "111010010010111",
    "N": "1000111001101011001110001",
    "1": "010110010010111",
    "X": "101010010010101",
    "H": "101101111101101",
    "4": "101101111001001",
}
MODULE_SPEC = "XXH4"  # Specification Identifier of ESP32-C3-MINI-1-H4X (packaging PDF section 2.1, Fig. 11)


def text(label, cx, cy, pixel, z):
    """The label as small square solids, centred on (cx, cy)."""
    widths = [len(_GLYPHS[c]) // 5 for c in label]
    x = cx - (sum(widths) + len(label) - 1) * pixel / 2
    out = []
    for char, width in zip(label, widths):
        for i, bit in enumerate(_GLYPHS[char]):
            if bit == "1":
                px, py = x + (i % width) * pixel, cy + (i // width - 2.5) * pixel
                out.append(box(px, py, px + pixel, py + pixel, z, z + 0.01, MARK))
        x += (width + 1) * pixel
    return out


def module():
    """13.2 x 16.6 x 2.4 mm; outline and antenna end as on the F.Fab layer of the footprint. Antenna, pads and marking
    are drawn for the look of it, not from the vendor drawing."""
    out = [box(-6.6, -11.0, 6.6, 5.6, 0.0, 0.8, PCB_BLACK)]
    # meander antenna
    xs = [-5.6 + 1.6 * i for i in range(8)]
    for i, x in enumerate(xs[:-1]):
        y = -10.3 if i % 2 == 0 else -7.6
        out.append(box(x, y, x + 2.05, y + 0.45, 0.8, 0.82, TRACE))
    for i, x in enumerate(xs):
        bottom = -6.0 if i in (0, len(xs) - 1) else -7.15
        out.append(box(x, -10.3, x + 0.45, bottom, 0.8, 0.82, TRACE))
    # edge pads, outside the shield
    for i in range(12):
        y = -4.4 + 0.8 * i
        out += [box(x, y - 0.2, x + 0.45, y + 0.2, 0.8, 0.82, GOLD) for x in (-6.6, 6.15)]
    # shield can with a low rim and a flat top, and the marking (module silk, packaging PDF section 2.1: no pin-1 mark)
    out += [
        box(-5.9, -5.4, 5.9, 5.2, 0.8, 2.25, METAL),
        box(-5.65, -5.15, 5.65, 4.95, 2.25, 2.40, METAL),
    ]
    out += text("ESP32-C3", 0.0, -1.2, 0.24, 2.40) + text("MINI-1", 0.0, 0.9, 0.24, 2.40)
    out += text(MODULE_SPEC, 0.0, 3.2, 0.24, 2.40)
    return out


def x2qfn():
    """TI RWB0012A, 1.6 x 1.6 x 0.4 mm: dark body, terminals at the edges, pin-1 dot."""
    out = [box(-0.8, -0.8, 0.8, 0.8, 0.03, 0.40, DARK), disc(-0.48, -0.48, 0.12, 0.40, 0.41, WHITE)]
    for v in (-0.4, 0.0, 0.4):
        out += [box(x, v - 0.09, x + 0.12, v + 0.09, 0.0, 0.14, METAL) for x in (-0.83, 0.71)]
        out += [box(v - 0.09, y, v + 0.09, y + 0.12, 0.0, 0.14, METAL) for y in (-0.83, 0.71)]
    return out


# footprint name -> solids in footprint coordinates (y down), z above the board
SOLIDS = {
    "LED_WS2812B-2020_PLCC4_2.0x2.0mm": led(),
    "ESP32-C3-MINI-1": module(),
    "X2QFN-12_RWB": x2qfn(),
}


def vrml(solids) -> str:
    """VRML 2.0 text of the solids. KiCad reads VRML in units of 0.1 inch with y up."""
    out = ["#VRML V2.0 utf8"]
    for outline, z0, z1, colour in solids:
        n = len(outline)
        corners = [(x, -y, z) for z in (z0, z1) for x, y in outline]
        points = ", ".join(" ".join(f"{v / 2.54:.5f}" for v in c) for c in corners)
        faces = [list(range(n))[::-1], list(range(n, 2 * n))]
        faces += [[i, (i + 1) % n, (i + 1) % n + n, i + n] for i in range(n)]
        index = ", ".join(", ".join(str(i) for i in f) + ", -1" for f in faces)
        rgb = " ".join(f"{v:g}" for v in colour)
        out.append(
            f"Shape {{ appearance Appearance {{ material Material {{ diffuseColor {rgb} }} }}\n"
            f"  geometry IndexedFaceSet {{ solid TRUE coord Coordinate {{ point [ {points} ] }}\n"
            f"    coordIndex [ {index} ] }} }}"
        )
    return "\n".join(out) + "\n"


def model_for(name: str, out_dir: Path) -> str | None:
    """Model path that replaces the footprint's own one, or None to keep it."""
    if name in STAND_IN:
        return LIB + STAND_IN[name]
    if name in SOLIDS:
        path = out_dir / f"{name}.wrl"
        path.write_text(vrml(SOLIDS[name]), encoding="utf-8")
        return str(path)
    return None


def main(argv: list[str]) -> int:
    if len(argv) != 3:
        print("usage: render_models.py <board.kicad_pcb> <out.kicad_pcb>", file=sys.stderr)
        return 2
    import pcbnew

    source, out = Path(argv[1]), Path(argv[2]).resolve()
    lib_dir = os.environ.get("KICAD10_3DMODEL_DIR", "/usr/share/kicad/3dmodels")
    board = pcbnew.LoadBoard(str(source))
    missing = []
    for fp in board.GetFootprints():
        name = str(fp.GetFPID().GetLibItemName())
        path = model_for(name, out.parent)
        models = fp.Models()
        if path:
            model = pcbnew.FP_3DMODEL()
            model.m_Filename = path
            models.clear()
            models.push_back(model)
        files = [str(m.m_Filename).replace("${KICAD10_3DMODEL_DIR}", lib_dir) for m in fp.Models()]
        # the last case: logos, text footprints and the bare holes of the panel's mouse bites
        holes = all(p.GetAttribute() == pcbnew.PAD_ATTRIB_NPTH for p in fp.Pads())
        bare = (
            name.startswith(NO_BODY)
            or fp.GetReference().startswith(NO_BODY_REF)
            or (not files and holes)
        )
        if not bare and not (files and all(os.path.isfile(f) for f in files)):
            missing.append(f"{fp.GetReference()} ({name})")
    if missing:
        print("no 3D model: " + ", ".join(sorted(missing)), file=sys.stderr)
        return 1
    pcbnew.SaveBoard(str(out), board)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
