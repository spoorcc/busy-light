# SPDX-License-Identifier: Apache-2.0
"""Linear FEM of the centre disc (plate, rim, flange, plunger column, pad) for four load cases.

Plan 17 (Draft); loads from MECH-010 (click at [2] to [5] N within [9] mm, Draft) and MECH-013
([20] N overload at the centre and the edge, Draft). The support of each case comes from the rigid
contact model button_press.py:
  L1 centre 20 N: the disc is down on the stop ring and the switch body (both bottomed).
  L2 edge 20 N at r 9: the press lands flat on the stop ring, the switch body bottomed (as L1).
  L3 edge 5 N at r 9: the disc pivots on the lid (far flange top) and the stop ring (near flange
     bottom); the switch pushes the pad up with its operating force 1.5 N. The pad drop from plate
     bending is the extra switch travel that the rigid model does not see.
  L4 column side load 6 N (0.3 x 20 N) at the pad, flange clamped: the stress at the column root.
Load through a [4] mm probe (MECH-010): the force is shared equally over the top-face nodes
under it.

Mesh: gmsh (second-order tetrahedra C3D10) from build/mech/disc.step (scripts/ci_mech.sh); solver:
CalculiX ccx. Both ship with the FreeCAD AppImage, so run it inside FreeCAD:
  echo "exec(open('scripts/mech_run_generator.py').read())" | \
      MECH_GEN=mech/analysis/fem_disc.py freecad -c
Material: PETG E 1500 MPa, nu 0.4 (plan 09 A2, working values; not measured). Linear, small
displacement, supports as fixed nodes (the peak at a support edge is a singularity: the 99.5th
percentile is also reported). Analysis only; results in build/mech/fem/fem_disc.json.
"""

import json
import math
import os
import re
import shutil
import subprocess
import sys
from dataclasses import dataclass, field
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import housing_params as p  # noqa: E402

E_PETG, NU_PETG = 1500.0, 0.4
PROBE_R = 2.0  # mm, half of the 4 mm probe of MECH-010
EDGE_R = 9.0  # mm, edge of the press zone of MECH-010
OVERLOAD_N, PRESS_N, SWITCH_N = 20.0, 5.0, 1.5
SIDE_N = 0.3 * OVERLOAD_N
PATCH_DEG = 15.0  # half angle of a line contact patch on the flange
Z_TOL = 1e-3
MESH_SIZE = 0.5  # mm, largest element edge

Nodes = dict[int, tuple[float, float, float]]


@dataclass
class Case:
    name: str
    fixed_z: list[int] = field(default_factory=list)
    fixed_xy: list[int] = field(default_factory=list)
    fixed_all: list[int] = field(default_factory=list)
    loads: list[tuple[list[int], tuple[float, float, float]]] = field(default_factory=list)
    note: str = ""


def parse_inp(text: str) -> tuple[Nodes, dict[int, list[int]]]:
    """Nodes and C3D10 elements of a gmsh Abaqus/CalculiX file (other element types dropped)."""
    nodes: Nodes = {}
    tets: dict[int, list[int]] = {}
    mode = None
    pending: list[int] = []
    for raw in text.splitlines():
        line = raw.strip()
        if not line:
            continue
        if line.startswith("*"):
            up = line.upper()
            if up.startswith("*NODE"):
                mode = "node"
            elif up.startswith("*ELEMENT"):
                mode = "tet" if "C3D10" in up else "skip"
            else:
                mode = None
            pending = []
            continue
        vals = [v for v in line.split(",") if v.strip()]
        if mode == "node":
            nodes[int(vals[0])] = (float(vals[1]), float(vals[2]), float(vals[3]))
        elif mode == "tet":
            pending += [int(v) for v in vals]
            if len(pending) >= 11:  # noqa: PLR2004 (element number + 10 nodes)
                tets[pending[0]] = pending[1:11]
                pending = []
    return nodes, tets


def select(  # noqa: PLR0913, PLR0917
    nodes: Nodes,
    z: float,
    r_min: float = 0.0,
    r_max: float = math.inf,
    az: float | None = None,
    half_angle: float = 180.0,
    centre: tuple[float, float] = (0.0, 0.0),
) -> list[int]:
    """Nodes on the plane z (+-Z_TOL) between r_min and r_max of `centre`, optionally within
    half_angle degrees of the azimuth az (degrees, about the axis)."""
    out = []
    for n, (x, y, zz) in nodes.items():
        if abs(zz - z) > Z_TOL:
            continue
        r = math.hypot(x - centre[0], y - centre[1])
        if not r_min - Z_TOL <= r <= r_max + Z_TOL:
            continue
        if az is not None:
            d = (math.degrees(math.atan2(y, x)) - az + 180.0) % 360.0 - 180.0
            if abs(d) > half_angle:
                continue
        out.append(n)
    return sorted(out)


