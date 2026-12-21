# ADR-0036: Read the hold-off and the fault on two processor pins, without the AND gate

- **Status:** Accepted (owner, 2026-12-16, "Accept Adr 36" in the working session; recorded by the assistant, decision D89
  in `docs/journal/2026-12-16-design-review-decisions.md`). The amendments of HW-021 and SW-009 are **not** approved by this
  decision. Accepted without an independent reader.
- **Number:** plan 22 reserved 0036 for a layer-count decision. That ADR was not written (the two-layer trial failed), and this
  decision took the number.
- **Date:** 2026-12-16
- **Deciders / reviewers:** owner (the direction and option C, in the working session of 2026-12-16; journal `2026-12-16-design-review-decisions.md`)
- **Related:** HW-021, SW-009, ADR-0024, ADR-0025, ADR-0030, RISK-048, RISK-049, RV-037

## Context and problem

U10, an AND gate, joins HOLD_OK (supervisor U5) and FAULT_N (load switch U7) into one level, GATE_OK_RB. ADR-0024 added it
to keep the processor pin away from the hardware current gate. ADR-0030 removed that gate. The processor has free pins.
The external design review (RV-037) asked whether each part still earns its place.

Both sources are open-drain outputs. HOLD_OK is pulled up to VDD_U1 (about 5 V) on purpose: the level is low when the CC
detection supply is absent while 3V3 is up. A processor pin takes at most 3.6 V.

## Decision criteria

| Criterion | Weight (1-5) | Source requirement |
|-----------|--------------|--------------------|
| The supply-valid level is low when VDD_U1 is absent and 3V3 is up | 5 | HW-021, RISK-049 |
| No pin of U9 above its rating | 5 | HW-021 |
| Fewer parts | 3 | HW-008 |
| Firmware can tell a hold-off from a fault | 2 | SW-007 |
| Fewer changes to approved texts | 2 | process |

## Alternatives considered

### A. Keep U10 (do nothing)
No change. Three parts (U10, C59 and their routing) stay for a function that two free pins do.

### B. Wire the two open-drain outputs together on one pin
R6 to VDD_U1 and one resistor to ground form a divider. U10, C59 and R8 go. No firmware change, and HW-021 stays as
approved. The firmware cannot tell the two causes apart.

### C. Two pins
HOLD_OK: R6 (100 kohm, to VDD_U1) and R29 (180 kohm, to ground), to GPIO6. FAULT_N: R8 (to 3V3), to GPIO10. U10 and C59
go. The firmware takes the AND in software. HW-021 and SW-009 change.

## Comparison

| Criterion | A | B | C |
|---|---|---|---|
| Low without VDD_U1 | 5 | 5 | 5 |
| Pin rating | 5 | 5 | 5 |
| Fewer parts | 1 | 5 | 4 |
| Tells the causes apart | 1 | 1 | 5 |
| Approved texts | 5 | 5 | 2 |

The weighted sum favours B (the assistant recommended B). The owner chose C.

## Decision

C.

The divider gives 0.643 x VDD_U1 at GPIO6: 2.57 V at 4.0 V and 3.47 V at 5.4 V, with nominal resistors.
**Amendment 2026-12-21 (owner decision D4, `docs/journal/2026-12-20-extended-part-swaps.md`; text by the assistant):** R29
is 150 kohm (C25755) from this date, for the order cost. The divider gives 0.600 x VDD_U1: 3.24 V at 5.4 V; the node reads
high from VBUS_IC about 4.5 V (worst case +15 mV at 4.5 V, +163 mV at 4.75 V; high side +235 mV).
The worst case is `docs/verification/reports/analysis-order-cost-swaps-2026-12-20.md`; it is an analysis with assumed
GPIO leakage and VDD33 spread, not a measurement. The sentence below about 4.0 V is the original text. The input-high
threshold of the processor is taken as 0.75 x 3.3 V = 2.48 V and the limit as 3.6 V; both are to be confirmed against the
datasheet in a worst-case analysis (resistor tolerance, leakage, the voltage drop of R_SU1). **Not done yet.**

## Consequences

- Positive: two parts fewer and one resistor more; no logic between the two sources and the processor; the causes are
  separate.
- **Negative / trade-offs accepted:** two processor pins and two edge interrupts instead of one. A GPIO6 or GPIO10 driven
  high by faulty firmware now drives against the open-drain output itself (before: against U10). The protection is the
  SW-009 rule that both are inputs, with its unit test.
- The HOLD_OK level is a divided 5 V level. A shorted R29 reads as "not valid" (safe side). An open R29 puts VDD_U1 on the
  pin through 100 kohm: about 15 uA into the pin clamp.
- R8 open leaves FAULT_N floating (an undefined input, as before at the gate input).
- Requirements changed (proposals in the requirement files, for the owner): HW-021, SW-009.

## Verification and revisit

`hw/kicad/tests` (nets of HOLD_OK and FAULT_N), `sw/app/tests/power_cap_zephyr` (FAULT_N alone latches and sheds; FAULT_N
low at the first read; 96 of 96 cases of the three Twister configurations passed on 2026-12-16, native_sim, host compiler;
the ESP32-C3 build was not run). Bench: TC-219 rows "IC unpowered with 3V3 up" and "FAULT_N low" (not run). Revisit if the
worst-case analysis leaves less than 0.1 V margin at either limit.

## Critical review notes

Strongest objection: B does the same with one part less and no change to approved texts. Answer: the owner values the two
causes apart. No independent review of this ADR has been done.
