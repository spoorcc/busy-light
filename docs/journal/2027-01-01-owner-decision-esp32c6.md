# Owner decision on the ESP32-C6, 2027-01-01

- **D137:** the owner decided to switch to the ESP32-C6, and not to order a development kit. Text in the working session: "I won't order C6 devkit, but I do want to switch".
- **What the question named:** a switch on condition that a development kit passes the tests, and a decision record for approval. The owner took the switch and refused the kit.
- **What the owner did not know then:** with the present settings, the C6 leaves nothing for the LEDs on a source of 500 mA. The assistant calculated this afterwards (ADR-0053).
- **Not approved by this:** the text of ADR-0053, a change of a requirement, a plan, or a board order.

## D138: ADR-0053 accepted, with a rule for the Wi-Fi speeds

- The owner first asked about a second USB port for power. The assistant advised against it: two cables, more parts, and the present port already takes more current from a stronger source.
- The assistant then asked to accept ADR-0053 with one USB-C port and the conditions, and to merge the pull request when its checks pass.
- **Answer of the owner:** "Ok, only if delivered current power is 500mA only use higher wifi speeds. On 1.5A it can still be used".
- **What this means:** ADR-0053 is accepted. The 802.11b rates are off on a source of 500 mA only.
- **Not approved by this:** new values of the budget, a change of a requirement, a plan, or a board order.
