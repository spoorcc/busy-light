# Plan 41, annex: requirement texts to approve

- **Status:** Draft. The owner approves these texts together with plan 41
- **Values:** in square brackets until a board shows that they work

## Changes of present requirements

### Change of SW-009 (Approved): pins
- **Changed clause:** "On the ESP32-C6 it shall configure GPIO0 and GPIO19 as inputs only, GPIO0 without any pull, and never as outputs; GPIO3 and GPIO7 as inputs; and GPIO2, GPIO4, GPIO5, GPIO15, GPIO20, GPIO21, GPIO22 and GPIO23 as inputs with the internal pull-down."
- **Changed criteria (7) and (8):** they name GPIO0 and GPIO19, the UART pins GPIO16 and GPIO17, and the eight unused pins.
- **Reason:** other pin functions of the module (plan 41, section 4.1). The text for the ESP32-C3 stays valid for the development kit.

### Change of SW-011 (Approved): budgets
- **Changed criterion (1):** for the ESP32-C6: DEFAULT 75 200 uA with the radio in LOW or off, and 0 uA else; HIGH_LOCKED 346 000 uA; HIGH 846 000 uA. The load without the LEDs is [424.8] mA with the radio in LOW and [504.0] mA else.
- **Reason:** other currents of the module, and D138 and D140.

### Change of HW-011 (Approved on the branch of pull request 30): cost
- **Changed value:** a part cost of at most EUR 1.00 at 10 units, in the place of EUR [0.5].
- **Reason:** D143.

## New requirement

### Text A, to become SW-045: transmitter limit on a weak source
- **Statement:** While the stable reading of the source does not show at least 1.5 A, the firmware shall operate the radio only without the 802.11b rates and with a transmit power of at most [18] dBm.
- **Rationale:** With these rates the calculated load without the LEDs is 504 mA, above the 500 mA of the source (ADR-0053, D138).
- **Parent:** SYS-020
- **Acceptance criteria:** (1) Without a stable reading, the radio starts in this mode. (2) After the source falls from 1.5 A to 500 mA, the transmit limit is in force within [200] ms and the 802.11b rates are off within [2] s. (3) Until then the LED budget is 0. (4) When a call to the radio fails, the radio stops or the device restarts. (5) On a board, the peak current of the radio in this mode is at most [316] mA at 3.3 V.
- **Verification method:** Test. **Verified by:** TC-407. **Category:** Safety. **Regulatory:** none. **Priority:** Must
