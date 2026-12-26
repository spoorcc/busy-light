# ADR-0047: One own server worker for push, setup and the web interface

- **Status:** Accepted (owner, 2026-12-26, D123, with plan 39)
- **Date:** 2026-12-26
- **Deciders / reviewers:** Ben Spoor (owner). Review by agents: RV-053
- **Supersedes in part:** ADR-0044, the number of workers (two become one)
- **Related:** SYS-003, SYS-005, SYS-012, SYS-014, SYS-026, SYS-034, SW-002, SW-026, SW-032, ADR-0008, ADR-0044, D120; plan 39

## Context and problem
ADR-0044 gave the push receiver its own small server with two workers, because the HTTP server of Zephyr was blocked by one client with half a request.
Now the device also needs a setup page and a web interface with a login. A build with Wi-Fi, push and poll leaves 14 368 of 378 640 bytes of static RAM (plan 39 section 2).
With one worker and a smaller TLS heap it leaves 36 000, and 32 192 with WPA3, the password hash and larger network tables (`docs/verification/reports/wifi-size-and-browser-trial.md`). The owner chose one request at a time on 2026-12-26 (D120).

Not known: the memory use at run time, and the time of a TLS handshake on the ESP32-C3. No board is available.

## Decision criteria
| Criterion | Weight (1-5) | Source requirement |
|-----------|--------------|--------------------|
| Fits in the RAM beside Wi-Fi, push and poll | 5 | SYS-026 |
| A slow or hostile client has a hard time limit | 5 | SW-026 |
| A browser works well | 4 | SYS-014 |
| Little new code that reads untrusted input | 4 | SYS-005 |
| Push waits a short time only | 3 | SYS-003 |

## Alternatives considered

### A. One worker of our own for all paths
Strongest case: one TLS connection, one stack, one reader for untrusted input that already has tests and time limits. The same worker serves setup without TLS when there is no push.
Cons: we write routes, cookies and answers ourselves. A browser and a sender wait for each other, up to 5 s.

### B. Our worker for push, the HTTP server of Zephyr for the pages
Strongest case: push never waits for a browser; Zephyr has routes and static files. Cons: a second TLS connection (up to 16 KB of heap by the trials of plan 38) and a second thread; a second port, because both need 443; the server of Zephyr has the fault of ADR-0044.

### C. The HTTP server of Zephyr for everything
Strongest case: least code of our own; several connections in one thread. Cons: one client with half a request blocks all (trial of 2026-12-25). Its handshake blocks its thread. We would have to change code of Zephyr.

### D. Two workers of our own
Strongest case: as today; a browser and a sender at the same time. Cons: about 9 KB more for the worker and up to 14 KB more heap, so about 10 KB are left for all new parts together. That is less than their estimate of 12 to 16 KB.

## Comparison
Scores 0 to 5, judgement of the assistant.

| Criterion (weight) | A | B | C | D |
|--------------------|---|---|---|---|
| RAM (5) | 4 | 1 | 3 | 1 |
| Time limit (5) | 5 | 2 | 0 | 5 |
| Browser (4) | 3 | 4 | 4 | 4 |
| Little new input code (4) | 3 | 3 | 5 | 3 |
| Push waits (3) | 2 | 4 | 1 | 4 |
| **Sum (max 105)** | **75** | **55** | **54** | **70** |

## Decision
Option A. A connection of the web interface stays open for more requests, at most [300] ms between them and 5 s in total.
A trial with Chromium needed 2 handshakes in place of 12 with this. Setup uses HTTP on the setup network only (ADR-0008 item 5), with a socket that is bound to that interface, not only to its address.

## Consequences
- Positive: about 21 KB of RAM; one reader for all input; the same limits for all clients.
- **Negative, accepted with D120:** one client on the network can keep push and web away for as long as it sends new connections. The poll and the light go on. With two workers, two such clients did the same.
- SW-002, SW-026 and SYS-003 change. A push can wait up to 5 s for another client.
- Later features (update upload, SYS-029) need another limit than 5 s for a session with a login.

## Verification and revisit
- Plan 39: N4, P5 to P7. On a board: handshake time and lowest free heap.
- Revisit when: a board shows more than [40] KB free with all parts; a handshake takes more than [1] s; or users report lost messages.

## Critical review notes
Strongest objection: "D scores 70 against 75, and the scores are a judgement." Correct. The RAM row decides: with weight 3 in place of 5, D wins (68 against 67). The measured 14 KB with two workers is the hard reason, not the sum.
Second objection: "36 KB is a build result, not a run." Correct. If the heap of the Wi-Fi library must grow, A still has room and D has not.
