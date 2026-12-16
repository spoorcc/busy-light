# SPDX-License-Identifier: Apache-2.0
"""Pilot 1 of plan 28: the USB input. Above: the current path. Below: what the processor reads."""

from __future__ import annotations

import math
import sys

from docs_circuits import ROOT, Netlist
from docs_sim import Circuit

sys.path += [str(ROOT / "hw" / "sim" / "scripts"), str(ROOT / "hw" / "kicad" / "sim")]
import ilim_steps  # type: ignore[import-not-found]  # noqa: E402
import power_budget  # type: ignore[import-not-found]  # noqa: E402

RT_CLASS = "Yageo RT, 0.1 %, 50 ppm/K, 1.0 % drift"
CC_DETECT_V = 0.66  # nominal detection threshold of the CC detector
SWITCH_OHM = 0.1  # on-resistance of the substitute load switch


def limit_ma(ref_value_ohm: float) -> tuple[int, int, int]:
    """Lowest, nominal and highest current limit in mA of the fitted resistor (rounded outward)."""
    low, high = power_budget.u7_bracket(ref_value_ohm / 1000, power_budget.DRIFT_CLASSES[RT_CLASS])
    nominal = ilim_steps.limits(ref_value_ohm / 1000, 0.0, anchored=True)[1]
    return math.floor(low), round(nominal), math.ceil(high)


