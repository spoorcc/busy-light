# 2026-12-25: plan 36 implemented in the PC simulation (assistant)

- The firmware receives messages over HTTPS in the PC simulation (SYS-003 to SYS-005, SYS-033, SYS-034, SYS-040, SW-026, SW-027, ADR-0044). It makes its key, certificate and token at the first start.
- The image for the ESP32-C3 does not have the receiver. A build check shows that the code compiles for it.
- The changes against the plan are in its section 9. Results: `docs/verification/reports/sw-push-unit-and-simulation-tests.md`.
- Compliance documents updated: findings F51 to F56 in `docs/regulatory/compliance-matrix.md`.
- Open: an independent review of the code; the poll of Jenkins (next plan); Wi-Fi.
