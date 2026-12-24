# ADR-0041: Refusal of older firmware on units on the market

- **Status:** Accepted (by the owner, Ben Spoor, 2026-12-24, chat answer "I agree with all four, record the decisions", option A; recorded by the assistant, `docs/journal/2026-12-24-cybersecurity-owner-decisions.md` D7). The function was read in the bootloader source; it was not built or run.
- **Date:** 2026-12-24
- **Deciders / reviewers:** Ben Spoor (owner). Not reviewed by a second person or a goldfish subagent.
- **Related:** SYS-029, SYS-080, RISK-014, ARCH-010, ADR-0007 (item 5)

## Context and problem
ADR-0007 item 5 lets a person with the web password install an older signed image. The owner accepted that for release 1. An old image can hold a known vulnerability, and CRA Annex I Part I (2)(a) asks for none at the time of supply. The refusal must not break the way back after a bad update.

What was read: the bootloader source that Zephyr v4.5.0 pins (MCUboot revision 725d63c9), files `boot/zephyr/Kconfig`, `boot/bootutil/src/loader.c` and `docs/design.md`. **Nothing was built or run.**

- `MCUBOOT_DOWNGRADE_PREVENTION` compares versions. With `MCUBOOT_DOWNGRADE_PREVENTION_SECURITY_COUNTER` it compares a counter in the signed part of each image. An equal counter is accepted.
- The counter option exists for the swap methods, and SYS-029 needs a swap method. `design.md` still says that the check works only with overwrite. The source shows the check for swap, so the document appears to be out of date *(verify in a build)*.
- **If the installed image has no counter, the bootloader accepts each image.** Thus the first image of a unit must have one.
- A refused image is erased from the second slot.
- `MCUBOOT_HW_DOWNGRADE_PREVENTION` needs a trusted store that the target must supply.

## Decision criteria
| Criterion | Weight (1-5) | Source |
|-----------|--------------|--------|
| Blocks an old image with a known vulnerability | 5 | SYS-080, CRA Annex I (2)(a) |
| A bad update still goes back (SYS-029) | 5 | SYS-029 |
| User can go back to a version without a known vulnerability | 2 | NEED-017 |
| No irreversible step in the chip | 3 | RISK-022 |
| Works with the pinned bootloader, little own code | 3 | ADR-0007 item 1 |
| Holds against a person with the open board | 1 | SYS-043 |

## Alternatives considered
### A. Security counter in the signed image, compared by the bootloader in software
The counter goes up only when a release corrects a vulnerability. The web interface makes the same check at upload, so that the user gets a message. Weak point: a person who can write the flash directly can go around it. Secure boot and encrypted flash (SYS-043) protect against that person.
### B. Version number, compared by the bootloader in software
No extra number to maintain. A user can never go back, also not from a release with an ordinary error.
### C. Do nothing: keep ADR-0007 item 5
No work. It does not carry the decision of the owner.
### D. Counter in the fuses of the chip
The strongest protection. The number of steps is limited, each step is irreversible, and the interface to the chip must be written and proven *(verify; the chip manual was not read for this)*. If the counter goes up before the new image confirms itself, the way back is lost.

## Comparison
Scores are estimates by the assistant.

| Criterion (weight) | A | B | C | D |
|--------------------|---|---|---|---|
| Blocks an old image with a known vulnerability (5) | 5 | 4 | 0 | 5 |
| A bad update still goes back (SYS-029) (5) | 5 | 5 | 5 | 3 |
| User can go back to a version without a known vulnerability (2) | 5 | 1 | 5 | 5 |
| No irreversible step in the chip (3) | 5 | 5 | 5 | 1 |
| Works with the pinned bootloader, little own code (3) | 4 | 5 | 5 | 1 |
| Holds against a person with the open board (1) | 2 | 2 | 0 | 5 |
| **Weighted sum (max 95)** | 89 | 79 | 65 | 61 |

C fails SYS-080 and is excluded regardless of its score.

## Decision
Choose **A**, on each image from the first one. It becomes mandatory for units on the market. This replaces item 5 of ADR-0007. The other items of ADR-0007 stay in force.

## Consequences
- Positive: an old image with a known vulnerability cannot be installed over the web interface; the way back after a bad update stays.
- **Negative / trade-offs accepted:** each release needs a decision on the counter; a forgotten increase leaves the old image permitted; the protection against a person with the open board depends on SYS-043.
- New risks: a counter that is too high by mistake blocks a later correction with a lower one. The release build must check it (SYS-080, criterion 5).
- Requirements created or changed: SYS-080.

## Verification and revisit
- TC-393. The most important case is a bad image with a higher counter: the unit must return to the previous image.
- Revisit when the bootloader revision changes, when spike 7.1 forces option E of ADR-0007, or when an attack with the open board becomes relevant.

## Critical review notes
Strongest objection: the check is only as good as the decision to increase the counter. Answer: the release step of SYS-077 already compares the components with known vulnerabilities, and the same step must ask for the counter.
