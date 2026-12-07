# SPDX-License-Identifier: Apache-2.0
"""Spike: hand-laid-out schematic of the whole board (ADR-0012 spike, exploratory, not a product design).

Sections: USB-C input, CC detection and the ADR-0016 gate, hold-off supervisor, current-limit switch
(TPS2553), 3.3 V regulator, ESP32-C3 module, button, buffers, test points, LED chain.
Every connection that is drawn is also recorded as intent (bind); run_full.sh compares the intent
with the netlist that kicad-cli exports from the drawn sheet. Placeholders and facts not read from a
datasheet are labelled in the sheet and in docs/verification/reports/spike-full-board-schematic.md.

Profiles (plan 08 section S): P1_PROFILE r58 (default since S6a) draws the
36-LED chain (D17 to D32, D1 to D16, D33 to D36) on an A2 sheet, the LED block as four rows of nine in chain
order. The references come from led_cells. A build mutates PLACE: build one profile per process.

Usage: layout_full.py <output.kicad_sch> [<intent.json>]
"""
import json
import sys

from kiutils.items.common import Position, TitleBlock
from kiutils.items.schitems import SchematicSymbol, SymbolProjectInstance, SymbolProjectPath

import custom_fp
import layout_sch as L
import led_cells as LC
import lib_tables
import mech_outline as MO
import write_sch as w
from sourcing import sourcing_fields

GRID = 1.27


def g(v):
    """Snap to the 1.27 mm connection grid (KiCad's default), so ERC has no off-grid endpoints."""
    return round(round(v / GRID) * GRID, 4)


DX = 55.0   # the gate fragment of layout_sch.py is drawn shifted right by this much


def gx(x):
    return round(x + DX, 4)


BUSX_FULL = g(gx(L.BUSX))   # x of the ILIM bus (grid-snapped, as the parts are)


# ------------------------------------------------------------------ part table
R = ("Device", "R", "Resistor_SMD:R_0603_1608Metric")
C = ("Device", "C", "Capacitor_SMD:C_0603_1608Metric")
C0805 = ("Device", "C", "Capacitor_SMD:C_0805_2012Metric")
C1206 = ("Device", "C", "Capacitor_SMD:C_1206_3216Metric")
TVS = ("Device", "D_TVS", "Diode_SMD:D_SOD-323")
G04 = ("74xGxx", "74LVC1G04", "Package_TO_SOT_SMD:Texas_R-PDSO-G5_DCK-5")   # ADR-0023: SC-70 (DCK) for one-sided placement
G11 = ("74xGxx", "74LVC1G11", "Package_TO_SOT_SMD:SOT-363_SC-70-6")
G08 = ("74xGxx", "74LVC1G08", "Package_TO_SOT_SMD:Texas_R-PDSO-G5_DCK-5")   # ADR-0024: SC-70 (DCK), pins 1 A, 2 B, 3 GND, 4 Y, 5 VCC
ZENER = ("Device", "D_Zener", "Diode_SMD:D_SOD-323")   # ADR-0023: SOD-323 (pin 1 K, pin 2 A)
AHCT125 = ("74xGxx", "74AHCT1G125", "Package_TO_SOT_SMD:SOT-353_SC-70-5")
R0402 = ("Device", "R", "Resistor_SMD:R_0402_1005Metric")   # ADR-0023: non-critical pull-ups and series resistors
C0402 = ("Device", "C", "Capacitor_SMD:C_0402_1005Metric")   # ADR-0023: small bypass and RC capacitors
TP = ("Connector", "TestPoint", "TestPoint:TestPoint_Pad_D1.5mm")
# pin numbers of the KiCad symbol LED:WS2812B-2020 (the 5050 symbol has other numbers: 1 VDD, 2 DOUT, 3 VSS, 4 DIN)
LED_DOUT, LED_VSS, LED_DIN, LED_VDD = "1", "2", "3", "4"
LED = ("LED", "WS2812B-2020", "LED_SMD:LED_WS2812B-2020_PLCC4_2.0x2.0mm")   # 2020 package per ADR-0004; the part number is still open

_STATIC_PARTS = {  # ref: (lib, part, footprint, value)
    "J1": ("Connector", "USB_C_Receptacle_USB2.0_16P", "CUSTOM:USB_C_Receptacle_GCT_USB4085_edge", "USB-C receptacle"),
    "TVS1": (*TVS, "TVS"), "U6": ("Power_Protection", "USBLC6-2P6", "Package_TO_SOT_SMD:SOT-666", "USBLC6-2P6"),
    "U1": (None, None, "CUSTOM:X2QFN-12_RWB", "TUSB321"),   # generated footprint, no X2QFN footprint in the KiCad libraries
    "R21": (*R, "887k"), "R1": (*R0402, "100k"),
    "U2": (*G04, "74LVC1G04"),
    "U3": (*G11, "74LVC1G11"), "U4": (*G11, "74LVC1G11"),
    "R4": (*R0402, "100k"), "R5": (*R0402, "100k"), "R2": (*R0402, "10k"), "R3": (*R0402, "10k"),
    "U14": (None, None, "Package_TO_SOT_SMD:SOT-353_SC-70-5", "TMUX1101DCKR"),
    "U15": (None, None, "Package_TO_SOT_SMD:SOT-353_SC-70-5", "TMUX1101DCKR"),
    "R18": (*R0402, "100k"), "R19": (*R0402, "100k"), "C24": (*C0402, "100n"), "C25": (*C0402, "100n"),
    # owner decision 2026-11-05 (b): 0.1 % 0603; step 3 is 27.4 k + 301 ohm in series (27.701 k)
    "R_ILIM2": (*R, "56.2k 0.1%"), "R_ILIM3": (*R, "54.9k 0.1%"),   # ADR-0023 step 3 = both switches on; 54.9 k Yageo AT (owner decision 2026-11-24, option A of analysis-ilim-drift.md)
    "R_ILIM1": (*R, "47.0k 0.1%"),
    "U5": (None, None, "Package_TO_SOT_SMD:SOT-23-6", "TPS3808G01"),   # ADR-0025 option B (owner decision 2026-11-24)
    "R26": (*R0402, "910k 1%"), "R27": (*R0402, "100k"),   # SENSE divider from VBUS_IC: 910 k / 100 k (931 k is not stocked, see ADR-0025)
    "R6": (*R0402, "100k"),   # HOLD_OK pull-up to VDD_U1 (ADR-0024, ADR-0025; owner 2026-11-24: 100 k, high level 2.77 V at the 4.399 V release maximum, RV-019 G9)
    "C33": (*C0402, "100n"), "C34": (*C0402, "1n"),   # TPS3808 bypass (SBVS050N 7.3.1 and table 5-1): 100 nF close to VDD, 1 nF on SENSE (owner 2026-11-24)
    "U10": (*G08, "74LVC1G08"),   # ADR-0024 (ADR-0018 option E): GATE_OK_RB = HOLD_OK AND FAULT_N, output to GPIO6 only
    # ADR-0024: GPIO0 series resistor (owner decision 2) and CC protection (owner decision 4, P3): ESD diode at the connector,
    # 100 ohm in series to the CC IC
    "R23": (*R0402, "10k"), "R24": (*R0402, "100"), "R25": (*R0402, "100"),
    "TVS3": (*TVS, "TVS"), "TVS4": (*TVS, "TVS"),
    "C1": (*C1206, "68n C0G 5% 50V"),   # ADR-0025: one 68 nF C0G on CT replaces the six 100 nF (hold-off 221.8 to 572.7 ms)
    "U7": (None, None, "Package_TO_SOT_SMD:SOT-23-6", "TPS2553"),
    "C2": (*C, "4.7u 16V X5R"), "C3": (*C0805, "10u 25V X5R"), "R8": (*R0402, "100k"),   # ADR-0024: pull-up of the open-drain FAULT_N of U7 (3V3)
    "U8": (None, None, "Package_TO_SOT_SMD:SOT-23-5", "TLV75733PDBV"),   # ADR-0019 option A
    "C5": (*C, "2.2u 16V X5R"), "C6": (*C, "10u 10V X5R"),
    "U9": (None, None, "CUSTOM:ESP32-C3-MINI-1", "ESP32-C3-MINI-1"),    # no such footprint in the KiCad libraries; pcb_full.derive_u9_footprint writes it
    "R9": (*R0402, "10k"), "C7": (*C0402, "1u"),
    "SW1": ("Switch", "SW_Push", "Button_Switch_SMD:SW_SPST_TL3342", "Button"),
    "R12": (*R0402, "1k"), "TVS2": (*TVS, "ESD diode"),
    "U11": (*AHCT125, "74AHCT1G125"),
    "R10": (*R0402, "330"), "R11": (*R0402, "10k"), "C4": (*C1206, "DNP spare"), "C32": (*C1206, "DNP spare"),   # HW-016: two spare 1206 footprints on +5V (P1: bottom side, not fitted)
    "R22": ("Device", "R", "Resistor_SMD:R_1206_3216Metric", "5m 1% 1W"),   # HW-017 amendment 2026-11-22: 1206 current-sense link VBUS -> VBUS_IC
   
    # supply-pin protection (HW-010 amendment, owner 2026-11-07): series resistor, 100 nF and 5.1 V zener per 6 V pin
    "R_SU1": (*R0402, "470"), "R_SU14": (*R0402, "1k"), "R_SU15": (*R0402, "1k"),
    "C26": (*C0402, "100n"),
    "DZ1": (*ZENER, "BZT52C5V1S"), "DZ14": (*ZENER, "BZT52C5V1S"), "DZ15": (*ZENER, "BZT52C5V1S"),
}


