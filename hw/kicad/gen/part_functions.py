# SPDX-License-Identifier: Apache-2.0
"""The `Function` field of every part of the full-board sheet (quality rule SQ-01, plan 22 S2a item 1).

One sentence per part that says why the part exists, 20 to 80 characters, not equal to its value or reference. A
protection part cites an ID (HW-, SYS-, ADR-, ...). The texts are the assistant's, from the roles recorded in
`layout_full.py` and the requirements; the owner spot-checks them (plan 22 D60). Parts that share a role (the 36 ring
LEDs and their capacitors) get a text from `build`.

`VISIBLE` is the set of parts whose text is drawn on the sheet (SQ-01: protection parts, pull and series resistors,
do-not-populate parts). The other texts are hidden fields that still go to the BOM. `tests/test_part_functions.py`
checks the contract and `tests/test_sq_generated.py` runs the gate on the generated sheet.
"""

from __future__ import annotations

from collections.abc import Iterable

# Drawn on the sheet: 20 to 33 characters, the sheet is crowded (tests/test_part_functions.py: at most 40).
_VISIBLE_TEXT = {
    "TVS1": "ESD clamp on VBUS (HW-003)",
    "U16": "USB D+, D-, CC ESD (ADR-0035)",
    "R21": "VBUS_DET feed from VBUS_IC",
    "R1": "CC_OUT1_N pull-up (HW-021)",
    "R28": "Redundant pull-up (HW-021)",
    "R6": "HOLD_OK pull-up to VDD_U1",
    "R29": "HOLD_OK divider, lower (HW-021)",
    "R26": "SENSE divider, upper (U5)",
    "R27": "SENSE divider, lower (U5)",
    "R_ILIM1": "Current limit set (HW-020)",
    "R8": "FAULT_N pull-up to 3V3",
    "R9": "EN pull-up to 3V3 (reset)",
    "TVS2": "ESD clamp, BUTTON (ADR-0026)",
    "R12": "Series R, BUTTON to SW1",
    "R11": "LED_DATA pull-down to GND",
    "R10": "Series R, LED data line",
    "C4": "Spare, not fitted (HW-016)",
    "C32": "Spare, not fitted (HW-016)",
    "DZ1": "VDD_U1 5.1 V clamp (ADR-0021)",
    "R24": "Series R in CC1 line",
    "R25": "Series R in CC2 line",
    "R23": "Series R before GPIO0",
    "R16": "GPIO2 pull-up to 3V3",
    "R17": "GPIO8 pull-up to 3V3",
    "R30": "I2C SDA pull-up to 3V3",
    "R31": "I2C SCL pull-up to 3V3",
}
VISIBLE = frozenset(_VISIBLE_TEXT)

# Hidden fields (they go to the BOM): the other parts.
_HIDDEN_TEXT = {
    "U17": "Orientation sensor LIS2DW12: I2C 0x18, interrupt ORI_INT1 (HW-011)",
    "C61": "100 nF decoupling of U17 VDD",
    "C62": "10 uF decoupling of U17 VDD",
    "C63": "100 nF decoupling of U17 VDD_IO",
    "J1": "USB-C receptacle: the 5 V supply and the data input of the light",
    "U1": "CC detection IC: the 5.1 kohm sink resistors and the advertised-current outputs",
    "U2": "Inverter: CC_OUT1_N low (1.5 A or more advertised) becomes CC_OK_1A5 high",
    "U5": "Supply supervisor: raises HOLD_OK after the hold-off time (HW-021, ADR-0025)",
    "C33": "100 nF bypass at the supply pin of U5",
    "C34": "1 nF bypass on the SENSE node of U5",
    "C1": "68 nF on the CT pin of U5: sets the hold-off time (ADR-0025)",
    "U7": "Load switch: limits the current taken from VBUS_IC to the 5 V rail (HW-020)",
    "C2": "Input capacitor of the load switch U7 on VBUS_IC",
    "C3": "Output capacitor of the load switch U7 on +5V",
    "U8": "3.3 V regulator for the module and the logic (ADR-0019)",
    "C5": "Input capacitor of the 3.3 V regulator U8",
    "C6": "Output capacitor of the 3.3 V regulator U8",
    "U9": "Radio module: runs the firmware, drives the LED data line, reads the button",
    "C7": "Capacitor on the reset input EN of U9: delays the reset release",
    "SW1": "Centre button: connects R12 to GND when pressed (ADR-0026)",
    "U11": "Level shifter: 5 V buffer for the LED data line (HW-002)",
    "R22": "Kelvin current-sense shunt between VBUS and VBUS_IC (HW-017)",
    "R_SU1": "Series resistor that feeds VDD_U1 from VBUS_IC (supply-pin protection)",
    "C26": "100 nF on VDD_U1 (supply-pin protection of the 6 V pins)",
    "C55": "100 nF bypass at the 3V3 pin of the radio module U9 (HW-018)",
    "C56": "100 nF bypass at the supply pin of the inverter U2 (HW-018)",
    "C60": "100 nF bypass at the supply pin of the LED buffer U11",
}
_TEST_POINT_TEXT = {
    "TP1": "Test point on the +5V rail",
    "TP2": "Test point on the +3V3 rail",
    "TP3": "Test point on GND for the probe return",
    "TP4": "Test point on the LED data line (LED_DATA)",
    "TP5": "Test point on the reset input (CHIP_EN)",
    "TP6": "Test point on the boot pin GPIO9 (BOOT)",
    "TP7": "Test point on the FAULT_N output of U7",
    "TP8": "Test point on VBUS_IC behind the shunt",
    "TP9": "Test point on CC_OK_1A5, the CC detection result",
    "TP10": "Second GND test point for a probe clip",
    "TP11": "Kelvin sense point on the VBUS side of R22",
    "TP12": "Kelvin sense point on the VBUS_IC side of R22",
    "TP13": "Test point on UART0 TXD of the module (ROM log, debug)",
    "TP14": "Test point on UART0 RXD of the module (debug)",
    "TP15": "Test point on I2C_SDA of the orientation sensor",
    "TP16": "Test point on I2C_SCL of the orientation sensor",
    "TP17": "Test point on ORI_INT1, the sensor interrupt",
}


def build(cells: Iterable[tuple[str, str]], test_points: dict[str, str]) -> dict[str, str]:
    """The text of every part. `cells` are the (LED, capacitor) references of the ring; `test_points` maps each test
    point reference to its value (a test point without a text of its own gets one from its value)."""
    out = {**_VISIBLE_TEXT, **_HIDDEN_TEXT}
    for ref, value in test_points.items():
        out[ref] = _TEST_POINT_TEXT.get(ref, f"Test point {value}")
    for led, cap in cells:
        out[led] = f"Ring LED {led}: one pixel of the 36-LED light ring (HW-001)"
        out[cap] = f"100 nF bypass capacitor of the ring LED {led}"
    return out
