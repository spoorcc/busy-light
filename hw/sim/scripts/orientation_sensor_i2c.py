#!/usr/bin/env python3
"""Plan 30 step 2 (HW-011, ADR-0040): electrical analysis of the orientation sensor I2C bus and INT1 line.

P1  rise time of the I2C lines with the 4.7 kohm pull-ups R30 and R31 (plan 30 section 4.4, 5.5).
P2  back-drive and power-off: which drivers can reach SDA, SCL and ORI_INT1 with +3V3 off, read from the
    generated netlist (the nets must have no driver outside the +3V3 domain); the bound of the current that
    a driven line could push into an unpowered +3V3 net.
P3  bus current: average pull-up current over the poll (plan 30 section 5.5), for the poll rate ceiling that
    G3 sets, and the continuous current with one line held low (finding F4; a fault condition).

Results are desk calculations with the datasheet values as claims in `hw/evidence/parts/lis2dw12.yaml`. The
claims are not all verified (HW-012), so every result is printed as "not released" until they are. Values
that come from outside the evidence files (the I2C specification limit, the diode drop, the transaction
length) are marked ASSUMPTION in the code and in the report.

Run: python3 -I hw/sim/scripts/orientation_sensor_i2c.py [--netlist PATH]
"""

from __future__ import annotations

import argparse
import re
from dataclasses import dataclass
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
DEFAULT_NETLIST = ROOT / "hw" / "kicad" / "tests" / "data" / "board-generated.net"

# --- values (ohm, V, F, Hz, A, s) -----------------------------------------------------------------------------
R_PULLUP = 4_700.0  # ohm, R30 and R31 (plan 4.4, layout_full.py)
V_IO = 3.3  # V, +3V3 on VDD_IO and on the pull-ups (TLV75733P output, plan 4.3)
CB_BOARD = 50e-12  # F, board budget of the bus capacitance (plan 5.5 P1)
K_RISE = 0.8473  # tr = K x R x C for the 30 % to 70 % rise (standard RC relation for the I2C pull-up)  ASSUMPTION
TR_LIMIT_FAST = 300e-9  # s, fast-mode rise time limit (I2C specification, 400 kHz)  ASSUMPTION (not in evidence)
F_SCL = 400_000.0  # Hz, fast mode (LIS2DW12 supports fast mode, claim LIS2DW12.i2c_fast)
BUDGET_I = 0.2e-3  # A, HW-011 average current budget (acceptance criteria)
V_DIODE = 0.6  # V, forward drop of the ESD clamp  ASSUMPTION (not in evidence)
I_GPIO3_DRIVE = 10e-3  # A, GPIO3 default drive strength (a note of ESP32-C3-MINI-1.drive_usb_pins, not a quoted claim)
N_LINES = 2  # SDA and SCL, both on pull-ups

# transaction for one 6-byte output read (OUT_X_L to OUT_Z_H), counted in SCL clocks:
# address write, register, address read and six data bytes = 9 bytes, 9 clocks each (8 bits + ACK),
# plus START, repeated START and STOP counted as one clock each  ASSUMPTION (the length of a read in this firmware
# is not yet written; G3 sets it)
BYTES_PER_POLL = 9
CLOCKS_PER_BYTE = 9
CLOCKS_CONDITIONS = 3

# the three nets of plan 30 section 4.1 and the pins they must reach
NETS = ("I2C_SDA", "I2C_SCL", "ORI_INT1")
SENSOR_ALLOWED = {"I2C_SDA": ("U17", "4"), "I2C_SCL": ("U17", "1"), "ORI_INT1": ("U17", "12")}
MCU_ALLOWED = {
    "I2C_SDA": ("U9", "18"),
    "I2C_SCL": ("U9", "13"),
    "ORI_INT1": ("U9", "6"),
}  # GPIO4, GPIO1, GPIO3
NON_SENSOR_ALLOWED = {
    "R30",
    "R31",
    "TP15",
    "TP16",
    "TP17",
}  # passive, pin 1 only (the pull-up and test points)
POWER_PINS = (
    ("U9", "3"),
    ("U17", "9"),
    ("U17", "10"),
    ("U17", "2"),
    ("R30", "2"),
    ("R31", "2"),
)  # on +3V3


@dataclass(frozen=True)
class Node:
    ref: str
    pin: str
    pintype: str


@dataclass(frozen=True)
class Result:
    name: str
    value: str
    passed: bool | None  # None when the item is information only
    note: str


# --- P1 rise time -------------------------------------------------------------------------------------------------
def rise_time(c_bus: float, r: float = R_PULLUP) -> float:
    """30 % to 70 % rise time of an open-drain line with the pull-up r and the bus capacitance c_bus (seconds)."""
    return K_RISE * r * c_bus


