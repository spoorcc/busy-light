# ADR-0046: Storage of the login and the certificate of a server

- **Status:** Accepted (owner, 2026-12-25, D117, with plan 38)
- **Date:** 2026-12-25
- **Deciders / reviewers:** Ben Spoor (owner). Review by agents: RV-051
- **Related:** SYS-007, SYS-019, SYS-030, SYS-041, SW-014, SW-023, SW-024, SW-025, SW-029, ADR-0007, ADR-0042, ADR-0044, D114, D116; plan 38

## Context and problem
Lumnal must keep the address of a Jenkins job, a user name, an API token and the certificate of an authority (D114, D116). The settings store of
ADR-0042 keeps one image of at most 1936 bytes for all settings together. A certificate of an authority with an RSA key of 4096 bits had 1373 bytes in the
trial of plan 38; one with an EC key had 465. The firmware may erase flash only at the start (SW-024), and may write at most 64 bytes in one pass of the main loop.

Not known: the size of the certificates that users have. The limit of SYS-030 (4 certificates, 8 KiB) does not fit in any image of the present store.

## Decision criteria
| Criterion | Weight (1-5) | Source requirement |
|-----------|--------------|--------------------|
| Never an old token with a new address, also after a power cut | 5 | SW-014, SW-023 |
| No erase and no long write during operation | 5 | SW-024 |
| Room for later settings (Wi-Fi, web password) | 4 | SYS-019 |
| A wipe removes it completely | 4 | SYS-041, SW-025 |
| Little new code that touches flash | 3 | SYS-025 |
| RAM | 2 | SYS-026 |
| Several certificates later | 2 | SYS-030 |

## Alternatives considered

### A. In the present settings image
No new area and no new code. Strongest case: one image is one consistent state. Cons: an RSA certificate and the login use up to 1.9 of the 1.9 KB, so no Wi-Fi
password fits. Each choice of a flow then writes 2 KB, and the area is full after about 14 changes until the next start.

### B. A second area with the same store, one record for the complete connection
The code of `cfg_service` gets a second area of 32 KB. The complete connection is one record, so it changes as one. The rules for a power cut, a wipe and the
main loop stay the same and keep their tests. Cons: 4 KB more RAM; the service gets an area number in its interface; only one certificate of at most 1480 bytes; the area for flows becomes 96 KB.

### C. A file system or the settings library of Zephyr (NVS, ZMS, LittleFS)
Room for several certificates of any size. Strongest case: known code, and SYS-030 fits completely. Cons: ADR-0042 rejected these libraries, because they erase
during operation; the reason still holds.

### D. Do not store it; enter it after each start
No secret in the flash. Cons: Lumnal gets its power from USB, so each restart of the PC would ask for the token again. Against D114.

## Comparison
0 (poor) to 5 (good). Scores are the judgement of the assistant.

| Criterion (weight) | A | B | C | D |
|-----------|---|---|---|---|
| Old token never with a new address (5) | 5 | 5 | 3 | 5 |
| No erase or long write (5) | 5 | 5 | 0 | 5 |
| Room for later settings (4) | 0 | 5 | 5 | 5 |
| Complete wipe (4) | 5 | 4 | 2 | 5 |
| Little new flash code (3) | 5 | 4 | 2 | 5 |
| RAM (2) | 5 | 3 | 2 | 3 |
| Several certificates (2) | 0 | 1 | 5 | 0 |
| **Weighted sum (max 125)** | 95 | 106 | 63 | 111 |

D has the highest sum, but it does not do what the owner decided (D114).

## Decision
Proposed: **B**. It keeps the tested rules of the store, and the settings image keeps its room.

## Consequences
- Positive: address, login and certificate change together. A power cut gives the old or the new connection.
- **Negative:** one certificate of at most 1480 bytes DER. An authority with a larger certificate is refused with a message.
- **Negative:** the token is readable for a person who reads the flash chip, until flash encryption is on (ADR-0007, RISK-013).
- **Negative:** after "remove", a new connection needs a new start first, because only the start erases.
- **Negative:** after a change, the old record stays in the flash until the store needs its sector.
- **Negative:** a factory reset must wipe two areas and the identity. SYS-041 asks for one result after a power cut, so its plan must define the order.
- The area for flows becomes 96 KB. The limit of plan 30 is 40 KB, so more than half stays free.
- Requirements created or changed: SW-029; amendment of SYS-030.

## Verification and revisit
Tests of plan 38 (power cut at each step, both areas at the same time). Revisit when a user needs a larger certificate, more than one certificate, or built-in public certificates.

## Critical review notes
Strongest objection: SYS-030 asks for 4 certificates, and this layout gives one. Answer: a larger image needs more RAM and longer saves for a need that nobody has yet. The record has a version number, so a later layout can replace it.
