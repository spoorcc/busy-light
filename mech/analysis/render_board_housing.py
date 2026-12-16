# SPDX-License-Identifier: Apache-2.0
"""Exploded render of the housing model with the stored board (illustration, not a fit test).

Inputs: <mesh.json> of render_dump_mesh.py (housing parts), <board.glb> of
`kicad-cli pcb export glb` with the origin at the board centre (mech/render_board_images.sh),
and the stored .kicad_pcb (read as text for the LED positions; nothing is written).
KiCad has no 3D model of the WS2812B-2020, the ESP32-C3 module and the TUSB321 package, and
its GLB export leaves out VRML models, so this script draws the solids of
hw/kicad/gen/render_models.py at the footprint positions; the LEDs are lit in example colours.
The board centre is SW1 (ADR-0026: at the board centre, pinned by
test_housing_params.py). Packages: mech/requirements-render.txt.
Run: python render_board_housing.py <mesh.json> <board.glb> <board.kicad_pcb> <out.png>
"""

import json
import math
import re
import sys
from pathlib import Path

import numpy as np
import pyvista as pv
import vtk
from PIL import Image
from scipy.ndimage import gaussian_filter

sys.path.insert(0, str(Path(__file__).resolve().parent))
import housing_params as p  # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "hw/kicad/gen"))
import render_models  # noqa: E402

DZ = {"accessory": -12.0, "base": 0.0, "pcb": 16.0, "stop_ring": 24.0, "lid": 34.0, "disc": 48.0}
RING_RGB = (1.0, 0.18, 0.12)  # example colours
CENTRE_RGB = (1.0, 0.85, 0.62)
DIE_Z = 0.82  # solids of the LED model above this height are its dies
LED_FP = "LED_SMD:LED_WS2812B-2020_PLCC4_2.0x2.0mm"
SW_FP = "Button_Switch_SMD:SW_SPST_B3U-1000P"
AT = re.compile(r"\(at ([-\d.]+) ([-\d.]+)(?: ([-\d.]+))?\)")


def footprints(text: str, name: str) -> list[tuple[float, float, float]]:
    """(x, y, rotation) in KiCad mm of every footprint `name` (the first `at` after it)."""
    out = []
    for m in re.finditer(re.escape(f'(footprint "{name}"'), text):
        a = AT.search(text, m.end())
        out.append((float(a.group(1)), float(a.group(2)), float(a.group(3) or 0.0)))
    return out


def in_housing_frame(text: str, name: str) -> list[tuple[float, float, float]]:
    """(x, y, rotation) of each footprint `name` in the housing frame: origin at SW1, Y up (KiCad
    Y is down)."""
    ((cx, cy, _),) = footprints(text, SW_FP)
    return [(x - cx, -(y - cy), rot) for x, y, rot in footprints(text, name)]


def prism(outline, z0: float, z1: float) -> pv.PolyData:
    """A solid of render_models (outline in footprint coordinates, y down), Y up."""
    n = len(outline)
    points = [(x, -y, z) for z in (z0, z1) for x, y in outline]
    faces = [list(range(n))[::-1], list(range(n, 2 * n))]
    faces += [[i, (i + 1) % n, (i + 1) % n + n, i + n] for i in range(n)]
    return pv.PolyData(np.array(points), np.hstack([[len(f), *f] for f in faces]))


def poly(part: dict) -> pv.PolyData:
    v = np.array(part["v"], float)
    t = np.array(part["t"], int)
    return pv.PolyData(v, np.hstack([np.full((len(t), 1), 3), t]).ravel())


def glb_matrix(dz: float) -> vtk.vtkMatrix4x4:
    """glTF (metres, Y up, z = KiCad y) to the housing frame (mm, Z up, +X to the USB-C window)."""
    m = vtk.vtkMatrix4x4()
    rows = [[1000, 0, 0, 0], [0, 0, -1000, 0], [0, 1000, 0, p.Z_PCB_BOT + dz], [0, 0, 0, 1]]
    for i in range(4):
        for j in range(4):
            m.SetElement(i, j, rows[i][j])
    return m


