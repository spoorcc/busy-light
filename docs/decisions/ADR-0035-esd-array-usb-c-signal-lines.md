# ADR-0035: ESD protection of the USB-C signal lines (one four-channel array)

- **Status:** Accepted (owner, Ben Spoor, 2026-12-09, "Ok pick a" in the working session after the assistant's summary of the ADR;
  recorded by the assistant). The owner accepted option A only: the requirement amendments (HW-017, HW-021, HW-003) and the G2
  policy diff are **not** approved by this decision and stay for the owner to confirm. Accepted without an independent reader: the
  only review is the author's self-review RV-032 (4 findings open) and the evidence file has had no second reader. It supersedes
  decision 3 (CC1 and CC2 protection, option 3A) of ADR-0024 and the "U6 on D+ and D-" part of the ADR-0018 realisation.
- **Date:** 2026-12-09
- **Deciders / reviewers:** owner (Ben Spoor) at G2; written by the assistant; `design-review` pass and a second-agent check of
  the evidence file still to do (plan 22 S2b item 1)
- **Related:** HW-003, HW-019 (rule SQ-08), HW-018, HW-021, HW-012, ADR-0024, ADR-0033, plan 22 (S2b, section 5.1),
  `hw/evidence/parts/tpd4e05u06.yaml`

## Context and problem
Rule SQ-08 of HW-019 (blocking since ADR-0033) says: one multi-channel ESD array protects the signal lines of one connector;
two or more single-channel TVS diodes on the signal lines of one connector are a finding. J1 (USB-C) has three ESD parts on
its signal lines today: U6 (USBLC6-2P6, D+ and D-, with a VBUS pin on VBUS), TVS3 (CC1) and TVS4 (CC2) (both PESD5V0S1BA).
The gate on the generated sheet fails SQ-08 and nothing else (plan 22 S2a, journal `2026-12-09-plan-22-s2a-schematic.md`).
Plan 22 S2b asks for one decision: replace the three parts by one array, keep part of them, or keep them with a deviation.

What the line needs (values read from datasheets unless marked):
- CC1 and CC2 can be held at VBUS by a faulty cable (VBUS pin A4 sits next to CC1 pin A5 on the receptacle), so a CC part must
  stand off at least 5.5 V (the USB VBUS maximum, as recalled, not read for this ADR) without conducting. TUSB321 absolute maximum on CC1, CC2: 6 V
  (`tusb321.yaml`, page 4).
- D+ and D- are full-speed lines (12 Mbit/s); the ESP32-C3 USB pins have no absolute maximum of their own in the datasheet
  (`esp32-c3-mini-1.yaml`: claim `abs_max_gpio_voltage`, status `source-missing`).
- The TUSB321 detects the source by the voltage across its 5.1 kohm Rd (RCC_D 4.6 to 5.6 kohm); a leaking part on CC shifts it.

**Finding about the plan text.** Plan 22 S2b item 1 asks for a clamp voltage "below the absolute maximum of the TUSB321 CC
pins and the ESP32-C3 USB pins". No TVS can meet this: the ESD rating of a TVS is a clamp of 10 V or more, the TUSB321 limit
is 6 V, and the ESP32-C3 has no stated limit. The parts on the board today do not meet it either. This ADR therefore
compares the clamp **with the parts it replaces** and relies on the 100 ohm series resistors R24 and R25 (ADR-0024) and the
input structures of the ICs for the rest. Whether the ICs survive an 8 kV contact pulse is **not shown by any document and
not tested** (plan 22 section 6: ESD is not run).

Not known: the leakage of the chosen part between 2.5 V and 5.5 V (the datasheet gives a limit only at 2.5 V and at the
stand-off voltage); the exact footprint source (to be checked in S2b).

## Decision criteria
| Criterion | Weight (1-5) | Source requirement |
|-----------|--------------|--------------------|
| One array protects all four signal lines (SQ-08 met without a waiver) | 4 | HW-019 |
| A CC line held at VBUS (5.5 V) does not make the part conduct | 5 | HW-003 (CC protection) |
| No effect on CC detection and on USB full-speed signals (leakage, capacitance) | 4 | HW-003, HW-021 |
| Datasheet read and part stocked; origin of the part known | 4 | HW-012, HW-019 |
| Assembly and layout risk (pitch, package, placement near J1) | 3 | HW-008, HW-018, DFM |
| Amount of circuit change (nets, tests, analyses) | 2 | plan 22 section 5 |

## Alternatives considered

