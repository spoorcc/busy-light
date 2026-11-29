# ADR-0027: Split LED ring on a round 58.5 mm board, module at the board edge, sharp light edges at the gaps

- **Status:** Accepted (owner, Ben Spoor, 2026-11-28, in the working session, question by question; recorded by the assistant, `docs/journal/2026-11-28-owner-decisions-adr-0027-accepted.md`). Answers: 32 ring LEDs; smaller round centre disc (radius about 11 mm); bright centre with 4 LEDs; today's LED current budget kept; ADR accepted as written with these answers. The ring diameter [52] mm and the LED clearance [3] mm were read from the owner's screenshot and stay working values. Nothing is printed or measured: the sharp-edge gate (MECH-015, TC-317) and the range test (SYS-038) decide the construction.
- **Date:** 2026-11-28
- **Deciders / reviewers:** owner (Ben Spoor); written by the assistant; no goldfish review yet (implementation readiness is pass 4 of plan 08, before any placement)
- **Related:** SYS-001, SYS-028, SYS-032, MECH-001, MECH-002, MECH-003, MECH-015 (new, Approved 2026-11-28), HW-017, HW-005, ADR-0003, ADR-0011, ADR-0023, ADR-0026, DEV-004, RISK-011, RISK-054 (new), plan 05, plan 08, plan 09, `docs/journal/2026-11-28-owner-decision-round-58-5-disc.md`, `docs/journal/2026-11-28-owner-decision-split-ring.md`

## Context and problem
The droplet nose of 2026-11-27 does not give a clean placement: with every setting that adds length, the placer misses the 8.0 mm rule R22 to J1 VBUS, and the best result is the 20 mm nose without extra length (2 of 4 clean at penalty 3000, `docs/verification/reports/p1-placement-feasibility.md` section 6.1).
The cause is the ring: the 40 mm ring leaves 3 mm to the rim of the 46 mm board, so J1 (pads from R 22.76 mm outwards, mouth 8.89 mm ahead of the rear pad edge) cannot sit on the board and needs the tab or nose.
On 2026-11-28 the owner chose a round 58.5 mm board without a nose (housing 65.5 mm: board radius 29.25 mm, radial gap 1.90 mm, wall 1.60 mm, plan 05 dimension chain; J1 mouth at the wall, R 31.65 mm).
The owner then asked for a split ring (two arcs, the connector in one gap and the antenna at the board edge in the other) and for sharp edges, "ensured by the mechanical design".
A mock-up of the layout is in the journal entry of 2026-11-28 (artifact; numbers from `mech_outline.py`, the generator and the paper power budget; the keep-out half width and the light model are estimates).

What the layout gives (mock-up, the owner's configuration: [32] LEDs on a [52] mm ring, [3] mm LED clearance to the antenna strip, read from the owner's screenshot): two arcs of 131 degrees with 16 LEDs each, pitch 4.0 mm, gaps of 21.6 mm between the end LEDs at J1 and at the module, 480 mA at full white for the ring (15 mA per LED) and 540 mA with the 4 centre LEDs, a per-LED ceiling of 44 % of today's 16-LED figure at the same current budget.
The ring is no longer in the way of J1 (J1 sits in a gap), and the module sits at the board edge with the antenna outside the base board, which is the first choice of the Espressif hardware design guidelines (plan 05 section 4.6). The antenna keep-out of 15 mm lies off the board, the slot and the module offset of ADR-0023 are not needed, and the centre is free for the switch of plan 09 (S2, module moved).

What "sharp" needs. A hard cut alone is not enough. A model of point sources (Lambertian, 8 mm to the diffuser, pitch 5.2 mm, 12 LEDs, end LED half a pitch from the wall; `mech/analysis/light_edge.py`, tests in `test_light_edge.py`) gives:

| End construction | Luminance at the wall | at the end LED (2.6 mm) | reaches 90 % of the arc mean at |
|---|---|---|---|
| Opaque wall, absorbing (black) | 50 % | 71 % | 7.0 mm |
| Opaque wall, white face (ideal mirror in the model) | 100 % | 100 % | at the wall |

