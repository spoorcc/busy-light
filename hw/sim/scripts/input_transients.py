# SPDX-License-Identifier: Apache-2.0
"""Transients at the USB-C input with each candidate switch of ADR-0042 (ngspice).

Usage: python3 input_transients.py   (prints the tables of the analysis report, about half a minute)

Circuit: source, cable (R, L), clamp diode, C2, switch, capacitors and load of the 5 V rail.
Three events:
  plug    the cable goes into a live source; does the 5 V rail come up, and how high does the input ring?
  step    the unit works at 5 V, then the source goes to a wrong voltage, fast or slowly
  short   the 5 V rail shorts; the switch opens and the cable pushes the input up

Source labels: [DS] datasheet read on 2026-12-24 (numbers in `analysis-input-protection.md`);
[BOARD] stored board; [ASSUME] stated parameter, no source.
The switches are functional models made from datasheet limits, not models of the maker. They do not
show heat, the slow current limit, or how fast the TPS25200 clamps (assumed: at once, the best
case). The clamp diode has no delay. A real charger limits its current; here it does not (worst case).
"""

from __future__ import annotations

import re
import subprocess
import sys
import tempfile
from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, replace
from itertools import product
from pathlib import Path

LOAD_A = 1.35  # SW-011, top cap
C_OUT = 15e-6  # [BOARD] 20 uF at 0 V, less with voltage: assumed 15 uF
C2_HALF_V = 25.0  # [ASSUME] voltage at which a 50 V part has half its capacitance

CABLES = {  # [ASSUME] about 0.6 uH and 50 mohm for each metre, plus the source
    "0.5 m": (0.3e-6, 0.05),
    "1 m": (0.6e-6, 0.08),
    "3 m": (1.8e-6, 0.18),
}


@dataclass(frozen=True)
class Clamp:
    """A flat-clamp diode: highest breakdown voltage and dynamic resistance [DS]."""

    vbr: float
    rdyn: float


@dataclass(frozen=True)
class Switch:
    """Functional model of one candidate."""

    name: str
    in_max: float  # [DS] absolute maximum of the input
    ron: float
    trip: float  # highest input voltage at which it switches off, or starts to clamp
    reset: float  # lowest input voltage at which it switches on again
    reset_off: float  # the same while the 5 V rail is down ("power good" low)
    delay: float  # [DS] typical response time
    clamp_out: float | None  # highest output voltage while clamping
    cuts: bool  # True: switches off above `trip`; False: clamps only
    fast_a: float  # [DS] output current that opens the switch at once
    fast_s: float  # [DS] typical response time to it


# Divider of the TPS25947: 0.1 % resistors, together 0.3 % error
OVLO_K, OVLO_K_OFF, OVLO_E = 4.75, 5.20, 0.003
FAST_A = 3 * 1.756  # [DS] three times the highest limit with 2.10 kohm
E_PLAIN = Switch(
    "TPS259474L, plain divider",
    28.0,
    0.045,
    1.223 * OVLO_K * (1 + OVLO_E),
    1.076 * OVLO_K * (1 - OVLO_E),
    1.076 * OVLO_K * (1 - OVLO_E),
    1.2e-6,
    None,
    cuts=True,
    fast_a=FAST_A,
    fast_s=0.5e-6,
)
E_PG = replace(
    E_PLAIN,
    name="TPS259474L, reset resistor",
    reset_off=1.076 * OVLO_K_OFF * (1 - OVLO_E),
)
F_CLAMP = Switch(
    "TPS259472A, clamps",
    28.0,
    0.045,
    6.2,
    6.1,
    6.1,
    5e-6,
    6.12,
    cuts=False,
    fast_a=FAST_A,
    fast_s=0.5e-6,
)
D_TPS25200 = Switch(
    "TPS25200", 20.0, 0.099, 8.45, 8.38, 8.38, 0.6e-6, 5.55, cuts=True, fast_a=1.72, fast_s=3.5e-6
)

# lines through the highest datasheet clamp voltage at 35 A: 28.35 V and 19.3 V
TVS2200 = Clamp(27.3, 0.03)


RESULTS = ("vinmax", "voutmax", "vend", "ttrip", "ipeak")


def _run(net: str) -> dict[str, float]:
    with tempfile.TemporaryDirectory() as d:
        cir = Path(d) / "c.cir"
        cir.write_text(net, encoding="utf-8")
        out = subprocess.run(
            ["ngspice", "-b", str(cir)], capture_output=True, text=True, timeout=90, check=False
        )
    text = out.stdout + out.stderr
    found = {m[1]: float(m[2]) for m in re.finditer(r"(?m)^(\w+)\s*=\s*([-+0-9.eE]+)", text)}
    if "vinmax" not in found or "aborted" in text:
        raise RuntimeError("no result from ngspice: " + text[-600:])
    return {k: x for k, x in found.items() if k in RESULTS}


