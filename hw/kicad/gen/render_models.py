#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Copy a board (or panel) and give every assembled footprint a 3D model, for the README renders only (HW-008).

Usage: render_models.py <board.kicad_pcb> <out.kicad_pcb>

The stored board is not written. KiCad's libraries have no model for some footprints: three have a stand-in of the same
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
    "WSON-6_DRV": "Package_SON.3dshapes/WSON-6-1EP_2x2mm_P0.65mm_EP1x1.6mm.step",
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
INK = (0.93, 0.93, 0.94)  # light print on the can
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


# The module's top marking is the image of scripts/make_esp32_marking.py, on the can's top face
MARKING_RECT = (-5.65, -5.15, 5.65, 4.95)  # x0, y0, x1, y1 of the inner can top, mm (module frame)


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
    # shield can with a low rim and a flat top; the marking is added by marking_solids()
    out += [
        box(-5.9, -5.4, 5.9, 5.2, 0.8, 2.25, METAL),
        box(*MARKING_RECT, 2.25, 2.40, METAL),
    ]
    return out


def marking_solids(cols=224, rows=200, light=190, dark=90):
    """The top marking as flat solids: the image of scripts/make_esp32_marking.py, cut into cols x rows cells.

    KiCad's VRML import does not show image textures (the module then disappears from the render), so the
    marking is drawn as runs of flat solids on the can top: light print (INK) and dark print (MARK, the
    data matrix modules). Logo, wordmark, CE, the Chinese company line and the data matrix come from the image.
    """
    from PIL import Image

    sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "scripts"))
    import make_esp32_marking

    img = make_esp32_marking.build_image().convert("L").resize((cols, rows), Image.BOX)
    x0, y0, x1, y1 = MARKING_RECT
    cw, ch = (x1 - x0) / cols, (y1 - y0) / rows
    pix = img.load()

    def cls(v):  # 1 light print, -1 dark print, 0 the can's own silver
        return 1 if v >= light else (-1 if v <= dark else 0)

    out = []
    for j in range(rows):
        i = 0
        while i < cols:
            c = cls(pix[i, j])
            k = i + 1
            while k < cols and cls(pix[k, j]) == c:
                k += 1
            if c:
                colour = INK if c > 0 else MARK
                out.append(box(x0 + i * cw, y0 + j * ch, x0 + k * cw, y0 + (j + 1) * ch, 2.40, 2.415, colour))
            i = k
    return out


def x2qfn():
    """TI RWB0012A, 1.6 x 1.6 x 0.4 mm: dark body, terminals at the edges, pin-1 dot."""
    out = [box(-0.8, -0.8, 0.8, 0.8, 0.03, 0.40, DARK), disc(-0.48, -0.48, 0.12, 0.40, 0.41, WHITE)]
    for v in (-0.4, 0.0, 0.4):
        out += [box(x, v - 0.09, x + 0.12, v + 0.09, 0.0, 0.14, METAL) for x in (-0.83, 0.71)]
        out += [box(v - 0.09, y, v + 0.09, y + 0.12, 0.0, 0.14, METAL) for y in (-0.83, 0.71)]
    return out


# footprint name -> solids in footprint coordinates (y down), z above the board
MARKED = "ESP32-C3-MINI-1"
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
        solids = SOLIDS[name] + marking_solids() if name == MARKED else SOLIDS[name]
        text = vrml(solids)
        path.write_text(text, encoding="utf-8")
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