### A. TPD4E05U06DQAR (TI), one part in place of U6, TVS3 and TVS4
Four unidirectional channels to GND, USON-10 2.5 x 1.0 mm, pitch 0.5 mm (JLCPCB C138714, extended). No VBUS pin. Read in
SLVSBO7O (August 2024): stand-off VRWM 5.5 V (IIO below 10 uA); breakdown 6.5 to 8.5 V at 1 mA; leakage 10 nA maximum at
2.5 V; line capacitance 0.5 pF typical; clamp (TLP, I/O to GND) 10 V at 1 A and 14 V at 5 A; IEC 61000-4-2 +-12 kV contact
as a product rating. Pins: channels on 1, 2, 4, 5; GND on 3 and 8; pins 6, 7, 9 and 10 are not connected inside and exist
for straight-through routing. Stock on 2026-12-09: LCSC 22,955; JLCPCB page overseas stock 39,734 (the jlcsearch mirror shows no
stock figure). Strongest case: the only candidate whose stand-off covers 5.5 V by its own specification, with the lowest
capacitance (against 2.5 pF typical for U6 and 35 pF typical for TVS3 and TVS4) and a clamp of the same order as the parts it
replaces. **The clamp comparison is not like for like:** the TI figures (10 V at 1 A, 14 V at 5 A) are typical TLP values
from I/O to GND; the figures of the old parts are maximum values at 8/20 us surge (U6 12 V at 1 A and 17 V at 5 A, TVS3 and
TVS4 10 V at 1 A and 14 V at 12 A, `usblc6-2p6.yaml`, `pesd5v0s1ba.yaml`). Two methods and typical against maximum do not
prove "as low or lower"; the claim is "comparable".
Against: the leakage on CC between 2.5 V and 5.5 V has only the 10 uA bound of the stand-off definition (the CC voltage in
normal use is below 2.5 V, so the 10 nA figure applies there; a CC at VBUS is a fault case); unidirectional (a negative
voltage clamps at 3 V below ground at 1 A and 7 V at 5 A (TLP, GND to I/O), which is worse than a steering diode of U6
(forward voltage at most 1.1 V at 10 mA); CC and data lines do not go negative in use, and the ESP32-C3 and TUSB321 limits
for negative voltages are not read); a 0.5 mm pitch USON is the finest
package on the board; the VBUS pin of U6 goes away (VBUS keeps TVS1 as its clamp); D+ and D- lose the series-free split
`USB_DP_RAW` / `USB_DP` (the two nets merge); the part is a new type (new footprint, new evidence).

### B. RClamp0524P (Semtech), SLP2510P8 (the same 10-pin 2.5 x 1.0 mm outline), one part
Four flow-through channels, 0.3 pF typical, VRWM 5 V, breakdown 6 V minimum at 1 mA, leakage 1 uA maximum at 5 V (a
specified value at 5 V, which A lacks). JLCPCB listing C316044 (jlcsearch 2026-12-09: 98,358 in stock, extended). Strongest
case: the leakage at 5 V is a guaranteed number and the stock is the deepest. Against: stand-off 5 V is below the 5.5 V
need, so CC at VBUS 5.25 to 5.5 V is in the breakdown knee by specification; the datasheet I read is the 2011 PRELIMINARY
version of a Farnell copy (a newer revision was not obtained); the JLCPCB listing carries the manufacturer string
"RCLAMP0524P-N", whose origin I could not verify.

### C. SRV05-4 class (SOT-23-6, four lines and a VCC pin)
JLCPCB C5180248 (SRV05-4-ES, 50,579), C151305 (SRV05-4HTG, 20,919). Distributor text only: 0.6 pF, 5 V, 1 uA; **no
datasheet was read for this ADR**. Strongest case: SOT-23-6 is the easiest package to assemble and place. Against: a rail
clamp has a diode from every line to its VCC pin. Tied to VBUS it clamps CC to the VBUS node plus a diode drop and feeds the
source's Rp current into VBUS, the reason ADR-0024 rejected USBLC6 for CC (decision 3B, not measured); left open its behaviour
is not known to me. Stand-off 5 V.

### D. Keep U6 and replace TVS3 and TVS4 by one two-channel CC part
Strongest case: D+ and D- stay as they are (proven nets, no merge) and the VBUS pin of U6 stays. Against: two arrays on one
connector are still a finding of SQ-08 (a waiver is needed anyway); no two-channel CC part was selected or read, so every
CC criterion would be open.

### E. Keep U6, TVS3 and TVS4 and record a deviation for SQ-08 (plan option c; "do nothing")
Strongest case: no circuit change on a board that is analysed and routed (plan 20, 21), and the gate rule is a quality
rule, not a safety rule. Against: it is an unblocked finding in a gate that ADR-0033 makes blocking, so the board would
need the first waiver of a schematic rule; TVS3 and TVS4 break down from 5.5 V minimum and are marginal for a 5.5 V CC
fault, with 35 pF typical each on a CC line.

## Comparison
Scores 1 (poor) to 5 (good), my judgement from the documents named above; C is scored from its distributor text only.
| Criterion (weight) | A TPD4E05U06 | B RClamp0524P | C SRV05-4 | D U6 + CC pair | E keep + DEV |
|---|---|---|---|---|---|
| One array (4) | 5 | 5 | 5 | 1 | 1 |
| CC at 5.5 V (5) | 5 | 3 | 2 | 3 | 3 |
| Detection and signal (4) | 5 | 4 | 3 | 4 | 3 |
| Datasheet, stock, origin (4) | 4 | 3 | 3 | 3 | 5 |
| Assembly and layout (3) | 3 | 3 | 4 | 4 | 5 |
| Circuit change (2) | 2 | 2 | 2 | 3 | 5 |
| **Sum** | **94** | **76** | **70** | **65** | **76** |