def _front(cable: str, clamp: Clamp | None, c2: float, rd: float, i0: float) -> str:
    ind, res = CABLES[cable]
    diode = (
        f"BTVS in 0 I = V(in) > {clamp.vbr} ? (V(in)-{clamp.vbr})/{clamp.rdyn} : 0\n"
        if clamp
        else ""
    )
    return f"""RC src a {res}
LC a in {ind} IC={i0}
C2 in x Q='{c2}*{C2_HALF_V}*atan(V(in,x)/{C2_HALF_V})'
RESR x 0 {rd}
CHF in 0 100n IC=0
RLEAK in 0 1e5
{diode}"""


def _switch(sw: Switch) -> str:
    """Comparator with hysteresis, delay line and a pass element that follows its gate."""
    lim = "min(V(in), V(g))"
    if sw.clamp_out is not None:
        held = f"min({lim}, {sw.clamp_out})"
        lim = held if sw.cuts else f"(V(ovd) > 0.5 ? {held} : {lim})"
    on = "(V(ovd) > 0.5 ? 0 : 1)" if sw.cuts else "1"
    gate = "V(ovd) > 0.5" if sw.cuts else "0 > 1"
    ratio = sw.reset / sw.reset_off
    # "power good" low: the comparator sees a smaller part of the input voltage
    return f"""BSEN sen 0 V = V(in) * (V(out) > 4.2 ? 1 : {ratio})
* the comparator holds its state on a small capacitor (time constant 10 ns)
BOV 0 ovr I = V(sen) > {sw.trip} ? (1-V(ovr))*1e-2 : (V(sen) < {sw.reset} ? -V(ovr)*1e-2 : 0)
COV ovr 0 100p IC=0
BDRV drv 0 V = 2*V(ovr)
TDEL drv 0 ovd 0 Z0=50 TD={sw.delay}
RDEL ovd 0 50
BG 0 g I = ({gate}) ? -V(g)*1e-2 : (V(g) < 30 ? 5e-6 : 0)
CG g 0 1n
BP in p I = {on} * (V(oc) > 0.5 ? 0 : 1) * max(0, ({lim} - V(out)) / {sw.ron})
VP p out 0
* fast trip: a current above the limit for the response time opens the switch until the end
BOC 0 oct I = I(VP) > {sw.fast_a} ? 1e-3 : (V(oct) > 0.5 ? 0 : -V(oct)*1)
COC oct 0 {sw.fast_s * 1e-3 / 0.5}
BLAT oc 0 V = V(oct) > 0.5 ? 1 : 0
"""


def plug(
    sw: Switch, clamp: Clamp | None, v: float, cable: str, c2: float, rd: float
) -> dict[str, float]:
    """Plug into a live source. `vend` is the 5 V rail after 2.4 ms."""
    net = f"""* plug
VS src 0 PWL(0 0 50n {v})
{_front(cable, clamp, c2, rd, 0.0)}{_switch(sw)}COUT out 0 {C_OUT} IC=0
BL out 0 I = V(out) > 3 ? 0.13 : 0
RL out 0 1k
.ic V(in)=0 V(out)=0 V(g)=0
.options method=gear reltol=1e-3
.tran 100n 2.5m 0 200n uic
.meas tran vinmax MAX v(in)
.meas tran voutmax MAX v(out)
.meas tran vend FIND v(out) AT=2.4m
.end
"""
    return _run(net)


def step(
    sw: Switch, clamp: Clamp | None, v: float, ramp_us: float, cable: str, c2: float, rd: float
) -> dict[str, float]:
    """The source goes from 5 V to `v` in `ramp_us`, with the full load."""
    net = f"""* step
VS src 0 PWL(0 5.1 5u 5.1 {5 + ramp_us}u {v})
{_front(cable, clamp, c2, rd, LOAD_A)}{_switch(sw)}COUT out 0 {C_OUT} IC=4.9
BL out 0 I = V(out) > 3 ? {LOAD_A} : 0
RL out 0 1k
.ic V(in)=5 V(out)=4.9 V(g)=30
.options method=gear reltol=1e-3
.tran 10n 203.7u 0 20n uic
.meas tran vinmax MAX v(in)
.meas tran voutmax MAX v(out)
.end
"""
    return _run(net)


def short(
    clamp: Clamp | None, v: float, trip_a: float, delay: float, cable: str, c2: float, rd: float
) -> dict[str, float]:
    """The 5 V rail shorts with 20 mohm. The switch opens `delay` after `trip_a` and stays open."""

    def net(t_open: float) -> str:
        return f"""* short
VS src 0 {v}
{_front(cable, clamp, c2, rd, 0.0)}VG c 0 PWL(0 0 5u 0 5.05u 1 {t_open} 1 {t_open + 1e-7} 0)
S1 in y c 0 SM
RSH y z 0.02
VI z 0 0
.model SM SW(VT=0.5 VH=0 RON=0.045 ROFF=1e8)
.ic V(in)={v}
.options method=gear reltol=1e-3
.tran 5n 100u 0 10n uic
.meas tran vinmax MAX v(in) FROM=5u TO=100u
.meas tran ttrip WHEN i(VI)={trip_a} RISE=1
.meas tran ipeak MAX i(VI)
.end
"""

    first = _run(net(50e-6))
    return _run(net(first["ttrip"] + delay))


