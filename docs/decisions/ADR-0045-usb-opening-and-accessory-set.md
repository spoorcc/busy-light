# ADR-0045: USB opening of the housing and the first set of accessories

- **Status:** Accepted (owner, Ben Spoor, 2026-12-25; recorded by the assistant, `docs/journal/2026-12-25-owner-approval-plans-36-37.md`)
- **Date:** 2026-12-25
- **Deciders / reviewers:** Ben Spoor (owner); goldfish review RV-049
- **Related:** NEED-022, MECH-004, MECH-007, MECH-008, MECH-016 to MECH-019, ADR-0011, ADR-0014, ADR-0027, plan 37

## Context and problem
The opening for the USB plug is much larger than the connector, and still too small for thick plugs, because the connector lies behind the wall.
The owner also asked for three accessories on the bayonet of ADR-0014: a screw ring, a desk stand that turns, and a monitor mount.

## Decision criteria
| Criterion | Weight (1-5) | Source |
|---|---|---|
| Any common cable goes in completely | 5 | MECH-004 |
| The housing looks closed; no view of the board | 3 | owner, 2026-12-25 |
| No change of the board or of the size | 5 | MECH-001, stored board |
| Prints without supports | 4 | ADR-0011 |

## Alternatives considered: USB opening
- **A. Keep the window of 14.2 x 8.2 mm.** Strongest case: a wide tolerance, already checked. Con: a large hole, and a thicker plug body does not go in.
- **B. A larger window, for example 17 x 10 mm.** Strongest case: the smallest change. Con: an even larger hole; only [1.2] mm of the wall stays below the lid.
- **C. A flat face level with the connector, with a small opening.** Strongest case: the plug body stays outside, so a body of up to [16] x [9] mm fits, and the hole is closed. Con: a thin wall near the opening, and the board must be held to about 0.7 mm in each direction.
- **D. Move the connector outwards on the board.** Strongest case: no change of the wall. Con: a new board, and the largest dimension is at its limit.

| Criterion (weight) | A | B | C | D |
|---|---|---|---|---|
| Cables (5) | 2 | 4 | 5 | 5 |
| Closed look (3) | 1 | 0 | 5 | 3 |
| No change of board and size (5) | 5 | 5 | 5 | 0 |
| Prints (4) | 5 | 4 | 4 | 5 |
| **Sum (max 85)** | 58 | 61 | 81 | 54 |

The scores are the judgement of the assistant.

## Alternatives considered: stand and monitor mount
- **E. A complete part for each accessory.** Strongest case: no joint between parts. Con: two designs, and the lugs point sideways in the print, which is the weak direction of the layers.
- **F. One flat head for both, in a slot of a foot or a clamp.** Strongest case: one part to test for the strength of the lugs, and it prints flat. Con: a joint that can become loose. The arm has two lengths, because the light sits lower on the monitor.
- **G. A standard camera thread.** Strongest case: many stands exist. Con: excluded by ADR-0014 (metal near the antenna, thin floor).

For the monitor, a hinged leg as on a webcam was compared with a sliding jaw. The leg fits a sloped rear better. It needs a hinge with constant friction, and a printed hinge does not give that reliably. The jaw has teeth and does not need friction.

## Decision
Proposed: **C** for the opening, **F** for the head, a sliding jaw for the monitor, and the cable to the side.

## Consequences
- Positive: any common cable; a closed look; one head design to test.
- **Negative / trade-offs accepted:** the board must be held more exactly (posts, key, lips); the cable is visible at the side; the monitor mount does not fit a strongly sloped rear.
- Requirements created or changed: MECH-016 to MECH-019, MECH-004, MECH-008.

## Verification and revisit
The models and checks of plan 37 section 6. Nothing is printed. Revisit when a cable of the fit check does not go in, when the spring hook or a lug breaks, or when the owner wants the cable downwards.

## Critical review notes
Strongest objection: "The large window was approved because of the tolerances." Answer: that check had the plug body inside the window. In option C only the shell of the connector is in the opening, and the plug goes into the shell. The position of the board now matters more, so the key, the lips and the posts are part of the same change.
