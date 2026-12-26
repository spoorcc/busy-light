# Evidence: tests of the poll of Jenkins on a PC (plan 38; SYS-006, SYS-007, SYS-010, SYS-030, SYS-031, SW-014, SW-028, SW-029)

- **Date:** 2026-12-26. **Author:** assistant. **Status:** Evidence of runs on a PC and in QEMU. Nothing ran on hardware or over Wi-Fi.
- **Basis:** plan 38 revision 3, ADR-0046, reviews RV-051 (design) and RV-052 (code, by two agents). No human reviewed the code. All results are from the code after RV-052, except where a row says something else.
- **Code:** `sw/app/src/poll/`, `sw/app/src/net/net_limit.c`, `sw/app/src/net/tls/`, `sw/app/src/cfg/cfg_service.c`, `sw/app/src/flow_thread.c`, `app_start.c`, and the simulation page.
- **Tests:** `sw/app/tests/connection/` (10 cases), `jenkins_body/` (8), `poll_http/` (14), `poll_plan/` (7), `poll_lookup/` (4), `poll_clock/` (1), `poll_cert/` (4), `poll_client/` (12), `poll_thread/` (16), `tls_lock/` (3), and the suites of the changed older code; `sw/app/sim_tests/test_poll.py` (48); `sw/app/sim_tests/real_jenkins.py`, by hand.

## What was run

Environment: Zephyr v4.5.0, host gcc, `native_sim/native/64`; OpenSSL 3.0.13 for the servers of the tests; Zephyr SDK 1.0.1 and Espressif QEMU for the ESP32-C3. The commands of `scripts/ci_sw.sh` and `scripts/ci_sim.sh` were run one by one, and the simulation tests in parts at the same time. Of the scripts, only `scripts/sim_target.sh` was run from start to end.

| Plan row | Step | Result as observed |
|---|---|---|
| - | All suites with gcov | 36 suites, 459 of 459 cases passed |
| - | Coverage of the files of `src/poll/` | 100 % of lines and branches for `connection.c`, `jenkins_body.c`, `poll_http.c`, `poll_plan.c`, `poll_lookup.c`, `poll_clock.c`, and for `net_limit.c`. `poll_cert.c` 100 % and 93 %, `poll_client.c` 97 % and 90 %, `poll_thread.c` 100 % and 94 % |
| - | All suites with ASan, LSan and UBSan | 36 suites, 459 of 459 cases passed, no report |
| - | Mutants of plan 38 | The 10 that are new or changed after RV-052: 10 of 10 killed on 2026-12-26 with `scripts/run_mutants.sh`. The others were killed on 2026-12-25 and 2026-12-26, before RV-052, and were not run again |
| M1 | Two areas of the store, with a cut at each write | Passed. Each area has the old or the new record, never a mixture |
| M2, M3, M4 | The rules, the body and the answer, with 10 000 changed inputs each | Passed |
| M5, M6, M6b to M6d | The plan of the polls, the time, the certificate, the limit of TCP, the refused addresses | Passed. The third failure comes at most 11 min after the first (SYS-006) |
| M7, M7a to M7d | The threads, the client with sockets that fail, the JSON of the page, the start | Passed. No byte of the login goes out after a change. The buffers are zero after each poll |
| M8 | Each result of Jenkins, on the LEDs | Passed. A change of the result was seen within 32 s, with an interval of 30 s. This was measured one time |
| M9 | Seven good combinations of certificate and cipher, and an IP address | All connect, also P-384, SHA-512, a chain of 5.4 KB and AES-256 only |
| M9 | Wrong authority, wrong name, expired, not yet valid, expired with a wrong name, a chain that is too long, no time | The expected reason each time. The server got no request, so it got no login |
| M10 | A redirect to another server, and `169.254.1.1` | No connection to the other server |
| M11 | Servers that are silent at each step, slow, or never stop, with messages of the push receiver at the same time | Each poll ended within 20 s, with 1 s of tolerance for the PC. Each message changed the light within 1 s |
| M12 | Three failures and a return, 5 times faster than real time | The last state stays after one failure. The source error comes after the third, and the next good poll clears it (SYS-010) |
| M12 | Three refused logins, 20 times faster, also with a change of the flow | Exactly three logins at the server, no "stale" between them, and no login in the 6 min after them |
| M13 | New start, removal, and a change or a removal during the time question, TCP, TLS, the answer and a late refusal | The connection stays after a new start. After a removal it is gone. No old result and no old login after a change |
| M14 | Search for the token in the log, the answers of the panel and the flash file | Found in the flash while the connection is stored, as expected. Not found after the removal and a new start, and never in the log or an answer |
| M15 | Two push connections and polls with RSA 4096 | All succeed. The highest use of the TLS heap was 48 280 of 72 000 bytes, measured on 2026-12-25, before RV-052 |
| M16 | The page, in a browser | Passed. The page was looked at in 1100, 390 and 320 px in step 5 |
| M17 | ESP32-C3 images, without Wi-Fi | They build. Static RAM of the poll: 20 349 of 20 480 bytes. The TLS library has its locks in both images with network code. The image of the device has no poll |
| M18 | Real Jenkins 2.580.3 | Passed, see below. The first run after RV-052 stopped on an error in the script of the trial, before any poll. The script was corrected and run again |
| - | The older simulation tests (`test_sim.py`, `test_push.py`) | 86 of 86 passed |

## M18: a real Jenkins

Jenkins 2.580.3 (`jenkins.war`, SHA-256 `39f69dbd41d78b050183684f81e2eb581bf032ed1c529e5d8fa8884b5fd062e2`) ran on the same PC, with HTTPS, an own certificate, a user and an API token.

| Case | Result as observed |
|---|---|
| A good, failed, unstable and stopped build, a job without a build, a build that runs | The right state and the right light for each |
| The start page | Refused when it is saved |
| A list of jobs, and the address of one build | `not_a_job` |
| A job that does not exist; no login; a wrong token; a wrong authority | `not_found` (404); `permission` (403); `login` (401); `authority` |
| The end of a build | On the light after 21.8 s, for a good and for a failed build, with an interval of 30 s |
| Jenkins stops | Source error after 90 s |
| The token in the log of Lumnal | Not found |

## What the runs showed

- **A login that gets no answer can count too.** After a refused login, Lumnal now waits at least 4 min after such a poll (RV-052 finding 9).
- **The poll fits in its RAM limit with 131 bytes left.** Together with the push receiver and Wi-Fi it does not fit with these sizes. That is a calculation (plan 38, result of step 6).

## What this does not show

- The ESP32-C3: the time of a handshake, the use of the stack, the radio and a real network.
- **Two TLS connections at the same moment.** In the simulation, code takes no time, so two threads never meet in the TLS library. `tls_lock` shows that the library takes its locks, not that everything works on a board. The Wi-Fi plan must show that.
- Folders, pipelines and single sign-on of Jenkins, a Jenkins behind a proxy, and other versions.
- Other REST servers (`src.poll`), and the web interface of the device.
- TLS warning alerts without end after the handshake.
- A protected time: SNTP has none, so a person on the network can give a wrong one (plan 38 section 4.4).
- Encryption of the stored login, a real power cut, and an attack on the TLS library.
- A person who follows the guide.