The edge of an absorbing wall is crisp, but the arc looks faded over its last 7 mm, because the end LEDs have a neighbour on one side only. A white wall face removes the fade. A real white face reflects less than the ideal mirror in the model, so a per-LED gain for the two end LEDs of each arc is the second measure (firmware table, headroom exists: the 500 mA budget leaves 5 to 58 % of full white, `spike-7-5-power-budget-paper.md`).
The housing must also stop the plate from guiding light sideways: the translucent lid of concept B (ADR-0011) is one plate over both arcs and both gaps, and a translucent plate spreads light sideways, so its glow has no sharp end whatever is under it.

Constraints: the owner decisions of 2026-11-07 (wide glow along the band, concept B) and plan 09 D8 (Apple-grade look); plan 09 D7 (centre disc dark, light from the ring only) is reversed by the owner on 2026-11-28 (section Centre light); MECH-003 (only non-conductive plastic in the 15 mm box around the antenna: no metallic paint, no carbon-fibre or other conductive filament; the walls at the antenna gap are inside that box); FDM tolerance 0.30 mm (plan 05); the printer and filaments of the owner are not known (ADR-0011).

Not known: the optical density of any printed black or white wall at [0.8], [1.2], [1.6] mm; the real reflectance of a printed or painted white face; whether the owner's printer can print two materials; the transmission of the diffuser insert; the range loss with the antenna 2.65 mm (plastic) from the wall (RISK-011, TC-303); the LED count and ring diameter (owner).

## Decision criteria
| Criterion | Weight (1-5) | Source requirement |
|-----------|--------------|--------------------|
| Sharp ends: luminance 1 mm inside at least [90] %, 3 mm outside at most [2] %, edge at most [1.5] mm | 5 | MECH-015 (new), owner request 2026-11-28 |
| Only non-conductive plastic near the antenna | 5 | MECH-003 |
| Apple-grade look: flush, even narrow seams | 5 | plan 09 D8 |
| Print feasibility and tolerance (FDM 0.30 mm, printer unknown) | 4 | MECH-001, plan 05 |
| Even glow along the arc, no point source | 4 | MECH-002 |
| Sharp border between the lit centre button and the ring | 3 | owner 2026-11-28, MECH-015 |
| Part count, cost and assembly | 3 | plan 05 |
| Change to approved texts and decisions | 2 | process |

## Alternatives considered
Two decisions are in this ADR. The layout (split ring) is the owner's decision of 2026-11-28 and is recorded here with the alternatives it replaced. The construction that makes the edges sharp is open and is compared in the table.

### Layout
- **L1 Droplet nose and continuous ring (2026-11-27).** Replaced. Strongest case: the housing stays at 59.24 mm and the ring is closed. Against: no clean placement with any setting tried; the nose needs new outline, hook, panel-tab and housing work.
- **L2 Round board, continuous Ø40 ring, J1 behind the ring.** Strongest case: no gap, the ring stays as today, 16 or 24 LEDs fit. Against: a dark 9 mm rim around the ring, which the owner does not want ("light from the ring and the rim"); the module stays in the keep-out conflict (2 LEDs in the vendor box).
- **L3 Round board, rim ring Ø52 open at J1 only.** Strongest case: a single gap, 23 LEDs. Against: the module stays inside the ring with 2 LEDs in its keep-out and the slot.
- **L4 Split ring, module at the board edge (chosen by the owner).** Two gaps, J1 and the antenna 180 degrees apart.

### Construction of the sharp edges
- **A. Opaque cap with two windows, two diffuser inserts, four radial light walls with white faces.** The walls rise from the base or the cap to the cap underside at each gap end, [1.2] mm thick, about [9.4] mm either side of the gap axis (end LED half a pitch inside), white faces. The window edge of the cap defines the visible edge; a lip of the cap overlaps the insert so that no seam shows. Parts: base, cap, two inserts (4). This is concept A of ADR-0011, adapted; a wall ring round the centre button separates the lit button from the lit arcs.
- **B. One translucent lid (concept B), light walls under the lid only.** Strongest case: two parts, the approved concept, the cleanest look. Against: the plate guides light sideways, so the ends stay soft whatever is under it. Excluded by the gate: it cannot meet MECH-015.
- **C. One translucent lid with an opaque mask (film, ink or paint) between the arcs, walls under the lid.** Strongest case: two parts plus a mask. Against: the mask edge and registration (+-0.3 mm) set the edge, the mask material near the antenna must be non-conductive (no metallic ink, no metallised film), and an Apple-grade crisp mask edge needs a process the owner has not named (plan 09 question 10).
- **D. One lid printed in two materials (opaque and translucent) in one part.** Strongest case: one part, no seam. Against: the printer is not known; material bleed at the boundary is 0.2 to 0.4 mm; adhesion of the two materials is unproven.
- **E. Do nothing.** Keep concept B and accept soft ends. Fails the owner's request.

