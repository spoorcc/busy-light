# Review Record RV-051

- **Subject:** `docs/plans/38-jenkins-poll.md` revision 1 and ADR-0046, with the requirement drafts of 2026-12-25
- **Type:** Design
- **Date:** 2026-12-25  **Reviewer(s):** three stateless reviewer agents (comprehension and readiness; security and failure modes; integration and testability)  **Independent?** yes for the findings; no for the resolutions. No human reviewed the plan.

The reviewers read documents and sources. They built and ran nothing. All three said: not ready. The author then made trials with Zephyr and with Jenkins 2.580.3 (plan 38, section 2).

## Findings
Findings that several reviewers gave are in one row.

| # | Severity | Finding | Resolution | Status |
|---|----------|---------|------------|--------|
| 1 | High | A new certificate with the old token sends the token to another server | The token is also necessary for a new certificate; SW-029, M2, mutant | Changed |
| 2 | High | A removed token can stay in the flash for ever | "Remove" is a wipe. After a change, the old record can stay: said in the plan and RISK-070 | Changed, rest accepted (assistant; owner decides) |
| 3 | High | The light shows the old job after a change, up to 3 h after a removal; a running poll can post it | A ticket for each result; the source becomes `unknown` | Changed |
| 4 | High | Wrong logins repeat for ever | Stop after three; amendment of SYS-006 | Changed (owner, Q1) |
| 5 | High | A job without a build gives 404 and shows as an error | Other request. Confirmed with a real Jenkins (J3) | Changed |
| 6 | High | SHA-384, SHA-512 and P-384 are off, so many company certificates fail | On; tried (T10) | Changed |
| 7 | High | A normal chain may not fit in 4096 bytes | 6144 bytes; a chain of 5.4 KB fits (T6) | Changed |
| 8 | High | No limit and no own reason for TCP: one call does TCP and TLS | A wrapper below TLS; tried (T12) | Changed |
| 9 | High | Conflicts with the approved texts of SYS-006 and SW-014 | Amendments for the owner | Open (owner) |
| 10 | Medium | The sum of the limits is 17 s without the lookup of the time server | One limit of 20 s for the complete poll | Changed |
| 11 | Medium | Endless wrong time answers hold the thread; one wrong time blocks for 24 h | `net_limit`; a new question after `cert_date` | Changed |
| 12 | Medium | "Stale" can show between refused logins | 240 s | Changed |
| 13 | Medium | The panel cannot carry the record, and it cannot say why it refuses | Formats, sizes and error codes in 4.6 | Changed |
| 14 | Medium | Owner of the data and of the TLS credential not said | "Threads" in 5.2 | Changed |
| 15 | Medium | States of the storage are not complete on the page | 4.6 | Changed |
| 16 | Medium | SW-024 and SW-025 speak of one area | Amendments | Open (owner) |
| 17 | Medium | Three areas at the start and the watchdog | 4.9, M7b | Changed |
| 18 | Medium | "Own address" cannot be tested in the simulation | M6d as a unit test | Changed |
| 19 | Medium | Redirect without a remedy; 128 characters too short | Own reason; 240 characters | Changed |
| 20 | Medium | Signatures, files and tests are not complete | 5.1, 5.2 and 6 | Changed |
| 21 | Low | `LMN1` in a certificate; quotes in the JSON; intervals other than 30 s only in unit tests | Error code; characters not permitted; said in the evidence of TC-006 | Changed |

## Readiness check of revision 2
A fourth, fresh reviewer read revision 2 and the sources. Answer: NO-GO, "all are text fixes; the architecture holds".

| # | Severity | Finding | Resolution (revision 3) | Status |
|---|----------|---------|-------------------------|--------|
| 22 | High | One ticket for a new flow and a new connection: a refused login could be lost from the count | Only the connection has a generation. A new flow does not make a result old | Changed |
| 23 | High | Full area: "used" and "refused" were both in the text | Refused, nothing changes | Changed |
| 24 | High | A connection without a login could not be saved | User and token empty: no login | Changed, also in SW-029 |
| 25 | High | After the stop, a new flow cleared the source error (SYS-010) | The thread puts the sources in error at once | Changed |
| 26 | Medium | Zephyr keeps a pointer to the certificate | Add at the start and delete at the end of each poll | Changed |
| 27 | Medium | `sntp_query` has no loop | Own loop with three questions | Changed |
| 28 | Medium | No tests for `poll_client`, `poll_thread`, `sim_state` | M7a, M7c, M7d | Changed |
| 29 | Low | No build check for the loopback option | M17 | Changed |

## Verdict
Revision 3 resolves the findings of the readiness check. No reviewer read revision 3 again: the author checked it. The independent review of the code must compare the code with 4.5 and 5.2.
