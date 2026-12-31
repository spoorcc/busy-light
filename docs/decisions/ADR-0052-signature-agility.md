# ADR-0052: New signature mechanisms and a replaceable bootloader

- **Status:** Accepted (owner, Ben Spoor, 2026-12-31, D134, in the working session; recorded by the assistant, `docs/journal/2026-12-31-update-plan-owner-answers.md`)
- **Date:** 2026-12-31
- **Deciders / reviewers:** Ben Spoor (owner); no review yet
- **Related:** SYS-029, SYS-043, SYS-046, SW-038, ADR-0002, ADR-0007, ADR-0051, RISK-022, RISK-023, plan 40

## Context and problem
A large quantum computer could forge RSA and elliptic-curve signatures. Lumnal must get updates for 5 years (ADR-0007). ADR-0007 fixes one signature mechanism in a bootloader that no update can change. The owner asks for a design that can change mechanisms, and for a bootloader that the network can update.

What was found:

| Fact | Source |
|---|---|
| ECDSA and P-256 are admissible in the European list, not recommended | evidence register, `ECCG-ACM` |
| The MCUboot in our tree has no post-quantum signature | search in the source, 2026-12-31 |
| Our crypto library has LMS, and ML-DSA as an experimental option | search in the source, 2026-12-31 |
| ML-DSA-65 needs 30 720 bytes to check a signature in its small-memory setting, else 62 432 | header of `mldsa-native`; not measured |
| The chip's own secure boot knows RSA on the ESP32-C3, and RSA or elliptic curves on the C6 and C5 | chip description files in our tree |
| The ROM of the ESP32-C3 starts the bootloader from one address, 0x0 | flash layout in our tree; no second address was looked for |

So even a replaceable bootloader stays below a chip check that is not post-quantum. No firmware can change that. It matters only for a person who has the board in hand.

The upload over the network goes through the firmware, not through the bootloader. The firmware can check any signature, and each update can change that check.

## Decision criteria
| Criterion | Weight (1-5) | Source |
|---|---|---|
| A power cut cannot make a unit useless | 5 | SYS-029, SYS-027 |
| Protects the network path against forged updates | 5 | SYS-029 |
| A mechanism can change in the field | 4 | owner, 2026-12-31 |
| Little work before the first working update | 3 | owner wants updates now |
| Fits RAM and flash | 3 | SYS-026 |

## Alternatives considered
### A. Keep ADR-0007 as it is
One mechanism, one fixed bootloader. Simplest. It cannot follow a change of mechanisms.
### B. The firmware checks a second signature
Each update has the ECDSA signature for MCUboot, and a second one that the running firmware checks before it accepts the file. The second mechanism is post-quantum, and an update can replace it. The bootloader stays as it is. Con: the bootloader itself still trusts ECDSA, so someone who can write the flash directly is not stopped.
### C. The firmware overwrites the bootloader
The network brings a new bootloader, and the firmware writes it to 0x0. Little code. Con: a power cut during the write leaves a unit that starts only after a repair over USB. On a locked unit that repair is not solved (SYS-046).
### D. A small fixed loader, and two copies of the bootloader
The fixed part checks and starts one of two copies of MCUboot. An update writes the copy that is not in use. A power cut is harmless. Con: the fixed part is new code that must be right for ever, and its own mechanism can never change. Our MCUboot tree has no ready version for this chip that we know of.

## Comparison
Scores 1 to 5, judgement of the assistant.

| Criterion (weight) | A | B | C | D |
|---|---|---|---|---|
| Power cut (5) | 5 | 5 | 1 | 4 |
| Network path (5) | 2 | 5 | 2 | 4 |
| Change in the field (4) | 1 | 4 | 4 | 5 |
| Little work (3) | 5 | 3 | 3 | 1 |
| RAM and flash (3) | 5 | 4 | 4 | 3 |
| **Sum (max 100)** | **69** | **87** | **52** | **72** |

## Decision
**B, and keep D possible.**

1. The first update function (plan 40) has a list of signature checks in the firmware. At first the list has only ECDSA P-256.
2. Before a unit goes to market, the list gets a post-quantum signature with a private release key. An update must then pass both checks.
3. The first candidate is LMS with SHA-256: it needs little RAM and a hash that we have. Each LMS key can sign only a limited number of files, and the signer must never use the same number again. A restored backup of the key can cause that. ML-DSA-65 is the second candidate, when the RAM allows it. A trial decides.
4. Plan 40 reserves the unused 64 KB at 0x3a0000 for a second bootloader copy.
5. D is decided in stage 2 of ADR-0007, together with secure boot, and before the first eFuse. C is refused, also for prototypes: they have USB.

## Consequences
- Positive: forged updates over the network stay impossible when one of the two mechanisms breaks. The mechanism can change with a normal update.
- **Negative / trade-offs accepted:** a second release key to keep safe. The bootloader is not replaceable in the first version. The chip check stays RSA on the ESP32-C3.
- For the choice of the chip (ADR-0002): more RAM makes ML-DSA easier.

## Verification and revisit
- Trial on the board: time, stack, RAM and flash of an LMS and an ML-DSA-65 check.
- Test: a file with only one good signature is refused, once both are required.
- Revisit when MCUboot gets a post-quantum signature, when the chip changes, or at stage 2 of ADR-0007.

## Critical review notes
"With the default key, a second signature protects nothing." True. Until a private key exists, this decision only prepares the format. The protection starts with step 2.
"Why not only wait for MCUboot?" The date is not known, and a unit in the field with a fixed bootloader could not get it.
