# 2026-12-16: decisions after the external design review (RV-037)

Owner answers in the working session, recorded by the assistant. The questions are plan 27 section 4.

| Id | Question | Owner answer |
|----|----------|--------------|
| D1 | The inverter after the CC detector | Remove it (an ADR then checks the AND gate and the supervisor) |
| D2 | TPS2553 or polyfuse | Keep the TPS2553 |
| D3 | Hierarchical schematic sheets | Yes, split |
| D4 | New design checks | Yes, all |

## Approval of the new check values

The owner answered "Yes" on 2026-12-16 to these values, asked in the working session: track width at least 0.2 mm, neck at
most 1 mm at a pad; USB pair gap at most 0.25 mm over at least 80 % of its length; a capacitor within 4 mm of each IC
supply pin, the nearest one at most 100 nF; detour at most 1.5 times the straight distance for pads more than 1 mm apart.

| Id | Decision |
|----|----------|
| D86 | `scripts/hwq/thresholds.py` is approved with SHA-256 3418aa0584e1f90739331146814f132e19f085170585ee80ef5a991175b71cb3 |

Not decided: requirement amendments, plan 27 approval.

## The AND gate

Owner, 2026-12-16, in the working session: "Drop the and gate, we have enough pins". Asked how the two signals reach the
processor, the owner chose "Two wires, two pins" over the recommended one-wire option (ADR-0036, Proposed). The ADR and
the amendments of HW-021 and SW-009 are not approved yet.