# Plan 13 S4 / plan 11 S2: the 20 parts of the ADR-0016 gate (two AND gates, two TMUX1101 switches, their resistors, bypass
# capacitors, supply-pin protection and the two readbacks) are not drawn under `r58r8`. The stored `r58` sheet keeps them.
GATE_PARTS = ("U3", "U4", "U14", "U15", "DZ14", "DZ15", "R_SU14", "R_SU15", "R_ILIM2", "R_ILIM3", "R2", "R3", "R4", "R5",
              "R18", "R19", "R14", "R15", "C24", "C25")
# `r58r8` additions: redundant CC pull-up (R28), local bypass of the module, U2 and U10, five test points, the Kelvin shunt.
REV8_ILIM1_VALUE = "16.2k 0.1%"     # plan 13: step 1 only, the single ILIM resistor of the no-gate design
REV8_SW1 = ("Switch", "SW_Push", "Button_Switch_SMD:SW_SPST_B3U-1000P", "B3U-1000P")      # plan 11 C8, ADR-0026; LCSC C231329
R22_KELVIN_FP = "CUSTOM:R_1206_Kelvin"   # box symbol drawn from custom_fp.R22_KELVIN_PINS (plan 11 C5)
REV8_TEST_POINTS = (("TP8", "TP_VBUS_IC"), ("TP9", "TP_CC_OK_1A5"), ("TP10", "TP_GND2"), ("TP11", "TP_KS_VBUS"),
                    ("TP12", "TP_KS_VBUS_IC"))


def build_parts(profile=None):
    """The part table of a profile: the static table, the LED cells of `led_cells.cell_refs`, then the test points and the
    0402 parts (the insertion order is the drawing order)."""
    rev8 = (MO.P1_PROFILE if profile is None else profile) == "r58r8"
    parts = {k: v for k, v in _STATIC_PARTS.items() if not (rev8 and k in GATE_PARTS)}
    for cell in LC.cell_refs(profile):
        parts[cell.led] = (*LED, "WS2812B")
        parts[cell.cap] = (*C, "100n")
    for i, n in enumerate(("TP_5V", "TP_3V3", "TP_GND", "TP_LED", "TP_EN", "TP_BOOT", "TP_FAULT"), 1):
        parts[f"TP{i}"] = (*TP, n)
    parts["R16"] = (*R0402, "10k")
    parts["R17"] = (*R0402, "10k")
    if rev8:
        parts["SW1"] = REV8_SW1                                      # the Omron B3U-1000P replaces the TL3342 placeholder
        parts["R_ILIM1"] = (*R, REV8_ILIM1_VALUE)
        parts["U6"] = (None, None, "Package_TO_SOT_SMD:SOT-666", "USBLC6-2P6")   # box symbol (legibility, see BOXES_REV8)
        parts["R22"] = (None, None, R22_KELVIN_FP, "5m 1% 1W")       # same MPN and value, four-pin footprint
        parts["R28"] = (*R0402, "100k")                              # parallel to R1 (plan 11 C1)
        for ref in ("C55", "C56", "C59"):
            parts[ref] = (*C0402, "100n")                            # as C33 (plan 11 C3)
        for ref, name in REV8_TEST_POINTS:
            parts[ref] = (*TP, name)
    else:
        parts["R14"] = (*R0402, "100k")
        parts["R15"] = (*R0402, "100k")
    return parts


PARTS = build_parts(MO.P1_PROFILE)

S = L.SIZE
# Pad numbers of the pins that the layout code names (the box symbols carry these numbers, so the schematic and the
# board use the same pad numbers and the DRC schematic parity check covers U1 and U9). Sources, read 2026-11-08 from the
# local datasheet folder (not committed, ADR-0015 item 8):
#   U1 TUSB321 RWB package: TI SLLSEO6C (revised August 2018), section 5 Pin Functions.
#   U9 ESP32-C3-MINI-1: Espressif datasheet v2.2, table 3-1 (page 11); the nine centre pads are all pin 49 (figure 3-1).
U9_GND = ("1", "2", "11", "14") + tuple(str(n) for n in range(36, 54))
PAD = {
    "U1": {"CC1": "1", "CC2": "2", "PORT": "4", "VBUS_DET": "5", "GND": "10", "VDD": "12"},
    "U9": {"GPIO0": "12", "GPIO1": "13", "GPIO2": "5", "GPIO3": "6", "GPIO4": "18", "GPIO5": "19",
           "GPIO6": "20", "GPIO7": "21", "GPIO8": "22", "GPIO9": "23", "GPIO10": "16",
           "GPIO18": "26", "GPIO19": "27", "GPIO20": "30", "GPIO21": "31", "3V3": "3", "EN": "8", "GND": U9_GND},
}


def pads(ref, pin):
    """Pad numbers (tuple) of a pin given by name or number."""
    p = PAD.get(ref, {}).get(str(pin), str(pin))
    return p if isinstance(p, tuple) else (p,)


def _numbered(ref, pins):
    """Box pins with the datasheet pad number; a multi-pad pin (GND) becomes stacked pins, extra ones passive."""
    out = []
    for num, name, side, off, etype in pins:
        for k, p in enumerate(pads(ref, num)):
            out.append((p, name, side, off, etype if k == 0 else "passive"))
    return out


BOXES = {
    "U1": L.box_symbol("CC_IC_TUSB321", _numbered("U1", [
        ("VDD", "VDD", "top", -2.54, "power_in"), ("VBUS_DET", "VBUS_DET", "top", 2.54, "passive"),
        ("GND", "GND", "bottom", -2.54, "power_in"), ("PORT", "PORT", "bottom", 2.54, "passive"),
        ("CC1", "CC1", "left", 2.54, "passive"), ("CC2", "CC2", "left", 0, "passive"),
        ("7", "OUT1_N", "right", 5.08, "open_collector"), ("8", "OUT2_N", "right", 0, "open_collector"),
        ("3", "CURRENT_MODE", "right", -5.08, "passive"), ("6", "VCONN_FAULT", "right", -7.62, "open_collector"),
        ("9", "ID", "right", -10.16, "open_collector"), ("11", "DIR", "right", -12.7, "open_collector")]), half_h=15.24),
    # TPS3808G01DBV (SBVS050N table 5-1, SOT-23): 1 RESET, 2 GND, 3 MR (90 kohm pull-up inside), 4 CT, 5 SENSE, 6 VDD
    "U5": L.box_symbol("TPS3808G01", [
        ("6", "VDD", "top", 0, "power_in"), ("2", "GND", "bottom", 0, "power_in"),
        ("1", "RESET", "right", 2.54, "open_collector"), ("4", "CT", "right", -5.08, "passive"),
        ("5", "SENSE", "left", 2.54, "passive"), ("3", "MR", "left", -2.54, "passive")]),
    "U14": L.TMUX1101, "U15": L.TMUX1101,
    "U7": L.box_symbol("TPS2553_BOX", [
        ("1", "IN", "top", -2.54, "power_in"), ("3", "EN", "top", 2.54, "input"),
        ("2", "GND", "bottom", 0, "power_in"), ("5", "ILIM", "left", 5.08, "passive"),
        ("6", "OUT", "right", 2.54, "passive"), ("4", "FAULT", "right", -2.54, "open_collector")]),
    "U8": L.box_symbol("TLV75733P_DBV", [
        ("1", "IN", "left", 0, "power_in"), ("3", "EN", "left", -2.54, "input"),
        ("5", "OUT", "right", 0, "passive"), ("4", "NC", "right", -2.54, "no_connect"),
        ("2", "GND", "bottom", 0, "power_in")]),
    "U9": L.box_symbol("ESP32_C3_MINI_1", _numbered("U9", [
        ("3V3", "3V3", "top", 0, "power_in"), ("GND", "GND", "bottom", 0, "power_in"),
        ("GPIO18", "GPIO18 USB_D-", "left", 27.94, "bidirectional"),
        ("GPIO19", "GPIO19 USB_D+", "left", 22.86, "bidirectional"),
        ("GPIO21", "GPIO21 U0TXD", "left", 12.7, "bidirectional"),
        ("GPIO20", "GPIO20 U0RXD", "left", 7.62, "bidirectional"),
        ("EN", "EN", "left", -7.62, "input"), ("GPIO9", "GPIO9 (boot)", "left", -22.86, "bidirectional"),
        ("GPIO2", "GPIO2 (strap)", "left", -27.94, "bidirectional"),
        ("GPIO8", "GPIO8 (strap)", "left", -30.48, "bidirectional"),
        ("GPIO0", "GPIO0", "right", 17.78, "bidirectional"), ("GPIO1", "GPIO1", "right", 12.7, "bidirectional"),
        ("GPIO3", "GPIO3", "right", 7.62, "bidirectional"), ("GPIO10", "GPIO10", "right", 2.54, "bidirectional"),
        ("GPIO4", "GPIO4", "right", -2.54, "bidirectional"), ("GPIO5", "GPIO5", "right", -7.62, "bidirectional"),
        ("GPIO6", "GPIO6", "right", -12.7, "bidirectional"), ("GPIO7", "GPIO7", "right", -17.78, "bidirectional")]),
        half_w=22.86, half_h=33.02, hide_numbers=True),
}
BOX_LIB = {"U1": "CC_IC_TUSB321", "U5": "TPS3808G01", "U14": "TMUX1101", "U15": "TMUX1101", "U7": "TPS2553_BOX", "U8": "TLV75733P_DBV",
           "U9": "ESP32_C3_MINI_1"}