def max_bus_capacitance(r: float = R_PULLUP, t_limit: float = TR_LIMIT_FAST) -> float:
    """Largest bus capacitance for which the rise time stays at or below t_limit (farads)."""
    return t_limit / (K_RISE * r)


def p1_rise_time() -> list[Result]:
    tr_board = rise_time(CB_BOARD)
    c_max = max_bus_capacitance()
    margin = TR_LIMIT_FAST - tr_board
    return [
        Result(
            "P1 rise time at 50 pF",
            f"{tr_board * 1e9:.0f} ns",
            tr_board < TR_LIMIT_FAST,
            f"limit {TR_LIMIT_FAST * 1e9:.0f} ns; margin {margin * 1e9:.0f} ns",
        ),
        Result(
            "P1 largest bus capacitance",
            f"{c_max * 1e12:.1f} pF",
            None,
            "the pull-up value sets this; 50 pF is the board budget",
        ),
        Result(
            "P1 10 kohm (not used)",
            f"{rise_time(CB_BOARD, 10_000.0) * 1e9:.0f} ns at 50 pF",
            None,
            "the datasheet example value; it fails the limit at the board budget (plan 4.4)",
        ),
    ]


# --- P3 bus current -----------------------------------------------------------------------------------------------
def line_current_low() -> float:
    """Current through one pull-up with the line held low, bounded at V_IO across R (no sink drop)."""
    return V_IO / R_PULLUP


def transaction_time() -> float:
    clocks = BYTES_PER_POLL * CLOCKS_PER_BYTE + CLOCKS_CONDITIONS
    return clocks / F_SCL


def average_current(poll_hz: float, low_fraction: float = 1.0) -> float:
    """Average pull-up current of both lines over the poll. low_fraction 1.0 is the bound used for the budget:
    every clock of the transaction is taken as low on both lines (a line is low at most in a fraction of clocks)."""
    return N_LINES * line_current_low() * low_fraction * transaction_time() * poll_hz


def poll_ceiling(budget: float = BUDGET_I) -> float:
    """Highest poll rate (Hz) for which the bounded average current stays within the budget."""
    return budget / (N_LINES * line_current_low() * transaction_time())


def p3_bus_current() -> list[Result]:
    f_max = poll_ceiling()
    i_100 = average_current(100.0)
    return [
        Result(
            "P3 transaction time",
            f"{transaction_time() * 1e6:.0f} us",
            None,
            "one 6-byte read at 400 kHz (ASSUMPTION on the transaction, see the module note)",
        ),
        Result(
            "P3 poll ceiling for 0.2 mA (bound)",
            f"{f_max:.0f} Hz",
            None,
            "G3 sets the poll rate; this is the limit it must stay under",
        ),
        Result(
            "P3 average at 100 Hz poll (bound)",
            f"{i_100 * 1e6:.1f} uA",
            i_100 <= BUDGET_I,
            f"budget {BUDGET_I * 1e3:.1f} mA",
        ),
        Result(
            "P3 continuous, one line low (F4)",
            f"{line_current_low() * 1e3:.2f} mA",
            None,
            "a fault condition, not averaged over a poll; checked against the 3V3 current limit below",
        ),
    ]


# --- P2 back-drive and power-off (netlist) ------------------------------------------------------------------------
NET_BLOCK = re.compile(
    r"\(net\s*\n\s*\(code \"[^\"]*\"\)\s*\n\s*\(name \"([^\"]*)\"\)(.*?)\n\t\t\)", re.S
)
NODE = re.compile(
    r"\(node\s*\n\s*\(ref \"([^\"]*)\"\)\s*\n\s*\(pin \"([^\"]*)\"\)(?:\s*\n\s*\(pinfunction \"[^\"]*\"\))?"
    r"(?:\s*\n\s*\(pintype \"([^\"]*)\"\))?",
    re.S,
)


def load_nets(netlist: Path) -> dict[str, list[Node]]:
    """Net name (without a leading '/') -> nodes, from a KiCad netlist file."""
    text = netlist.read_text(encoding="utf-8")
    nets: dict[str, list[Node]] = {}
    for m in NET_BLOCK.finditer(text):
        name = m.group(1).lstrip("/")
        nodes = [Node(r, p, t or "") for r, p, t in NODE.findall(m.group(2))]
        nets.setdefault(name, []).extend(nodes)
    return nets


