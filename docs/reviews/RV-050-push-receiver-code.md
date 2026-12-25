# Review Record RV-050

- **Subject:** code of plan 36 (`sw/app/src/net/`, `flow_thread.c`, `app_start.c`, `main.c`, `scripts/push_state.py`) and its test report, commit `b70a4de`
- **Type:** Code
- **Date:** 2026-12-25  **Reviewer(s):** one stateless reviewer agent  **Independent?** yes for the findings; no for the resolutions. No human reviewed the code.

The reviewer read the code and the source of Zephyr v4.5.0 and Mbed TLS, and ran the simulation for finding 1. The author did each check again in the source.

## Findings

| # | Severity | Finding | Resolution | Status |
|---|----------|---------|------------|--------|
| 1 | High | A client that sends TLS warning alerts without a pause holds a worker for ever, without a token. Mbed TLS reads them in its own loop, and Zephyr does not look at the time there. This is against SW-026 | `push_limit.c` checks the time at each read below TLS. Test `test_a_client_that_floods_the_handshake` failed before the change and passes after it; suite `push_limit`; mutant `push-limit-ignored` | Changed |
| 2 | Medium | `push_state.py` wrote other letters than ASCII as backslash escapes, which the receiver refuses | UTF-8, with a test that failed before | Changed |
| 3 | Low | `rate_ok` read the time before the lock, so a worker with an older time could open the window again: more than 10 messages in 1 s | The time is read in the lock, with a test | Changed |
| 4 | Low | The same in the count of refusals: one log line too many | The same change. No test | Changed |
| 5 | Low | `drain` left bytes of the client on the stack, possibly a token | The bytes are erased. No test | Changed |
| 6 | Medium | The report said that each connection ended within 5 s. The tests allow 5.7 s, and the test of a client that never reads does not block the send | Report corrected | Changed |
| 7 | Low | The script of the 10 002 requests was not in the repository. Its messages were not too long and did not change the body | `sw/app/sim_tests/many_requests.py` with both kinds; run again | Changed |

Review points of plan 36 without a test, all three correct in the code: the compare of the token reads all 32 characters; `take_wanted` clears the
flag and sets `loading` in one lock section; `main` starts the receiver only after a good identity.

## Limits
- In the simulation the clock stands still while code runs. In the run of the reviewer the page stopped too. That part is an effect of the simulation. The missing limit is not.
- Not checked: the ESP32-C3 (time, stack, heap), the TCP code of Zephyr, the cryptography of Mbed TLS.
- A flood after the handshake was not run. It uses the same read function.

## Verdict
The findings are resolved. The code can stay in the simulation. The Wi-Fi plan must run the flood test on a board.
