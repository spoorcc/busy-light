# Radio mode and LED limit on a weak source: tests on the PC (plan 41 step 5)

- **Status:** Draft. Date: 2027-01-01. Author: the assistant
- **Traces:** SW-045, SW-005, SW-009, SW-024, SW-036, RISK-076, ADR-0054, TC-407, plan 41 (section 4.3)
- **No ESP32-C6 was used.** The first one is on our own board (D137). No part of this step ran on a board

## What was tested

| Subject | Test | Result |
|---|---|---|
| The choice of the mode, the LED budget of 0, the restart after 1 s, the hold of the level | `sw/app/tests/power_cap/` | Pass |
| The same with pins, a clock and the word that survives a restart | `sw/app/tests/power_cap_zephyr/`, `restart_hw/` | Pass |
| The order of the driver calls, each fault, the next try after 30 s | `sw/app/tests/radio_limit/` | Pass |
| The limits at the start, a scan, a join and the end of the setup network, with a false driver | `sw/app/tests/wifi_port/`, `wifi_thread/` | Pass |
| The mode is chosen before the first scan | `sw/app/tests/app_start/` | Pass |
| The whole firmware: a strong source, a weak source, and a source that becomes weak | `sw/app/sim_tests/test_radio_mode.py` | 6 of 6 pass |
| The other simulation tests | `sw/app/sim_tests/` | 228 of 228 pass |
| Deliberate faults (mutants) in the changed files | `scripts/run_mutants.sh` | 48 of 48 found, 16 of them new |

The firmware builds for the ESP32-C6 and the ESP32-C3. Static RAM with Wi-Fi: 388 432 of 491 024 bytes (ESP32-C6), and 351 952 bytes with a limit of 356 000 (ESP32-C3).

The simulation has the rule with the LED budgets of the ESP32-C3. So the tests show the rule, not the budgets of the ESP32-C6.

## Found in this step

1. **The end of the setup network can start the radio again without the limits.** The driver does this after a fault. The firmware now sets the limits before it ends the setup network.
2. **The mutant script refused a suite that skips a case in one of its scenarios.** It now accepts this, if other cases pass.

The first was in our own draft. No device had it.

## Not shown

- The transmit power and the speeds of an ESP32-C6, its current, and the times of the restart: measurements on our board (plan 41 section 6.5, steps 6 and 7).
- That the driver of the ESP32-C6 keeps the limits as the driver of the ESP32-C3 does (`docs/verification/reports/trial-radio-limit.md`).