def p2_backdrive(nets: dict[str, list[Node]]) -> list[Result]:
    out: list[Result] = []
    # 1. every node on the three nets is an allowed pin of the plan
    stray: list[str] = []
    for net in NETS:
        if net not in nets:
            stray.append(f"{net} missing")
            continue
        for n in nets[net]:
            ok = (n.ref, n.pin) in (SENSOR_ALLOWED[net], MCU_ALLOWED[net]) or (
                n.ref in NON_SENSOR_ALLOWED and n.pin == "1"
            )
            if not ok:
                stray.append(f"{net}: {n.ref}.{n.pin} ({n.pintype})")
        for want in (SENSOR_ALLOWED[net], MCU_ALLOWED[net]):
            if not any((n.ref, n.pin) == want for n in nets[net]):
                stray.append(f"{net}: {want[0]}.{want[1]} missing")
    out.append(
        Result(
            "P2 nodes on SDA, SCL, INT1",
            "only the planned pins" if not stray else f"{len(stray)} finding(s)",
            not stray,
            "; ".join(stray) if stray else "no other pin reaches the three nets",
        )
    )

    # 2. all pins that can drive the nets are supplied from +3V3: the MCU pins from +3V3 (U9.3), the sensor
    #    pins from +3V3 (U17.9, U17.10); the pull-ups and test points are passive
    p3v3 = {(n.ref, n.pin) for n in nets.get("+3V3", [])}
    unpowered = [f"{r}.{p}" for r, p in POWER_PINS if (r, p) not in p3v3]
    out.append(
        Result(
            "P2 pins tied to +3V3",
            "all on +3V3" if not unpowered else "not on +3V3",
            not unpowered,
            ", ".join(unpowered) if unpowered else "U9.3, U17.9, U17.10, U17.2, R30.2, R31.2",
        )
    )

    # 3. sources on +3V3 itself: a second rail source would change the back-drive case
    sources = sorted(
        {
            (n.ref, n.pin, n.pintype)
            for n in nets.get("+3V3", [])
            if n.pintype in ("output", "power_out", "bidirectional")
        }
    )
    out.append(
        Result(
            "P2 drivers on +3V3",
            ", ".join(f"{r}.{p} ({t})" for r, p, t in sources) or "none",
            None,
            "the regulator output is the only rail source; the other pins are loads",
        )
    )

    # 4. bound: a driven line (MCU high at 3.3 V) pushing into the unpowered +3V3 net through R30 or R31 and
    #    the pin clamp. Only reachable if the MCU stays powered while +3V3 is at 0 V (not a state of the design);
    #    the test-point case is the same path (procedure in the report).
    i_back = (V_IO - V_DIODE) / R_PULLUP
    out.append(
        Result(
            "P2 back-drive, I2C line (bound)",
            f"{i_back * 1e3:.2f} mA per line",
            None,
            "the MCU is powered from the same +3V3, so this needs a partly powered rail; not simulated",
        )
    )
    # 5. INT1 has no series resistor: the GPIO3 output drives the sensor's INT1 clamp directly. The bound is the
    #    GPIO3 drive strength, 10 mA, which is only in a note of claim ESP32-C3-MINI-1.drive_usb_pins (no quote yet)
    out.append(
        Result(
            "P2 back-drive, ORI_INT1 (bound)",
            f"{I_GPIO3_DRIVE * 1e3:.0f} mA",
            None,
            "no series resistor on INT1; the GPIO3 drive strength is not yet a quoted claim (HW-012); "
            "a design decision if a partly powered rail is possible",
        )
    )
    return out


def p3_fault_budget(i_fault: float = line_current_low(), limit_ma: float = 70.0) -> list[Result]:
    """Fault current against the average 3V3 current limit (about 70 mA, regulator heat, not yet a requirement)."""
    share = i_fault * 1e3 / limit_ma
    return [
        Result(
            "P3 fault current vs 3V3 limit",
            f"{i_fault * 1e3:.2f} mA of {limit_ma:.0f} mA ({share * 100:.1f} %)",
            None,
            "the 70 mA figure is the bracket of analysis-regulator-heat, not a requirement yet",
        )
    ]


def run(netlist: Path) -> list[Result]:
    nets = load_nets(netlist)
    return p1_rise_time() + p2_backdrive(nets) + p3_bus_current() + p3_fault_budget()


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--netlist", type=Path, default=DEFAULT_NETLIST)
    args = ap.parse_args()
    results = run(args.netlist)
    width = max(len(r.name) for r in results)
    for r in results:
        verdict = {True: "PASS", False: "FAIL", None: "info"}[r.passed]
        print(f"{r.name:<{width}}  {r.value:<28} {verdict:<5} {r.note}")
    print("status: not released (HW-012: the claims behind these numbers are not all verified)")
    return 1 if any(r.passed is False for r in results) else 0


if __name__ == "__main__":
    raise SystemExit(main())
