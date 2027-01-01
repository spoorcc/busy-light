# Owner decisions after step 0 of plan 41, 2027-01-01

The assistant reported the facts of step 0 (`docs/verification/reports/esp32-c6-facts.md`) and asked three things in one question. The owner answered: "yes to both, merge #91 and #92 once checks pass".

- **D147:** R11, the pull-down of LED_DATA, becomes 4.7 kohm on the board with the ESP32-C6. It was 10 kohm. The change is part of step 7.
- **D148:** The short overload stays as it is, when a charger gets weaker. It is recorded as a deviation from USB Type-C Release 2.5, which asks for at most 60 ms (DEV-016). The other option was to stop the radio at once.
- **Merge:** pull requests 91 (web server) and 92 (facts), when their checks pass.

## Still to be decided by the owner
- ADR-0054, the record of the rule for the radio mode. Step 5 waits for it.
- The points of `2027-01-01-owner-approval-plan-41.md` for steps 7 and 8 and for the order.
