# Evidence: tests of Wi-Fi, setup and the web interface on a PC (plan 39)

- **Date:** 2026-12-26. **Author:** assistant. **Status:** Evidence of runs on a PC and in QEMU. Nothing ran on hardware or over Wi-Fi. This report grows with each step of plan 39.
- **Basis:** plan 39 revision 4, ADR-0047, SW-002, SW-026, SW-032.
- **Environment:** Zephyr v4.5.0, host gcc, `native_sim/native/64`; Zephyr SDK 1.0.1 and Espressif QEMU for the ESP32-C3. The commands of `scripts/ci_sw.sh` and `scripts/ci_sim.sh` were run one by one, not the scripts as a whole. The simulation tests ran in four parts at the same time.
- **Review:** no agent and no person has reviewed the code of this plan. Step 8 of the plan has a review by agents.

## Step 1: one connection at a time

Code: `sw/app/src/net/http_request.[ch]`, `push_http.[ch]`, `net_server.[ch]`, `net_limit.[ch]`.

| Plan row | Step | Result as observed |
|---|---|---|
| - | All suites with gcov | 470 of 470 cases passed |
| - | Coverage of `http_request.c`, `push_http.c` and `net_limit.c` | 100 % of lines and branches |
| - | Coverage of `net_server.c` | 100 % of lines, 87 % of branches (89 of 102; the log macros of Zephyr count here) |
| - | The changed suites, `identity` and `poll_client` with ASan, LSan and UBSan | 81 of 81 cases passed |
| - | Mutants of this step, and `net-limit-ignored` | 6 of 6 killed |
| N4 | Requests cut in pieces of 1 and 7 bytes, two and three requests in one packet, each header two times or too long, the exact limits, 20 000 changed requests | Passed. The cut never changed the answer |
| N1 | All tests of push and poll in the simulation, with a TLS heap of 60 000 bytes | 84 of 84 passed |
| SW-026 | A client with half a request, then a correct message | The message got 200 after the limit of 3 s, within 5 s |
| SW-026 | A silent client after the handshake, then a correct message | The silent client lost its connection after 1 s, and the message got 200 |
| - | Image for the ESP32-C3 with push and poll, without Wi-Fi | Builds. Static RAM of `src/net/`: 13 694 bytes. The limit in `scripts/sim_target.sh` went from 28 672 to 16 384 |
| - | Image for the ESP32-C3 in QEMU | Booted once and ran for 20 s without a reset |

The tests of the time limits use the clock of the simulation or allow 0.7 s for the PC. The time of a TLS handshake on the ESP32-C3 is not known (plan 39, A2).
