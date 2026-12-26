# ADR-0049: Place of the setup passphrase, and how a reset removes secrets

- **Status:** Accepted (owner, 2026-12-26, D123, with plan 39)
- **Date:** 2026-12-26
- **Deciders / reviewers:** Ben Spoor (owner). Review by agents: RV-053
- **Supersedes in part:** ADR-0006, items 1, 4, 7 and 10
- **Related:** SYS-012, SYS-013, SYS-017, SYS-041, SW-025, SW-033, ADR-0039, ADR-0042; plan 39

## Context and problem
The label of a unit has the setup passphrase. It must stay the same through each reset (ADR-0006 item 4), which asks for a flash area of its own.
Each area takes 32 KB. The free flash is kept for the flows of the user (plan 31).
A reset must remove all other secrets. The settings store keeps the image before the last one, so a normal save leaves an old password or private key in the flash. A review of plan 39 found this.

## Decision criteria
| Criterion | Weight (1-5) | Source requirement |
|-----------|--------------|--------------------|
| No old secret in the flash after a reset | 5 | SYS-041, SW-025 |
| The label stays correct after a power cut or a damaged area | 5 | SW-033 |
| Flash stays for flows | 3 | SYS-056 |
| Little new code | 3 | SYS-025 |

## Alternatives considered

### A. Two copies, in the areas of the identity and the settings, and a "purge" of an area
Strongest case: damage of one area does not lose the label; no new area; the same purge serves both resets. Cons: a new operation in the store, with its own tests for power cuts.

### B. An area of its own
Strongest case: ADR-0006 as accepted; the reset wipes the other areas with code that exists. Cons: 32 KB of the 96 KB for flows; one copy only; "setup again" still needs a purge, because it keeps some settings.

### C. One copy with the identity
Strongest case: least data. Cons: damage of that area makes a new passphrase, and the label is wrong without a warning.

## Comparison
Scores 0 to 5, judgement of the assistant.

| Criterion (weight) | A | B | C |
|--------------------|---|---|---|
| No old secret (5) | 5 | 3 | 5 |
| Label correct (5) | 5 | 3 | 1 |
| Flash for flows (3) | 5 | 1 | 5 |
| Little code (3) | 2 | 3 | 3 |
| **Sum (max 80)** | **71** | **42** | **54** |

## Decision
Option A. In place of ADR-0006:
- **Item 1:** the setup network starts by itself only on a device without settings, or by a press of 5 s on such a device. A device with settings first needs "setup again" (ADR-0039).
- **Item 4:** two copies, as in A.
- **Item 7:** the read-back needs the button for [3] s within [10] s after a start.
- **Item 10:** no certificate upload in the setup page (plan 29, decision O6).

A reset removes the old key without the radio. The next step of the start makes the new one.

## Consequences
- Positive: a dead radio or a full store cannot keep secrets in the flash.
- Negative: when both areas are damaged, the label is wrong. The user needs the USB console to read the new passphrase.
- The store changes (SW-025). Its power cut tests run again.

## Verification and revisit
- Plan 39: N9, N10, P9, P10. On a board: erase times and real power cuts.
- Revisit when: flash encryption is on (then an erased key is enough), or the flash gets a new layout.

## Critical review notes
Strongest objection: "B is accepted and simple. This changes an accepted decision to save 32 KB." The flash is one reason; the second copy and the purge for "setup again" are the others. If the owner prefers B, the purge stays and only the place of the copy changes.
