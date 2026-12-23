# Board temperature above the shell, with KiTherm (2026-12-23)

- **Status:** simulation with assumed heat transfer, not a measurement. It changes no design file and no document status.
- **Trace:** HW-013 (every part within its rated limit), MECH-005, RISK-005.
- **Tool:** [KiTherm](https://github.com/samerps/KiTherm) 0.4.0 at commit `3a26685` (GPL-3.0), mesh method, Gmsh 4.15.2, in a
  container without network access, on a copy of the stored board with the JLC04161H-7628 stack added.
- **Question:** the report `analysis-thermal-housing-2026-12-22.md` computes the mean shell temperature. It takes the parts as
  at least that warm. How much warmer is the board?

## 1. Result

- **With only air around it, the board is far warmer than the shell.** The board rests on three printed pads of 4 x 2 mm.
  They carry about 0.002 W/K; the air and radiation carry about 0.07 W/K. The hottest LED is 40 K above its surroundings in
  the housing at DEFAULT, 69 K at HIGH_LOCKED and 110 K at HIGH.
- **Added to the shell temperature, the hottest LED passes its 85 degC limit even at DEFAULT** (500 mA, the cap, at a room of
  35 degC: 90 to 106 degC). With the optimistic coefficient of
  16 W/m2K on both faces the range is 82 to 98 degC. This holds only if the cap is drawn all the time and all power becomes heat.
- **A gap pad between the board underside and the floor is a cheap countermeasure** (the underside has no parts, the gap is
  3 mm). Whether it works depends on where the floor can send the heat: see section 4.
- **Hot spots:** the LEDs differ by up to 25 K around the ring at HIGH (9 K at DEFAULT). U7 is 12 K above the board mean at
  HIGH. U8 is 8 K above it at DEFAULT. U9 is not a hot spot.

## 2. Model

- Both faces exchange heat with one temperature, the inside of the housing, by a fixed coefficient that includes radiation.
  Top: 10 W/m2K. Bottom: 16 W/m2K with the 3 mm air gap. These values are assumptions.
- The powers follow the other desk analyses: 3V3 current 60 mA (U9 0.20 W, U8 0.10 W), U7 = I2 x 135 mohm, the rest of
  5 V x I shared over the 36 LEDs. All power is taken as heat; light that leaves lowers every rise by about 10 to 20 %.
- Part bodies are the default SMD package of the tool (1 mm, k 20, attach 0.05 mm). Mesh 0.6 mm near parts, 1.5 to 2 mm in
  copper, 190 000 nodes. The energy balance closes. A finer mesh (235 000 nodes, 1.1 million elements) changes no rise of the
  DEFAULT air-gap case by more than 0.2 K.
- The rises add to the shell temperature of the lumped model, as two resistances in series.

## 3. Rise over the inside of the housing (K)

| Level | Under the board (h top / bottom, W/m2K) | Board mean (underside) | LEDs | U7 | U8 | U9 |
|---|---|---|---|---|---|---|
| DEFAULT | air gap (10 / 16) | 29 | 31 to 40 | 28 | 37 | 30 |
| DEFAULT | pad, part of the face (10 / 100) | 8 | 11 to 18 | 8 | 17 | 11 |
| DEFAULT | pad, whole face (10 / 500) | 2 | 7 to 11 | 4 | 10 | 5 |
| HIGH_LOCKED | air gap (10 / 16) | 49 | 54 to 69 | 52 | 55 | 46 |
| HIGH_LOCKED | pad, part of the face (10 / 100) | 13 | 20 to 32 | 18 | 21 | 15 |
| HIGH_LOCKED | pad, whole face (10 / 500) | 3 | 11 to 20 | 9 | 12 | 6 |
| HIGH | air gap (10 / 16) | 79 | 85 to 110 | 91 | 81 | 70 |
| HIGH | pad, part of the face (10 / 100) | 21 | 32 to 51 | 35 | 28 | 21 |
| HIGH | pad, whole face (10 / 500) | 5 | 18 to 32 | 20 | 13 | 8 |

## 4. Hottest LED at a room of 35 degC (degC)

Shell mean temperature from the housing report (best to worst of its four cases) plus the rise of section 3.

| Level | Mean shell | Air gap | Pad, part of the face | Pad, whole face |
|---|---|---|---|---|
| DEFAULT | 50 to 66 | 90 to 106 | 68 to 84 | 61 to 77 |
| HIGH_LOCKED | 60 to 85 | 129 to 154 | 92 to 117 | 80 to 105 |
| HIGH | 74 to 109 | 184 to 220 | 125 to 161 | 106 to 141 |

Limit of the LEDs: 85 degC (evidence register, `ws2812b-2020-v6`).

- The lumped model takes the shell as one temperature. A pad sends the heat into the floor. The lamp mounts on an accessory
  by its floor, so the floor can be a covered face that sheds little, and 2 mm of printed plastic spreads heat badly. The
  pad columns are therefore optimistic for that case. A model of the housing walls, or a measurement, must settle it.
- The part temperatures in the housing report are lower bounds. These numbers show how far below.

## 5. What to do (owner decisions, none taken)

1. Run TC-213 with a thermocouple on the board at an LED, first at the DEFAULT cap, then at HIGH_LOCKED. Do this before
   long use at full load in a closed housing. It settles the assumed coefficients.
2. In the next mechanical revision, give the board a heat path to the shell and model the walls with it.
3. Review the likelihood of RISK-005 (now 3).

## 6. Not covered

- No measurement. No airflow or natural-convection solution inside the housing: the coefficients are assumed.
- No heat from light absorbed in the diffuser, no accessory or table contact.

## Appendix: scripts

`lumnal.thermal.json` comes from `kitherm init` plus `kitherm sources ... add D1-D36` and `add U7,U8,U9`. The driver:

```python
"""Closed-housing cases for KiTherm: the board exchanges heat with surroundings at 0 degC, so results are rises."""
import copy, json, subprocess, sys
from pathlib import Path

base = json.loads(Path("/kt/lumnal.thermal.json").read_text())
LEVELS = {"DEFAULT": 0.50, "HIGH_LOCKED": 0.85, "HIGH": 1.35}
I3V3, VBUS, RON = 0.060, 5.0, 0.135
SURF = ["top_cu", "top_bare", "bottom_cu", "bottom_bare", "edges", "sources_top", "sources_sides"]


def powers(amps):
    p = {"U9": 3.3 * I3V3, "U8": (VBUS - 3.3) * I3V3, "U7": RON * amps**2}
    led = (VBUS * amps - p["U9"] - p["U8"] - p["U7"]) / 36
    p.update({f"D{i}": led for i in range(1, 37)})
    return p


def case(level, h):
    d = copy.deepcopy(base)
    p = powers(LEVELS[level])
    for s in d["sources"]:
        s["power"] = round(p[s["ref"]], 4)
    d["ambient_C"] = 0.0
    d["mesh"].update(fine=0.6, copper=1.5, copper_far=2.0, max=4.0, per_part=False)
    d["boundaries"] = [{"name": "inside of the housing", "type": "convection", "h_mode": "fixed", "h": h, "emissivity": 0.0, "surfaces": SURF}]
    d["output_dir"] = "out_HIGH_8"
    path = Path(f"/kt/{level}_{h}.thermal.json")
    path.write_text(json.dumps(d, indent=1))
    if "--write" in sys.argv:
        return print(f"wrote {path}")
    r = subprocess.run(["/venv/bin/kitherm", "run", str(path), "--json", "--quiet"], capture_output=True, text=True, cwd="/kt", check=False)
    Path(f"/kt/{level}_{h}.result.json").write_text(r.stdout)
    Path(f"/kt/{level}_{h}.log").write_text(r.stderr)
    Path(f"/kt/{level}_{h}.full.json").write_text(Path(f"/kt/out_HIGH_8/baseline/results.json").read_text())
    print(f"RUN {level} h={h}: rc={r.returncode} total {sum(p.values()):.3f} W, stdout {len(r.stdout)} bytes")


if __name__ == "__main__":
    for level, h in [a.split(":") for a in sys.argv[1:] if ":" in a]:
        case(level, int(h))
```

The variants of the underside:

```python
"""Variants: different exchange on the top and on the bottom of the board (air gap, or a gap pad to the floor)."""
import json, subprocess
from pathlib import Path

import drive

TOP = ["top_cu", "top_bare", "edges", "sources_top", "sources_sides"]
BOTTOM = ["bottom_cu", "bottom_bare"]
# name: (h top, h bottom) in W/m2K. 3 mm air gap with radiation; pad 3 mm, k 1.5 W/mK over the whole or about a fifth of the face.
VARIANTS = {"air": (10, 16), "pad_part": (10, 100), "pad_full": (10, 500)}


def run(level, name):
    top, bottom = VARIANTS[name]
    d = json.loads(Path(f"/kt/{level}_8.thermal.json").read_text())
    base = {"type": "convection", "h_mode": "fixed", "emissivity": 0.0}
    d["boundaries"] = [dict(base, name="top and edges", h=top, surfaces=TOP), dict(base, name="bottom", h=bottom, surfaces=BOTTOM)]
    path = Path(f"/kt/{level}_{name}.thermal.json")
    path.write_text(json.dumps(d, indent=1))
    r = subprocess.run(["/venv/bin/kitherm", "run", str(path), "--json", "--quiet"], capture_output=True, text=True, cwd="/kt", check=False)
    res, full = json.loads(r.stdout), json.loads(Path("/kt/out_HIGH_8/baseline/results.json").read_text())
    parts = [v for k, v in full["surfaces"].items() if k.startswith("bottom")]
    mean = sum(x["T_mean_C"] * x["area_mm2"] for x in parts) / sum(x["area_mm2"] for x in parts)
    s = {x["ref"]: x["rise_K"] for x in res["sources"]}
    leds = [s[f"D{i}"] for i in range(1, 37)]
    out = {"level": level, "variant": name, "h_top": top, "h_bottom": bottom, "board_mean": mean, "led_min": min(leds),
           "led_max": max(leds), "U7": s["U7"], "U8": s["U8"], "U9": s["U9"], "energy_error_pct": res["energy_error_pct"]}
    Path(f"/kt/{level}_{name}.summary.json").write_text(json.dumps(out))
    print(f"{level:12s} {name:9s} mean {mean:5.1f}  LED {min(leds):5.1f}..{max(leds):5.1f}  U7 {s['U7']:5.1f}  U8 {s['U8']:5.1f}  U9 {s['U9']:5.1f}  err {res['energy_error_pct']}%")


for level in ("DEFAULT", "HIGH_LOCKED", "HIGH"):
    for name in VARIANTS:
        run(level, name)
```
