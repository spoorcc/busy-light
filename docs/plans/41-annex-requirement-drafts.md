# Plan 41, annex: requirement texts to approve

- **Status:** Approved (D145, revision 5). Record: `docs/journal/2027-01-01-owner-approval-plan-41.md`. Each text counts when its step puts it into `docs/requirements/`
- **Values:** in square brackets until a board shows that they work
- **Scope:** the values for the ESP32-C3 stay valid for the development kit

## Changes of present requirements

### Change of SYS-020 (Approved): load without the LEDs, and a short exception
- **Changed criterion (10):** "The non-LED load (processor, Wi-Fi radio, regulator) is assumed to be at most [453.6] mA on the ESP32-C3. On the ESP32-C6 it is at most [424.8] mA with the limited radio and [504.0] mA with the full radio (SW-045)."
- **Added criterion (11):** "When a source that advertised 1.5 A advertises less while the radio is in the full mode, the current can be above the new limit for a short time: at the earlier load for at most [100] ms, or for at most [600] ms at no more than [579] mA during an erase of an update; then, with dark LEDs, at no more than [547] mA. All of this ends at most [1.5] s after the fall."
- **Reason:** other currents of the module. The mode of the radio changes only with a restart (D144).

### Change of SW-005 (Approved): count during the start and an update
- **Added clause:** "The count goes on while the firmware holds the cap at DEFAULT for a start or an update. The cap is raised only after the hold."
- **Added criterion:** "When the count is complete at the end of the hold, the cap is raised within [50] ms. The [850] ms of criterion (1) count from the later of the two: the rising edge of GATE_OK_RB or the end of the hold."
- **Reason:** the mode of the radio needs the reading before the first scan.

### Change of SW-009 (Approved): pins
- **Lines of GATE_OK_RB on the ESP32-C6:** HOLD_OK is GPIO19 and FAULT_N is GPIO7.
- **Changed clause:** "On the ESP32-C6 it shall configure GPIO0, GPIO7 and GPIO19 as inputs only, GPIO0 without any pull, and never as outputs; and GPIO2, GPIO3, GPIO4, GPIO5, GPIO15, GPIO16, GPIO17, GPIO20, GPIO21, GPIO22 and GPIO23 as inputs with the internal pull-down. GPIO3 can lose its pull-down when the firmware reads the orientation sensor."
- **Changed criteria:** (5) and (7) name GPIO0, GPIO7 and GPIO19. (7) shows no UART activity on GPIO16. (8) names the eleven pins with pull-down.
- **Reason:** other pin functions of the module (plan 41, section 4.1).

### Change of SW-011 (Approved): budgets
- **Changed criterion (1), for the ESP32-C6:** "DEFAULT 75 200 uA; HIGH_LOCKED 346 000 uA; HIGH 846 000 uA. The budget is 0 at DEFAULT while the radio is in the full mode and the source does not advertise at least 1.5 A, and at each cap while a limit of the radio could not be set and the radio could not be stopped."
- **Reason:** other currents of the module, D138 and D140.

### Change of SW-036 (Approved): one more event
- **Added to the list of events:** "and a limit of the radio that could not be set".
- **Reason:** SW-045 (4).

### Change of HW-005 (Approved): name of the module
- **Changed clause:** "The ESP32-C6 module" in the place of "The ESP32-C3 module". All values stay.
- **Reason:** ADR-0053. The dimensions of both modules are equal.

### Change of HW-011 (Approved on the branch of pull request 30): cost and alternate
- **Changed value:** a part cost of at most EUR 1.00 at 10 units, in the place of EUR [0.5].
- **Changed criterion:** the alternate part is in `sourcing/alternates.yaml`, in the place of its own record in `sourcing/avl/`.
- **Reason:** D143. A record without a part on the board fails the sourcing check.

## New requirement

### Text A, to become SW-045: transmitter limit on a weak source
- **Statement:** The firmware shall operate the radio in the limited mode, unless a stable reading at the start of the firmware showed a source of at least 1.5 A.
- **Definitions:** Limited mode: without the 802.11b rates on the station and the access point, and with a transmit power of at most [18] dBm. Full mode: without these limits.
- **Rationale:** In the full mode the calculated load without the LEDs is 504 mA, above the 500 mA of a weak source. 18 dBm is the highest power for which the datasheet gives a current that fits (316 mA at 19 dBm, 295 mA at 18 dBm).
- **Parent:** SYS-020
- **Acceptance criteria:** (1) The mode is chosen before the first scan. Each of these gives the limited mode: 500 mA, a reading that is not stable within [1.5] s, no good supply, a lock or back-off of SW-007, an earlier restart by criterion (2) since the power-up. (2) When the source does not advertise at least 1.5 A for [1] s in the full mode, the device restarts within [1.5] s of the fall and starts in the limited mode. A shorter fall gives no restart. An erase at the start of the firmware moves these times to its end; the radio does not send then. (3) There is at most one such restart between two power-ups. (4) When a limit cannot be set, the radio stops and the firmware tries again after [30] s. At a start without an identity, it can first try three times, [1] s apart. When the radio cannot be stopped, the LED budget is 0. (5) On a board, the peak current of the module in the limited mode is at most [354] mA at 3.3 V (radio [316] mA and processor [38] mA).
- **Verification method:** Test. **Verified by:** TC-407. **Category:** Safety. **Regulatory:** none. **Priority:** Must
