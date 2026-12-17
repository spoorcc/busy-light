# ADR-0039: Recovery of a forgotten Lumnal web password

- **Status:** Proposed. The owner chose the direction on 2026-12-17 (plan 29, O4: physical reset). Not Accepted until the owner accepts this record. The gesture question in "Open points" must be answered first.
- **Date:** 2026-12-17
- **Deciders / reviewers:** Ben Spoor (owner). Not reviewed by a goldfish subagent.
- **Related:** NEED-002, SYS-013, SYS-016, SYS-039, SYS-012, ADR-0006 (items 4 and 7), plan 29 (section 4 and decision O4), ADR-0007

## Context and problem
The web password is set during setup and stored only as a salted hash (SYS-039). The device cannot show it again, so a user who forgets it is locked out of the web interface. The setup passphrase on the label is a different secret (ADR-0006) and cannot be used for this. A recovery path must exist before release, and it must not open a remote way to change the password (SYS-016, SYS-034).

## Decision criteria
| Criterion | Weight (1-5) | Source |
|-----------|--------------|--------|
| No remote way to reset the web password | 5 | SYS-016, SYS-034, A3 |
| User recovers without a computer or tools | 4 | NEED-016 |
| Setup passphrase and label stay valid | 3 | ADR-0006 items 4 and 7 |
| Small code and small flash use | 3 | SYS-026 |
| Consistent with the physical-presence rule of ADR-0006 | 4 | ADR-0006 items 1 and 7 |

## Alternatives considered
**A. Physical reset.** A long press with the device in hand clears the web password and the Wi-Fi settings. The setup passphrase is kept. The setup network then starts again, and the user sets a new web password.
**B. USB-only recovery.** The web password is cleared by a command over the USB cable with a computer. This is the production and recovery path of ADR-0006 (item 7).
**C. No recovery.** A locked-out user must erase the device with a programmer.

## Comparison
Scores 1 to 5, my judgement.

| Criterion (weight) | A physical reset | B USB only | C none |
|--------------------|------------------|------------|--------|
| No remote reset (5) | 4 | 5 | 5 |
| No computer needed (4) | 5 | 1 | 0 |
| Label stays valid (3) | 5 | 5 | 2 |
| Small code (3) | 4 | 3 | 5 |
| Physical-presence rule (4) | 4 | 4 | 3 |
| **Weighted sum (max 85)** | **83** | **69** | **58** |

## Decision (proposed)
Option A. A physical reset clears the web password and the Wi-Fi settings and keeps the setup passphrase. Option B stays available as the production and recovery path (ADR-0006), so a builder keeps the USB route.

## Consequences
- Positive: a user can recover without tools; the label stays valid; no network path changes the password.
- **Negative / trade-offs accepted:** whoever holds the device can reset it and set a new web password. Physical access becomes control of the device. The setup passphrase does not change, so the label is still a secret.
- The reset also clears the Wi-Fi settings, so the device leaves the home network until setup is done again.
- Changing the Wi-Fi network later needs the web password (through the web interface). A device whose password is lost is reset, not changed.
- Needs amendments: SYS-012, ADR-0006 item 1 (see open point 1).
- New risk to add to the register: a person with physical access takes over the device through the reset.

## Open points
1. **Gesture conflict: resolved in direction (owner, 2026-12-17).** One 5-second press with two meanings, chosen by the device state. On a vanilla device (no Wi-Fi settings, no web password) the press starts the setup network, and the network also starts by itself when there are no settings. On a configured device (Wi-Fi settings and web password stored) the press is the reset. The reset clears both, so the device is vanilla again and setup starts by itself. Requires: (a) SYS-012 no longer lets a configured device start the setup network on a press; (b) ADR-0006 item 1 is amended the same way; (c) Wi-Fi changes on a configured device go through the web interface; (d) settings are stored only after a successful join, so a failed setup leaves the device vanilla.
2. SYS-039 needs a new clause for the reset, and TC-039 needs a case for it.
3. The reset must be tested on the prototype: the clearing of the hash and the Wi-Fi settings, and the setup passphrase kept.

## Verification and revisit
- Test: after the reset, the old web password is refused, the setup passphrase still joins the setup network, and no Wi-Fi settings remain.
- Revisit when secure boot or flash encryption is introduced (ADR-0007), or when a remote management feature is proposed.
