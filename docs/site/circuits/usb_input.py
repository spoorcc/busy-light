# SPDX-License-Identifier: Apache-2.0
"""Pilot 1 of plan 28: the USB input. Above: the current path. Below: what the processor reads."""

from __future__ import annotations

import math
import sys

from docs_circuits import ROOT, Netlist
from docs_sim import Circuit

sys.path.append(str(ROOT / "hw" / "sim" / "scripts"))
import load_switch  # type: ignore[import-not-found]  # noqa: E402
import power_budget  # type: ignore[import-not-found]  # noqa: E402

RT_CLASS = "Yageo RT, 0.1 %, 50 ppm/K, 1.0 % drift (chosen)"
CC_DETECT_V = 0.66  # nominal detection threshold of the CC detector
SWITCH_OHM = 0.1  # on-resistance of the substitute load switch
SENSE_V = 0.405  # nominal threshold of the supervisor U5


def limit_ma(ref_value_ohm: float) -> tuple[int, int, int]:
    """Lowest, nominal and highest current limit in mA of the fitted resistor (rounded outward)."""
    low, high = power_budget.u7_bracket(ref_value_ohm / 1000, power_budget.DRIFT_CLASSES[RT_CLASS])
    nominal = load_switch.ios_nom(ref_value_ohm / 1000)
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
            "TP15": "test point",
            "C26": "capacitor",
            "C34": "capacitor",
            "R30": "enable pin: the model switch is always on",
            "R32": "fault signal: the model has no fault output",
        },
        mpns={
            "R_ILIM1": "RT0603BRE0761K9L",
            "U7": "TPS25200DRVR",
            "U1": "TUSB321RWBR",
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
        {"A": "U7.6", "B": "U7.1", "+": "U7.6", "-": "U7.1"},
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
    c.pin((176, 208), "U7.2")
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
    # the pull-ups on both sides of R23 go to 3.3 V: an open wire or a missing part reads "default"
    c.part("R1", (640, 432), (640, 496), ("1", "2"))
    c.text((628, 520), "R1")
    c.node("RAIL_3V3", (640, 432), (640, 400))
    c.part("R23", (704, 496), (800, 496), ("2", "1"))
    c.text((736, 472), "R23")
    c.path((800, 496), (864, 496), (960, 496))
    c.part("R28", (864, 432), (864, 496), ("1", "2"))
    c.text((852, 520), "R28")
    c.node("RAIL_3V3", (864, 432), (864, 400))
    c.node("CC_IO", (960, 496), (960, 448))
    c.pin((960, 496), "U9.12")
    c.supply("U8", (864, 336), (864, 272), 3.3, "U8.5")
    c.ground((864, 336))
    c.node("RAIL_3V3", (864, 272), (864, 240))
    c.text((884, 312), "3.3 V rail", 12)
    c.model("3.3 V rail", "3.3 V", "steady in the model, also in a short circuit")

    # ---- supply supervisor (sheet "USB-C power input": HOLD_OK)
    c.text((32, 704), "Supply supervisor: HOLD_OK = supply of U1 valid (HW-021, ADR-0043)", 18)
    c.part("R_SU1", (96, 816), (192, 816), ("1", "2"))
    c.text((120, 844), "R_SU1")
    c.node("RAIL_5V", (96, 816), (96, 784))
    c.pin((192, 816), "U1.12")
    c.node("VDD_U1", (192, 816), (192, 784))
    c.switch("SW_SUPPLY", (192, 816), (288, 816), closed=True)
    c.text((208, 848), "supply valid", 12)
    c.part("R26", (288, 816), (288, 896), ("1", "2"))
    c.text((244, 864), "R26")
    c.part("R27", (288, 896), (288, 976), ("1", "2"))
    c.text((244, 944), "R27")
    c.ground((288, 976))
    ins5, drain, com5 = c.block(
        "U5",
        (384, 896),
        2,
        f"a>{SENSE_V}?0:-b/100",
        {"A": "U5.5", "+": "U5.1", "B": "U5.1"},
        current=True,
    )
    c.text((384, 872), "U5 supervisor")
    c.wire((288, 896), ins5[0])
    c.ground(com5)
    c.path(ins5[1], (352, 928), (352, 1008), (512, 1008), (512, 896), drain)
    c.part("R6", (608, 816), (608, 896), ("1", "2"))
    c.text((564, 864), "R6")
    c.node("RAIL_3V3", (608, 816), (608, 784))
    c.path((512, 896), (608, 896))
    c.part("R31", (608, 896), (704, 896), ("2", "1"))
    c.text((640, 872), "R31")
    c.node("HOLD_OK", (704, 896), (768, 896))
    c.pin((704, 896), "U9.20")
    c.model("Supervisor U5: threshold", f"{SENSE_V} V", "claim TPS3808G01.vit_ref, without delay")
    c.control("SW_CC", "Source offers", ("Default USB", 0), ("1.5 A", 1))
    c.control("SW_LOAD", "Heavy load", ("Off", 1), ("On", 0))
    c.control("SW_SHORT", "Short circuit", ("Off", 1), ("On", 0))
    c.control("SW_SUPPLY", "Supply of U1", ("Valid", 0), ("Lost", 1))
    c.readout("Current drawn", "amp", "R22")
    c.readout("5 V rail", "volt", "RAIL_5V")
    c.readout("Processor pin CC_OK_1A5 (low: 1.5 A)", "logic", "CC_IO")
    c.readout("Processor reads HOLD_OK", "logic", "HOLD_OK")
    return c
