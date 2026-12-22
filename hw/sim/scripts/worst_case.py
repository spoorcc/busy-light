#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Worst-case tolerance check of the stored board (HW-002, HW-003, HW-004, HW-007, HW-020, HW-021; RISK-056; RV-027 C6). Analysis, not a measurement.

Resistor values and their tolerances are read from the stored board, so a value change re-runs every check.
Datasheet limits come from the evidence register (hw/evidence/parts). Limits that the register does not hold are
constants below, each with its document. Every row is PASS, FAIL, or OPEN (a datasheet gives no limit for a
quantity in the chain, or contradicts itself).

Usage: python3 -I worst_case.py          print the table as Markdown
"""

from __future__ import annotations

import re
import sys
from dataclasses import dataclass
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[3]
BOARD = ROOT / "hw/kicad/board/lumnal.kicad_pcb"
PARTS = ROOT / "hw/evidence/parts"
sys.path.insert(0, str(ROOT / "hw/kicad/sim"))
sys.path.insert(0, str(Path(__file__).parent))
import hold_ok_divider as divider  # noqa: E402
import supervisor_options as supervisor  # noqa: E402

# Not in the evidence register. Documents read 2026-12-22 (first 16 hex digits of the SHA-256 of the PDF).
ILIM_MIN_EQ = (
    25230.0,
    1.016,
)  # IOSmin mA = k / R_kohm**n; TI TPS2553 datasheet eq. 3, b6a2d18ce02fb21e
ILIM_MAX_EQ = (22980.0, 0.94)  # IOSmax; eq. 1
LDO_ACCURACY = 0.015  # TI SBVS322C table 5.5, VOUT >= 1 V, TJ -40 to 125 degC, 88996005b5d6a27d
LDO_DROPOUT_MAX = 0.475  # V at 1 A, same table
LDO_LOAD_REG = 0.060  # V/A typical, DBV package, same table
ZENER_TEST_A = (
    5e-3  # BZT52C5V1S (hongjiacheng, LCSC C19077440), 3d9882637a5b80be: 4.8 to 5.4 V at 5 mA
)
CC_RD_SPEC = (
    4590.0,
    5610.0,
)  # USB Type-C Rd 5.1 k +-10 %, as recorded in plan 31; specification not read
CC_THR = (0.61, 0.70)  # TUSB321 threshold 1.5 A, min and max (datasheet table 6.5)

# Copper drop of the stored board, hw/kicad/gen/pcb_power_check.py run 2026-12-22, at 1.72 A.
COPPER_VBUS, COPPER_VBUS_IC, COPPER_5V = 0.0106, 0.0053, 0.0162
LOAD_TOP_A = 1.35  # top current step at the connector (HW-013, power budget)
VBUS_MIN_SOURCE, VBUS_SAG, VBUS_MAX = 4.75, divider.VBUS_IC_FLOOR, 5.5
LOAD_3V3_A = 0.35  # radio transmit peak plus logic, order of magnitude for the load regulation
DT = 80.0  # K, resistor temperature excursion from 25 degC


@dataclass(frozen=True)
class Row:
    key: str
    trace: str
    quantity: str
    low: float
    high: float
    lo_limit: float | None = None
    hi_limit: float | None = None
    unit: str = "V"
    open_reason: str = ""
    note: str = ""

    @property
    def verdict(self) -> str:
        if (self.lo_limit is not None and self.low < self.lo_limit) or (
            self.hi_limit is not None and self.high > self.hi_limit
        ):
            return "FAIL"
        return "OPEN" if self.open_reason else "PASS"


def board_values(board: Path = BOARD) -> dict[str, str]:
    out: dict[str, str] = {}
    for block in re.split(r"\n\t\(footprint\b", board.read_text(encoding="utf-8"))[1:]:
        ref = re.search(r'\(property "Reference" "([^"]*)"', block)
        value = re.search(r'\(property "Value" "([^"]*)"', block)
        if ref and value:
            out[ref[1]] = value[1]
    return out


def resistor(value: str) -> tuple[float, float]:
    """(ohm, tolerance fraction) of a value text such as '16.2k 0.1%'. Without a percentage: 1 %."""
    m = re.match(r"^([0-9.]+)([mkM]?)(?![0-9.])(.*)$", value)
    if not m:
        msg = f"not a resistor value: {value!r}"
        raise ValueError(msg)
    tol = re.search(r"([0-9.]+) ?%", m[3])
    return float(m[1]) * {"": 1.0, "m": 1e-3, "k": 1e3, "M": 1e6}[m[2]], (
        float(tol[1]) if tol else 1.0
    ) / 100


def claim(part: str, key: str, field: str) -> float:
    data = yaml.safe_load((PARTS / f"{part}.yaml").read_text(encoding="utf-8"))
    for item in data["claims"]:
        if item["id"].split(".", 1)[1] == key:
            return float(item[field])
    msg = f"{part}: no claim {key}"
    raise KeyError(msg)


def span(value: str, extra: float = 0.0) -> tuple[float, float]:
    ohm, tol = resistor(value)
    return ohm * (1 - tol - extra), ohm * (1 + tol + extra)


def ilim_bracket(r_ilim: str) -> tuple[float, float]:
    """Current limit of U7 in A. Initial tolerance, 25 ppm/K over DT, 0.5 % life and 0.5 % soldering heat."""
    drift = (
        25e-6 * DT
        + claim("ilim-resistors", "rt.life_70c_1000h", "max") / 100
        + claim("ilim-resistors", "rt.soldering_heat", "max") / 100
    )
    lo, hi = span(r_ilim, drift)
    return ILIM_MIN_EQ[0] / (hi / 1e3) ** ILIM_MIN_EQ[1] / 1e3, ILIM_MAX_EQ[0] / (
        lo / 1e3
    ) ** ILIM_MAX_EQ[1] / 1e3


def rail_5v(vbus: float, load_a: float, r22: str) -> float:
    """+5V at the LEDs: connector voltage minus R22, the switch at its hot maximum and the copper."""
    r_series = span(r22)[1] + claim("tps2553", "rds_on.dbv_125c", "max") / 1e3
    return vbus - COPPER_VBUS - COPPER_VBUS_IC - COPPER_5V - load_a * r_series


def vdd_u1(vbus_ic: float, r_su: str, r6: str) -> float:
    """VDD_U1 without any zener current: U1 (typical, no maximum given), U5 and the R6 pull-up with HOLD_OK held low."""
    v = vbus_ic
    for _ in range(30):
        i = divider.I_U1 + divider.I_U5 + v / span(r6)[0]
        v = vbus_ic - span(r_su)[1] * i
    return v


LDO_HI = 3.3 * (1 + LDO_ACCURACY)
LDO_LO = 3.3 * (1 - LDO_ACCURACY)


def power_rows(v: dict[str, str]) -> list[Row]:
    out: list[Row] = []
    lo, hi = ilim_bracket(v["R_ILIM1"])
    out.append(Row("ilim", "HW-020", "U7 current limit", lo, hi, 1.45, 1.72, "A"))

    out.append(
        Row(
            "rail-3v3",
            "HW-004",
            "3V3 at the module",
            LDO_LO - LDO_LOAD_REG * LOAD_3V3_A,
            LDO_HI,
            claim("esp32-c3-mini-1", "rec_vdd33", "min"),
            claim("esp32-c3-mini-1", "rec_vdd33", "max"),
            note="load regulation is a typical value",
        )
    )
    worst_5v = rail_5v(VBUS_SAG, ilim_bracket(v["R_ILIM1"])[1], v["R22"])
    out.append(
        Row(
            "ldo-headroom",
            "HW-004",
            "Regulator input at 4.5 V and the current limit",
            worst_5v,
            worst_5v,
            LDO_HI + LDO_DROPOUT_MAX,
        )
    )

    buffer_min = claim("sn74ahct1g125", "rec_vcc", "min")
    for key, source in (("u11-supply-4v75", VBUS_MIN_SOURCE), ("u11-supply-4v5", VBUS_SAG)):
        x = rail_5v(source, LOAD_TOP_A, v["R22"])
        out.append(
            Row(
                key,
                "HW-002",
                f"+5V at {source} V on the connector, {LOAD_TOP_A} A (buffer minimum)",
                x,
                x,
                buffer_min,
            )
        )
    out.append(
        Row(
            "led-supply-high",
            "RISK-056",
            "+5V at no load, source at its maximum",
            VBUS_MAX,
            VBUS_MAX,
            hi_limit=claim("ws2812b-2020-v6", "abs_max_vdd", "max"),
            note="accepted for the prototype, RISK-056",
        )
    )
    x = rail_5v(VBUS_SAG, LOAD_TOP_A, v["R22"])
    out.append(
        Row(
            "led-supply-low",
            "RISK-056",
            f"+5V at {VBUS_SAG} V on the connector (LED minimum)",
            x,
            x,
            claim("ws2812b-2020-v6", "abs_max_vdd", "min"),
            open_reason="the LED document gives 3.3 V as rating and 4.5 V in its electrical table",
        )
    )

    return out


def controller_rows(v: dict[str, str]) -> list[Row]:
    out: list[Row] = []
    u1_min, u1_max = claim("tusb321", "rec_vdd", "min"), claim("tusb321", "rec_vdd", "max")
    x = vdd_u1(VBUS_MIN_SOURCE, v["R_SU1"], v["R6"])
    zener_allow = (x - u1_min) / span(v["R_SU1"])[1] * 1e3
    out.append(
        Row(
            "vddu1-4v75",
            "HW-021",
            "VDD_U1 at 4.75 V",
            x,
            x,
            u1_min,
            open_reason=f"zener current below {ZENER_TEST_A * 1e3:.0f} mA is not in its datasheet; {zener_allow:.2f} mA is allowed",
        )
    )
    x = vdd_u1(VBUS_SAG, v["R_SU1"], v["R6"])
    out.append(Row("vddu1-4v5", "HW-021", "VDD_U1 at 4.5 V", x, x, u1_min, note="RV-027 C6"))
    x = divider.vdd_u1_high(VBUS_MAX)
    out.append(
        Row("vddu1-high", "HW-021", "VDD_U1 at 5.5 V, zener at its maximum", x, x, hi_limit=u1_max)
    )

    lo, hi = span(v["R21"], 100e-6 * DT)
    out.append(
        Row(
            "vbus-det",
            "HW-021",
            "R21 (VBUS_DET resistor)",
            lo / 1e3,
            hi / 1e3,
            claim("tusb321", "rvbus", "min"),
            claim("tusb321", "rvbus", "max"),
            "kohm",
            note="100 ppm/K assumed",
        )
    )

    rd_lo, rd_hi = claim("tusb321", "rcc_d", "min") * 1e3, claim("tusb321", "rcc_d", "max") * 1e3
    for key, ref in (("cc1-rd", "R24"), ("cc2-rd", "R25")):
        lo, hi = span(v[ref])
        out.append(
            Row(
                key,
                "HW-003",
                f"Rd seen by the source ({ref} plus the controller)",
                (rd_lo + lo) / 1e3,
                (rd_hi + hi) / 1e3,
                CC_RD_SPEC[0] / 1e3,
                CC_RD_SPEC[1] / 1e3,
                "kohm",
                note="ADR-0024; limit not read from the specification",
            )
        )
    r_lo, r_hi = span(v["R24"])
    x = 0.55 * rd_hi / (rd_hi + r_lo)
    out.append(
        Row(
            "cc-default",
            "HW-021",
            "Controller input with 0.55 V held on CC",
            x,
            x,
            hi_limit=CC_THR[0],
        )
    )
    x = 0.75 * rd_lo / (rd_lo + r_hi)
    out.append(Row("cc-1a5", "HW-021", "Controller input with 0.75 V held on CC", x, x, CC_THR[1]))

    return out


def holdoff_rows(v: dict[str, str]) -> list[Row]:
    out: list[Row] = []
    r26, r27 = resistor(v["R26"])[0] / 1e3, resistor(v["R27"])[0] / 1e3
    fall_lo, fall_hi, _, release_hi = supervisor.tps3808_divider(r26, r27)
    out.append(
        Row(
            "release",
            "HW-021",
            "U5 release voltage on VBUS_IC (highest)",
            release_hi,
            release_hi,
            hi_limit=VBUS_SAG,
        )
    )
    out.append(
        Row(
            "falling",
            "HW-021",
            "U5 falling threshold on VBUS_IC",
            fall_lo,
            fall_hi,
            hi_limit=VBUS_SAG,
        )
    )
    ct_nf = 68.0
    typ = claim("tps3808g01", "td_ct_180n", "typ")
    lo = (ct_nf * 0.95 / 175 + 0.0005) * claim("tps3808g01", "td_ct_180n", "min") / typ
    hi = (ct_nf * 1.05 / 175 + 0.0005) * claim("tps3808g01", "td_ct_180n", "max") / typ
    out.append(
        Row(
            "hold-off",
            "HW-021",
            "Hold-off delay with C1 68 nF",
            lo * 1e3,
            hi * 1e3,
            200.0,
            600.0,
            "ms",
            note="assumes the spread at 180 nF also holds at 68 nF",
        )
    )

    r29 = resistor(v["R29"])[0]
    node_lo = divider.node(
        vdd_u1(VBUS_SAG, v["R_SU1"], v["R6"]),
        r29,
        ratio_low=True,
        leak=divider.I_RESET_LEAK + divider.I_GPIO_LEAK,
    )
    margin = node_lo - claim("esp32-c3-mini-1", "vih", "min") * LDO_HI
    out.append(
        Row(
            "holdok-high-level",
            "HW-021",
            "GPIO6 above its high threshold at 4.5 V",
            margin,
            margin,
            0.0,
            note="needs the zener to draw almost nothing, see vddu1-4v75",
        )
    )
    margin = (
        LDO_LO
        + divider.VIH_MAX_ABOVE_VDD
        - divider.node(divider.VZ_MAX, r29, ratio_low=False, leak=0.0)
    )
    out.append(
        Row(
            "holdok-input-max",
            "HW-021",
            "GPIO6 below VDD33 + 0.3 V, zener at its maximum",
            margin,
            margin,
            0.0,
        )
    )

    return out


def logic_rows(v: dict[str, str]) -> list[Row]:
    out: list[Row] = []
    voh = claim("esp32-c3-mini-1", "voh", "min") * (LDO_LO - LDO_LOAD_REG * LOAD_3V3_A)
    vol = claim("esp32-c3-mini-1", "vol", "max") * LDO_HI
    out.append(
        Row(
            "led-data-high",
            "HW-002",
            "Processor high level into the LED buffer",
            voh,
            voh,
            claim("sn74ahct1g125", "rec_vih", "min"),
        )
    )
    out.append(
        Row(
            "led-data-low",
            "HW-002",
            "Processor low level into the LED buffer",
            vol,
            vol,
            hi_limit=claim("sn74ahct1g125", "rec_vil", "max"),
        )
    )
    x = claim("sn74ahct1g125", "voh.ioh_8ma", "min")
    out.append(
        Row(
            "led-din",
            "HW-002",
            "Buffer high level into the first LED (both at 4.5 V)",
            x,
            x,
            claim("ws2812b-2020-v6", "vih", "min") * 4.5,
        )
    )
    x = claim("tusb321", "vol_od", "max")
    out.append(
        Row(
            "out1-low",
            "HW-021",
            "CC_OUT1_N low level into U2",
            x,
            x,
            hi_limit=claim("sn74lvc1g04", "rec_vil.vcc_3v", "max"),
        )
    )
    out.append(
        Row(
            "out1-high",
            "HW-021",
            "CC_OUT1_N high level into U2 (pull-up to VBUS_IC)",
            VBUS_SAG,
            VBUS_MAX,
            claim("sn74lvc1g04", "rec_vih.vcc_3v", "min"),
            claim("sn74lvc1g04", "rec_vi", "max"),
        )
    )

    leak = (
        claim("tps2553", "i_leak_fault", "max") * 1e-6
        + claim("esp32-c3-mini-1", "iih", "max") * 1e-9
    )
    high = (LDO_LO - LDO_LOAD_REG * LOAD_3V3_A) - span(v["R8"])[1] * leak
    out.append(
        Row(
            "fault-high",
            "HW-020",
            "FAULT_N high level",
            high,
            high,
            claim("esp32-c3-mini-1", "vih", "min") * LDO_HI,
        )
    )
    low = claim("tps2553", "vol_fault", "max") / 1e3
    out.append(
        Row(
            "fault-low",
            "HW-020",
            "FAULT_N low level",
            low,
            low,
            hi_limit=claim("esp32-c3-mini-1", "vil", "max") * LDO_LO,
        )
    )
    r12 = span(v["R12"])[1]
    x = LDO_HI * r12 / (10e3 + r12)
    out.append(
        Row(
            "button-low",
            "HW-007",
            "Button pressed level, internal pull-up assumed at least 10 kohm",
            x,
            x,
            hi_limit=claim("esp32-c3-mini-1", "vil", "max") * LDO_LO,
            note="pull-up typical 45 kohm, no minimum given",
        )
    )
    return out


def rows(values: dict[str, str] | None = None) -> list[Row]:
    v = values or board_values()
    return power_rows(v) + controller_rows(v) + holdoff_rows(v) + logic_rows(v)


def table(items: list[Row]) -> str:
    def cell(x: float | None) -> str:
        return "-" if x is None else f"{x:.3g}"

    head = "| Check | Trace | Quantity | Worst low | Worst high | Limit low | Limit high | Unit | Result | Note |\n|---|---|---|---|---|---|---|---|---|---|\n"
    return head + "".join(
        f"| {r.key} | {r.trace} | {r.quantity} | {cell(r.low)} | {cell(r.high)} | {cell(r.lo_limit)} | {cell(r.hi_limit)} | {r.unit} | **{r.verdict}** | {r.open_reason or r.note} |\n"
        for r in items
    )


def main() -> None:
    print(table(rows()), end="")


if __name__ == "__main__":
    main()