def r22_kelvin_symbol():
    """Box symbol of the four-pin R22 (plan 11 C5), pins from `custom_fp.R22_KELVIN_PINS` (pin number, pad number, net).
    Current pins 1 and 2 on the upper row, the sense pins 3 and 4 below them, as the pads of R_1206_Kelvin are."""
    side = {"1": ("left", 2.54), "3": ("left", -2.54), "2": ("right", 2.54), "4": ("right", -2.54)}
    pins = [(pad, net.lstrip("/"), *side[num], "passive") for num, pad, net in custom_fp.R22_KELVIN_PINS]
    return L.box_symbol("R_SHUNT_KELVIN", pins, half_w=15.24, half_h=5.08, ref="R")   # wide: the pin names are net names


if MO.P1_PROFILE == "r58r8":     # a build handles one profile per process (see the module docstring)
    for _ref in GATE_PARTS:
        BOXES.pop(_ref, None)
        BOX_LIB.pop(_ref, None)
    BOXES["R22"] = r22_kelvin_symbol()
    BOX_LIB["R22"] = "R_SHUNT_KELVIN"
    # Legibility (HW-019 Draft; the frozen r58 sheet keeps its symbols): pin names of the CC IC and the ESD array no longer
    # print on top of each other. U1: wider body, the top and bottom pins spread (R21 follows VBUS_DET).
    BOXES["U1"] = L.box_symbol("CC_IC_TUSB321", _numbered("U1", [
        ("VDD", "VDD", "top", -5.08, "power_in"), ("VBUS_DET", "VBUS_DET", "top", 0, "passive"),
        ("GND", "GND", "bottom", -5.08, "power_in"), ("PORT", "PORT", "bottom", 0, "passive"),
        ("CC1", "CC1", "left", 2.54, "passive"), ("CC2", "CC2", "left", 0, "passive"),
        ("7", "OUT1_N", "right", 5.08, "open_collector"), ("8", "OUT2_N", "right", 0, "open_collector"),
        ("3", "CURRENT_MODE", "right", -5.08, "passive"), ("6", "VCONN_FAULT", "right", -7.62, "open_collector"),
        ("9", "ID", "right", -10.16, "open_collector"), ("11", "DIR", "right", -12.7, "open_collector")]),
        half_w=10.16, half_h=15.24)
    # USBLC6-2P6 (SOT-666): 1 and 6 are one channel (I/O1), 3 and 4 the other (I/O2), 2 GND, 5 VBUS. A box symbol: the library
    # symbol is 5 mm wide and prints its pin names inside the body on top of each other.
    BOXES["U6"] = L.box_symbol("USBLC6_2P6", [
        ("5", "VBUS", "top", 0, "power_in"), ("2", "GND", "bottom", 0, "power_in"),
        ("1", "I/O1", "left", 2.54, "passive"), ("3", "I/O2", "left", -2.54, "passive"),
        ("6", "I/O1", "right", 2.54, "passive"), ("4", "I/O2", "right", -2.54, "passive")], half_w=7.62, half_h=10.16)
    BOX_LIB["U6"] = "USBLC6_2P6"

LED_X0, LED_PITCH = 218.0, (20.32 if MO.P1_PROFILE == "r58r8" else 22.86)
# Per profile (r58 only since S6b): paper size, LEDs per row and the y of each row of the LED block (chain order, left to right, top to bottom).
_SHEET_R58 = {"paper": "A2", "per_row": 9, "rows": (190.0, 232.0, 274.0, 316.0)}
# r58r8 (legibility, no white space): rows 33 mm apart (an LED with its GND symbol and the capacitor of the next row need 33 mm), pitch 20.32 mm
SHEET = {"r58": _SHEET_R58, "r58r8": {"paper": "A2", "per_row": 9, "rows": (190.0, 223.0, 256.0, 289.0)}}
PLACE = {
    "J1": (30, 78.74, 0), "TVS1": (57.15, 63.5, 0), "U6": (68, 118, 0),
    "U1": (gx(50.8), 71.12, 0), "R21": (gx(50.8) + 2.54, 49.53, 0), "R1": (gx(76.2), 62.23, 0),
    "U2": (gx(104.14), 66.04, 0),
    "U3": (gx(162.56), 50.8, 0), "R4": (gx(137.16), 59.69, 0), "R2": (gx(198.12), 54.61, 0),
    "U14": (gx(223.52), 50.8, 0), "R18": (gx(208.28), 54.61, 0), "C24": (gx(228.6), 38.1, 0),
    "R_ILIM2": (gx(250.19), 50.8, 90),
    "U4": (gx(162.56), 91.44, 0), "R5": (gx(137.16), 100.33, 0), "R3": (gx(198.12), 95.25, 0),
    "U15": (gx(223.52), 91.44, 0), "R19": (gx(208.28), 95.25, 0), "C25": (gx(228.6), 78.74, 0),
    "R_ILIM3": (gx(250.19), 91.44, 90),
    "U5": (gx(50.8), 137.16, 0), "R6": (gx(76.2), 130.81, 0), "C1": (gx(78.74), 146.05, 0),
    "R26": (gx(26.67), 126.0, 0), "R27": (gx(26.67), 146.05, 0),
    "C33": (gx(63.5), 124.46, 0), "C34": (gx(15.24), 136.0, 0),
    "U7": (330.0, 38.1, 0), "R_ILIM1": (BUSX_FULL, 25.4, 180), "C2": (296.0, 20.0, 0),
    "C3": (350.5, 24.0, 0), "R8": (364.0, 36.83, 0),
    "U8": (335.0, 100.0, 0), "C5": (317.0, 103.81, 0), "C6": (353.0, 103.81, 0),
    "U9": (85.0, 222.0, 0), "R9": (48.0, 225.81, 0), "C7": (43.0, 233.43, 0),
    "TVS2": (148.0, 193.81, 90), "R12": (158.0, 190.0, 90),
    "SW1": (174.0, 190.0, 0),
    "U10": (158.0, 232.0, 0), "U11": (158.0, 266.0, 0), "R11": (138.0, 269.81, 0),
    "R10": (203.0, 190.0, 90), "C4": (206.0, 205.0, 0), "C32": (218.0, 205.0, 0),
    "R_SU1": (290.0, 143.0, 90), "C26": (306.0, 149.0, 0), "DZ1": (316.0, 149.0, 270),
    "R_SU14": (330.0, 143.0, 90), "DZ14": (346.0, 149.0, 270),
    "R_SU15": (356.0, 143.0, 90), "DZ15": (372.0, 149.0, 270),
    "R22": (385.0, 143.0, 90),   # HW-017 damping link
}
# plan 11 S2: placements of the new r58r8 parts (assistant's choice; free sheet area, checked by ERC and the drawn-sheet tests)
_PLACE_REV8 = {
    "R28": (gx(88.9), 62.23, 0),                      # beside R1, same nets
    "C55": (100.0, 182.0, 0),                         # above U9, +3V3 pad
    "C56": (gx(118.11), 52.07, 0),                    # beside U2 (+3V3 pin 5)
    "C59": (170.0, 220.0, 0),                         # above U10 (+3V3 pin 5)
    "R22": (400.0, 150.0, 0),                         # Kelvin box symbol, current pins on the upper row
}
# Legibility moves of the r58r8 sheet (HW-019 Draft): U6 up (the net label of C34 no longer runs into it), R21 clear of the pin
# number of U1, U2 and C56 right (room for the label CC_OUT1_N between R28 and U2), U10 right (GATE_OK_RB and HOLD_OK met).
_PLACE_LEGIBLE = {"U6": (68, 112, 0), "R21": (gx(50.8), 44.45, 0), "U2": (gx(104.14) + 14.0, 66.04, 0),
                  "C56": (gx(118.11) + 14.0, 52.07, 0), "U10": (163.0, 232.0, 0),
                  "C4": (218.0, 316.0, 0), "C32": (238.0, 316.0, 0),
                  # the regulator, the test points, the supply protection and R22 move up by 14 mm (the area between U7 and U8 was empty)
                  "U8": (335.0, 86.0, 0), "C5": (317.0, 89.81, 0), "C6": (353.0, 89.81, 0),
                  "R_SU1": (290.0, 129.0, 90), "C26": (306.0, 135.0, 0), "DZ1": (316.0, 135.0, 270), "R22": (416.0, 88.0, 0)}   # the spares below the LED block: at 205 mm C32 sat under D17 and its +5V arrow on the GND symbol of D17
if MO.P1_PROFILE == "r58r8":
    for _ref in GATE_PARTS:
        PLACE.pop(_ref, None)
    PLACE.update(_PLACE_REV8)
    PLACE.update(_PLACE_LEGIBLE)
    PLACE["R_ILIM1"] = (BUSX_FULL, 25.4, 180)