def build(net: Netlist) -> Circuit:
    c = Circuit(
        "usb-input",
        net,
        rails=("GND", "+5V", "VBUS_IC", "+3V3"),
        left_out={
            "TVS1": "surge clamp: the model has no voltage spike",
            "U16": "discharge protection: the model has no discharge",
            "TP9": "test point",
            "C26": "capacitor",
            "C33": "capacitor",
            "DZ1": "clamp: the model supply cannot rise too high",
        },
        mpns={
            "R_ILIM1": "RT0603BRD0716K2L",
            "U7": "TPS2553DBVR",
            "U1": "TUSB321RWBR",
            "U2": "SN74LVC1G04DCKR",
            "U5": "TPS3808G01DBVR",
        },
    )
    low, nominal, high = limit_ma(c.value("R_ILIM1"))
    c.analysed(
        "Current limit of U7",
        f"{low} to {high} mA, model uses {nominal} mA",
        f"power_budget.u7_bracket, class {RT_CLASS}",
        "HW-020",
    )

    # ---- the current path
    c.text((96, 64), "Current path: connector, shunt, load switch, 5 V rail", 18)
    c.supply("J1_VBUS", (96, 192), (96, 112), 5, "J1.A4 J1.A9 J1.B4 J1.B9")
    c.ground((96, 192))
    c.part("R22", (96, 112), (224, 112))
    c.text((128, 96), "R22 shunt")
    c.node("VBUS_IC", (224, 112), (224, 80))
    expression = (
        f"-min((a-b)/{SWITCH_OHM},{nominal / 1000:g})"  # max() makes the solver converge wrongly
    )
    _, out, _ = c.block(
        "U7",
        (320, 160),
        2,
        expression,
        {"A": "U7.1 U7.3", "B": "U7.6", "+": "U7.1 U7.3", "-": "U7.6"},
        current=True,
    )
    c.text((320, 136), "U7 load switch")
    c.path((224, 112), (320, 112), (320, 160))
    c.path((320, 112), (416, 112), out)
    c.path((416, 192), (512, 192))
    c.path((320, 192), (288, 192), (288, 256), (512, 256), (512, 192))
    c.node("RAIL_5V", (704, 192), (752, 192))
    c.part("R_ILIM1", (240, 208), (240, 288))
    c.text((96, 240), "R_ILIM1 sets the limit")
    c.pin((240, 208), "U7.5")
    c.ground((240, 288))
    c.switch("SW_LOAD", (512, 192), (608, 192), closed=False)
    c.text((520, 168), "heavy load")
    c.resistor("LOAD", (608, 192), (608, 288), 3.6)
    c.ground((608, 288))
    c.switch("SW_SHORT", (512, 192), (512, 288), closed=False)
    c.text((448, 312), "short circuit")
    c.ground((512, 288))
    c.resistor("IDLE", (704, 192), (704, 288), 50)
    c.path((512, 192), (512, 144), (704, 144), (704, 192))
    c.ground((704, 288))
    c.model("Load switch U7 on-resistance", f"{SWITCH_OHM} ohm", "our substitute")
    c.model("Loads", "50 ohm idle, 3.6 ohm heavy", "chosen to give about 0.1 A and 1.35 A")

    # ---- what the processor reads
    c.text((96, 368), "What the processor reads", 18)
    throws = c.selector("SW_CC", (192, 448), (128, 448), 2, 0)
    c.text((48, 392), "source offers")
    offers_default, offers_high = throws
    c.supply("CC_DEFAULT", (48, 512), (96, 512), 0.55)
    c.path((96, 512), (96, offers_default[1]), offers_default)
    c.ground((48, 512))
    c.supply("CC_HIGH", (48, 432), (96, 432), 0.75)
    c.path((96, 432), (96, offers_high[1]), offers_high)
    c.ground((48, 432))
    c.pin((192, 448), "J1.A5")
    c.part("R24", (192, 448), (288, 448))
    c.pin((192, 544), "J1.B5")
    c.part("R25", (192, 544), (288, 544))
    c.text((192, 424), "R24")
    c.text((192, 520), "R25")
    # U1: the detector pulls its open-drain output low above the threshold
    inputs, sink, common = c.block(
        "U1",
        (384, 448),
        2,
        f"a>{CC_DETECT_V}?-b/100:0",
        {"A": "U1.1", "+": "U1.7", "B": "U1.7"},
        current=True,
    )
    c.text((384, 424), "U1 CC detector")
    c.path((288, 448), (320, 448), inputs[0])
    c.pin((288, 544), "U1.2")
    c.resistor("RD1", (320, 448), (320, 512), 5100)
    c.ground((320, 512))
    c.ground(common)
    c.path(inputs[1], (352, 480), (352, 400), (576, 400), (576, 448), sink)
    c.model(
        "CC detector U1: threshold",
        f"{CC_DETECT_V} V",
        "docs/verification/reports/cc-ic-datasheet-evidence.md item 4",
    )
    c.model("CC detector U1: pull-down on CC", "5.1 kohm", "HW-003")
    for ref, x in (("R1", 576), ("R28", 640)):
        c.part(ref, (x, 336), (x, 400), ("1", "2"))
        c.text((x + 12, 388), ref)
        c.node("VBUS_IC", (x, 336), (x, 304))
    c.path((576, 400), (640, 400), (704, 400))
    # U2: inverter on 3.3 V
    ins, y_out, y_ref = c.block(
        "U2", (704, 400), 1, "a>1.65?0:3.3", {"A": "U2.2", "+": "U2.4"}, current=False
    )
    c.text((704, 376), "U2 inverter")
    c.ground(y_ref)
    c.path(y_out, (864, 400))
    c.part("R23", (864, 400), (960, 400), ("2", "1"))
    c.text((880, 376), "R23")
    c.node("CC_OK", (960, 400), (960, 352))
    c.pin((960, 400), "U9.12")
    # U5: the supervisor releases HOLD_OK only while its supply is valid
    c.part("R_SU1", (384, 640), (480, 640), ("1", "2"))
    c.text((408, 668), "R_SU1")
    c.node("VBUS_IC", (384, 640), (384, 608))
    c.pin((480, 640), "U1.12 U5.6")
    c.switch("SW_SUPPLY", (480, 640), (576, 640), closed=True)
    c.text((472, 616), "detector supply valid")
    c.resistor("SENSE", (576, 640), (576, 736), 100000)
    c.ground((576, 736))
    ins5, drain, com5 = c.block(
        "U5", (672, 640), 2, "a>2.5?0:-b/100", {"+": "U5.1", "B": "U5.1"}, current=True
    )
    c.text((672, 616), "U5 supervisor")
    c.wire((576, 640), ins5[0])
    c.ground(com5)
    c.path(ins5[1], (640, 672), (640, 592), (800, 592), (800, 640), drain)
    c.part("R6", (896, 528), (896, 592), ("1", "2"))
    c.text((864, 556), "R6")
    c.node("VDD_U1", (896, 528), (896, 496))
    c.part("R29", (896, 592), (896, 688), ("1", "2"))
    c.text((856, 644), "R29")
    c.ground((896, 688))
    c.path((800, 592), (896, 592))
    c.node("HOLD_OK", (896, 592), (960, 592))
    c.pin((896, 592), "U9.20")
    c.node("VDD_U1", (480, 640), (480, 688))
    c.control("SW_CC", "Source offers", ("Default USB", 0), ("1.5 A", 1))
    c.control("SW_LOAD", "Heavy load", ("Off", 1), ("On", 0))
    c.control("SW_SHORT", "Short circuit", ("Off", 1), ("On", 0))
    c.control("SW_SUPPLY", "Detector supply", ("Valid", 0), ("Lost", 1))
    c.readout("Current drawn", "amp", "R22")
    c.readout("5 V rail", "volt", "RAIL_5V")
    c.readout("Processor reads CC_OK", "logic", "CC_OK")
    c.readout("Processor reads HOLD_OK", "logic", "HOLD_OK")
    return c