def von_mises(  # noqa: PLR0913, PLR0917
    sxx: float, syy: float, szz: float, sxy: float, sxz: float, syz: float
) -> float:
    return math.sqrt(
        0.5 * ((sxx - syy) ** 2 + (syy - szz) ** 2 + (szz - sxx) ** 2)
        + 3.0 * (sxy**2 + sxz**2 + syz**2)
    )


def cload_lines(nset: list[int], force: tuple[float, float, float]) -> list[str]:
    """The force shared equally over the nodes (an approximation for quadratic elements)."""
    out = []
    for dof, f in enumerate(force, start=1):
        if f:
            out += [f"{n}, {dof}, {f / len(nset)}" for n in nset]
    return out


def _nset(name: str, ids: list[int]) -> str:
    rows = [", ".join(str(i) for i in ids[k : k + 12]) for k in range(0, len(ids), 12)]
    return f"*NSET, NSET={name}\n" + "\n".join(rows)


def deck(nodes: Nodes, tets: dict[int, list[int]], case: Case, e_mpa: float, nu: float) -> str:
    out = ["*HEADING", f"busy-light centre disc, case {case.name}", "*NODE"]
    out += [f"{n}, {x}, {y}, {z}" for n, (x, y, z) in sorted(nodes.items())]
    out.append("*ELEMENT, TYPE=C3D10, ELSET=EALL")
    out += [f"{e}, " + ", ".join(str(v) for v in conn) for e, conn in sorted(tets.items())]
    out += [_nset("NALL", sorted(nodes))]
    out += ["*MATERIAL, NAME=PETG", "*ELASTIC", f"{e_mpa}, {nu}"]
    out += ["*SOLID SECTION, ELSET=EALL, MATERIAL=PETG", "*STEP", "*STATIC", "*BOUNDARY"]
    sets = []
    for name, ids, dofs in (
        ("FIXZ", case.fixed_z, "3, 3"),
        ("FIXXY", case.fixed_xy, "1, 2"),
        ("FIXALL", case.fixed_all, "1, 3"),
    ):
        if ids:
            sets.append(_nset(name, ids))
            out.append(f"{name}, {dofs}")
    out[out.index("*STEP") : out.index("*STEP")] = sets
    out.append("*CLOAD")
    for ids, force in case.loads:
        out += cload_lines(ids, force)
    out += ["*NODE PRINT, NSET=NALL", "U", "*EL PRINT, ELSET=EALL", "S", "*END STEP"]
    return "\n".join(out) + "\n"


def parse_dat(
    text: str,
) -> tuple[dict[int, tuple[float, ...]], list[tuple[int, tuple[float, ...]]]]:
    """Displacements per node and stresses per (element, integration point) from a ccx .dat."""
    disp: dict[int, tuple[float, ...]] = {}
    stress: list[tuple[int, tuple[float, ...]]] = []
    mode = None
    num = re.compile(r"^\s*-?\d")
    for line in text.splitlines():
        if "displacements" in line:
            mode = "u"
            continue
        if "stresses" in line:
            mode = "s"
            continue
        if not num.match(line):
            continue
        v = line.split()
        if mode == "u" and len(v) == 4:  # noqa: PLR2004
            disp[int(v[0])] = tuple(float(x) for x in v[1:])
        elif mode == "s" and len(v) == 8:  # noqa: PLR2004
            stress.append((int(v[0]), tuple(float(x) for x in v[2:])))
    return disp, stress


def cases(nodes: Nodes) -> list[Case]:
    pad = select(nodes, p.Z_PAD_BOT, r_max=p.SW_ACT_D / 2)
    stop_ring = select(nodes, p.Z_FLANGE_BOT, r_min=p.STOP_R_IN)
    stop_near = select(nodes, p.Z_FLANGE_BOT, r_min=p.STOP_R_IN, az=0.0, half_angle=PATCH_DEG)
    lid_far = select(nodes, p.Z_LID_BOT, r_min=p.AP_R, az=180.0, half_angle=PATCH_DEG)
    flange = select(nodes, p.Z_FLANGE_BOT, r_min=p.FLANGE_R_IN) + select(
        nodes, p.Z_LID_BOT, r_min=p.AP_R
    )
    top_c = select(nodes, p.Z_DISC_TOP, r_max=PROBE_R)
    top_e = select(nodes, p.Z_DISC_TOP, r_max=PROBE_R, centre=(EDGE_R, 0.0))
    for name, ids in (("pad", pad), ("stop", stop_ring), ("lid", lid_far), ("probe", top_e)):
        assert ids, f"no nodes for {name}: check the mesh and housing_params"
    return [
        Case("L1 centre 20 N", pad + stop_ring, pad, [], [(top_c, (0, 0, -OVERLOAD_N))]),
        Case("L2 edge 20 N", pad + stop_ring, pad, [], [(top_e, (0, 0, -OVERLOAD_N))]),
        Case(
            "L3 edge 5 N",
            stop_near + lid_far,
            pad,
            [],
            [(top_e, (0, 0, -PRESS_N)), (pad, (0, 0, SWITCH_N))],
            note="pad drop = extra switch travel from bending",
        ),
        Case("L4 column side 6 N", [], [], flange, [(pad, (SIDE_N, 0, 0))]),
    ]


