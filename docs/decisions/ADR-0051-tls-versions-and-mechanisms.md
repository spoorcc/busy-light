# ADR-0051: TLS versions and mechanisms

- **Status:** Accepted (owner, 2026-12-31, D128)
- **Date:** 2026-12-31
- **Deciders / reviewers:** Ben Spoor (owner)
- **Related:** SW-038, SYS-034, SW-002, SW-028, RISK-010, RISK-072, ADR-0008 (its TLS version changes)

## Context and problem
ADR-0008 chose TLS 1.2. The device now uses TLS 1.2 with AES-128, without Extended Master Secret. SW-038 asks for the recommended mechanisms of the ECCG list first. In that list TLS 1.3 with `TLS_AES_256_GCM_SHA384` is recommended. TLS 1.2 is admissible until 2031, and only with Extended Master Secret.

## Decision criteria
| Criterion | Weight (1-5) | Source requirement |
|-----------|--------------|--------------------|
| Recommended mechanisms first | 5 | SW-038 |
| Works with the servers and tools of users | 4 | SYS-034, SW-038 |
| Fits in RAM | 5 | SW-002 |
| Polls work under load | 3 | SW-028 |

## Alternatives considered

### A. TLS 1.3 first, TLS 1.2 with Extended Master Secret second
Strongest case: the best mechanism for each peer, with no action of the user. Cons: 66 KB more flash and two versions to test. Processor time for each record is higher.

### B. TLS 1.2 with Extended Master Secret only
Strongest case: almost no change, and the least processor time. Cons: never a recommended version, and the list ends TLS 1.2 in 2031.

### C. TLS 1.3 only
Strongest case: one version, and no weak path. Cons: a server with only TLS 1.2 does not work, but SW-038 permits it.

## Comparison
Scores 0 to 5, judgement of the assistant. Measured data: `docs/verification/reports/tls13-board-trial.md`.

| Criterion (weight) | A | B | C |
|--------------------|---|---|---|
| Recommended first (5) | 5 | 0 | 5 |
| Works with servers and tools (4) | 5 | 5 | 2 |
| Fits in RAM (5) | 4 | 4 | 4 |
| Polls under load (3) | 3 | 4 | 3 |
| **Sum (max 85)** | **74** | **52** | **62** |

C was not built. Its score for RAM is an estimate.

## Decision
Option A.
- Order: `TLS_AES_256_GCM_SHA384`, then ECDHE with AES-256-GCM, then ECDHE with AES-128-GCM.
- The TLS library can offer Extended Master Secret but cannot require it. The firmware checks it itself, at the step that makes the keys (`mbedtls_ssl_derive_keys`, with the wrap option of the linker). This is before the login goes out.
- The callback for each certificate refuses RSA keys below 3000 bits, or below 2048 bits with the permission of the user.
- The permission is a field of the stored Jenkins connection. A connection from an older firmware has it off.

## Consequences
- Positive: a new connection for a message is faster in the trial, 540 ms and not 651 ms.
- Negative: a client in the network that asks without a pause can stop the polls. With TLS 1.2 it did not in the same test. AES in hardware can decrease this; it needs its own decision.
- Negative: with TLS 1.3 the library cannot ask the server for small records. A server that sends more than 6 KB in one record is refused.
- The key exchange, the signatures and the certificate hashes stay admissible (P-256, ECDSA, SHA-256). The library has none of the recommended hybrid groups.
- A Jenkins server with an RSA key of 2048 bits stops after the update, until the user gives the permission. The user documentation and the reason on the page must say so.

## Found during the work
- TLS 1.3 has only AES-256. The library takes the first suite of the client, and many browsers put AES-128 first. A peer that has TLS 1.3 without AES-256 is refused.
- TLS 1.3 needs `CONFIG_MBEDTLS_X509_RSASSA_PSS_SUPPORT` for each server with an RSA key. The trial had only elliptic curves, so it did not show this.
- A large error page of a server can be one record that is too long. The reason is then "answer not understood" and not, for example, "job not found". A refused login with a large page also does not count for the limit of 3 logins.
- `tls_policy.c` uses a private header of the library. An update of the library can stop the build there.

## Verification and revisit
- TC-400.
- Revisit when: the TLS library has ML-KEM, the list changes, or TLS 1.2 ends in 2031.

## Critical review notes
Strongest objection: "RSA with 2048 bits is still common, so the default stops many users for a small risk." The owner chose the strict default with a permission for each connection. The message on the page must name the cause and the action, or users will see only a failure.
