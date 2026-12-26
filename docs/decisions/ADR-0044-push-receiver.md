# ADR-0044: Receiver for push events

- **Status:** Accepted (owner, Ben Spoor, 2026-12-25; recorded by the assistant, `docs/journal/2026-12-25-owner-approval-plans-36-37.md`). The number of workers is superseded by ADR-0047 (2026-12-26)
- **Date:** 2026-12-25
- **Deciders / reviewers:** Ben Spoor (owner)
- **Related:** SYS-003, SYS-004, SYS-005, SYS-034, SYS-040, SW-002, SW-026, ADR-0008, ADR-0041, RISK-010, RISK-018; plan 36

## Context and problem
ADR-0008 chose TLS 1.2 with a key of the device. It did not choose the program that receives the requests. Zephyr v4.5.0 has an HTTP server, and
the simulation panel uses it. The local network can have hostile users (assumption A3). So one bad sender must not stop the other senders.

## Trial of 2026-12-25
Throwaway code in a session scratchpad, not in the repository: `native_sim`, sockets of the PC, TLS 1.2, certificate made on the device, curl 8.5.0.

| Check | A. Zephyr HTTP server | B. Own receiver, two workers |
|---|---|---|
| Good request | 200 in 0.10 to 0.12 s | 200 in 0.06 to 0.07 s |
| Ten good requests at the same time | ten times 200 | ten times 200 |
| Another client stops in the TLS handshake | next request waits 9.8 s; 1.8 s with a handshake limit of 2 s | 1.8 s with the same limit |
| Another client sends half a request and stays connected | **409 for every other sender**, also after the inactivity time of 2 s | 200 |
| Two such clients | 409 | 200, after the time limit of 3 s ends them |
| Body of 3000 bytes, TLS buffer of 4 KiB | 200 (no limit in the trial code) | 413 |
| Random bytes in the TLS stream for 8 s | not run | 115 connections, still working |

One time, the complete simulation with option A stayed at 97 % processor load after slow senders and did not answer. It did not occur again in four
other runs, so the cause is not known.

The cause of the 409: a dynamic resource of the Zephyr server has one owner at a time, and the limit for inactive clients did not free it over TLS.

Two workers that both wait in `accept` on one socket failed in the trial (lost connections). They work when one worker at a time waits with `poll`.

## Decision criteria
| Criterion | Weight (1-5) | Source requirement |
|-----------|--------------|--------------------|
| One bad sender does not stop the others | 5 | SYS-005, RISK-018 |
| Fixed upper limit for time and memory | 4 | SW-002, SYS-026 |
| Little own code that reads hostile input | 4 | SW-003 |
| Also usable for the later web interface | 2 | SYS-014 |
| Effort | 2 | project |

## Alternatives considered

### A. HTTP server of Zephyr
Strongest case: maintained by others, serves files, and the web interface can use it later. Cons: the 409 above. An unknown person on the network can
block the status light with one connection. A correction needs a change in Zephyr that we must keep.

### B. Own receiver with two workers and the HTTP parser of Zephyr
Two threads. Each takes one connection, reads one request with a time limit for the complete connection, answers and closes. The library
`http_parser` in Zephyr reads the protocol, so our code reads only the token and the small body. Strongest case: the time and the memory of each
connection have a fixed limit. Cons: about 200 lines of own network code, and the web interface needs its own choice later.

### C. Zephyr server for all, corrected by us and offered upstream
Strongest case: one server for all later pages. Cons: we do not know how long the correction takes, and the pinned Zephyr needs a patch until then.

### D. Do nothing / defer
The buttons of the simulation stay the only input. Cons: the main function of the product stays untested.

## Comparison
Scores 0 (poor) to 5 (good); my judgement, supported by the trial for the first two rows.

| Criterion (weight) | A | B | C | D |
|--------------------|---|---|---|---|
| Bad sender (5) | 0 | 4 | 4 | 5 |
| Fixed limits (4) | 1 | 5 | 2 | 5 |
| Little own code (4) | 5 | 3 | 3 | 5 |
| Web interface later (2) | 5 | 1 | 5 | 0 |
| Effort (2) | 4 | 3 | 1 | 5 |
| **Sum (max 85)** | 42 | 60 | 52 | 75 |

D has a high sum because it has no input at all. It does not meet SYS-003, so it is not a candidate.

## Decision
Proposed: **B**. It is the only option in the trial where a slow sender did not stop the others.

## Consequences
- Positive: one connection takes at most 5 s (2 s handshake and 3 s request).
- **Negative / trade-offs accepted:** the TLS handshake runs one at a time, because Zephyr does it inside `accept`. N stopped clients in front of a request
  delay it by about N x 2 s, so a client that opens such connections all the time can block all events. The device does not prevent that; the stale
  indication (SYS-033) shows it after 5 min. The owner decides on this in plan 36, Q4.
- The web interface gets its own decision. If it uses the Zephyr server, two servers are in the image, and SYS-026 decides if that fits.
- Requirements created or changed: SW-002 (amendment), SW-026.

## Verification and revisit
TC-005, TC-102 and TC-381. Revisit when a Zephyr release frees a resource of an inactive TLS client, or when the web interface chooses its server.

## Critical review notes
Strongest objection: "Own network code in a security function is a well-known mistake." Answer: TLS and the HTTP grammar stay in the libraries. Own code
has the loop, the comparison of the token and a parser for three fixed body forms. The parser is pure C with fuzz tests (SW-003).
