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

    # Layout as in the schematic sheets: signals run from left to right, rails point up, grounds
    # hang down.
    # ---- the current path (sheet "Power rails")
    c.text((32, 48), "Power path: connector, shunt, load switch, 5 V rail (HW-017, HW-020)", 18)
    c.supply("J1_VBUS", (64, 240), (64, 144), 5, "J1.A4 J1.A9 J1.B4 J1.B9")
    c.ground((64, 240))
    c.text((32, 120), "J1 VBUS")
    c.part("R22", (64, 144), (192, 144))
    c.text((104, 120), "R22 shunt")
    c.node("VBUS_IC", (192, 144), (192, 96))
    expression = (
        f"-min((a-b)/{SWITCH_OHM},{nominal / 1000:g})"  # max() makes the solver converge wrongly
    )
    _, out, _ = c.block(
        "U7",
        (320, 144),
        2,
        expression,
        {"A": "U7.1 U7.3", "B": "U7.6", "+": "U7.1 U7.3", "-": "U7.6"},
        current=True,
    )
    c.text((336, 88), "U7 load switch")
    c.path((192, 144), (256, 144), (320, 144))
    c.path((256, 144), (256, 112), (416, 112), out)
    c.path((320, 176), (288, 176), (288, 320), (480, 320), (480, 176))
    c.path((416, 176), (480, 176), (512, 176), (608, 176), (736, 176))
    c.node("RAIL_5V", (736, 176), (736, 144))
    c.part("R_ILIM1", (176, 208), (176, 272))
    c.text((200, 288), "R_ILIM1")
    c.text((200, 308), "sets the limit")
    c.pin((176, 208), "U7.5")
    c.ground((176, 272))
    c.switch("SW_SHORT", (512, 176), (512, 256), closed=False)
    c.text((524, 276), "short circuit", 12)
    c.ground((512, 256))
    c.switch("SW_LOAD", (608, 176), (608, 240), closed=False)
    c.text((620, 200), "heavy load", 12)
    c.resistor("LOAD", (608, 240), (608, 304), 3.6)
    c.ground((608, 304))
    c.resistor("IDLE", (736, 176), (736, 272), 50)
    c.ground((736, 272))
    c.model("Load switch U7 on-resistance", f"{SWITCH_OHM} ohm", "our substitute")
    c.model("Loads", "50 ohm idle, 3.6 ohm heavy", "chosen to give about 0.1 A and 1.35 A")

    # ---- what the processor reads (sheet "USB-C power input": CC detection)
    c.text((32, 384), "CC detection: what the processor reads (HW-003, HW-021)", 18)
    throws = c.selector("SW_CC", (192, 496), (128, 496), 2, 0)
    c.text((32, 440), "source offers")
    offers_default, offers_high = throws
    c.supply("CC_HIGH", (48, 480), (96, 480), 0.75)
    c.path((96, 480), offers_high)
    c.ground((48, 480))
    c.supply("CC_DEFAULT", (48, 544), (96, 544), 0.55)
    c.path((96, 544), (96, offers_default[1]), offers_default)
    c.ground((48, 544))
    c.pin((192, 496), "J1.A5")
    c.part("R24", (192, 496), (288, 496))
    c.pin((192, 592), "J1.B5")
    c.part("R25", (192, 592), (288, 592))
    c.text((224, 472), "R24")
    c.text((224, 568), "R25")
    # U1: the detector pulls its open-drain output low above the threshold
    inputs, sink, common = c.block(
        "U1",
        (384, 496),
        2,
        f"a>{CC_DETECT_V}?-b/100:0",
        {"A": "U1.1", "+": "U1.7", "B": "U1.7"},
        current=True,
    )
    c.text((384, 472), "U1 CC detector")
    c.path((288, 496), (320, 496), inputs[0])
    c.pin((288, 592), "U1.2")
    c.resistor("RD1", (320, 496), (320, 576), 5100)
    c.ground((320, 576))
    c.ground(common)
    c.path(inputs[1], (352, 528), (352, 624), (544, 624), (544, 496))
    c.path(sink, (544, 496), (576, 496), (640, 496), (704, 496))
    c.model(
        "CC detector U1: threshold",
        f"{CC_DETECT_V} V",
        "docs/verification/reports/cc-ic-datasheet-evidence.md item 4",
    )
    c.model("CC detector U1: pull-down on CC", "5.1 kohm", "HW-003")
    for ref, x in (("R1", 576), ("R28", 640)):
        c.part(ref, (x, 432), (x, 496), ("1", "2"))
        c.text((x - 12, 520), ref)
        c.node("VBUS_IC", (x, 432), (x, 400))
    # U2: inverter on 3.3 V
    ins, y_out, y_ref = c.block(
        "U2", (704, 496), 1, "a>1.65?0:3.3", {"A": "U2.2", "+": "U2.4"}, current=False
    )
    c.text((704, 472), "U2 inverter")
    c.ground(y_ref)
    c.path(y_out, (864, 496))
    c.part("R23", (864, 496), (960, 496), ("2", "1"))
    c.text((880, 472), "R23")
    c.node("CC_OK", (960, 496), (960, 448))
    c.pin((960, 496), "U9.12")

    # ---- supply supervisor (sheet "USB-C power input": HOLD_OK)
    c.text((32, 704), "Supply supervisor: HOLD_OK = supply valid (HW-021, ADR-0025)", 18)
    c.part("R_SU1", (96, 816), (192, 816), ("1", "2"))
    c.text((120, 844), "R_SU1")
    c.node("VBUS_IC", (96, 816), (96, 784))
    c.pin((192, 816), "U1.12 U5.6")
    c.node("VDD_U1", (192, 816), (192, 784))
    c.switch("SW_SUPPLY", (192, 816), (288, 816), closed=True)
    c.text((208, 848), "supply valid", 12)
    c.resistor("SENSE", (288, 816), (288, 912), 100000)
    c.ground((288, 912))
    ins5, drain, com5 = c.block(
        "U5", (384, 816), 2, "a>2.5?0:-b/100", {"+": "U5.1", "B": "U5.1"}, current=True
    )
    c.text((384, 792), "U5 supervisor")
    c.wire((288, 816), ins5[0])
    c.ground(com5)
    c.path(ins5[1], (352, 848), (352, 768), (512, 768), (512, 816), drain)
    c.part("R6", (608, 704), (608, 768), ("1", "2"))
    c.text((568, 736), "R6")
    c.node("VDD_U1", (608, 704), (608, 672))
    c.part("R29", (608, 768), (608, 864), ("1", "2"))
    c.text((564, 816), "R29")
    c.ground((608, 864))
    c.path((512, 768), (608, 768))
    c.node("HOLD_OK", (608, 768), (672, 768))
    c.pin((608, 768), "U9.20")
    c.control("SW_CC", "Source offers", ("Default USB", 0), ("1.5 A", 1))
    c.control("SW_LOAD", "Heavy load", ("Off", 1), ("On", 0))
    c.control("SW_SHORT", "Short circuit", ("Off", 1), ("On", 0))
    c.control("SW_SUPPLY", "Detector supply", ("Valid", 0), ("Lost", 1))
    c.readout("Current drawn", "amp", "R22")
    c.readout("5 V rail", "volt", "RAIL_5V")
    c.readout("Processor reads CC_OK", "logic", "CC_OK")
    c.readout("Processor reads HOLD_OK", "logic", "HOLD_OK")
    return c