TEXT = {
    "J1": (-7.62, 26.0, "left"), "TVS1": (-3.81, -5.5, "left"), "U6": (6.0, 8.0, "left"),
    "U1": (-7.62, 20.5, "left"), "U5": (-5.08, 19.5, "left"), "U7": (-7.62, 17.0, "left"),
    "U8": (-7.62, 15.0, "left"), "U9": (-22.86, -40.0, "left"),
    "U2": (3.81, 7.62, "left"), "U3": (3.81, 8.89, "left"),
    "U4": (3.81, 8.89, "left"), "U10": (3.81, 8.89, "left"), "U11": (3.81, 8.89, "left"),
    "U14": (-6.35, -8.89, "right"), "U15": (-6.35, -8.89, "right"),
    "R_ILIM2": (-2.54, -5.08, "left"), "R_ILIM3": (-2.54, -5.08, "left"),
    "R_ILIM1": (-2.54, -1.27, "right"),
    "R12": (-3.81, -4.5, "left"), "TVS2": (2.54, 3.0, "left"), "SW1": (-5.08, -7.5, "left"),
    "R10": (-3.81, -4.5, "left"),
}
# r58r8 only (HW-019 Draft, legibility of the drawn sheet): text offsets that keep reference and value off wires, pin numbers,
# net labels and neighbours. The frozen r58 sheet keeps its own. Right-justified text of a part turned by 180 degrees is flipped by KiCad.
_TEXT_LEGIBLE = {
    "J1": (-12.0, 29.0, "left"), "TVS1": (-3.81, -8.5, "left"), "U6": (-7.62, 17.0, "right"),
    "U1": (-7.62, 17.8, "right"), "U8": (-2.5, 15.0, "right"),
    "R_ILIM1": (-2.54, -1.27, "left"), "R8": (-2.54, -1.27, "right"), "C34": (-2.54, -1.27, "right"), "C2": (-2.54, -1.27, "right"), "C5": (-2.54, -1.27, "right"),
    "R24": (-1.0, -5.2, "left"), "R25": (-3.81, 3.0, "left"),
    "R16": (-2.54, -1.27, "right"), "R17": (-2.54, -1.27, "right"),
    "R22": (-5.08, 9.0, "left"), "R_SU1": (1.0, -6.5, "left"),
    "R28": (-2.54, -1.27, "right"), "R1": (-2.54, -1.27, "right"),
    "R12": (-1.0, -4.5, "left"), "R10": (-1.0, -4.5, "left"), "C4": (4.0, -1.27, "left"), "C32": (4.0, -1.27, "left"),
    "R23": (-1.0, -4.5, "left"),   # above the resistor: its own pin number and the wire were under the default text
}
if MO.P1_PROFILE == "r58r8":
    TEXT.update(_TEXT_LEGIBLE)
# Library symbols that print overlapping text: J1 ties four VBUS and four GND pins at two points (KiCad prints B4, A4, B9 and A9
# on top of each other and ignores a per-pin hide, so the numbers of J1 are hidden for the whole symbol; the names stay and the pad
# numbers still reach the netlist); the inverter, the zener and the TVS print their pin names inside the body.
# The numbers 1 and 2 of resistors, capacitors, diodes and test pads carry no information and, where a wire meets the pin end, were drawn
# on the wire (R1, R28, R6, R8, R9 and the 36 capacitors).
HIDE_NUMBERS = {"USB_C_Receptacle_USB2.0_16P", "R", "C", "D_TVS", "D_Zener", "TestPoint"} if MO.P1_PROFILE == "r58r8" else set()
HIDE_NAMES = {"74LVC1G04", "D_Zener", "D_TVS", "TestPoint"} if MO.P1_PROFILE == "r58r8" else set()
DNP = {"C4", "C32"}
HIDE_VALUE = {ref for c in LC.cell_refs(MO.P1_PROFILE) for ref in (c.led, c.cap)}
for _cell in LC.cell_refs(MO.P1_PROFILE):
    TEXT[_cell.led] = (2.54, -10.5, "left")
    TEXT[_cell.cap] = (-1.9, -1.27, "right")
for i in range(1, 13):
    TEXT[f"TP{i}"] = (1.5, 1.0, "left")
for i in (5, 6):
    TEXT[f"TP{i}"] = (-2.5, -1.0, "right")
if MO.P1_PROFILE == "r58r8":
    for _cell in LC.cell_refs(MO.P1_PROFILE):
        TEXT[_cell.cap] = (-2.5, -1.27, "right")   # the reference touched the pin number 1 of its capacitor (0.3 mm)
    TEXT["TP6"] = (1.5, 1.0, "left")       # the pull-up resistors R16 and R17 are to its left
    TEXT["TP11"] = (-1.5, 1.0, "right")    # left of its pad: to the right it sat under the label VBUS_KS
    TEXT["TP4"] = (-1.5, -1.0, "right")    # left of it and clear of the label LED_DATA and of the pin number of U11


class Full(L.Sheet):
    def __init__(self):
        comps = []
        for ref, (lib, part, fp, value) in PARTS.items():
            if lib is None:
                lib, part = L.NS_LIB, BOX_LIB[ref]
            comps.append({"ref": ref, "lib": lib, "part": part, "footprint": fp, "value": value})
        super().__init__(comps)
        self.sch.paper.paperSize = SHEET[MO.P1_PROFILE]["paper"]
        self.intent = {}
        self.flags = 0

    def lib(self, lib, part):
        """Library symbol. J1 ties four VBUS and four GND pins at two points; KiCad prints their numbers (B4, A4, B9, A9)
        on top of each other and ignores a per-pin hide, so the numbers of J1 are hidden for the whole symbol. The names
        stay and the pad numbers still reach the netlist (legibility, HW-019 Draft)."""
        sym = super().lib(lib, part)
        if part in HIDE_NUMBERS:
            sym.hidePinNumbers = True
        if part in HIDE_NAMES:
            sym.pinNames = True
            sym.pinNamesHide = True
            sym.pinNamesOffset = sym.pinNamesOffset or 0.508
        return sym

    # ---- intent
    def bind(self, net, ref, pin):
        for p in pads(ref, pin):
            self.intent.setdefault(net, set()).add((ref, p))

    def pin(self, ref, pin):
        """Pin position by pad number or, for U1 and U9, by pin name (stacked pads share the first one's position)."""
        return super().pin(ref, pads(ref, pin)[0])

    def at(self, a):
        return self.pin(*a) if isinstance(a[0], str) else (g(a[0]), g(a[1]))

    # everything the layout draws is snapped to the connection grid
    def wire(self, *pts):
        super().wire(*[(g(p[0]), g(p[1])) for p in pts])

    def junction(self, x, y):
        super().junction(g(x), g(y))

    def label(self, net, x, y, ang=0):
        super().label(net, g(x), g(y), ang)
        if ang == 270:      # KiCad stores justify right for labels turned to 180 and 270 degrees: the text then runs downward from the anchor
            self.labels[-1].effects.justify = w.Justify(horizontally="right")

    def flag(self, x, y, k):
        super().flag(g(x), g(y), k)

    def put(self, ref):
        x, y, rot = PLACE[ref]
        x, y = g(x), g(y)
        PLACE[ref] = (x, y, rot)
        self.place(ref, x, y, rot, TEXT.get(ref, L.DEFAULT_TEXT))
        rot = PLACE[ref][2]
        if rot in (90, 270):
            for p in self.syms[-1].properties:
                if p.key in ("Reference", "Value"):
                    p.position.angle = (-rot) % 360
        if ref in DNP:                  # HW-016: spare footprints, not fitted and not in the BOM (DRC parity with the P1 footprint)
            self.syms[-1].dnp = True
            self.syms[-1].inBom = False
        sym = self.syms[-1]             # hidden BOM fields from the sourcing table (empty when the part has no recorded source)
        sym.properties.extend(w.prop(k, v, sym.position.X, sym.position.Y, 4 + n, True)
                              for n, (k, v) in enumerate(sourcing_fields(PARTS[ref][3], PARTS[ref][2]).items()))
        if ref.startswith("TP"):        # bare test pads: the footprint is excluded from the BOM, so is the symbol
            self.syms[-1].inBom = False
        if ref in HIDE_VALUE:
            for p in self.syms[-1].properties:
                if p.key == "Value":
                    p.effects.hide = True

    def run(self, net, *pts):
        """Wire through points (pins as (ref, pin) or coordinates); pin ends are bound to net."""
        pts = [self.at(p) if not isinstance(p[0], str) else self.pin(*p) for p in pts]
        self.wire(*pts)

    def ends(self, net, *items):
        """Draw a wire through items and bind every pin item to the net."""
        pts = []
        for it in items:
            if isinstance(it[0], str):
                self.bind(net, *it)
                pts.append(self.pin(*it))
            else:
                pts.append((round(it[0], 4), round(it[1], 4)))
        self.wire(*pts)
        return pts

    def pw(self, net, a, hide=False, rot=0, dy=None):
        """Power symbol with its pin at a (pin or point); binds the pin."""
        x, y = self.at(a)
        if isinstance(a[0], str):
            self.bind(net, *a)
        part = w.RAIL_SYMBOLS.get(net, w.DEFAULT_RAIL_SYMBOL)
        self.lib("power", part)
        ref = f"#PWR{self.n + 1:03d}"
        up = (rot == 180)
        off = (-3.81 if (part != "GND") != up else 3.81)
        self.syms.append(SchematicSymbol(
            libraryNickname="power", entryName=part, position=Position(x, y, rot), unit=1,
            inBom=False, onBoard=False, uuid=self.uid("pwr", net), mirror=None,
            properties=[w.prop("Reference", ref, x, y - 2.54, 0, hide=True),
                        w.prop("Value", net, x + 1.27, y + off, 1, hide, "left")],
            pins={"1": self.uid("pwrpin")},
            instances=[SymbolProjectInstance(w.PROJECT, [SymbolProjectPath(self.root, ref, 1)])]))

    def stub(self, net, a, dx, dy, ang):
        """Wire from a pin to a label dx, dy away."""
        x, y = self.at(a)
        self.bind(net, *a)
        e = (round(x + dx, 4), round(y + dy, 4))
        self.wire((x, y), e)
        self.label(net, *e, ang)
        return e

    def j(self, a):
        self.junction(*self.at(a))

    def nc(self, a):
        self.ncs.append(L.NoConnect(Position(*self.at(a)), self.uid("nc")))

    def rail(self, net, x, y):
        self.pw(net, (x, y))
        self.wire((x, y), (x + 10.16, y))
        self.flags += 1
        self.flag(x + 10.16, y, self.flags)

    def tp(self, ref, net, x, y, from_pt=None):
        """Test point whose pin is at (x, y); a wire from from_pt (if any) ends there."""
        px, py = self.at(("%s" % ref, "1")) if False else (None, None)
        if from_pt:
            self.wire(from_pt, (x, y))
        self.bind(net, ref, 1)

    def caption(self, msg, x, y, size=1.8):
        self.text(msg, x, y, size)