## Decision
Choose **A**: one TPD4E05U06DQAR (C138714) on the connector side of R24 and R25, in place of U6, TVS3 and TVS4. It is the only
candidate whose own datasheet stands off 5.5 V, it meets SQ-08 without a waiver, and it loads D+ and D- and the CC lines
less than the parts it replaces. Channel assignment: pin 1 D+ (`USB_DP`), pin 2 D- (`USB_DN`), pin 4 CC1, pin 5 CC2,
pins 3 and 8 GND, pins 6, 7, 9 and 10 left unconnected (a layout may pass a trace over pad pairs only if the pads carry the
same net; decided in S3 or S5, not here). R24 and R25 (100 ohm) stay between the array and the TUSB321 (nets `CC1`, `CC2`
at the array, `CC1_IC`, `CC2_IC` at the IC). Box symbol and value name: `ESD_TPD4E05U06`, value `TPD4E05U06DQAR`.

## Consequences
- Positive: SQ-08 passes without a waiver; three parts become one (133 to 131 parts); capacitance on D+ and D- falls from
  2.5 pF typical (U6) to 0.5 pF; the 35 pF U6 VBUS-pin assumption in `dc_bias_caps.py` disappears from the VBUS budget; CC has
  a datasheet stand-off of 5.5 V.
- **Negative / trade-offs accepted:** a new part type with the finest pitch on the board (0.5 mm USON; JLCPCB assembles it,
  not shown on this board); CC leakage between 2.5 V and 5.5 V is bounded only by 10 uA; the VBUS pin and its clamp are
  gone (TVS1 stays; its clamp is the VBUS protection, HW-018); `USB_DP_RAW` and `USB_DN_RAW` disappear from the schematic
  (the plan 22 SQ-04 labels added in S2a are removed again); one part failing now removes D+, D-, CC1 and CC2 together.
- New risks (to add to the register): array shorted to GND on a line holds that line low (no attach or no USB, the safe
  side; the old TVS3 and TVS4 failure row was the same for CC); array open leaves the lines unprotected without a visible
  failure (an ESD test or the 5.5 V stand-off cannot show it on a normal board); the ESD part's effect on a real 8 kV
  contact pulse is unknown (not tested; plan 22 section 6).
- Requirements created or changed (all for the owner at G2): HW-021 fault list gets the two rows above (an amendment of an
  Approved requirement); HW-003 names the new part in its CC protection row (its Proposed change of ADR-0024 says
  "bidirectional 5 V ESD diode (PESD5V0S1BA)"; the new array is unidirectional); **HW-017 (Approved) acceptance criterion
  says "TVS1 and U6 are on the connector side" of R22**: with U6 gone it names a part that does not exist and needs the
  amendment "TVS1 is on the connector side; the ESD array has no VBUS pin"; the test `DampingLink` already follows the new
  wording; the compliance matrix row RED Art. 3(1)(b) names the datasheet as the only evidence.
- Placement: the plan keeps both rules of the old parts for the one array (4 mm to a VBUS pad, HW-018; 6 mm to each CC
  pad). Whether one USON can meet both is not shown; the S3 and S4 runs show it. If not, the owner decides which rule
  changes.

## Verification and revisit
`hw/kicad/tests/test_esd_array.py` (each of D+, D-, CC1, CC2 reaches one channel pin; CC pins are on `CC1` and `CC2`, not
the IC nets; GND pins; the three old references are gone), the gate (SQ-08 passes, the part is classed as protection),
`hw/sim/scripts/dc_bias_caps.py` re-run without the U6 VBUS term, the evidence file checked by a second agent. Bench: leakage
on CC at 5.0 and 5.5 V with a source meter before the first board is accepted; IEC 61000-4-2 on J1 (test case to write; not in
plan 22). Revisit if the CC leakage at 5.5 V exceeds [1] uA on the bench, if the assembler rejects the 0.5 mm USON, or if
the C138714 stock is zero on the order day (then option B needs its own ADR, because its stand-off is 5 V).

## Critical review notes
Strongest objection: "A changes a proven, routed circuit to satisfy a lint rule, and a USON at 0.5 mm pitch is the highest
assembly risk on the board; option E costs nothing." Answer: SQ-08 is the owner's rule and the plan makes the gate blocking,
so E needs a waiver of the first schematic rule; the board is not yet stored with the final layout (S5), so the change is
paid for once; the CC stand-off of the old TVS parts (breakdown from 5.5 V minimum) is a real weakness, not only a lint
finding. The assembly risk is real and is not closed here. Second objection: "5.5 V is the stand-off, but leakage at
5 V on CC is not guaranteed." Answer: recorded as a negative consequence; the CC voltage in normal use stays below 2.5 V
where 10 nA is guaranteed, and the bench measurement is a condition.