def add_solids(pl: pv.Plotter, board: str, z_top: float) -> None:
    """The parts that the GLB lacks, standing on the board top at z_top."""
    for name, solids in render_models.SOLIDS.items():
        full = LED_FP if name == LED_FP.split(":")[1] else f"CUSTOM:{name}"
        places = in_housing_frame(board, full)
        assert places, f"footprint {full} not on the board"
        for x, y, rot in places:
            lit = CENTRE_RGB if math.hypot(x, y) < 10 else RING_RGB  # noqa: PLR2004
            for outline, z0, z1, colour in solids:
                m = prism(outline, z0, z1)
                m.rotate_z(rot, inplace=True)
                m.translate((x, y, z_top), inplace=True)
                if full == LED_FP and colour == render_models.LENS:
                    pl.add_mesh(
                        m, color=lit, ambient=1.0, diffuse=0.0, specular=0.0, lighting=False
                    )
                elif not (full == LED_FP and z0 > DIE_Z):  # the dies are not visible on a lit LED
                    pl.add_mesh(m, color=colour, ambient=0.3, diffuse=0.7)


def main(argv: list[str]) -> None:
    parts = json.loads(Path(argv[1]).read_text())
    board = Path(argv[3]).read_text()
    leds = in_housing_frame(board, LED_FP)
    assert len(leds) == 36, f"expected 36 LEDs, found {len(leds)}"  # noqa: PLR2004
    pv.OFF_SCREEN = True
    pl = pv.Plotter(off_screen=True, window_size=(1700, 2150), lighting="none")
    pl.set_background("#0b0d12", top="#1d2331")
    pl.enable_anti_aliasing("ssaa")
    style = {
        "accessory": {"color": "#c98a3d", "pbr": True, "metallic": 0.0, "roughness": 0.5},
        "base": {"color": "#2b2f36", "pbr": True, "metallic": 0.05, "roughness": 0.55},
        "stop_ring": {"color": "#3a3e46", "pbr": True, "metallic": 0.05, "roughness": 0.5},
        "lid": {"color": "#dfe2e5", "ambient": 0.35, "diffuse": 0.7, "specular": 0.2},
        "disc": {"color": "#f3f1ec", "ambient": 0.35, "diffuse": 0.7, "specular": 0.25},
    }
    for name, kw in style.items():
        m = (
            poly(parts[name])
            .translate((0, 0, DZ[name]))
            .compute_normals(split_vertices=True, feature_angle=35)
        )
        pl.add_mesh(m, smooth_shading=True, **kw)

    before = set(pl.renderer.actors)
    pl.import_gltf(argv[2])
    frame = glb_matrix(DZ["pcb"])
    for key, act in pl.renderer.actors.items():
        if key in before:
            continue
        own = act.GetUserMatrix()  # a glTF node can carry its own placement (J1): keep it
        m = vtk.vtkMatrix4x4()
        if own is not None:
            vtk.vtkMatrix4x4.Multiply4x4(frame, own, m)
        else:
            m.DeepCopy(frame)
        act.SetUserMatrix(m)

    z_top = p.Z_PCB_BOT + DZ["pcb"] + p.T_PCB
    add_solids(pl, board, z_top)

    pl.add_light(
        pv.Light(position=(-70, 40, 120), focal_point=(0, 0, 20), color="#fff6ec", intensity=0.85)
    )
    pl.add_light(
        pv.Light(position=(80, 90, 50), focal_point=(0, 0, 20), color="#a9bcff", intensity=0.35)
    )
    pl.add_light(pv.Light(position=(20, -100, 30), focal_point=(0, 0, 20), intensity=0.35))
    fill = pv.Light(
        position=(0, 0, z_top + 6), focal_point=(0, 0, 60), color=RING_RGB, intensity=0.35
    )
    fill.positional = True
    pl.add_light(fill)
    pl.camera_position = [(100, -132, 92), (0, 0, 24), (0, 0, 1)]
    pl.camera.view_angle = 29
    img = pl.screenshot(return_img=True)
    pl.close()

    # glow of the lit LEDs: bright, saturated pixels bleed into their surroundings (screen blend)
    f = img[..., :3].astype(float) / 255.0
    lum, sat = f.max(-1), f.max(-1) - f.min(-1)
    mask = np.clip((lum - 0.6) / 0.4, 0, 1) * np.clip(sat / 0.3, 0, 1)
    glow = np.stack([gaussian_filter(f[..., c] * mask, 6) for c in range(3)], -1) * 1.6
    glow += np.stack([gaussian_filter(f[..., c] * mask, 30) for c in range(3)], -1) * 1.4
    res = 1 - (1 - f) * (1 - np.clip(glow, 0, 1))
    Image.fromarray((np.clip(res, 0, 1) * 255).astype(np.uint8)).save(argv[4])
    print("render:", argv[4])


if __name__ == "__main__":
    main(sys.argv)
