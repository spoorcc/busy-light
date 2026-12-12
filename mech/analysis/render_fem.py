# SPDX-License-Identifier: Apache-2.0
"""Picture of the disc FEM: von Mises stress of the edge overload (L2) and the side load (L4).

Input: the folder of fem_disc.py (disc_mesh.inp, case2.dat, case4.dat). Element mean of the
integration-point stresses, deformation exaggerated. Packages: mech/requirements-render.txt.
Run: python render_fem.py <fem folder> <out.png>
"""

import sys
from pathlib import Path

import numpy as np
import pyvista as pv

sys.path.insert(0, str(Path(__file__).resolve().parent))
import fem_disc as fd  # noqa: E402

VTK_QUADRATIC_TETRA = 24  # node order equals the CalculiX C3D10 order
CASES = (
    (2, "L2: 20 N at r 9 mm (overload at the edge of the press zone)", 150),
    (4, "L4: 6 N sideways on the column (flange held)", 60),
)
CLIM_MPA = (0.0, 6.0)


def main(argv: list[str]) -> None:
    folder = Path(argv[1])
    nodes, tets = fd.parse_inp((folder / "disc_mesh.inp").read_text())
    ids = sorted(nodes)
    idx = {n: i for i, n in enumerate(ids)}
    pts = np.array([nodes[n] for n in ids])
    eids = sorted(tets)
    cells = np.hstack([[10] + [idx[n] for n in tets[e]] for e in eids])
    types = np.full(len(eids), VTK_QUADRATIC_TETRA, dtype=np.uint8)
    pv.OFF_SCREEN = True
    pl = pv.Plotter(off_screen=True, shape=(1, 2), window_size=(1800, 800))
    for col, (k, title, scale) in enumerate(CASES):
        disp, stress = fd.parse_dat((folder / f"case{k}.dat").read_text())
        vm: dict[int, list[float]] = {}
        for e, s in stress:
            vm.setdefault(e, []).append(fd.von_mises(*s))
        grid = pv.UnstructuredGrid(cells, types, pts + np.array([disp[n] for n in ids]) * scale)
        grid.cell_data["von Mises (MPa)"] = np.array([np.mean(vm[e]) for e in eids])
        pl.subplot(0, col)
        pl.add_text(f"{title}\ndeformation x{scale}, view from below", font_size=11)
        pl.add_mesh(
            grid,
            scalars="von Mises (MPa)",
            cmap="viridis",
            clim=CLIM_MPA,
            scalar_bar_args={"title": "von Mises, MPa (element mean)"},
        )
        pl.camera_position = [(30, -38, -4), (0, 0, 12), (0, 0, 1)]
        pl.camera.zoom(0.8)  # the exaggerated dent of L2 stays in the frame
    pl.screenshot(argv[2])
    print("render:", argv[2])


if __name__ == "__main__":
    main(sys.argv)
