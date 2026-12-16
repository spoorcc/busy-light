# 27 -- Actions from the external design review (design doc)

- **Status:** Draft
- **Date:** 2026-12-16  **Owner:** Ben Spoor
- **Area:** hw
- **Requirements addressed:** HW-006, HW-008, HW-016, HW-018, HW-019, HW-020, HW-021, HW-025
- **EGM review record:** not run yet

## 1. Problem definition
RV-037 lists 15 findings on the stored board. This plan fixes them, and adds checks so that they cannot come back.
Out of scope: firmware, housing (except the effect of a flat bottom), order package.

## 2. Constraints and assumptions
- Approved requirements and Accepted ADRs change only on the owner's word.
- Board changes go through the generators and the hand flow (`hw/kicad/gen/`, `hw/kicad/hand/`).
- Assumption: a 0.2 to 0.25 mm signal track fits outside the fine-pitch escapes. Not tried.
- Assumption: an unpowered TUSB321 output is high impedance. Not checked in the datasheet.

## 3. Alternatives considered
| Option | For | Against |
|--------|-----|---------|
| A. All actions and new gate rules in one board revision (recommended) | One re-route; the rules prove the fixes | Largest change |
| B. Fix only the drawn findings by hand in the flow | Fast | The same faults return at the next re-route |
| C. Do nothing (order as is) | No work | ESD stubs, no capacitor at U11, weak USB pair |

## 4. Owner decisions
| Id | Question | Recommendation | Consequence |
|----|----------|----------------|-------------|
| D1 | CC readback | Remove U2 and the second pull-up; OUT1_N pulls up to 3V3; firmware reads active low. Then decide U10, U5 in the ADR | New ADR; amends HW-021, ADR-0030 survivors. ADC on CC is not recommended (band edges, calibration, ADR-0009) |
| D2 | TPS2553 or polyfuse | Keep TPS2553; write the reason on the sheet | A fuse gives no soft start and no reverse blocking (HW-020, ADR-0010 option D) |
| D3 | Hierarchical sheets | Yes: power, controller, LEDs | The gate loader and schematic generator must learn sheets first |
| D4 | New gate rules R1 to R8 | Approve as Draft rules, then make them blocking | Standard `hw-quality-rules.md` changes; the stored board fails until the revision |

**Decided by the owner on 2026-12-16** (`docs/journal/2026-12-16-design-review-decisions.md`): D1 remove the inverter;
D2 keep the TPS2553; D3 split into hierarchical sheets; D4 add all new checks. The other actions of section 5 are the
assistant's proposal and are not yet approved.

## 5. Detailed implementation plan
Exact values and code interfaces are written after D1 to D4 (before the goldfish review).

| Id | Action | Where |
|----|--------|-------|
| A1 | Ground symbols down, labels horizontal | `gen/layout_full.py`, `layout_sch.py` |
| A2 | Test points on TXD0 and RXD0; amend HW-006 rationale | generator, `requirements/hw.md` |
| A3 | Signal width 0.2 to 0.25 mm, 0.15 mm only as neck-down; +3V3 trunk 0.64 mm | `gen/pcb_rules.py`, `hand/route_all.py` |
| A4 | USB pair: width and gap for 90 ohm from the fab's stack-up calculator (record it); route coupled; remove tuning bumps, fix skew at the ends | `gen/pcb_usb_pair.py`, `hand/pair_match.py` |
| A5 | Draw C6 and C55 at U9 pin 3; place C55 nearest, then C6 | generator, `hand/plan.json` |
| A6 | Add 100 nF at U11 pin 5 (new requirement line in HW-018) | generator, `plan.json` |
| A7 | Connect U16 pads 10, 9, 7, 6 to the nets of pads 1, 2, 4, 5; route straight through from J1 to the module | `gen/layout_full.py`, `hand/` |
| A8 | No 45 degree forks; R11 in line; rotate R1, R28, R_SU1 | `hand/plan.json`, `hand/tidy.py` |
| A9 | 3V3 area on In2 under the module, clear of B.Cu signals that reference 5 V (amend ADR-0028) | `gen/`, `hand/` |
| A10 | C4 and C32 to the top within 10 mm of U7 pin 6, or remove them (amends HW-016) | `plan.json` |

Proposed rules (rule, what it measures):

| Id | Rule |
|----|------|
| R1 | Ground symbols point down, supply symbols up, labels are horizontal |
| R2 | A signal track below the preferred width is a finding, except a short neck at a pad |
| R3 | USB pair: coupled fraction at a stated gap; no tuning meander; width from the recorded impedance calculation |
| R4 | Every IC supply pin has its own capacitor within 4 mm; the smallest value is the nearest |
| R5 | A flow-through ESD array passes each line through |
| R6 | No acute fork at joints of three or more tracks or in pads |
| R7 | Detour limit also between neighbouring pads of nets with more than two pads |
| R8 | No surface-mount footprint on the bottom (test points and fiducials excepted) |
| R9 | Debug pins of the module reach a test point or connector (extends SQ-10) |

The checks are written (branch `design-review-rules`): R1 is SQ-20, R2 to R8 are RQ-08 to RQ-14, R9 is part of SQ-10. On the
present board they report 2 open debug pins, 12 drawing findings, 82 narrow runs, 61 % pair coupling, U9 and U11
decoupling, 4 lines that do not pass through U16, 3 forks, 27 detours and 2 bottom footprints. Not all detours may be
removable (for example between the two VBUS pads of J1); each one that stays needs a waiver from the owner. They merge
only with a board that passes (ADR-0033 rule 3).

## 6. Test and verification plan
Each rule gets a failing test on a small fixture first, then must report the findings of RV-037 on the present board.
After the revision: strict DRC, gate, power check, GND coverage, rendered pictures read by eye. Test cases get
`TC-nnn` numbers when the rules are approved.

## 7. Risks and open questions
- Wider tracks may not route; report the neck-downs instead of lowering the rule.
- A 3V3 area on In2 cuts the 5 V plane: run the power check again.
- Removing U5 or U10 changes the fault behaviour of RISK-044, RISK-047, RISK-049; the ADR must cover them.
- No EMC or signal integrity analysis exists for the USB pair.

## 8. Rollout / rollback and traceability
The stored board stays until the new one passes and the owner says store. Rollback is the git history.