C2 = 4.7e-6
C2_CORNERS = (0.6, 1.1)  # [ASSUME] -40 % and +10 % at 0 V
DAMP = 1.0  # proposed resistor in series with C2, ohm
NO_DAMP = 0.005

Row = tuple[str, Switch, Clamp | None, float]
BUILDS: tuple[Row, ...] = (
    ("TPS25200, no clamp, no resistor", D_TPS25200, None, NO_DAMP),
    ("TPS25200, no clamp, 1 ohm", D_TPS25200, None, DAMP),
    ("TPS259474L, clamp, no resistor", E_PG, TVS2200, NO_DAMP),
    ("TPS259474L, clamp, 0.47 ohm", E_PG, TVS2200, 0.47),
    ("TPS259474L, clamp, 1 ohm", E_PG, TVS2200, DAMP),
    ("TPS259474L, no clamp, 1 ohm", E_PG, None, DAMP),
    ("TPS259474L, clamp, 1 ohm, plain divider", E_PLAIN, TVS2200, DAMP),
    ("TPS259472A, clamp, 1 ohm", F_CLAMP, TVS2200, DAMP),
)
PLUG_V = (5.25, 5.5, 12.0, 15.0, 21.0)
STEPS = ((9.0, 1.0), (21.0, 1.0), (21.0, 20.0), (21.0, 40.0), (21.0, 100.0))


def worst(fn: Callable[..., dict[str, float]], *args: object, rd: float = DAMP) -> dict[str, float]:
    """The highest value of each result over all cables and C2 corners, and the lowest `vend`."""
    got = [fn(*args, cable, C2 * k, rd) for cable, k in product(CABLES, C2_CORNERS)]
    res = {k: max(g[k] for g in got) for k in got[0]}
    if "vend" in res:
        res["vend"] = min(g["vend"] for g in got)
    return res


def main() -> int:
    slow_trip = replace(E_PG, fast_a=1e3)
    changes: list[Row] = [
        ("TPS25200, no clamp, 1 ohm", D_TPS25200, None, DAMP),
        ("TPS259474L, clamp, no resistor", E_PG, TVS2200, NO_DAMP),
        ("TPS259474L, clamp, 1 ohm", E_PG, TVS2200, DAMP),
        ("the same, fast trip ignored", slow_trip, TVS2200, DAMP),
    ]
    plugs = [(b, v) for b in BUILDS for v in PLUG_V]
    steps = [(b, v, us) for b in changes for v, us in STEPS]
    shorts = [
        ("TPS25200, no clamp, no resistor", None, NO_DAMP, 1.72, 3.5e-6, 20),
        ("TPS25200, no clamp, 1 ohm", None, DAMP, 1.72, 3.5e-6, 20),
        ("TPS259474L, clamp, no resistor", TVS2200, NO_DAMP, FAST_A, 0.5e-6, 28),
        ("TPS259474L, clamp, 1 ohm", TVS2200, DAMP, FAST_A, 0.5e-6, 28),
    ]
    with ThreadPoolExecutor(4) as pool:
        r_plug = list(pool.map(lambda a: worst(plug, *a[0][1:3], a[1], rd=a[0][3]), plugs))
        r_step = list(pool.map(lambda a: worst(step, *a[0][1:3], *a[1:], rd=a[0][3]), steps))
        r_short = list(pool.map(lambda a: worst(short, a[1], 5.5, *a[3:5], rd=a[2]), shorts))
    print("| Parts | Plug into | Input peak | Maximum | 5 V rail peak | 5 V rail after 2.4 ms |")
    print("|---|---|---|---|---|---|")
    for ((name, sw, *_), v), r in zip(plugs, r_plug, strict=True):
        print(
            f"| {name} | {v:g} V | {r['vinmax']:.1f} V | {sw.in_max:g} V "
            f"| {r['voutmax']:.2f} V | {r['vend']:.2f} V |"
        )
    print("\n| Parts | 5 V goes to | In | Input peak | Maximum | 5 V rail peak |")
    print("|---|---|---|---|---|---|")
    for ((name, sw, *_), v, us), r in zip(steps, r_step, strict=True):
        print(
            f"| {name} | {v:g} V | {us:g} us | {r['vinmax']:.1f} V | {sw.in_max:g} V "
            f"| {r['voutmax']:.2f} V |"
        )
    print("\n| Parts | Short on the 5 V rail at 5.5 V: input peak | Maximum |")
    print("|---|---|---|")
    for (name, *_, top), r in zip(shorts, r_short, strict=True):
        print(f"| {name} | {r['vinmax']:.1f} V | {top} V |")
    return 0


if __name__ == "__main__":
    sys.exit(main())
