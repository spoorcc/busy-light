# SPDX-License-Identifier: Apache-2.0
"""Pad numbers of the load switch U7 by function: the one source for the schematic, the board scripts and their checks.

TPS25200DRVR, package WSON-6 (DRV): TI SLVSCJ0F (July 2025), table 4-1 Pin Functions, page 3, and the drawing DRV0006A, pages 28 to 30,
where the thermal pad has the number 7. `tests/test_part_pins.py` compares this table with `hw/evidence/parts/tps25200.yaml`.
Pure Python, no KiCad module.
"""
from __future__ import annotations

U7_OUT, U7_ILIM, U7_FAULT, U7_EN, U7_GND, U7_IN, U7_PAD = "1", "2", "3", "4", "5", "6", "7"
U7 = {"OUT": U7_OUT, "ILIM": U7_ILIM, "FAULT": U7_FAULT, "EN": U7_EN, "GND": (U7_GND, U7_PAD), "IN": U7_IN}
# Net of each pad on the board (names of the drawn labels)
U7_NETS = {U7_OUT: "+5V", U7_ILIM: "ILIM", U7_FAULT: "FAULT_N", U7_EN: "U7_EN", U7_GND: "GND", U7_IN: "VBUS_IC", U7_PAD: "GND"}