def summarise(nodes: Nodes, tets: dict[int, list[int]], case: Case, dat: str) -> dict:
    disp, stress = parse_dat(dat)
    z_col_top, z_col_bot = p.Z_DISC_BOT, p.Z_PAD_BOT + p.PAD_T
    vm_all, vm_col = [], []
    for e, s in stress:
        vm = von_mises(*s)
        vm_all.append(vm)
        xc, yc, zc = (sum(nodes[n][i] for n in tets[e][:4]) / 4 for i in range(3))
        in_column = math.hypot(xc, yc) < p.PLUNGER_ROOT_R + 0.2
        if in_column and z_col_bot + 0.2 < zc < z_col_top:
            vm_col.append(vm)
    vm_all.sort()
    vm_col.sort()
    pad = select(nodes, p.Z_PAD_BOT, r_max=p.SW_ACT_D / 2)
    umax = max(math.sqrt(sum(c * c for c in u)) for u in disp.values())
    pad_dz = sum(disp[n][2] for n in pad) / len(pad)

    def pct(v: list[float], q: float) -> float:
        return v[min(len(v) - 1, int(q * len(v)))] if v else 0.0

    return {
        "case": case.name,
        "note": case.note,
        "vm_max_mpa": vm_all[-1],
        "vm_p995_mpa": pct(vm_all, 0.995),
        "column_vm_max_mpa": vm_col[-1] if vm_col else 0.0,
        "column_vm_p995_mpa": pct(vm_col, 0.995),
        "u_max_mm": umax,
        "pad_dz_mm": pad_dz,
    }


def tool(name: str) -> str:
    path = os.environ.get(f"{name.upper()}_BIN") or shutil.which(name)
    if not path:
        raise SystemExit(
            f"fem_disc: NOT RUN - {name} not found (run inside FreeCAD, see the docstring)"
        )
    return path


def main() -> None:
    build = Path(os.environ.get("MECH_BUILD_DIR", "build/mech"))
    out = build / "fem"
    out.mkdir(parents=True, exist_ok=True)
    step = build / "disc.step"
    if not step.exists():
        raise SystemExit(
            "fem_disc: NOT RUN - build/mech/disc.step missing (run scripts/ci_mech.sh)"
        )
    mesh = out / "disc_mesh.inp"
    subprocess.run(
        [tool("gmsh"), str(step), "-3", "-order", "2", "-clmax", str(MESH_SIZE),
         "-format", "inp", "-o", str(mesh), "-v", "1"],
        check=True,
    )  # fmt: skip
    nodes, tets = parse_inp(mesh.read_text())
    print(f"fem_disc: {len(nodes)} nodes, {len(tets)} C3D10 elements, mesh size {MESH_SIZE} mm")
    results = []
    for k, case in enumerate(cases(nodes), start=1):
        job = out / f"case{k}"
        job.with_suffix(".inp").write_text(deck(nodes, tets, case, E_PETG, NU_PETG))
        subprocess.run([tool("ccx"), job.name], cwd=out, check=True, capture_output=True)
        res = summarise(nodes, tets, case, job.with_suffix(".dat").read_text())
        results.append(res)
        print(
            f"fem_disc: {res['case']:20s} von Mises max {res['vm_max_mpa']:6.2f} MPa "
            f"(99.5 % {res['vm_p995_mpa']:5.2f}), column max {res['column_vm_max_mpa']:5.2f} "
            f"(99.5 % {res['column_vm_p995_mpa']:5.2f}), |u| max {res['u_max_mm']:.4f} mm, "
            f"pad dz {res['pad_dz_mm']:+.4f} mm"
        )
    (out / "fem_disc.json").write_text(json.dumps(results, indent=2))
    print("fem_disc: OK, written to", out)


if __name__ == "__main__":
    main()
