# Further thermal and EMC analyses of the board: tools and first results

Survey and desk analysis of 2026-12-22. Nothing here is a measurement or a compliance result.

## 1. Tools found online

Read from the project pages on 2026-12-22. kicad-happy (section 7), padne (`analysis-dc-drop-padne-2026-12-22.md`) and KiTherm
(`analysis-thermal-board-kitherm-2026-12-23.md`) were run afterwards. For the others every capability and validation statement is the project's own.

| Tool | What it adds | Licence, state | Use for this board |
|---|---|---|---|
| [kicad-happy](https://github.com/aklofas/kicad-happy) | Rule-based EMC risk review of schematic and PCB (return path, stitching, decoupling, filters, ESD); headless Python, KiCad 10 | MIT; release 3.0.3; no validation against measurements stated | Worth one trial as a second reviewer. Its findings need triage |
| [KiTherm](https://github.com/samerps/KiTherm) | 3D steady temperature of the whole board from the `.kicad_pcb` | GPL-3.0; 0.4.0, "early development"; states a comparison with measured still-air boards | For hot spots (U7, U8, LEDs) after the housing question is settled. Needs extra solvers |
| [padne](https://github.com/atx/padne) | 2.5D FEM of DC voltage drop and current density; command line | GPL-3.0; native build | Current crowding in pours and vias; `pcb_power_check.py` already gives the drop of 12 nets |
| [gerber2ems](https://github.com/antmicro/gerber2ems) with openEMS | Field solver for traces (impedance, S-parameters) | Apache-2.0; openEMS built from source | Not worth it now: USB full speed (12 Mbit/s) and 800 kHz LED data |
| [Ki-PIDA](https://github.com/lapnesee/KiPIDA) | KiCad GUI plugin: IR drop, decoupling impedance, thermal, EMC rules | AGPL-3.0; no release | Not for CI: it runs from the open KiCad board (no headless mode stated) |
| [SPIKE](https://github.com/wayri/SPIKE) | Workbench for power, signal and thermal analysis | Apache-2.0; 0.5.7; its own numerical review is pending | Not yet |

No tool found predicts emission levels well enough to replace a pre-compliance scan (near-field probe or LISN with a spectrum analyser), which needs hardware.

## 2. Thermal

See `analysis-thermal-housing-2026-12-22.md`. This is the largest finding: the housing, not the board copper, limits the LED current.

## 3. Return path of the signal nets

Method: the check of HW-025 (`gnd_coverage.py`, a sample every 0.1 mm over filled GND on an adjacent layer), applied to every signal net of the stored board, not only USB. HW-025 itself applies to USB only, so **no requirement is failed here**. Script in section 6.

- 64 signal nets, 549 mm of track. 153 mm is not over GND (the exemptions of HW-025 apply).
- On B.Cu the reference is In2, which carries the +5V area as well as GND. By a mid-point sample without the exemptions, 171 mm of B.Cu track is over the +5V area, 25 mm (B.Cu) and 20 mm (F.Cu) over no copper.
- Nets with the most length off GND: HOLD_OK 23 mm, FAULT_N 22 mm, CC_OK_1A5 20 mm, D16 to D33 LED data 19 mm, CC_OUT1_N 17 mm, the GPIO0 net to R23 14 mm. LED_DATA from the module: 2 mm.
- 38 signal vias; 23 are more than 2 mm from a GND via or GND through-hole pad. Where the reference changes to the +5V area, a capacitor and not a GND via carries the return.

Reading: most of these are slow logic lines, where the return path matters little for emissions. The D16 to D33 LED data link is the one to probe in a pre-compliance scan (compliance matrix F13 names the long data links). No board change is recommended from this alone.

## 4. Proposed next steps, in order

1. **Owner:** decide the interim current cap and the housing material (report of section 2).
2. **Owner:** approve an EMC and ESD requirement. None exists (compliance matrix F2, open since 2026-11-03), so no EMC work on the board can trace to one. I can draft it.
3. ESD discharge simulation at the J1 pins: **done the same day**, see `analysis-esd-usb-2026-12-22.md`. It proposes series resistor footprints in D+ and D- (owner decision).
4. Trial run of kicad-happy on a copy of the board: **done**, section 7.
5. KiTherm for component hot spots, once the current cap is fixed. A first pass with the existing models is in the thermal report (parts in the housing).
6. With hardware: TC-213 (temperature) and a near-field scan of the LED data links, the USB cable and the module area.

## 5. Not done

No third-party tool other than kicad-happy, padne and KiTherm was run. No emission, immunity, ESD or thermal measurement. No signal integrity simulation.

## 6. Script of section 3

Run in the image that `ci.yml` pins, repository mounted read-only at `/work`.

```python
# Scratch analysis: the HW-025 method of gnd_coverage.py applied to every signal net, plus GND via distance at signal vias.
import json, math, sys
sys.path.insert(0, "/work/hw/kicad/gen")
import pcbnew
import gnd_coverage as g

b = pcbnew.LoadBoard("/work/hw/kicad/board/lumnal.kicad_pcb")
pcbnew.ZONE_FILLER(b).Fill(b.Zones())
stack = g._stack(b)
power = {"GND", "+5V", "+3V3", "VBUS", "VBUS_IC"}
tracks = list(b.GetTracks())
gnd_pts = [(pcbnew.ToMM(t.GetPosition().x), pcbnew.ToMM(t.GetPosition().y)) for t in tracks
           if t.GetClass() == "PCB_VIA" and t.GetNetname() == "GND"]
gnd_pts += [(pcbnew.ToMM(p.GetPosition().x), pcbnew.ToMM(p.GetPosition().y)) for f in b.GetFootprints() for p in f.Pads()
            if p.GetNetname() == "GND" and p.GetAttribute() == pcbnew.PAD_ATTRIB_PTH]
rows = []
for net in sorted({t.GetNetname() for t in tracks}):
    if not net or net.lstrip("/") in power:
        continue
    segs = [t for t in tracks if t.GetNetname() == net and t.GetClass() == "PCB_TRACK"]
    length = sum(pcbnew.ToMM(t.GetLength()) for t in segs)
    _ok, bad, _found = g._over_gnd(b, (net,), stack)
    vias = [t for t in tracks if t.GetNetname() == net and t.GetClass() == "PCB_VIA"]
    d = [min(math.hypot(pcbnew.ToMM(v.GetPosition().x) - x, pcbnew.ToMM(v.GetPosition().y) - y) for x, y in gnd_pts) for v in vias]
    rows.append({"net": net, "mm": round(length, 1), "off_gnd_mm": round(bad * g.SAMPLE_MM, 1), "vias": len(vias),
                 "max_gnd_via_mm": round(max(d), 2) if d else None, "over_2mm": sum(x > 2.0 for x in d)})
print(json.dumps({"gnd_points": len(gnd_pts), "rows": rows}))
```

Second script (what lies under the off-GND track):

```python
import math, sys, collections
sys.path.insert(0, "/work/hw/kicad/gen")
import pcbnew
import gnd_coverage as g
b = pcbnew.LoadBoard("/work/hw/kicad/board/lumnal.kicad_pcb")
pcbnew.ZONE_FILLER(b).Fill(b.Zones())
stack = g._stack(b)
zones = [(z.GetNetname(), [b.GetLayerName(l) for l in z.GetLayerSet().Seq()]) for z in b.Zones() if not z.GetIsRuleArea()]
print("zones:", collections.Counter((n, tuple(l)) for n, l in zones).most_common())
fills = {}
for z in b.Zones():
    if z.GetIsRuleArea():
        continue
    for lay in stack:
        if z.IsOnLayer(lay):
            fills.setdefault(lay, []).append((z.GetNetname(), z.GetFilledPolysList(lay)))
under = collections.Counter(); on = collections.Counter()
for t in b.GetTracks():
    net = t.GetNetname()
    if t.GetClass() != "PCB_TRACK" or net.lstrip("/") in {"GND", "+5V", "+3V3", "VBUS", "VBUS_IC"}:
        continue
    i = stack.index(t.GetLayer())
    adj = [stack[j] for j in (i - 1, i + 1) if 0 <= j < len(stack)]
    x0, y0, x1, y1 = (pcbnew.ToMM(v) for v in (t.GetStart().x, t.GetStart().y, t.GetEnd().x, t.GetEnd().y))
    n = max(1, math.ceil(math.hypot(x1 - x0, y1 - y0) / 0.1))
    for k in range(n):
        x, y = x0 + (x1 - x0) * (k + 0.5) / n, y0 + (y1 - y0) * (k + 0.5) / n
        nets = {zn for lay in adj for zn, ps in fills.get(lay, []) if g._contains(ps, x, y)}
        on[b.GetLayerName(t.GetLayer())] += 0.1
        if "GND" not in nets:
            under[(b.GetLayerName(t.GetLayer()), ",".join(sorted(nets)) or "no copper")] += 0.1
print("signal mm per layer (approx):", {k: round(v) for k, v in on.items()})
print("off-GND mm by (layer, what is under it):", {f"{k[0]} over {k[1]}": round(v, 1) for k, v in under.most_common()})
```

## 7. Trial run of kicad-happy

kicad-happy at commit `84dd153` (MIT), run on a copy of the stored board and schematic in the image of `ci.yml` with no network: schematic, board, EMC (`--market eu`), thermal (`--ambient 60`) and cross analyzers. 25 EMC, 11 thermal and 3 cross findings. Each warning and error was checked against the board:

| Finding | Verdict |
|---|---|
| RP-001: no stitching via at a layer change (17 nets) | Agrees with section 3. Mostly slow lines |
| GP-001, RP-002: reference plane gaps (USB D+/D- 84 to 85 %, CC2 68 %, CC1 94 %) | Gaps confirmed, all at J1 (x 57 to 64 mm). Own raw figures: 93, 95, 59 and 38 %. The USB part there is the exemption of HW-025 (owner decision D81); CC lines are quasi-static. No change |
| GP-004: In2 ground fill 43 % | By design: In2 holds GND and the +5V area |
| BE-001: LED_ROW2 0.20 mm from the board edge | **Wrong.** Smallest copper to edge distance is 2.53 mm; the outline has no cutout |
| ES-001: TVS2 far from J1 | **Wrong.** TVS2 protects the button (nets BUTTON and GND) |
| EG-001: two unprotected pins on J1 | **Wrong.** SBU1 and SBU2 are not connected |
| TS-001: U8 at 166 degC with 60 degC ambient | Same direction as the thermal report; it assumes 250 mA average on 3V3, more than the 157 mA download case there |

Result: no new design problem. It did not report the missing series resistors on D+ and D- (see the ESD report). Three of the warnings are false, so its output needs review and is not fit as a CI gate as it is.

