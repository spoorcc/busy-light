# SPDX-License-Identifier: Apache-2.0
"""How each component of the board works, by circuit block (plan 28 amendment 1, TC-349).

Every reference of the netlist is in exactly one group. A text states only what the netlist, a requirement, an ADR,
an evidence claim or a report shows. The purpose column comes from the netlist, not from this file.
"""

from __future__ import annotations

from docs_circuits import Block


def _run(prefix: str, first: int, last: int) -> tuple[str, ...]:
    return tuple(f"{prefix}{n}" for n in range(first, last + 1))


BLOCKS: tuple[Block, ...] = (
    Block(
        "usb-input",
        (
            (
                ("J1",),
                "Brings in 5 V on VBUS, the two data lines, and the two CC lines. The source uses the CC lines to say how much current it offers.",
            ),
            (
                ("TVS1",),
                "Sits from VBUS to GND. In normal use it does nothing. A voltage spike makes it conduct to GND.",
            ),
            (
                ("U16",),
                "Four protection channels to GND for D+, D-, CC1 and CC2, next to the connector. The array has no VBUS pin.",
            ),
            (
                ("R22",),
                "All input current flows through it. Its small voltage drop is a measure of the current, on two separate sense pins.",
            ),
            (
                ("R24", "R25"),
                "In series with each CC line, between the protection array and U1. It limits the current into the U1 pin during a spike.",
            ),
            (
                ("U7",),
                "A switch from VBUS_IC to the +5 V rail. Above its current limit it holds the current down and pulls FAULT_N low. When the input is too high, it limits the voltage of the rail or switches off.",
            ),
            (
                ("R_ILIM1",),
                "Its resistance sets the current limit of U7. A larger value gives a lower limit.",
            ),
            (
                ("R30",),
                "Feeds the enable pin of U7 from VBUS_IC. It limits the current into that pin when the input voltage is too high.",
            ),
            (
                ("C61",),
                "Takes the fast part of a voltage spike, close to the input pin of U7.",
            ),
            (("C2",), "Holds VBUS_IC steady for U7 when the current changes quickly."),
            (("C3",), "Holds the +5 V rail steady at the output of U7."),
        ),
    ),
    Block(
        "supply-detection",
        (
            (
                ("U1",),
                "Reads the voltage on CC1 and CC2. Its own pull-down resistors tell the source that a device is attached. OUT1 goes low when the source offers 1.5 A or more.",
            ),
            (("R21",), "Lets U1 see that VBUS_IC is present, through its VBUS_DET pin."),
            (
                ("R1", "R28"),
                "Pull the signal up to 3.3 V, one on each side of R23. If a wire or a resistor is open, the processor pin still reads high. High means the default current.",
            ),
            (("R23",), "In series between the output of U1 and the processor pin."),
            (
                ("R_SU1",),
                "Feeds the supply pin of U1 from the +5 V rail. With C26 it filters short spikes. The current of U1 makes a small voltage drop in it.",
            ),
            (("C26",), "Holds the supply pin of U1 steady."),
            (
                ("U5",),
                "Watches VDD_U1, the supply of U1. It keeps HOLD_OK low while VDD_U1 is too low, and for a delay after that. Its own supply is the 3.3 V rail.",
            ),
            (("R26", "R27"), "A voltage divider. It scales VDD_U1 down to the sense input of U5."),
            (("C34",), "Filters short transients on the sense input of U5."),
            (("C1",), "U5 charges it to time the delay. A larger value gives a longer delay."),
            (("C33",), "Holds the supply pin of U5 steady."),
            (("R6",), "Pulls the open-drain output of U5 up to 3.3 V."),
            (
                ("R31", "R32"),
                "In series before the processor pins of HOLD_OK and FAULT_N. They limit the current if the firmware drives a pin by mistake.",
            ),
            (("R8",), "Pulls the open-drain fault output of U7 up to 3.3 V. Low means a fault."),
        ),
    ),
    Block(
        "power",
        (
            (
                ("U8",),
                "A linear regulator. It takes the +5 V rail and holds +3V3 for the module and the logic. The voltage difference becomes heat.",
            ),
            (("C5",), "Holds the input of U8 steady."),
            (
                ("C6",),
                "The output capacitor that U8 needs to stay stable, and a reserve for short current peaks.",
            ),
            (
                ("C4", "C32"),
                "Empty footprints on the +5 V rail of the prototype. A capacitor can be added after a bench measurement.",
            ),
        ),
    ),
    Block(
        "processor",
        (
            (
                ("U9",),
                "A module with the processor, the flash memory and the antenna. It joins Wi-Fi and runs the firmware. Its USB pins connect to the data lines.",
            ),
            (("C55",), "Supplies the short current peaks of the module, close to its 3.3 V pin."),
            (
                ("R9", "C7"),
                "R9 pulls the reset input high. C7 charges through R9, so reset is released a short time after power arrives.",
            ),
            (
                ("R16", "R17"),
                "These pins select how the chip starts. They float without a resistor, so the resistor sets them high.",
            ),
        ),
    ),
    Block(
        "button",
        (
            (
                ("SW1",),
                "Connects R12 to GND while the button is pressed. The processor pin then reads low. The pin needs the pull-up of the processor.",
            ),
            (
                ("R12",),
                "In series between the processor pin and the switch. It limits the current in a discharge.",
            ),
            (
                ("TVS2",),
                "Sits from the button line to GND and takes an electrostatic discharge from the button.",
            ),
        ),
    ),
    Block(
        "led-data",
        (
            (
                ("R11",),
                "Holds the data line low while the processor does not drive it, for example at reset.",
            ),
            (
                ("U11",),
                "A buffer on the +5 V rail with a low input threshold. It takes the 3.3 V signal and drives a 5 V signal.",
            ),
            (("C60",), "Holds the supply pin of U11 steady."),
            (
                ("R10",),
                "In series at the input of the first LED. It limits the current into the line and softens the signal edges.",
            ),
        ),
    ),
    Block(
        "led-ring",
        (
            (
                _run("D", 1, 36),
                "An RGB LED with its own driver. It takes its colour from the data stream and passes the rest to the next LED.",
            ),
            (
                _run("C", 8, 23) + _run("C", 35, 54),
                "One per LED, on the +5 V rail. It supplies the current steps when the LED switches.",
            ),
        ),
    ),
    Block(
        "test-and-assembly",
        (
            (
                ("TP1", "TP2", "TP3", "TP8", "TP10", "TP15", "TP16"),
                "A bare pad for a probe on a supply rail or on ground.",
            ),
            (
                ("TP4", "TP5", "TP6", "TP7", "TP9"),
                "A bare pad for a probe on a control or status signal.",
            ),
            (
                ("TP11", "TP12"),
                "A bare pad on a sense pin of R22. A meter across the two pads reads the voltage drop.",
            ),
            (
                ("TP13", "TP14"),
                "A bare pad on the serial port of the module, for the start-up log and debugging.",
            ),
        ),
    ),
)