## Comparison
Scores 0 to 5 are the assistant's judgement from the text above; nothing was measured. B scores 1 on a gate criterion (sharp ends) and is excluded whatever its sum.

| Criterion (weight) | A | B | C | D | E |
|---|---|---|---|---|---|
| Sharp ends (5) | 5 | 1 | 4 | 4 | 0 |
| Antenna, non-conductive (5) | 4 | 4 | 3 | 3 | 4 |
| Apple-grade look (5) | 3 | 4 | 3 | 4 | 4 |
| Print feasibility (4) | 3 | 4 | 3 | 1 | 4 |
| Even glow (4) | 4 | 3 | 3 | 3 | 3 |
| Sharp border of the lit centre button (3) | 5 | 2 | 4 | 5 | 2 |
| Part count and cost (3) | 2 | 5 | 4 | 5 | 5 |
| Change to approved texts (2) | 2 | 5 | 4 | 4 | 5 |
| **Weighted sum (max 155)** | **113** | 104 (excluded) | 106 | 109 | 99 (excluded) |

The margin between A, C and D is small (7 points) and rests on unmeasured numbers. The coupon test, not the sum, decides.

## Decision
The owner accepted the split ring (L4) with construction A as the working concept, with C and D as fallbacks that use the same board:
1. **Board.** Round 58.5 mm board, J1 in one gap, module at the board edge with the antenna end flush with the edge at the module corners (x = -28.50 mm), ring in two arcs, 32 LEDs (owner, 2026-11-28) on a [52] mm ring, [3] mm LED clearance to the antenna strip. The gaps are equal. The end LED of each arc sits half a pitch from its light wall. The four wall feet are keep-out strips for parts on the board (foot [1.2] mm plus [0.5] mm clearance either side).
2. **Housing.** Construction A: opaque cap with two windows, two diffuser inserts of [1.2] mm, light walls with white faces. Wall and cap material non-conductive and non-metallic (MECH-003); the black filament is checked for conductivity before use.
3. **Light.** A per-LED gain table in firmware for the two end LEDs of each arc, tuned from the coupon and lid photos. It is the second measure; it does not replace the white faces.
4. **Gate.** MECH-015 and TC-317: sector coupons first (wall thickness [0.8], [1.2], [1.6] mm, black core, white face against black face, optical density of each wall), then the finished lid. A fails the gate when the edge needs more than [1.5] mm or the gap luminance is above [2] %; then C or D is tried on the same board.
5. Ring and centre: the owner chose 32 ring LEDs on [52] mm, [3] mm clearance, white wall faces, and 4 LEDs under a translucent centre button on a round disc of about 11 mm radius (section Centre light). The quarters of SYS-032 divide (8 LEDs per quarter).

