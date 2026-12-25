# Review Record RV-048

- **Subject:** `docs/plans/36-push-over-the-network.md` revision 1 and ADR-0044, with the requirement drafts of 2026-12-25
- **Type:** Design
- **Date:** 2026-12-25  **Reviewer(s):** three stateless reviewer agents (comprehension; failure modes and security; integration and testability)  **Independent?** yes for the findings; no for the resolutions. No human reviewed the plan.

The reviewers read the documents, the firmware and the source of Zephyr v4.5.0. They built and ran nothing.

## Findings
Findings that two reviewers gave are in one row.

| # | Severity | Finding | Resolution | Status |
|---|----------|---------|------------|--------|
| 1 | High | N stopped handshakes delay a request by N x 2 s, so one client can block all events. The plan said 2 s | Text of the plan, ADR-0044 and RISK-068 corrected; test with 5 clients; question Q4 for the owner | Open (owner) |
| 2 | High | A heartbeat after a lost `failure` keeps a wrong green state alive | The sender repeats its state and tries again; tests in N12 | Changed |
| 3 | High | No time limit for the answer and the close | One deadline of 3 s for all steps after the handshake | Changed |
| 4 | High | The random source of the simulation repeats itself, so the test of the stored identity passes with a broken store | Different seeds, and the reverse test (N4) | Changed |
| 5 | High | Nothing stops a device image that makes a weak key | `CONFIG_LUMNAL_IDENTITY_ENTROPY`, off on the device | Changed |
| 6 | High | The frame test in the simulation cannot prove SW-002 | Said so; TC-102 stays open until a board runs it | Changed |
| 7 | High | `cfg_store` does not write a save; the writer was missing | `cfg_store_put`, with tests N3b | Changed |
| 8 | High | No unit test for `flow_thread_push` | N3a | Changed |
| 9 | High | RAM: 75 KB were free in the spike, and the plan gave no budget | Budget, a limit in the build check, and a fallback. The measurement needs a board | Open (Wi-Fi plan) |
| 10 | High | The key is made on the main stack (2048 bytes on the ESP32-C3) | It runs on the stack of a worker | Changed |
| 11 | High | `push_http` is not pure C for the CI step | The check runs after `west update` | Changed |
| 12 | Medium | One wait of 100 ms for each failed handshake; a race between the workers | Only errors of resources wait | Changed |
| 13 | Medium | Limits on numbers and names were not visible to the owner | Any number of decimals is accepted; the other limits are in the amendment of SYS-040. Backslash escapes stay refused, as in the flow files | Changed |
| 14 | Medium | Copies of the key stay in RAM | All copies are erased; N3 checks it | Changed |
| 15 | Medium | A damaged area changes the identity | Accepted: visible after 5 min as stale. Two copies rejected as too much for a rare fault | Accepted (assistant) |
| 16 | Medium | With time 30 times faster, the TLS limits are too short | 5 times faster | Changed |
| 17 | Medium | The order of the answers was different in the table and in the text, and in SYS-004 | Rows in the real order; amendment of SYS-004 | Changed |
| 18 | Medium | No build path for the fuzz tests and no night run | The way of `tests/flow_parse`; the long run once by hand | Changed |
| 19 | Medium | Three mutants could not run | A suite for each one; one becomes a review point | Changed |
| 20 | Medium | Restart, backlog and start order were not specified | In 4.4 and 4.6 | Changed |
| 21 | Medium | A push during a change of flow can get lost with a 200 | 503 also while a change waits | Changed |
| 22 | Medium | Files missing in the list | Added | Changed |
| 23 | Low | The token was in the command line of the example | Variable or file | Changed |
| 24 | Low | Open points of the comprehension reader (body of the answer, `LMN1`, window of the rate, level limit, fingerprint in the log) | Text added | Changed |

## Readiness check of revision 2
A fourth stateless reviewer gave **NO-GO** with 12 text gaps. The assistant checked them against the code and changed the plan (revision 3).

| # | Severity | Gap | Resolution | Status |
|---|----------|-----|------------|--------|
| 25 | High | No defined way for the result of `identity_load` to reach `main`; no owner of the stack | Signatures in 5.2 | Changed |
| 26 | High | `identity_wipe` cannot be built with `cfg_store_put` | Moved to the plan for the reset; nothing calls it here | Changed |
| 27 | High | Finding 21 was not closed: `run()` clears `wanted` before `loading` is set | `take_wanted()` in one lock section; review point | Changed |
| 28 | Medium | Tests of the identity could not inject their faults | Entropy driver of the suite | Changed |
| 29 | Medium | The pin was ambiguous | DER `SubjectPublicKeyInfo`, as curl | Changed |
| 30 | Medium | The Kconfig list was not complete | Full list in 5.3 | Changed |
| 31 | Medium | 503 cannot be tested over the socket | N2 and N3a cover it | Changed |
| 32 | Medium | No tests for the panel, `app_start` and most of the script | N14, N16, N17 | Changed |
| 33 | Medium | The RAM limit had no method | Symbols of `src/net/` in the map file | Changed |
| 34 | Medium | `push_http` and `push_gate` were not defined | Structures and lock in 5.2 | Changed |
| 35 | Medium | Documents missing in the list | Added | Changed |
| 36 | Low | A push during an LED test shows nothing | Stated and tested (N16) | Changed |

## Outcome
Approved with actions, for the owner's decision. The reviewer expected GO after these corrections; no reviewer has read revision 3. No human has approved anything.
