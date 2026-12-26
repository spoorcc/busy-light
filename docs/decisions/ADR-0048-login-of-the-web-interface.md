# ADR-0048: Login of the web interface

- **Status:** Accepted (owner, 2026-12-26, D123, with plan 39)
- **Date:** 2026-12-26
- **Deciders / reviewers:** Ben Spoor (owner). Review by agents: RV-053
- **Related:** SYS-016, SYS-034, SYS-039, SW-018, SW-031, ADR-0006, ADR-0008, ADR-0039; plan 39

## Context and problem
SYS-016 needs a password for the web interface, SYS-039 a salted hash, a limit on attempts and a mark for each browser, and SW-018 a session with a CSRF token.
The requirements do not say which hash, how long a session lives, or how the browser proves it. The chip has one core at 160 MHz and little RAM.

Not known: the time of the hash on the ESP32-C3.

## Decision criteria
| Criterion | Weight (1-5) | Source requirement |
|-----------|--------------|--------------------|
| Another web site cannot act for the user | 5 | SW-018 |
| Fits in the 5 s of a connection and in the RAM | 5 | SW-026, SYS-026 |
| Guessing over the network is slow | 4 | SYS-039 |
| Guessing from a copy of the flash is slow | 3 | SYS-039 |
| The user can end the session | 3 | SW-018 |
| Small code from known parts | 3 | SYS-025 |

## Alternatives considered

### A. Session cookie, PBKDF2-HMAC-SHA-256
Strongest case: the PSA library in the firmware has PBKDF2; it needs almost no RAM; the browser keeps a random value, not the password; logout works. Cons: a graphics card guesses PBKDF2 fast; we write the session code.

### B. HTTP Basic, PBKDF2
Strongest case: almost no code, and no cookie. Cons: the browser sends the password with each request and calculates nothing itself, so the device needs the slow hash for each request or a cache. No logout. Another site can use the stored login, so CSRF needs extra work.

### C. Session cookie, a hash that needs memory (scrypt, Argon2)
Strongest case: best against graphics cards. Cons: useful settings need megabytes; the chip has 0.4 MB. With 16 KB the advantage is small, and PSA in Zephyr v4.5.0 has neither (option list of the build).

### D. Client certificate
Strongest case: no password to guess. Cons: a normal user cannot install it (NEED-016).

## Comparison
Scores 0 to 5, judgement of the assistant.

| Criterion (weight) | A | B | C | D |
|--------------------|---|---|---|---|
| Other web site (5) | 5 | 1 | 5 | 2 |
| Time and RAM (5) | 4 | 2 | 1 | 4 |
| Guess over the network (4) | 5 | 4 | 5 | 5 |
| Guess from the flash (3) | 2 | 2 | 3 | 5 |
| End the session (3) | 5 | 0 | 5 | 1 |
| Small code (3) | 3 | 5 | 1 | 2 |
| **Sum (max 115)** | **95** | **52** | **77** | **74** |

## Decision
Option A with the values of plan 39 section 4.6: [10 000] rounds, stored beside the hash, so a later firmware can use more. A board sets the final number: the largest one that takes at most [0.8] s, because a change of the password needs two hashes in one connection.

## Consequences
- Positive: known parts, 0.5 KB of RAM, logout, no password in the browser.
- **Negative:** who reads the flash can test about 60 times more passwords in the same time than with the 600 000 rounds that OWASP advises for servers *(verify the figure before release)*. The same person also reads the Wi-Fi password, which must be stored in clear. Flash encryption (ADR-0007) solves both.
- A restart ends all sessions.

## Verification and revisit
- Plan 39: N5 to N7, P5, P6, P10. On a board: the time of the hash.
- Revisit when: flash encryption is on, a chip with more RAM is chosen, or a harmonised standard asks for another method.

## Critical review notes
Strongest objection: "A mark for each browser is unusual and is more code." It is an approved requirement (SYS-039, 2026-12-24): without it, anyone on the network can lock out the owner.
Second objection: "10 000 rounds is a weak value." Yes. The network path is protected by the limit of five attempts per minute, not by the hash.
