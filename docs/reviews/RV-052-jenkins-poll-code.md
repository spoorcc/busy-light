# Review Record RV-052

- **Subject:** code of plan 38 (`sw/app/src/poll/`, `sw/app/src/net/net_limit.c`, `cfg_service.c`, `flow_thread.c`, `app_start.c`, the panel) and its tests, commit `6eea14b`
- **Type:** Code
- **Date:** 2026-12-26  **Reviewer(s):** two stateless reviewer agents, one for security and wrong servers, one for threads, limits and tests  **Independent?** yes for the findings; no for the resolutions. No human reviewed the code.

The reviewers read the code and the source of Zephyr v4.5.0 and Mbed TLS, and ran small programs of their own. The author did each check again in the source. For findings 2 to 6, 8 and 9 the new test failed before the change and passes after it.

## Findings

| # | Severity | Finding | Resolution | Status |
|---|----------|---------|------------|--------|
| 1 | High, on the device | Zephyr builds the TLS library without locks. The workers of the push receiver and the poll thread share its heap and its keys. A change of thread at a wrong moment breaks them. The simulation cannot show this, because code takes no time there | `sw/app/src/net/tls/`: the library uses the locks of Zephyr. Suite `tls_lock`, mutant `tls-no-lock`, and `scripts/sim_target.sh` looks for the locks in both target images | Changed |
| 2 | Medium | After a change of the time server, the time of the old server stayed in use for 24 h | Each saved connection asks for the time again. Mutant `poll-old-time-after-a-change` | Changed |
| 3 | Medium | The limit of 8 KiB did not count the lines behind the body, so a server could hold the poll until the time limit | All bytes that are not body count | Changed |
| 4 | Medium | The body of a 1xx answer became the body of the answer | Refused. Mutant `poll-interim-body` | Changed |
| 5 | Low | A good answer that also offers another protocol (`Upgrade`) gave an empty body | The offer is ignored | Changed |
| 6 | Low | After a slow lookup, the handshake could pass the 20 s of SW-028 | The handshake gets only the time that is left | Changed |
| 7 | Low | The firmware believes a time server that says "I have no time" (leap 3 or stratum 16) | Zephyr does not give these fields to the application. Recorded in plan 38 section 4.4. SNTP has no protection in any case | Open, known limit |
| 8 | Low | With nothing to poll, the thread looked 1000 times per second. It must look 5 times | It waits 200 ms. Mutant `poll-thread-never-rests` | Changed |
| 9 | Medium | After a refused login, a server that got the next login but gave no answer was asked again after 10 s. The server can count these logins | Such a poll waits at least 240 s too. Plan 38 section 4.5. Mutant `poll-lost-login-ignored` | Changed |
| 10 | Low | The error after the stop could arrive just after a removal | The check and the post are in one lock section. A test of the removal; the moment itself is not tested | Changed |
| 11 | Low | A flow with four Jenkins nodes can fill the queue of the flow engine at the stop | The predefined flows have one node. Recorded in plan 38 for the flows of the user (plan 31) | Open, for plan 31 |
| 12 | Info | A change in the microseconds between the last check and the send does not stop the login | Accepted. The login goes to the server that the user entered before | Accepted |
| 13 | Low | Nothing checked that the poll thread has a lower priority than the push workers | Check at build time | Changed |
| 14 | Medium | Tests that prove less than they say: the search for the token in the flash had no proof that it can find a token; no test of a certificate that is not yet valid, of one that is expired and has a wrong name, of a certificate with 1480 bytes, or of a change during the question for the time and during TCP | Tests added | Changed |

## Limits
- Not checked: the ESP32-C3 (time, stack, two TLS connections at the same time), the TCP code of Zephyr, the cryptography of Mbed TLS.
- TLS warning alerts without end after the handshake were not run. They use the same read function as the flood in the handshake, which was run.

## Outcome
Approved with actions, for the simulation only. This is the verdict of the author after the changes, not of a person. The Wi-Fi plan must run a poll and two push connections at the same time on a board, before finding 1 counts as verified there.
