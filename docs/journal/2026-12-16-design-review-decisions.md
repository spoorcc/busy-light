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

## The CC2 waiver and the new board

One board rule still failed: RQ-13 on CC2 at the receptacle. The owner was asked and chose "Approve a waiver" (one waiver
for CC2 J1.B5 only, with a deviation entry). The owner also chose "Yes, store it" for the new board. The change of the
policy file is this one waiver entry; its new hash is in `scripts/hwq/approved-hashes.json`.

| Id | Decision |
|----|----------|
| D87 | DEV-012 is Approved; `scripts/hwq/policy/busy-light.json` has the waiver RQ-13 `CC2:J1.B5-U16.6`; SHA-256 d1019313ec5487a66656e7fd07cd41ee6f52932a7207741b38812ce7dc96a9a0 |
| D88 | The finished design-review board is stored in `hw/kicad/board/` on branch `design-review-rules` |
| D89 | ADR-0036 is Accepted (owner: "Accept Adr 36"). The amendments of HW-021 and SW-009 stay open |
| D90 | The ADR-0036 amendments of HW-021 and SW-009 are Approved (owner: "Accept them"). TC-219 keeps its proposed note |
| D91 | The ADR-0036 note of TC-219 is Approved (owner: "Yes accept") |
| D92 | DQ-05: the `stitched-4l` ceilings go down to the observed counts: `courtyards_overlap` 4, `footprint_filters_mismatch` 0, `lib_footprint_issues` 0 (owner: "Lower them"); SHA-256 8b6cd89d949d0e0aff704feb6bb4f6e708a81a54dd32405fc56a4e6ac6977089 |
| D93 | DQ-06: the policy names `docs/verification/reports/two-layer-trial.md` as the two-layer evidence. The trial (2026-12-09) ran before the design-review changes; no new trial (owner: "Accept it"); SHA-256 3945543a4cc87e16aa2a18f6ecf290f6df1a858a310f1420978b85cbcdaf390c |
| D94 | `pcb_power_check.py` no longer reports the removed U10 (owner: "Fix open points", after the assistant listed this line); SHA-256 dee540de6a03cc8b5c89f9a52f10925e7101a9eef76aa243045271cc91288ae3 |
| D95 | The board is stored again with a label on all 14 test points, and the schematic is redrawn so that no text crosses a wire, a part or another text (owner: "Fix open points"). The netlist is unchanged |
| D96 | The strict silkscreen clearance rule leaves out tracks and vias (owner: "Silkscreen can go over copper just not over exposed pads, check solder mask and jlcpcb docs"). Checked: the board vias are tented; the JLCPCB silkscreen design notes (https://jlcpcb.com/blog/character-design-specifications, read 2026-12-16) allow silk on covered traces and state 0.15 mm to exposed pads. The router changes that kept copper out of label spots are reverted; `strict.kicad_dru` SHA-256 0a73b3a305b7fb26e58da1a11fd1d6edf65ede6fd6258343d5fe1f57f9755166 |
| D97 | Owner: "Can't you mark the first and last led in the arches for easier measuring? I think more silk screen is possible on top side now as well" and "And the four middle leds?". Silkscreen now names D1, D16, D17, D32, D33 to D36, the ICs, the diodes, R22 and R_ILIM1 (the parts beyond the LEDs are the assistant's choice). Placement changes only; the routing and `strict.kicad_dru` of D96 are unchanged |