## Centre light (owner decision of 2026-11-28)
The owner looked at the mock-up (32 ring LEDs, half circles, white faces, 3 mm clearance) and wrote: "This is what I want + 4 LEDs in the center under the translucent button". This reverses plan 09 D7 ("the disc must not glow", owner 2026-11-24) and the first answer of the project ("Light should come from the ring/rim not the center"): the centre button is translucent and lit by 4 LEDs.
What follows, from the mock-up model (8 mm LED to disc, Lambertian points, no reflection off the wall ring, no actuator shadow):
- **Wall ring.** The border between the lit button and the lit arcs is sharp only with an opaque wall ring in the gap (r about [14.6] mm), so MECH-015 covers the button border as well as the arc ends and borders.
- **Owner answers of 2026-11-28 (question by question, after this section was written).** (1) Ring LEDs: 32. (2) Module collision: a smaller round disc, radius about [11] mm, wall ring at about [11.2] mm (0.7 mm clear of the module's inner end at 11.9 mm); the disc stays round and the three bridges of plan 09 stay symmetric. (3) Glow: bright centre with 4 LEDs, no extra LEDs, no reflector; the border of the press zone is dark by design. (4) Power: today's LED current budget stays; total light is unchanged and each LED is about 44 % as bright as in the 16-LED plan. (5) ADR accepted. (6) MECH-015 approved as written. The three bullets below (collision, evenness, current) are the open points as they were asked.
- **Module collision.** The module at the board edge has its inner end 11.9 mm from the axis, 2.7 mm inside the wall ring. Options: a disc and wall ring with a flat on the module side; a smaller disc (radius about 11 mm, press zone smaller than the 13 mm of plan 09); the module further out (the antenna end then reaches the housing wall). Decided: the smaller disc. Plan 09 revision 10 redoes the S2 pose search with the 11 mm disc.
- **Evenness.** Four LEDs on a 6 mm radius give a bright centre: ripple +-62 % inside r 13 and the border of the press zone at 23 % of the peak. The best radius for four is about 9 mm (+-49 %, border 35 %). Eight LEDs on r 9 give +-29 % (border 55 %). A bright centre fading outwards is a look; an even disc needs more LEDs or a reflector. Decided: a bright centre with 4 LEDs.
- **Current.** 36 LEDs are 540 mA at full white on a source of 500 mA: the current limit scales the frame (SYS-020). At the same current budget the per-LED ceiling is 44 % of the 16-LED figure, so the 100 mcd per LED of SYS-001 (working value) needs a new check. Decided: the current budget stays, so the total ring intensity stays and the per-LED figure is restated (SYS-001, Draft).
- **Switch.** The switch of plan 09 S2 sits at the centre; the 4 LEDs sit round it, and its actuator post throws a shadow on a translucent disc. Not modelled.
- **Plan 09.** The opaque disc, its transmission limit (4.5 % at r = 15 mm) and the proposed MECH-002 change "the disc shall not glow" no longer apply; the S2 and S3 comparison and the bridge analysis stay. Plan 09 gets D10 (revision 10 with the ADR). `button_light.py` stays as the model of the ring spill; its limit is not a requirement any more.
- **Chain.** One chain of 36 LEDs through the two arcs and the centre; the level display of SYS-032 uses the 32 ring LEDs.

## Consequences
- Positive: J1 and the antenna both leave the crowded area; the antenna follows the vendor's first choice and DEV-004 (keep-out overlap) can close for the module (the LED and track clearances to the antenna remain a layout deviation); the nose, its outline, hook, panel-tab and housing work is not needed; the centre is free for plan 09 S2; the placement region is larger (free board area about 1400 mm2 against about 650 mm2, an estimate).
- **Negative / trade-offs accepted:** four housing parts instead of two (concept A instead of B); MECH-002 "closed band" becomes two arcs; two dark gaps in the lit ring and an arc fill (SYS-032) that runs through them; a larger housing, 65.5 mm (MECH-001 limit 66 mm); twenty more LEDs (16 to 36) with their capacitors, 540 mA at full white on a 500 mA source and a per-LED ceiling of 44 % at 500 mA; the antenna is 2.65 mm of plastic wall from the housing and the LEDs are about 5 mm from the antenna strip, against the vendor's 15 mm, so the 6 dB range test decides (MECH-003); a white wall face and a per-LED gain table are extra tuning work.
- New risks (add to risk register): RISK-054 (sharp edges not reached: light through the walls, dim ends, seam light); RISK-011 (antenna detuning) gets a new cause (wall at 2.65 mm).
- Requirements created or changed: MECH-015 (new, Approved 2026-11-28); MECH-002 amended by the owner (closed band to two arcs, recorded); MECH-001 limit 65 to 66 mm with this ADR's acceptance and the generator change; SYS-001, SYS-028 and SYS-032 (LED count, ring, quarter steps) when the owner chooses the count; TC-317 (stub); HW-017 and plan 08 revision 7 (placement region, keep-outs, module position); plan 05 and plan 09 (pose search of S2 with the module at the edge: inner end 11.9 mm from the axis, 2.1 mm inside the 14 mm support circle). ADR-0003 (module position), ADR-0011 (concept B lid) and ADR-0023 item 5 (module offset) are superseded in part by this acceptance; their status lines say so.

## Verification and revisit
Evidence so far is a model and a layout mock-up; nothing is printed or measured. Confirm with: TC-317 (edge profile on sector coupons, then the lid), TC-302 (diffuser), TC-303 and the range test of SYS-038 (antenna at the edge, wall at 2.65 mm), the generator check of the keep-outs and the housing size (65.5 mm), the placer run on the new region (plan 08 revision 7, readiness pass 4), the plan 09 coupon gate.
Revisit when: a coupon cannot reach [1.5] mm or [2] % with A (try C or D); the range loss is above 6 dB (move the module inwards, accept the slot again); the owner's printer is found to print two materials (D); the owner changes the LED count or the ring diameter.

## Critical review notes
Strongest objection: the owner decision of 2026-11-07 asked for a wide glow, not a sharp ring (MECH-002, ADR-0011 item 6), and concept A was a fallback. The answer is that this ADR reads "sharp" as the ends of the two arcs and the borders of the band, not as a thin ring: the glow along each arc stays soft and even, the windows define the ends. The owner confirmed on 2026-11-28 that the edges meant are the edges of the light ("Of the light I mean"), so the ends and the borders of the lit arcs. Whether the glow along each arc stays soft was not asked and is assumed from MECH-002. The window of the cap also sets the inner and outer border of each arc, so MECH-015 covers them.
Second objection: a hard cut with 50 % luminance at the end looks worse than a soft fade. The answer is the model above: black walls would do exactly that, so the white faces and the gain table are part of the decision, not options.
Third objection: the antenna 2.65 mm from the wall breaks the 15 mm goal. The answer is MECH-003: 15 mm to the wall is a goal, the 6 dB range test is the criterion, and the vendor prefers an antenna outside the board.

## Implementation notes (2026-11-29, plan 08 S6a; added after acceptance, the decision is unchanged)
The round board is placed, routed and stored (`hw/kicad/spike-gate/board-p1/`, `docs/verification/reports/p1-board.md`). Where the figures of this ADR were working values or readings of a screenshot, the geometry of plan 08 section S gives these numbers (computed from the library footprints in S1, checked on the stored board by the strict DRC and the placement rules; no measurement):
- **Wall foot position.** The ADR gives two readings ("half a pitch from the wall", "about [9.4] mm either side of the gap axis"). The foot face towards the LED sits at |y| 8.360 mm (centre line 7.760 mm), the largest value whose keep-out clears the end-LED courtyard; the lit arc ends 0.63 to 1.10 mm later along the arc than the light model of this ADR assumed. The light-edge gate (mirror wall, luminance 1.0 mm inside the wall against the plateau) gives 0.9007 against the limit 0.90: it passes with no margin, and TC-317 decides.
- **Antenna distances.** The end LEDs D16 and D17 are 2.40 mm (courtyard), 2.71 mm (pad) and 2.95 mm (package body) from the antenna strip. The text "about 5 mm" is not met and the working value [3] mm is met by no measure. Wall to antenna: 2.654 mm along the module axis, 1.90 mm at the two module corners. The module keeps its library courtyard (owner decision of 2026-11-28); it overlaps the courtyards of D15 to D18 (four pairs, DEV-004). The range test (SYS-038, RISK-011) decides.
- **J1 mouth.** The mouth is the F.Fab front of the receptacle at R 31.65 mm (0.5 mm into the housing window); the largest dimension is 65.5 mm (MECH-001 limit 66 mm, generator guard 0.2 mm below it).
- **LED capacitors and centre.** The 36 ring capacitors sit radially inside their LEDs with the long axis tangential; the four centre LEDs sit at R 6.4 mm, the smallest radius that clears the courtyard of the switch placeholder (0.02 mm).
- **Silkscreen.** 78 of 144 parts have no designator on the silkscreen (accepted by the owner for the prototype on 2026-11-29); the board identification reads `P1 0f999ea`.
