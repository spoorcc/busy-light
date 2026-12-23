# DC voltage drop and current density with padne (2026-12-22)

- **Status:** analysis, not a measurement. It changes no design file and no document status.
- **Trace:** HW-013, HW-018, HW-020 (copper drop and current).
- **Tool:** [padne](https://github.com/atx/padne) at commit `acab836` (GPL-3.0), a 2.5D finite-element solver for DC current in
  copper. KiCad 10.0.9. It ran in a container without network access, on a copy of the stored board with the
  JLC04161H-7628 stack added (the stored board has none).
- **Assumed loads:** VBUS 5 V at J1, R22 5.05 mohm, switch U7 135 mohm, the LED current shared evenly over 36 LEDs,
  0.25 A on the 3V3 regulator. Cases: 1.35 A (highest level) and 1.72 A (switch limit, HW-020).

## 1. Voltage drop

| Quantity | 1.35 A | 1.72 A |
|---|---|---|
| Supply at the LED pads, lowest to highest | 4.794 to 4.796 V | 4.738 to 4.740 V |
| Spread between LEDs | 1.9 mV | 2.3 mV |
| Ground rise at the LEDs, highest | 2.7 mV | 3.3 mV |
| VBUS copper, J1 to R22 | 6.1 mV | 7.8 mV |
| VBUS_IC copper, R22 to U7 | 3.4 mV | 4.3 mV |
| 3V3 copper, U8 to U9 (0.25 A) | 2.4 mV | 2.4 mV |
| Loss in the copper | 20.2 mW | 32.2 mW |

**Compared with `pcb_power_check.py`** (same board, 1.72 A): U7 to D16 is 10.9 mV here and 16.2 mV there, U7 to D1 9.5 and
14.6 mV, VBUS 7.8 and 10.6 mV, VBUS_IC 4.3 and 5.3 mV. padne is 0 to 35 % lower, the same order. The project check is the
safer of the two and its limits stay as they are.

## 2. Current density and vias (1.35 A)

- Highest on F.Cu: 88 A/mm2 in the 0.65 mm VBUS_IC track at R22, then 84 (R22), 76 (TVS1), 72 and 66 A/mm2 near U7. The
  IPC-2221 formula gives about 5.5 K of track heating for 0.65 mm at 1.35 A and 9.6 K at 1.72 A.
- The high values on In1 are at the J1 ground pads, where the model injects the current. Not a property of the board.
- **One via carries most of the LED current.** The 0.3 mm via at (51.9, 33.8), 0.8 mm from U7 pin 6, carries 0.95 A of
  1.35 A into the +5V plane (about 1.21 A at 1.72 A). The second via at (52.6, 34.5) carries 0.40 A. The sum into the plane
  equals the sum out. With 25 um plating that is 37 A/mm2 at 0.95 A and 47 A/mm2 at 1.21 A (the 1.72 A case); with 18 um that is 53 and
  67 A/mm2. The IPC-2221 rises of 4 to 6 K (barrel as an outer conductor) and 17 to 31 K (inner) are not re-derived
  here; the current they assume is not stated in this report.
- This is not a failure against any requirement, and no project rule limits the current of a via.
  **Proposal for the next board revision:** add two to four +5V vias at U7 pin 6. **Owner decision.**

## 3. Not covered

- The loads are assumptions and steady. No temperature dependence of copper, no transients of the LED drivers.
- The voltage drop inside U7, R22 and the connector contacts is modelled as one resistor or not at all.
- No measurement.

## Appendix: scripts

Main script (`padne_dc.py`, run in a container with padne, KiCad's Python and the board copy at `/in`):

```python
"""DC drop and current density of the stored board with padne. Loads are analyst assumptions."""
import json, math, shutil, sys, tempfile
from pathlib import Path

import numpy as np
import pcbnew
from scipy.spatial import cKDTree

import padne.kicad
import padne.solver

SRC = Path("/in")
work = Path(tempfile.mkdtemp())
for f in SRC.iterdir():
    if f.is_file():
        shutil.copy(f, work / f.name)
# The stored board has no stack-up section; the working copy gets the one pcb_power_check.py assumes (JLC04161H-7628).
pcb = work / "lumnal.kicad_pcb"
text = pcb.read_text()
if "(stackup" not in text:
    layer = lambda n, t, h: f'(layer "{n}" (type "{t}") (thickness {h}))'
    stack = "".join([layer("F.Cu", "copper", 0.035), layer("dielectric 1", "prepreg", 0.2104), layer("In1.Cu", "copper", 0.0152),
                     layer("dielectric 2", "core", 1.065), layer("In2.Cu", "copper", 0.0152), layer("dielectric 3", "prepreg", 0.2104),
                     layer("B.Cu", "copper", 0.035)])
    pcb.write_text(text.replace("(setup", f"(setup (stackup {stack})", 1))
board = pcbnew.LoadBoard(str(pcb))
MM = pcbnew.ToMM
fps = {f.GetReference(): f for f in board.GetFootprints()}
pads = {(r, p.GetNumber()): p for r, f in fps.items() for p in f.Pads()}
LEDS = sorted((r for r in fps if r[0] == "D" and r[1:].isdigit()), key=lambda r: int(r[1:]))
gnd9 = ",".join(f"U9.{p.GetNumber()}" for p in fps["U9"].Pads() if p.GetNetname() == "GND" and p.GetNumber() in ("1", "2", "11", "14"))


def directives(total_a, ldo_a, p2p=None):
    d = ["!padne COPPER conductivity=5.81e7",
         "!padne VOLTAGE v=5V p=J1.A4,J1.A9,J1.B4,J1.B9 n=J1.A1,J1.A12,J1.B1,J1.B12",
         "!padne RESISTANCE r=5.05m a=R22.1 b=R22.2",
         "!padne RESISTANCE r=135m a=U7.1,U7.3 b=U7.6"]
    if p2p:
        d.append(f"!padne CURRENT i={total_a}A f={p2p}.4 t={p2p}.2")
    else:
        each = (total_a - ldo_a) / len(LEDS)
        d += [f"!padne CURRENT i={each * 1000:.4f}mA f={r}.4 t={r}.2" for r in LEDS]
        d.append(f"!padne CURRENT i={ldo_a}A f=U8.1 t=U8.2")
        d.append("!padne VOLTAGE v=3.3V p=U8.5 n=U8.2")
        d.append(f"!padne CURRENT i={ldo_a}A f=U9.3 t={gnd9}")
    path = work / "dir.txt"
    path.write_text("\n".join(d) + "\n")
    return path


def solve(total_a, ldo_a, p2p=None):
    extra = padne.kicad.load_directives_file(directives(total_a, ldo_a, p2p))
    prob = padne.kicad.load_kicad_project(work / "lumnal.kicad_pro", extra_directives=extra, schematic_directives=False)
    sol = padne.solver.solve(prob)
    layers = {}
    for layer, ls in zip(prob.layers, sol.layer_solutions):
        xy, val, jmax, watts = [], [], [], 0.0
        for msh, pot, pd in zip(ls.meshes, ls.potentials, ls.power_densities):
            for v in msh.vertices:
                xy.append((v.p.x, v.p.y))
                val.append(pot.values[v.i])
            for face in msh.faces:
                if face.is_boundary:
                    continue
                pts = [v.p for v in face.vertices]
                area = 0.5 * abs((pts[1].x - pts[0].x) * (pts[2].y - pts[0].y) - (pts[2].x - pts[0].x) * (pts[1].y - pts[0].y))
                w = pd.values[face.i]
                watts += w * area
                c = (sum(p.x for p in pts) / 3, sum(p.y for p in pts) / 3)
                jmax.append((math.sqrt(max(w, 0) * layer.conductance) / layer.thickness, area, c))
        layers[layer.name] = (cKDTree(np.array(xy)), np.array(val), jmax, watts, layer.thickness)
    return sol, layers


def potential(layers, ref, num, layer="F.Cu"):
    p = pads[(ref, num)].GetPosition()
    tree, val = layers[layer][0], layers[layer][1]
    best = None
    for sign in (1, -1):
        d, i = tree.query((MM(p.x), sign * MM(p.y)))
        if best is None or d < best[0]:
            best = (d, i)
    if best[0] > 0.6:
        raise RuntimeError(f"no mesh vertex near {ref}.{num} on {layer}: {best[0]:.2f} mm")
    return float(val[best[1]])


def report(name, total_a, ldo_a):
    sol, layers = solve(total_a, ldo_a)
    v = {r: potential(layers, r, "4") - potential(layers, r, "2") for r in LEDS}
    rise = {r: potential(layers, r, "2") - potential(layers, "J1", "A1") for r in LEDS}
    lo, hi = min(v, key=v.get), max(v, key=v.get)
    print(f"CASE {name}: total {total_a} A, of which 3V3 regulator {ldo_a} A; ground node current {sol.solver_info.ground_node_current:.2e} A, residual {sol.solver_info.relative_residual:.1e}")
    print(f"  LED supply at the pads: lowest {lo} {v[lo]:.4f} V, highest {hi} {v[hi]:.4f} V, spread {1000 * (v[hi] - v[lo]):.1f} mV; ground rise at the LEDs up to {1000 * max(rise.values()):.1f} mV")
    print(f"  VBUS copper J1->R22 {1000 * (potential(layers, 'J1', 'A4') - potential(layers, 'R22', '1')):.1f} mV; VBUS_IC R22->U7 {1000 * (potential(layers, 'R22', '2') - potential(layers, 'U7', '1')):.1f} mV; 3V3 U8->U9 {1000 * (potential(layers, 'U8', '5') - potential(layers, 'U9', '3')):.1f} mV")
    total_w = sum(x[3] for x in layers.values())
    print(f"  copper loss {1000 * total_w:.1f} mW: " + ", ".join(f"{n} {1000 * x[3]:.1f}" for n, x in layers.items()))
    for n, (_, _, j, _, th) in layers.items():
        j.sort(reverse=True)
        area, acc, j999 = sum(a for _, a, _ in j), 0.0, 0.0
        for val, a, _ in j:
            acc += a
            if acc >= 0.001 * area:
                j999 = val
                break
        big = next(((val, c) for val, a, c in j if a > 0.02), j[0][::2])
        print(f"  {n} ({th * 1000:.1f} um): current density 99.9th percentile {j999:.1f} A/mm2, highest on a face over 0.02 mm2 {big[0]:.1f} A/mm2 at x={big[1][0]:.1f} y={big[1][1]:.1f}")
    return v


if __name__ == "__main__":
    report("HW-013 top step", 1.35, 0.25)
    report("HW-020 maximum", 1.72, 0.25)
    for led in ("D16", "D1"):
        _, layers = solve(1.72, 0.0, p2p=led)
        print(f"CHECK point to point U7.6 -> {led}.4 at 1.72 A: {1000 * (potential(layers, 'U7', '6') - potential(layers, led, '4')):.1f} mV")
```

Via currents (imports the script above):

```python
import math, sys
sys.path.insert(0, "/rp")
import padne_dc as m
import pcbnew

MM = m.MM
if __name__ == "__main__":
    _, layers = m.solve(1.35, 0.25)
    b = m.board
    vias = [t for t in b.GetTracks() if t.GetClass() == "PCB_VIA" and t.GetNetname() in ("+5V", "VBUS", "VBUS_IC", "/VBUS", "/VBUS_IC")]
    u7 = m.pads[("U7", "6")].GetPosition()
    probe = m.pads[("J1", "A4")].GetPosition()
    sign = 1 if layers["F.Cu"][0].query((MM(probe.x), MM(probe.y)))[0] <= layers["F.Cu"][0].query((MM(probe.x), -MM(probe.y)))[0] else -1
    length = 0.0175 + 0.2104 + 0.0152 + 1.065 + 0.0076
    out = []
    for t in vias:
        x, y, drill = MM(t.GetPosition().x), MM(t.GetPosition().y), MM(t.GetDrillValue())
        v = {}
        for name in ("F.Cu", "In2.Cu", "B.Cu"):
            tree, val = layers[name][0], layers[name][1]
            ring = [i for i in tree.query_ball_point((x, sign * y), drill / 2 + 0.03)]
            if ring:
                v[name] = float(sum(val[i] for i in ring) / len(ring))
        if "F.Cu" in v and "In2.Cu" in v and t.GetNetname().endswith("+5V"):
            area = math.pi * ((drill / 2 + 0.025) ** 2 - (drill / 2) ** 2)
            r = 1.306 / (58100 * area)
            i2 = (v["F.Cu"] - v["In2.Cu"]) / r  # into the In2 plane
            ib = (v["B.Cu"] - v["In2.Cu"]) / r if "B.Cu" in v else 0.0
            out.append((i2, x, y, math.hypot(x - MM(u7.x), y - MM(u7.y)), t.GetNetname(), drill, ib))
    out.sort(key=lambda o: -abs(o[0]))
    print(f"VIA +5V with both layers: {len(out)}; into In2 {sum(o[0] for o in out if o[0] > 0):.3f} A, out of In2 {-sum(o[0] for o in out if o[0] < 0):.3f} A; with B.Cu contact: {sum(1 for o in out if o[6] != 0)}")
    for i, x, y, d, net, drill, _ in out[:6]:
        print(f"VIA {net} drill {drill:.2f} at ({x:.1f},{y:.1f}), {d:.1f} mm from U7.6: {i:+.2f} A into In2")
```
