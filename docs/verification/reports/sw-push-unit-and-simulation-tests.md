# Evidence: tests of the push receiver on a PC (plan 36; SYS-003 to SYS-005, SYS-033, SYS-034, SYS-040, SW-002, SW-026, SW-027)

- **Date:** 2026-12-25. **Author:** assistant. **Status:** Evidence of runs on a PC and in QEMU. Nothing ran on hardware or over Wi-Fi.
- **Basis:** plan 36 revision 3, ADR-0044, reviews RV-048 (design) and RV-050 (code, by an agent). All results are from the code after RV-050. No human reviewed the code.
- **Code:** `sw/app/src/net/`, `sw/app/src/flow_thread.c`, `app_start.c`, `main.c`, `sw/app/src/cfg/`, the simulation page, and `scripts/push_state.py`.
- **Tests:** `sw/app/tests/push_body/` (7 cases), `push_http/` (13), `identity/` (11), `push_limit/` (5), `push_server/` (8), `flow_thread/` (10), `cfg_store/` (47), `cfg_flash/` (3), `app_start/` (6, in two variants), `sw/app/sim_tests/test_push.py` (36), `scripts/tests/test_push_state.py` (34).

## What was run

Environment: Zephyr v4.5.0, host gcc, `native_sim/native/64`; Zephyr SDK 1.0.1 and Espressif QEMU for the ESP32-C3. The commands of `scripts/ci_sw.sh` and `scripts/ci_sim.sh` were run one by one, and the simulation tests in four parts at the same time. The scripts themselves were not run from start to end, except `scripts/sim_target.sh`.

| Plan row | Step | Result as observed |
|---|---|---|
| - | All suites with gcov | 361 of 361 cases passed |
| - | Coverage of `push_body.c`, `push_http.c`, `push_limit.c` and `cfg_store.c` | 100 % of lines and branches |
| - | Coverage of the other files | `identity.c` 99 % of lines, 91 % of branches; `push_server.c` 100 % and 86 %; `flow_thread.c` 98 % and 95 % |
| - | The changed suites with ASan, LSan and UBSan | 116 of 116 cases passed. The suites that RV-050 did not change ran before it |
| - | Mutants of plan 36 | 8 of 8 killed with `scripts/run_mutants.sh` |
| N1, N2, N13 | The body and the request, with 10 000 changed inputs each | Passed |
| N3, N3b | The identity: a power cut at each step, a damaged area, read errors, no random numbers | Passed. A read error does not make a new identity |
| N4, N11 | The identity in the simulation | The same after a new start with other random numbers. OpenSSL reads P-256, SHA-256 and the dates of ADR-0008, and it gives the same fingerprint. curl accepts the fingerprint and refuses another. The log has no token |
| N5 | 100 messages over TLS, light within 1 s (SYS-003: 95 or more) | Passed. HTTP without TLS changed nothing |
| N6 | The codes 200, 400, 401, 404, 405, 409, 413 and 429 | Passed. No LED changed for a code other than 200. 503 is tested in the suites only |
| N7 to N9 | Clients with half a request, in the handshake, and one that never reads | Each connection ended within 5 s, with 0.7 s of tolerance for the PC. The answer to the client that never reads fits in the buffers, so no send was blocked. A correct message arrived with one or two such clients |
| RV-050 | A client that sends TLS warning alerts without a pause | Failed before RV-050: the connection was still open after 15 s. Now it ends within the limit, and the next message arrives |
| N8 | 5 stopped clients at the same time | A correct message took 10.1 s. This has no limit in the requirements |
| N10 | 10 messages at the same time | Passed, and the frames went on. The simulation gives no time for code, so this is no evidence for the frame rate of SW-002 |
| N12 | Old states, five times faster than real time | A state that is repeated every 2 min stays. After 5 min without a message, the light shows that the state is old. The next message restores it |
| N13 | 500 random connections, 20 at a time | Passed |
| N13 | 10 002 wrong requests over TLS, by hand, on three simulations at the same time (SYS-005) | No crash, no report of the sanitizers and no LED change. 10 000 got an answer (400, 401, 404, 413 or 429). The time limit ended two, which gave a wrong length. Script: `sw/app/sim_tests/many_requests.py` |
| N14 | `push_state.py` against a small TLS server | 34 of 34 passed. A wrong fingerprint sends no token |
| N15 | ESP32-C3 image with the receiver on, without Wi-Fi | It builds. Static RAM of `src/net/`: 22 054 bytes of 28 672. The complete image has 213 264 bytes of data RAM, of which 60 000 for the TLS heap |
| N16 | The page | The copied command makes the ring green. The page was looked at in 1100, 390 and 320 px |
| N17 | The start with two slow erases | The watchdog was fed between the two areas and after them |
| - | ESP32-C3 image of today, in QEMU | Starts once, and starts the stored flow. The receiver is not in it |
| - | The older simulation tests | 50 of 50 passed |

## What the runs showed

- **Many connections at once delay a message.** The port has a queue of 4. When it is full, the TCP of the client tries again after 1 s, then after 2 s. The owner accepted this risk for the first version (D112).
- **The limits of the sockets are not enough.** A client that never stops needs its own limit (RV-050 finding 1). The simulation adds 20 µs for each read, because its clock stands still while code runs. This time is a guess.
- **A refused message takes up to 0.2 s of a worker**, because the receiver waits until the client has read the answer.

## What this does not show

- The radio, a real network, and the time of the TLS code on the ESP32-C3. The frame rate of SW-002 during a handshake is an entry condition of the Wi-Fi plan.
- A flood of data after the handshake, and any flood on the ESP32-C3.
- Real random numbers. The simulation uses a generator that repeats itself. The image for the device makes no identity until a plan gives it good random numbers (ADR-0008 item 2).
- Real power cuts during the first start.
- The replacement of the token by the user (SYS-004), and the web interface (SYS-034).
- A real Jenkins server.
- An attack on the TLS library or a test by a security laboratory.