def _away(s, ref, pin, other):
    """Stub offset (dx, dy) that points from the other pin of a two-pin part through this pin."""
    (x1, y1), (x0, y0) = s.pin(ref, pin), s.pin(ref, other)
    dx, dy = x1 - x0, y1 - y0
    n = max(abs(dx), abs(dy)) or 1.0
    return round(5.08 * dx / n, 4), round(5.08 * dy / n, 4)


def build():
    saved = dict(L.BOX)
    L.BOX.update(BOXES)
    try:
        return _build()
    finally:
        L.BOX.clear()
        L.BOX.update(saved)


def _build():
    REV8 = MO.P1_PROFILE == "r58r8"
    UP = 14.0 if REV8 else 0.0     # r58r8: the right-hand blocks below U7 move up (white space)
    s = Full()
    for ref in PLACE:
        s.put(ref)
    sheet = SHEET[MO.P1_PROFILE]
    led_chain = LC.chain_order(MO.P1_PROFILE)
    for k, cell in enumerate(led_chain):
        row, col = divmod(k, sheet["per_row"])
        PLACE[cell.led] = (LED_X0 + col * LED_PITCH, sheet["rows"][row], 0)
        s.put(cell.led)
        PLACE[cell.cap] = (LED_X0 + col * LED_PITCH + 11.43 + 1.27, sheet["rows"][row] - 11.43, 0)
        s.put(cell.cap)
    # test points sit with their pin on the wire end: placed once the end is known
    P = s.pin

    # ------------------------------------------------------------ captions
    s.caption("USB-C input (HW-003)", 18, 12)
    if REV8:
        s.caption("CC detection: OUT1_N low = 1.5 A or more advertised; R1 and R28 in parallel pull it to VBUS_IC (plan 11 C1)", gx(38.1), 27.0)
    else:
        s.caption("CC detection and gate (ADR-0016): OUT1_N low = 1.5 A or more advertised", gx(38.1), 27.0)
        s.caption("Gate: step enable = select AND CC OK AND hold-off done; step 3 = both switches on (ADR-0023, ADR-0024)", gx(128.27), 20.0)
    if REV8:    # legibility (HW-019 Draft): HW-010 is Superseded, the caption sits above the labels of the supply nodes
        s.caption("Supply supervisor: HOLD_OK = supply valid (HW-021, ADR-0025)", gx(38.1), 105.5)
    else:
        s.caption("Hold-off after VBUS returns (HW-010: 200 to 600 ms)", gx(38.1), 111.76)
    s.caption("Current limit: TPS2553 with R_ILIM1 only, no gate (ADR-0030); pins per SLVS841G" if REV8 else "Current limit: TPS2553 (ADR-0010 option A); pins per SLVS841G", 262, 8)
    s.caption("3.3 V regulator (U8, TLV75733P)" if REV8 else "3.3 V regulator (part not chosen)", 305, 64 if REV8 else 78)
    s.caption("TUSB321: pins 3, 6, 7, 8, 9, 11 numbered; others named", gx(38.1), 99.0, 1.27)
    s.caption("U5: TPS3808G01DBVR, reset delay set by C1" if REV8 else "TPS3840DL40 is a candidate, not chosen", gx(38.1), 164.0, 1.27)
    s.caption("ESP32-C3-MINI-1 module (GPIO names, not pad numbers)" if REV8 else "ESP32-C3-MINI-1 module (box uses GPIO names, module pin numbers not drawn)", 15, 172)
    s.caption("Button (HW-007; GPIO5 is not a strapping pin)", 128, 172)
    if REV8:
        s.caption("GATE_OK_RB = HOLD_OK AND FAULT_N (ADR-0024)", 128, 211)
        s.caption("3.3 V gate, inputs accept 5 V", 128, 214.5, 1.27)
    else:
        s.caption("GATE_OK_RB = HOLD_OK AND FAULT_N (ADR-0018 option E, ADR-0024); 3.3 V gate, inputs accept 5 V", 128, 211)
    s.caption("OE tied to GND (symbol drawn pointing up)", 160.0, 249.5, 1.27 if REV8 else 1.0)   # r58r8: not below the 1.27 mm minimum of SQ-06
    if REV8:
        s.caption("LED data buffer, 5 V (HW-002)", 112, 250.5)
    else:
        s.caption("LED data: 5 V buffer (HW-002)", 128, 246)
    s.caption(f"{len(led_chain)} LEDs as a chain; the ring geometry is a PCB matter (HW-001)", 218 if REV8 else 200, 172)
    s.caption("Rails (sources are in this sheet):", 18, 20, 1.27)

    # ------------------------------------------------------------ rails with power flags
    if REV8:   # GND last: its value sits below it, the others above (legibility, HW-019 Draft)
        for k, net in enumerate(("VBUS_IC", "+5V", "+3V3", "VBUS", "GND")):
            s.rail(net, 20, 28 + 6.5 * k)
    else:
        for k, net in enumerate(("VBUS_IC", "+5V", "+3V3", "GND", "VBUS")):
            s.rail(net, 20, 28 + 7 * k)

    # ------------------------------------------------------------ USB-C
    for pin in ("A4", "B4", "A9", "B9"):
        s.bind("VBUS", "J1", pin)     # HW-017: connector side, R22 joins it to VBUS_IC
    vb = P("J1", "A4")
    s.wire(vb, (53.34, vb[1]))
    s.pw("VBUS", (48.26, vb[1]), True)
    s.junction(48.26, vb[1])
    s.bind("VBUS", "TVS1", 1)
    s.bind("GND", "TVS1", 2)
    s.pw("GND", ("TVS1", "2"), True)
    for pin in ("A1", "B1", "A12", "B12"):
        s.bind("GND", "J1", pin)
    s.pw("GND", P("J1", "A1"))
    s.pw("GND", ("J1", "SH"), True)
    s.nc(P("J1", "A8"))
    s.nc(P("J1", "B8"))
    s.caption("Shield to GND (network not drawn)" if REV8 else "Shield to GND (shield network not drawn)", 14, 116 if REV8 else 113, 1.27)
    # CC lines (owner decision 4 of 2026-11-22, P3, ADR-0024): bidirectional ESD diode on the connector side, 100 ohm in series
    # to the CC IC. The two lines are 2.54 mm apart: the series resistors are staggered, the diodes sit above and below.
    for jp, up, net, ic_net, rs, tv, rx, tdy, rot_tv, gnd_up in (
            ("A5", "CC1", "CC1", "CC1_IC", "R24", "TVS3", 74.93, -7.62, 90, True),
            ("B5", "CC2", "CC2", "CC2_IC", "R25", "TVS4", 85.09, 7.62, 90, False)):
        y = P("J1", jp)[1]
        PLACE[rs] = (rx, y, 90)
        s.put(rs)
        near, far = sorted(("1", "2"), key=lambda k: P(rs, k)[0])
        s.bind(net, rs, near)
        s.bind(ic_net, rs, far)
        s.wire(P("J1", jp), P(rs, near))
        s.bind(net, "J1", jp)
        s.wire(P(rs, far), P("U1", up))
        s.bind(ic_net, "U1", up)
        PLACE[tv] = (66.04, y + tdy, rot_tv)
        s.put(tv)
        top, bottom = sorted(("1", "2"), key=lambda k: P(tv, k)[1])
        wire_pin, gnd_pin = (bottom, top) if gnd_up else (top, bottom)
        s.bind(net, tv, wire_pin)
        s.bind("GND", tv, gnd_pin)
        s.wire(P(tv, wire_pin), (P(tv, wire_pin)[0], y))
        s.junction(P(tv, wire_pin)[0], y)
        s.pw("GND", (tv, gnd_pin), True, 180 if gnd_up else 0)
        s.label(net, 58.42, y)
        if REV8:    # up above CC1, down below CC2: clear of the pin names of U1 (legibility, HW-019 Draft)
            s.label(ic_net, P(rs, far)[0] + (2.3 if tdy < 0 else 1.55), y, 90 if tdy < 0 else 270)
        else:
            s.label(ic_net, P(rs, far)[0] + 1.27, y)
    # data lines: tie both receptacle pins, then to the ESD part
    for pins, net, up, tx in ((("A7", "B7"), "USB_DN_RAW", "1", 55.4), (("A6", "B6"), "USB_DP_RAW", "3", 50.32)):
        a, b = P("J1", pins[0]), P("J1", pins[1])
        s.bind(net, "J1", pins[0])
        s.bind(net, "J1", pins[1])
        ya, yb = a[1], b[1]
        s.wire(a, (50.32, ya), (50.32, yb))
        s.wire(b, (50.32, yb))
        s.junction(50.32, yb)
    u6 = {"1": ("USB_DN_RAW", "6"), "3": ("USB_DP_RAW", "4")}
    s.bind("USB_DN_RAW", "U6", 1)   # pins 1 and 6 (3 and 4) are one channel inside the part, two nets here
    s.bind("USB_DP_RAW", "U6", 3)
    ydn = P("J1", "B7")[1]
    ydp = P("J1", "B6")[1]
    dnx = 53.34 if REV8 else 55.4     # r58r8: the pin of the wider box U6 would sit on the 55.4 column
    s.wire((50.32, ydn), (dnx, ydn), (dnx, P("U6", "1")[1]), P("U6", "1"))
    s.wire((50.32, ydp), (50.32, P("U6", "3")[1]), P("U6", "3"))
    s.pw("VBUS", ("U6", "5"), True)
    s.pw("GND", ("U6", "2"), True)
    s.stub("USB_DN", ("U6", "6"), 6.6, 0, 0)
    s.stub("USB_DP", ("U6", "4"), 6.6, 0, 0)

    # ------------------------------------------------------------ CC IC, pull-ups, inverters
    s.stub("VDD_U1", ("U1", "VDD"), 0, -5.08, 90)   # supply through R_SU1 (surge protection)
    s.pw("GND", ("U1", "GND"))
    s.pw("GND", ("U1", "PORT"), True)
    for pin in ("3", "6", "9", "11"):  # CURRENT_MODE, VCONN_FAULT, ID, DIR: DFP/VCONN/orientation features, unused (UFP)
        s.nc(P("U1", pin))
    s.ends("VBUS_DET_N", ("R21", "2"), ("U1", "VBUS_DET"))
    s.pw("VBUS_IC", ("R21", "1"))
    o1 = P("U1", "7")
    s.ends("CC_OUT1_N", ("U1", "7"), ("U2", "2"))
    s.label("CC_OUT1_N", *P("U2", "2"), 180)
    s.pw("VBUS_IC", ("R1", "1"))
    s.bind("CC_OUT1_N", "R1", 2)
    s.j(("R1", "2"))
    s.pw("+3V3", ("U2", "5"))
    s.pw("GND", ("U2", "3"))
    s.nc(P("U2", "1"))
    y2 = P("U2", "4")
    s.ends("CC_OK_1A5", ("U2", "4"), (y2[0] + 5.08, y2[1]))
    s.bind("CC_OK_1A5", "U2", 4)
    s.label("CC_OK_1A5", y2[0] + 5.08, y2[1])
    # OUT2 is not used: no 3 A reading (owner decision 2026-11-07, OUT2 is not a clean 3 A signal); the pin is left open
    s.nc(P("U1", "8"))

    if not REV8:
        # ------------------------------------------------------------ gates and ILIM switches
        for g, rsel, ren, sw, rpd, cap, sel, en in (("U3", "R4", "R2", "U14", "R18", "C24", "SEL_STEP2_GPIO", "ILIM_STEP2_EN"),
                                                    ("U4", "R5", "R3", "U15", "R19", "C25", "SEL_STEP3_GPIO", "ILIM_STEP3_EN")):
            a, b, c, yo = P(g, 1), P(g, 3), P(g, 6), P(g, 4)
            okn = "CC_OK_1A5"   # ADR-0023: step 3 = both switches on, so no exclusivity term (U13 removed)
            s.wire(a, (a[0] - 7.62, a[1]))
            s.bind(okn, g, 1)
            s.label(okn, a[0] - 7.62, a[1], 180)
            s.wire(c, (c[0] - 7.62, c[1]))
            s.bind("HOLD_OK", g, 6)
            s.label("HOLD_OK", c[0] - 7.62, c[1], 180)
            bs = P(rsel, 1)
            s.wire(b, bs)
            s.bind(sel, g, 3)
            s.bind(sel, rsel, 1)
            s.label(sel, *bs, 180)
            s.pw("GND", (rsel, "2"), True)
            s.pw("+3V3", (g, "5"), True)
            s.pw("GND", (g, "2"), True)
            # owner decision 2026-11-05 (a): the gate output drives SEL of a TMUX1101 (high = on); R2/R3 (10k) and the
            # 100 kohm pull-down R18/R19 hang on the net, so an open gate output means switch off (step 1)
            s.bind(en, g, 4)
            s.bind(en, sw, 4)
            s.wire(yo, P(sw, 4))
            for r_ in (ren, rpd):
                s.bind(en, r_, 1)
                s.junction(*P(r_, 1))
                s.pw("GND", (r_, "2"), True)
            s.label(en, yo[0] + 2.54, yo[1])
            # switch supply with 0.1 uF; S and GND pins to ground
            vdd = P(sw, 5)
            ty = P(cap, 1)[1]
            vnet = f"VDD_{sw}"   # supply through R_SU14 / R_SU15 (surge protection)
            s.bind(vnet, sw, 5)
            s.bind(vnet, cap, 1)
            s.wire(vdd, (vdd[0], ty), P(cap, 1))
            s.junction(vdd[0], ty)
            s.label(vnet, vdd[0], ty, 90)
            s.pw("GND", (cap, "2"), True)
            s.bind("GND", sw, 3)
            s.bind("GND", sw, 2)
            s.pw("GND", (sw, "3"), True)
            s.wire(P(sw, 2), P(sw, 3))
        # step 2: switch - 56.2 k - ILIM; step 3: switch - 27.7 k - ILIM (plan 08 trim T1; was 301 ohm + 27.4 k)
        for sw, chain, tag in (("U14", ("R_ILIM2",), "ILIM_D_U14"), ("U15", ("R_ILIM3",), "ILIM_D_U15")):
            prev, prev_pin = P(sw, 1), (sw, 1)
            for k, rl in enumerate(chain):
                (lo_pin, lo), (hi_pin, hi) = sorted((("1", P(rl, 1)), ("2", P(rl, 2))), key=lambda e: e[1][0])
                net = tag if k == 0 else tag + "_MID"
                s.bind(net, *prev_pin)
                s.bind(net, rl, lo_pin)
                s.wire(prev, lo)
                prev, prev_pin = hi, (rl, hi_pin)
            s.bind("ILIM", *prev_pin)
            s.wire(prev, (BUSX_FULL, prev[1]))
        # ILIM bus: both switched resistor chains meet on a vertical bus that runs up to the TPS2553 ILIM pin
        y2, y3 = P("R_ILIM2", 1)[1], P("R_ILIM3", 1)[1]
        il = P("U7", "5")
        s.wire((BUSX_FULL, y3), (BUSX_FULL, il[1]), il)
        s.junction(BUSX_FULL, y2)
        s.bind("ILIM", "U7", 5)
        s.label("ILIM", BUSX_FULL, il[1] + 5.08 * 2, 90)
        s.bind("ILIM", "R_ILIM1", 1)
        s.wire(P("R_ILIM1", 1), (BUSX_FULL, il[1]))
        s.junction(BUSX_FULL, il[1])
        s.pw("GND", ("R_ILIM1", "2"), True, 180)
    else:
        # plan 13: no switches. R_ILIM1 alone sets the TPS2553 limit (step 1); its second pad goes to GND
        il = P("U7", "5")
        s.bind("ILIM", "U7", 5)
        s.bind("ILIM", "R_ILIM1", 1)
        s.wire(il, (BUSX_FULL, il[1]), P("R_ILIM1", 1))
        s.label("ILIM", BUSX_FULL, il[1] + 5.08 * 2, 90)
        s.wire((BUSX_FULL, il[1]), (BUSX_FULL, il[1] + 5.08 * 2))
        s.junction(BUSX_FULL, il[1])
        s.pw("GND", ("R_ILIM1", "2"), True, 180)

    # ------------------------------------------------------------ hold-off supervisor (ADR-0025 option B)
    s.stub("VDD_U1", ("U5", "6"), 0, -5.08, 90)   # VDD from the protected TUSB321 supply node (6 V pin, ADR-0021)
    s.pw("GND", ("U5", "2"))
    s.nc(P("U5", "3"))                            # MR: 90 kohm pull-up to VDD inside the part, left open
    rs = P("U5", "1")
    s.bind("HOLD_OK", "U5", 1)   # open drain, pull-up R6 to VDD_U1 (ADR-0024 structure, ADR-0025 supply node)
    s.wire(rs, (gx(101.6), rs[1]))
    s.bind("HOLD_OK", "R6", 2)
    s.junction(*P("R6", "2"))
    s.stub("VDD_U1", ("R6", "1"), 0, -5.08, 90)
    s.stub("VDD_U1", ("C33", "1"), 0, -5.08, 90)   # 100 nF at the supply pin of U5 (placement rule: close to U5)
    s.pw("GND", ("C33", "2"), True)
    s.label("HOLD_OK", gx(101.6), rs[1])
    ct = P("U5", "4")
    s.bind("SUP_CT", "U5", 4)
    s.bind("SUP_CT", "C1", 1)
    s.wire(ct, P("C1", 1))
    s.junction(*P("C1", 1))
    s.label("SUP_CT", gx(68.58), ct[1])
    s.pw("GND", ("C1", "2"), True)
    # SENSE divider: VBUS_IC - R26 (910 k) - SENSE - R27 (100 k) - GND; falling threshold 3.915 to 4.271 V, release up to 4.399 V
    s.pw("VBUS_IC", ("R26", "1"), True)
    s.ends("SUP_SENSE", ("R26", "2"), ("R27", "1"))
    s.stub("SUP_SENSE", ("R27", "1"), 2.54, 0, 0)
    s.j(("R27", "1"))
    s.pw("GND", ("R27", "2"), True)
    s.stub("SUP_SENSE", ("U5", "5"), -7.62, 0, 180)
    if REV8:    # 1 nF SENSE bypass (SBVS050N 7.3.1): wired to the divider node, a rotated net label would run up into U6
        s.bind("SUP_SENSE", "C34", 1)
        c34 = P("C34", "1")
        s.wire(c34, (P("R26", "2")[0], c34[1]))
        s.junction(P("R26", "2")[0], c34[1])
    else:
        s.stub("SUP_SENSE", ("C34", "1"), 0, -5.08, 90)   # 1 nF SENSE bypass (SBVS050N 7.3.1)
    s.pw("GND", ("C34", "2"), True)

    # ------------------------------------------------------------ TPS2553 and 5 V output
    uin, uen = P("U7", "1"), P("U7", "3")
    s.bind("VBUS_IC", "U7", 1)
    s.bind("VBUS_IC", "U7", 3)
    s.wire(uin, (uin[0], 20.32), (uen[0], 20.32), uen)
    mid = ((uin[0] + uen[0]) / 2, 20.32)
    s.pw("VBUS_IC", mid)
    s.junction(*mid)
    s.pw("GND", ("U7", "2"), True)
    s.bind("VBUS_IC", "C2", 1)
    s.pw("VBUS_IC", ("C2", "1"))
    s.pw("GND", ("C2", "2"), True)
    out = P("U7", "6")
    s.bind("+5V", "U7", 6)
    s.wire(out, (356.0, out[1]))
    s.pw("+5V", (356.0, out[1]))
    s.pw("+5V", ("C3", "1"), True)
    s.pw("GND", ("C3", "2"), True)
    fl = P("U7", "4")
    s.bind("FAULT_N", "U7", 4)   # open drain FAULT, own net again (ADR-0024); read through U10 on GPIO6
    s.wire(fl, (372.0, fl[1]))
    s.label("FAULT_N", 369.5 if REV8 else 372.0, fl[1])   # r58r8: between R8 and the test pad, so the pad does not sit on the text
    s.bind("FAULT_N", "R8", 2)
    s.junction(*P("R8", "2"))
    s.pw("+3V3", ("R8", "1"))
    s.wire((372.0, fl[1]), (379.62, fl[1]))     # test pad for FAULT_N (ADR-0018 condition 1, HW-006)
    PLACE["TP7"] = (379.62, fl[1], 0)
    s.put("TP7")
    s.bind("FAULT_N", "TP7", 1)

    # ------------------------------------------------------------ 3.3 V regulator
    rin = P("U8", "1")
    s.bind("+5V", "U8", "1")
    s.wire((312.0, rin[1]), rin)
    s.pw("+5V", (312.0, rin[1]))
    ren = P("U8", "3")                         # EN tied to IN (always on; TLV757P datasheet)
    s.bind("+5V", "U8", "3")
    s.wire(ren, (ren[0] - 3.81, ren[1]))
    s.wire((ren[0] - 3.81, ren[1]), (ren[0] - 3.81, rin[1]))
    s.junction(ren[0] - 3.81, rin[1])
    s.nc(P("U8", "4"))
    s.bind("+5V", "C5", 1)
    s.junction(*P("C5", 1))
    s.pw("GND", ("C5", "2"), True)
    rout = P("U8", "5")
    s.bind("+3V3", "U8", "5")
    s.wire(rout, (362.0, rout[1]))
    s.pw("+3V3", (362.0, rout[1]))
    s.bind("+3V3", "C6", 1)
    s.junction(*P("C6", 1))
    s.pw("GND", ("C6", "2"), True)
    s.pw("GND", ("U8", "2"))
    for k, (net, ref, y) in enumerate((("+5V", "TP1", 112.0 - UP), ("+3V3", "TP2", 122.0 - UP), ("GND", "TP3", 132.0 - UP))):
        x = 372.0
        if REV8:                # beside the current limit, in the empty area right of U7 (legibility, no white space)
            x, y = 402.0, 24.0 + 10.0 * k
        s.pw(net, (x, y), net != "GND" and False)
        s.wire((x, y), (x + 7.62, y))
        PLACE[ref] = (x + 7.62, y, 0)
        s.put(ref)
        s.bind(net, ref, 1)

    # ------------------------------------------------------------ MCU
    s.pw("+3V3", ("U9", "3V3"))
    s.pw("GND", ("U9", "GND"))
    for pin, net in (("GPIO3", "SEL_STEP2_GPIO"),
                     ("GPIO10", "SEL_STEP3_GPIO"), ("GPIO5", "BUTTON"),
                     ("GPIO6", "GATE_OK_RB"), ("GPIO7", "LED_DATA")):
        if REV8 and pin in ("GPIO3", "GPIO10"):      # the step selects are gone with the gate: the pins stay free (no-connect flags)
            s.nc(P("U9", pin))
            continue
        s.stub(net, ("U9", pin), 5.08, 0, 0)
    # GPIO0 reads CC_OK_1A5 through R23 (owner decision 2 of 2026-11-22, ADR-0024): a GPIO0 driven high cannot hold the gate open
    a = P("U9", "GPIO0")
    s.bind("CC_OK_RB", "U9", "GPIO0")
    PLACE["R23"] = (a[0] + 8.89, a[1], 90)
    s.put("R23")
    near, far = sorted(("1", "2"), key=lambda k: P("R23", k)[0])
    s.bind("CC_OK_RB", "R23", near)
    s.wire(a, P("R23", near))
    s.bind("CC_OK_1A5", "R23", far)
    e = (P("R23", far)[0] + 5.08, a[1])
    s.wire(P("R23", far), e)
    s.label("CC_OK_1A5", e[0], e[1])
    s.nc(P("U9", "GPIO4"))   # reserved for the orientation sensor (HW-011); FAULT_N is read through U10 on GPIO6
    s.nc(P("U9", "GPIO1"))   # was CC_OK_3A: OUT2 reading deleted (owner decision 2026-11-07)
    s.stub("USB_DN", ("U9", "GPIO18"), -5.08, 0, 180)
    s.stub("USB_DP", ("U9", "GPIO19"), -5.08, 0, 180)
    # test points on the left side
    a = P("U9", "GPIO9")
    s.bind("BOOT", "U9", "GPIO9")
    s.wire(a, (36.0, a[1]))
    PLACE["TP6"] = (36.0, a[1], 0)
    s.put("TP6")
    s.bind("BOOT", "TP6", 1)
    # gate-enable readbacks on GPIO20 / GPIO21 (HW-010 proposed amendment); 100k series resistor
    # because GPIO21 (U0TXD) is an output while the ROM prints boot messages;
    # 100k series with 10k pull-downs R2/R3 keeps an open gate output below the TMUX1101 SEL VIL max (and the old 2N7002 Vgs(th) min) (N1,
    # analysis-n1-n2-readback-backfeed.md); firmware must switch the internal pull-ups of GPIO20/21 off
    if not REV8:
        for pin, net, rb, ref in (("GPIO20", "ILIM_STEP2_EN", "STEP2_EN_RB", "R14"),
                                  ("GPIO21", "ILIM_STEP3_EN", "STEP3_EN_RB", "R15")):
            a = P("U9", pin)
            s.bind(rb, "U9", pin)
            PLACE[ref] = (44.0, a[1], 90)
            s.put(ref)
            near, far = sorted(("1", "2"), key=lambda k: -P(ref, k)[0])
            s.bind(rb, ref, near)
            s.wire(a, P(ref, near))
            s.bind(net, ref, far)
            e = (P(ref, far)[0] - 5.08, a[1])
            s.wire(P(ref, far), e)
            s.label(net, e[0], e[1], 180)
    else:
        for pin in ("GPIO20", "GPIO21"):     # the readbacks are gone with the gate (GPIO20, GPIO21 stay free)
            s.nc(P("U9", pin))
    # strapping pins GPIO2 and GPIO8 float by default (module datasheet Tables 4-1, 4-3): pull both
    # up (GPIO2 against glitches, GPIO8 = 1 for download boot; GPIO8 = 1 also leaves UART0 ROM
    # printing enabled while the eFuse default is unchanged)
    dy = P("R9", "2")[1] - PLACE["R9"][1]
    for pin, ref, rx in (("GPIO2", "R16", 30.0), ("GPIO8", "R17", 22.0 if REV8 else 30.0)):   # side by side: the pins are 2.54 mm apart, the resistors 7.6 mm tall
        a = P("U9", pin)
        s.bind("PULL_" + pin, "U9", pin)
        PLACE[ref] = (rx, a[1] - dy, 0)
        s.put(ref)
        s.bind("PULL_" + pin, ref, 2)
        s.wire(a, (rx, a[1]))
        s.junction(*P(ref, "2"))
        s.bind("+3V3", ref, 1)
        s.pw("+3V3", (ref, "1"))
    # reset: pull-up and capacitor, test point
    en = P("U9", "EN")
    s.bind("CHIP_EN", "U9", "EN")
    s.wire(en, (38.0, en[1]))
    PLACE["TP5"] = (38.0, en[1], 0)
    s.put("TP5")
    s.bind("CHIP_EN", "TP5", 1)
    s.bind("CHIP_EN", "R9", 2)
    s.junction(*P("R9", "2"))
    s.pw("+3V3", ("R9", "1"))
    s.bind("CHIP_EN", "C7", 1)
    s.junction(*P("C7", "1"))
    s.pw("GND", ("C7", "2"), True)

    # ------------------------------------------------------------ button
    bt = (124.0, 190.0)
    s.stub("BUTTON", ("R12", "1"), 0, 0, 0) if False else None
    s.bind("BUTTON", "R12", 1)
    s.wire((134.0, 190.0), P("R12", 1))
    s.label("BUTTON", 134.0, 190.0, 180)
    s.junction(148.0, 190.0)   # ADR-0023: no external pull-up; the firmware enables the GPIO5 internal pull-up (HW-007)
    s.bind("BUTTON", "TVS2", 2)
    s.bind("GND", "TVS2", 1)
    s.pw("GND", ("TVS2", "1"), True)
    s.bind("BTN_SW", "R12", 2)
    s.bind("BTN_SW", "SW1", 1)
    s.wire(P("R12", 2), P("SW1", 1))
    s.bind("GND", "SW1", 2)
    sw2 = P("SW1", 2)
    s.wire(sw2, (sw2[0] + 4.0, sw2[1]))
    s.pw("GND", (sw2[0] + 4.0, sw2[1]))

    # ------------------------------------------------------------ gate OK readback: AND of HOLD_OK and FAULT_N
    # ADR-0018 option E (restored by ADR-0024): one input pin on GPIO6 reports "hold-off done AND no load-switch fault"
    a1 = P("U10", 1)
    s.bind("FAULT_N", "U10", 1)
    s.wire(a1, (a1[0] - 6.0, a1[1]))
    s.label("FAULT_N", a1[0] - 6.0, a1[1], 180)
    a = P("U10", 2)
    s.bind("HOLD_OK", "U10", 2)
    s.wire(a, (a[0] - 6.0, a[1]))
    s.label("HOLD_OK", a[0] - 6.0, a[1], 180)
    y = P("U10", 4)
    s.bind("GATE_OK_RB", "U10", 4)
    s.wire(y, (y[0] + 6.0, y[1]))
    s.label("GATE_OK_RB", y[0] + 6.0, y[1])
    s.pw("+3V3", ("U10", "5"), True)
    s.pw("GND", ("U10", "3"), True)

    # ------------------------------------------------------------ supply-pin protection (HW-010 amendment)
    s.caption("Supply pins with 6 V maximum (TUSB321" + ("" if REV8 else ", TMUX1101") + "): series resistor, 100 nF, 5.1 V zener", 288, 126.5 - UP if REV8 else 132, 1.27)
    for rs, dz, vnet, cap in (("R_SU1", "DZ1", "VDD_U1", "C26"), ("R_SU14", "DZ14", "VDD_U14", None),
                              ("R_SU15", "DZ15", "VDD_U15", None)):
        if rs not in PARTS:          # r58r8: the supply pins of the two TMUX1101 are gone
            continue
        s.pw("VBUS_IC", (rs, "1"), True)
        away = _away(s, rs, "2", "1")
        s.stub(vnet, (rs, "2"), *away, 0)
        s.pw("GND", (dz, "2"), True)          # anode (D_Zener pin 2)
        e = s.stub(vnet, (dz, "1"), 0, -5.08, 90)   # cathode (D_Zener pin 1)
        s.flags += 1
        if REV8:    # the flag sits on the wire, 2.54 mm below the label: at the end it was drawn on the vertical label text
            s.junction(e[0], e[1] + 2.54)
            s.flag(e[0], e[1] + 2.54, s.flags)
        else:
            s.flag(e[0], e[1], s.flags)   # the resistor is passive: the node needs a power flag
        if cap:
            s.stub(vnet, (cap, "1"), 0, -5.08, 90)
            s.pw("GND", (cap, "2"), True)

    # ------------------------------------------------------------ HW-017 damping link (plan 08)
    if REV8:
        s.caption("HW-017: Kelvin shunt R22, VBUS to VBUS_IC; pads 3 and 4 sense (plan 11 C5)", 390, 76.0, 1.27)
        s.pw("VBUS", ("R22", "1"), False)
        s.pw("VBUS_IC", ("R22", "2"), False)     # arrow up, like pin 1: pointing down it put its value on the pin-4 row
        for pin, net, tp, dx in (("3", "VBUS_KS", "TP11", -16.0), ("4", "VBUS_IC_KS", "TP12", 16.0)):
            x, y = P("R22", pin)
            s.bind(net, "R22", pin)
            PLACE[tp] = (x + dx, y, 0)
            s.put(tp)
            s.wire((x, y), (x + dx, y))
            s.bind(net, tp, 1)
            s.label(net, x + (1.27 if dx > 0 else -1.27), y, 0 if dx > 0 else 180)
    else:
        s.caption("HW-017: 0 ohm link, VBUS (connector, TVS1, U6) to VBUS_IC", 380, 132, 1.27)
        s.pw("VBUS", ("R22", "1"), False)
        s.pw("VBUS_IC", ("R22", "2"), False, 180)

    # ------------------------------------------------------------ r58r8 additions (plan 11 C1, C3, C6)
    if REV8:
        s.caption("R28 (100 k) is the redundant CC pull-up of R1; C55, C56, C59 are 100 nF bypass capacitors", 15, 168, 1.27)
        # R28 beside R1: pin 1 on VBUS_IC, pin 2 on the CC_OUT1_N wire
        s.pw("VBUS_IC", ("R28", "1"))
        s.bind("CC_OUT1_N", "R28", 2)
        s.j(("R28", "2"))
        for cap, supply in (("C55", "U9 pad 3"), ("C56", "U2 pin 5"), ("C59", "U10 pin 5")):
            s.pw("+3V3", (cap, "1"), True)
            s.pw("GND", (cap, "2"), True)
        # test points: TP8 VBUS_IC, TP9 CC_OK_1A5 (plan 13: the ILIM point is dropped), TP10 a second GND
        for k, (net, tp) in enumerate((("VBUS_IC", "TP8"), ("GND", "TP10"))):
            x, y = (426.0, 24.0 + 10.0 * k) if REV8 else (400.0, 112.0 - UP + 10.0 * k)
            s.pw(net, (x, y), True)
            s.wire((x, y), (x + 7.62, y))
            PLACE[tp] = (x + 7.62, y, 0)
            s.put(tp)
            s.bind(net, tp, 1)
        x9, y9 = P("U2", "4")
        PLACE["TP9"] = (x9 + 5.08 + 14.0, y9, 0)   # the label CC_OK_1A5 is 11 mm long and sits on the wire
        s.put("TP9")
        s.wire((x9 + 5.08, y9), (x9 + 5.08 + 14.0, y9))
        s.bind("CC_OK_1A5", "TP9", 1)

    # ------------------------------------------------------------ LED data buffer
    a = P("U11", 2)
    s.bind("LED_DATA", "U11", 2)
    s.wire(a, (a[0] - 10.0, a[1]))
    s.label("LED_DATA", a[0] - 10.0, a[1], 180)
    pd = P("R11", 1)
    s.bind("LED_DATA", "R11", 1)
    s.junction(*pd)
    s.pw("GND", ("R11", "2"), True)
    PLACE["TP4"] = (pd[0], a[1] - 6.0, 0)
    s.put("TP4")
    s.bind("LED_DATA", "TP4", 1)
    s.wire(pd, PLACE["TP4"][:2])
    y = P("U11", 4)
    s.bind("LED_BUF", "U11", 4)
    s.wire(y, (y[0] + 6.0, y[1]))
    s.label("LED_BUF", y[0] + 6.0, y[1])
    s.pw("+5V", ("U11", "5"), True)
    s.pw("GND", ("U11", "3"), True)
    oe = P("U11", 1)
    s.bind("GND", "U11", 1)
    s.wire(oe, (oe[0], oe[1] - 4.0))
    s.pw("GND", (oe[0], oe[1] - 4.0), True, 180)

    # ------------------------------------------------------------ LED chain
    s.bind("LED_BUF", "R10", 1)
    r10l = P("R10", 1)
    s.wire((r10l[0] - 2.5, r10l[1]), r10l)
    s.label("LED_BUF", r10l[0] - 2.5, r10l[1], 180)
    s.bind("LED_N0", "R10", 2)
    s.bind("LED_N0", led_chain[0].led, LED_DIN)
    s.wire(P("R10", 2), P(led_chain[0].led, LED_DIN))
    per_row = sheet["per_row"]
    for k, cell in enumerate(led_chain):
        d, c = cell.led, cell.cap
        s.pw("+5V", (d, LED_VDD), True)
        s.pw("GND", (d, LED_VSS), True)
        s.pw("+5V", (c, "1"), True)
        s.pw("GND", (c, "2"), True)
        if (k + 1) % per_row and k + 1 < len(led_chain):
            nxt = led_chain[k + 1].led
            net = f"LED_N{k + 1}"
            s.bind(net, d, LED_DOUT)
            s.bind(net, nxt, LED_DIN)
            s.wire(P(d, LED_DOUT), P(nxt, LED_DIN))
    for k in range(per_row - 1, len(led_chain) - 1, per_row):         # row ends: the link to the next row is a label pair
        net = f"LED_ROW{(k + 1) // per_row + 1}"
        dout = P(led_chain[k].led, LED_DOUT)
        s.bind(net, led_chain[k].led, LED_DOUT)
        s.wire(dout, (dout[0] + 4.0, dout[1]))
        s.label(net, dout[0] + 4.0, dout[1])
        din = P(led_chain[k + 1].led, LED_DIN)
        s.bind(net, led_chain[k + 1].led, LED_DIN)
        s.wire(din, (din[0] - 4.0, din[1]))
        s.label(net, din[0] - 4.0, din[1], 180)
    s.nc(P(led_chain[-1].led, LED_DOUT))
    # bulk capacitor on 5 V
    s.pw("+5V", ("C4", "1"))
    s.pw("GND", ("C4", "2"))
    s.pw("+5V", ("C32", "1"))
    s.pw("GND", ("C32", "2"))

    sch = s.finish()
    sch.titleBlock = TitleBlock(
        title="busy-light full board (spike, exploratory)", date="2026-11-04", revision="spike",
        company="busy-light", comments={1: "Not a product schematic: ADR-0012 is Proposed",
                                        2: "Placeholders and unread pins are marked; see spike-full-board-schematic.md"})
    return sch, s.intent


def write(out_path, intent_path=None):
    sch, intent = build()
    sch.to_file(out_path)
    lib_tables.write_schematic_project(out_path)
    if intent_path:
        with open(intent_path, "w", encoding="utf-8") as f:
            json.dump({k: sorted(v) for k, v in sorted(intent.items())}, f, indent=0)


if __name__ == "__main__":
    write(sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else None)
