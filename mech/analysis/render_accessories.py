# SPDX-License-Identifier: Apache-2.0
"""Pictures of the accessories for docs/site/how-to/mount-lumnal.md (pyvista, off screen).

Usage: python -I render_accessories.py <accessories.json> <out dir>
Input: render_dump_accessories.py. Output: ring.png, stand.png, stand-back.png, monitor.png and
monitor-back.png. Tool output of the generated models; not a photo, and nothing is edited by hand.
"""

import json
import sys
from pathlib import Path

import numpy as np
import pyvista as pv
from PIL import Image

BACKGROUND = "#f7f7f5"
SIZE = 1400  # drawn at this size, stored at half
STYLE = {
    "base": "#2b2f36",
    "lid": "#e6e8ea",
    "disc": "#f3f3f1",
    "plug": "#17191d",
    "cable": "#17191d",
    "monitor": "#22252a",
}
ACCESSORY = "#4d5661"
# picture: (group, camera, looks at, camera angle)
VIEWS = {
    "ring": ("ring", (-150, -260, 190), (6, 0, 18), 20),
    "stand": ("stand", (-170, -300, 170), (8, 6, 30), 19),
    "stand-back": ("stand", (210, 280, 160), (8, 14, 30), 21),
    "monitor": ("monitor", (-120, -330, 95), (0, 0, 10), 22),
    "monitor-back": ("monitor", (190, 300, 120), (0, 8, 8), 22),
}


def poly(part: dict) -> pv.PolyData:
    v = np.array(part["v"], float)
    t = np.array(part["t"], int)
    return pv.PolyData(v, np.hstack([np.full((len(t), 1), 3), t]).ravel())


def draw(parts: dict, view: tuple, path: Path) -> None:
    group, camera, target, angle = view
    pl = pv.Plotter(off_screen=True, window_size=(SIZE, SIZE), lighting="none")
    pl.set_background(BACKGROUND)
    pl.enable_anti_aliasing("ssaa")
    for key, part in parts.items():
        kind, name = key.split("/")
        if kind != group:
            continue
        mesh = poly(part).clean().compute_normals(split_vertices=True, feature_angle=30)
        color = STYLE.get(name, ACCESSORY)
        pl.add_mesh(mesh, color=color, smooth_shading=True, ambient=0.25, diffuse=0.8, specular=0.1)
    c = np.array(camera, float)
    side = np.cross((0, 0, 1), c)
    side = side / np.linalg.norm(side) * 250
    for place, power in ((c + side + (0, 0, 260), 0.7), (c - side, 0.3), ((0, 0, 400), 0.2)):
        pl.add_light(pv.Light(position=tuple(place), focal_point=target, intensity=power))
    pl.camera_position = [camera, target, (0, 0, 1)]
    pl.camera.view_angle = angle
    img = pl.screenshot(return_img=True)
    pl.close()
    small = Image.fromarray(img[..., :3]).resize((SIZE // 2, SIZE // 2), Image.Resampling.LANCZOS)
    small.quantize(128).save(path, optimize=True)


def main(argv: list[str]) -> None:
    parts = json.loads(Path(argv[1]).read_text(encoding="utf-8"))
    out = Path(argv[2])
    out.mkdir(parents=True, exist_ok=True)
    pv.OFF_SCREEN = True
    for name, view in VIEWS.items():
        draw(parts, view, out / f"{name}.png")
        print("render:", out / f"{name}.png")


if __name__ == "__main__":
    main(sys.argv)
