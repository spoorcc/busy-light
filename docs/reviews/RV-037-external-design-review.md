# Review Record RV-037

- **Subject:** stored board (`hw/kicad/board/`) and its schematic, as of `main` 31d15ce
- **Type:** Design
- **Date:** 2026-12-16  **Reviewer(s):** an external electronics reviewer (not named, at the owner's request); analysis and sweep by the assistant  **Independent?** yes for the findings; no for the analysis
- **Actions:** `docs/plans/27-design-review-actions.md`

The findings are written here in our own words. The sweep numbers were read from the board and schematic files on 2026-12-16.

## The reasons behind the findings

The findings come from a few habits that were missing. These are the things to apply to new work.

| Id | Principle | What went wrong here |
|----|-----------|----------------------|
| P1 | **When a decision removes something, revisit everything that only existed for it.** | The hardware current gate was removed (ADR-0030). The inverter, the AND gate and the "no UART test points" choice stayed. |
| P2 | **Every part must earn its place against the simplest circuit that works.** State the reason where the reader looks. | Inverter on an open-drain output; current-limit switch with no visible reason why a fuse is not enough. |
| P3 | **Copy the vendor's reference circuit and layout first; deviate only with a written reason.** | ESD array not routed through; module capacitors in the wrong order. |
| P4 | **Minimum rules are limits, not defaults.** Use a comfortable value and go to the minimum only where space forces it. | Almost all signal copper at the 0.15 mm minimum. |
| P5 | **Draw and route for the person who reads it.** Ground down, supply up, text horizontal, short straight copper, parts in the order of the signal. | Upside-down grounds, vertical labels, zigzags, V-shaped detours. |
| P6 | **A passing check is not a good design.** A rule must measure the intent, not a proxy that the generator can satisfy. | HW-018 passed with the 10 uF nearer to the pin than the 100 nF; the pair passed length matching but is not routed as a pair. |

## Findings

| # | Severity | Finding | Same problem elsewhere (sweep) | Gap in checks or skill | Resolution | Status |
|---|----------|---------|--------------------------------|------------------------|------------|--------|
| 1 | Low | The schematic is one large sheet; split it into sheets (power, controller, LEDs). | One A2 sheet with frames. | SQ-05 allows sheets, but the gate loader refuses them. | Plan 27 D3 | Open |
| 2 | Low | A resistor to ground is drawn upwards, with the ground symbol inverted and a vertical label. | 2 inverted ground symbols (R_ILIM1, U11 OE); 10 vertical labels (VDD_U1 six times, CC1_IC, CC2_IC, CHIP_EN, ILIM). | No drawing convention rule; SQ-06 checks overlap only. | Plan 27 A1, R1 | Open |
| 3 | Medium | The inverter after the CC detector output is not needed: only the MCU reads it, so the open-drain output can go to the MCU with a pull-up to 3V3. Optional: drop the detector and measure CC with the ADC. | U10 (AND of two open-drain or MCU-only signals) has the same pattern. The inversion also makes an unpowered detector read "1.5 A or more" (HW-021 rationale). Two parallel pull-ups R1, R28. | No rule asks "who consumes this signal". | Plan 27 D1 | Open (owner) |
| 4 | Medium | The current-limit switch may be more than needed; a 1.5 A polyfuse could do. | Its reasons (soft start, reverse blocking, HW-020) are not visible on the sheet. | Function text says what, not why not simpler. | Plan 27 D2 | Open (owner) |
| 5 | Medium | UART0 of the module is not brought out. | TXD and RXD both open. The reason for removing them (pins used by the gate) no longer exists. | SQ-10 allows a test point but does not require one. | Plan 27 A2 | Open |
| 6 | Medium | Many 0.15 mm tracks although there is room. | 548 of 764 mm of track is 0.15 mm, including all signals. +3V3 is 0.3 mm; the recorded module guideline is at least 0.64 mm (`hw-generated-design-guardrails.md` section 3). | Floors only; no preferred width; the 20 % margin of `design-hw.md` section 2 has no check. | Plan 27 A3, R2 | Open |
| 7 | High | The USB pair is not a good impedance-controlled, matched pair (length-tuning bumps in one leg, a kink, uncoupled parts). | About 24 of 45 mm of USB_DP runs at the 0.2 mm gap to USB_DN; the rest is 0.3 to over 1 mm apart. No width or gap was ever calculated for 90 ohm. | RQ-06 checks length, vias and layers only, so the tool added bumps to pass it. | Plan 27 A4, R3 | Open |
| 8 | Medium | The module datasheet shows a 10 uF capacitor at the supply pin besides the 100 nF. | The 10 uF exists (C6) but is drawn at the regulator, so the sheet does not show it for the module. | Decoupling drawn away from its pin is a review item only. | Plan 27 A5 | Open |
| 9 | Medium | Put the decoupling capacitor closer to the module. | Order is wrong: C6 (10 uF) 3.4 mm, C55 (100 nF) 3.6 mm from the pin. **U11 (LED buffer) has no capacitor of its own at all**; the nearest 5 V capacitor is an LED capacitor 5.8 mm away. | HW-018 limits distance only, names U2 and U10 only. | Plan 27 A5, A6, R4 | Open |
| 10 | High | The ESD array is placed and routed oddly; its pinout is made for the signals to pass straight through. | All four lines (USB D+, D-, CC1, CC2) stub in and drop to vias. Cause: the four pass-through pads are marked no-connect, so copper cannot cross them. | No check for flow-through; the vendor layout example was not used. | Plan 27 A7, R5 | Open |
| 11 | Low | Untidy joint in the 3V3 copper at a capacitor and pin. | 3 forks at 45 degrees (+3V3, CC_OUT1_N, VDD_U1). | RQ-03 sees only two-track joints (stated limit). | Plan 27 A8, R6 | Open |
| 12 | Low | A part in the LED data line sits beside the line, so the track detours; move it in line. | Pull-down R11 beside U11 pin 2. | RQ-05 checks only two-pad nets. | Plan 27 A8, R7 | Open |
| 13 | Low | Neighbouring resistors force V-shaped detours; turn or move them so equal nets face each other. | R1, R28, R_SU1 column. | Same as 12; placement is not optimised for pad-to-pad order. | Plan 27 A8, R7 | Open |
| 14 | Low | Split the inner 5 V layer so that 3V3 lies under and near the module; the routing there becomes cleaner. | In2 is 5 V over the whole board except the USB ground patch. | No review item for plane use. | Plan 27 A9 | Open |
| 15 | Medium | Put the optional capacitors on the top side; a flat bottom allows a thinner housing. | C4 and C32 are SMD footprints on the bottom, which also conflicts with HW-008 (surface-mount parts on one side). | No check for SMD footprints on the bottom. | Plan 27 A10, R8 | Open |

## Outcome
Approved with actions: not decided. The board stays "not an order candidate". No file in `hw/` changed for this record.

## Not checked
The vendor datasheets were not read again (`hw/datasheets/` is empty here). Not run: impedance calculation, DRC with any new rule, behaviour of an unpowered TUSB321 output.
