# SPDX-License-Identifier: Apache-2.0
"""Pilot 2 of plan 28: the LED data line, from the processor pin to the first LED."""

from __future__ import annotations

from docs_circuits import Netlist
from docs_sim import Circuit

LED_SUPPLY_V = 5.0
BUFFER_SWITCH_V = 1.4  # between the input-low and input-high limits of the buffer


def build(net: Netlist) -> Circuit:
    c = Circuit(
        "led-data",
        net,
        rails=("GND", "+5V"),
        left_out={"TP4": "test point"},
        mpns={
            "U9": "ESP32-C3-MINI-1-H4X",
            "U11": "SN74AHCT1G125DCKR",
            "D17": "WS2812B-2020-V6",
        },
    )
    voh = float(
        str(
            c.claim(
                "esp32-c3-mini-1",
                "ESP32-C3-MINI-1.voh",
                "Processor pin high, factor of 3.3 V (high-impedance load)",
            )["min"]
        )
    )
    vih = float(
        str(
            c.claim(
                "ws2812b-2020-v6",
                "WS2812B-2020-V6.vih",
                "LED input high threshold, factor of its supply",
            )["min"]
        )
    )
    buffer_vih = c.claim("sn74ahct1g125", "SN74AHCT1G125.rec_vih", "Buffer input high, volt")["min"]
    if not float(str(buffer_vih)) > BUFFER_SWITCH_V:
        raise ValueError("the model switches above the buffer input-high limit")
    low_high = round(voh * 3.3, 2)
    threshold = round(vih * LED_SUPPLY_V, 2)

    # Layout as in the schematic sheets: signals run from left to right, rails point up, grounds
    # hang down.
    c.text((32, 48), "LED data line: processor pin to the first LED", 18)
    c.text((64, 112), "Processor pin: open (reset), low, or high", 14)
    # the first position is left open: the pin does not drive the line
    open_contact, low, high = c.selector("SW_PIN", (224, 208), (160, 208), 3, 0)
    c.node("open", open_contact, (112, open_contact[1]))
    c.path(low, (112, low[1]), (112, 304))
    c.ground((112, 304))
    c.supply("V_HIGH", (64, 304), (64, 224), 3.3)
    c.path((64, 224), (64, high[1]), high)
    c.ground((64, 304))
    c.level("V_HIGH", "Voltage of a high on the pin", low_high, 3.3)
    c.pin((224, 208), "U9.21")
    c.part("R11", (256, 208), (256, 304))
    c.text((216, 248), "R11")
    c.ground((256, 304))
    c.wire((224, 208), (256, 208))
    c.node("LED_DATA", (256, 208), (256, 160))

    inputs, out, common = c.block(
        "U11",
        (384, 208),
        1,
        f"a>{BUFFER_SWITCH_V}?{LED_SUPPLY_V:g}:0",
        {"A": "U11.2", "+": "U11.4"},
        current=False,
    )
    c.text((384, 184), "U11 buffer")
    c.path((256, 208), (320, 208), inputs[0])
    c.ground(common)

    buffered, direct = c.selector("SW_BYPASS", (624, 224), (560, 224), 2, 0)
    c.text((504, 168), "with or without buffer")
    c.path(out, (512, out[1]), (512, buffered[1]), buffered)
    c.path((320, 208), (320, 352), (544, 352), (544, direct[1]), direct)
    c.part("R10", (624, 224), (752, 224))
    c.text((664, 200), "R10")
    c.pin((752, 224), "D17.3")
    c.node("D17_DIN", (752, 224), (800, 224))
    c.text((736, 264), "first LED, D17")

    c.supply("THRESHOLD", (752, 448), (752, 368), threshold)
    c.ground((752, 448))
    c.node("THRESHOLD", (752, 368), (800, 368))
    c.text((520, 416), "D17 needs more for a one")

    c.control("SW_PIN", "Processor pin", ("Open (reset)", 0), ("Low", 1), ("High", 2))
    c.control("SW_BYPASS", "Signal path", ("With buffer", 0), ("Without buffer", 1))
    c.readout("Line at the processor", "volt", "LED_DATA")
    c.readout("At the first LED", "volt", "D17_DIN")
    c.readout("LED needs more than", "volt", "THRESHOLD")
    c.readout("The first LED reads", "reads", "D17_DIN")
    c.model("Buffer U11: switching point", f"{BUFFER_SWITCH_V} V", "our substitute")
    c.model("LED supply in the model", f"{LED_SUPPLY_V} V", "nominal +5 V rail")
    return c
