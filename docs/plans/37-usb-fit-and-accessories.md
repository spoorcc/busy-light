# 37 -- USB fit of the housing, and three accessories (design doc)

- **Status:** Draft, revision 2 (after the first review and the owner's remark on the look). No file under `mech/` changes before the owner approves it.
- **Date:** 2026-12-25  **Owner:** Ben Spoor  **Author:** the assistant (Elephant)
- **Area:** mech
- **Requirements addressed:** MECH-001, MECH-003, MECH-004, MECH-006 to MECH-009 (Approved); MECH-016 to MECH-019 and the amendments of MECH-004 and MECH-008 (Draft, for approval with this plan)
- **EGM review record:** RV-049. **Decision record:** ADR-0045 (Proposed)

## 1. Problem definition

The owner asked on 2026-12-25 for two things: a housing in which the USB connector fits well, and two or three accessories:
1. a simple ring with screw holes, on which Lumnal mounts with a turn;
2. a desk stand on which Lumnal can turn;
3. a mount for the top of a monitor.

The owner saw pictures of the first concept on the same day and called the monitor mount angular and ugly. Revision 2 has a new shape for it, and one style for all three accessories (4.4).

The housing model has these defects at the USB side (read from `housing.py` and `housing_params.py`, and checked with a model):

| # | Defect | Effect |
|---|---|---|
| D1 | The window is 14.2 x 8.2 mm and the connector is 9.0 x 3.2 mm | A large hole with a view of the board. Dust and fingers get in |
| D2 | The mouth of the connector is 1.05 mm behind the outer face, so the body of the plug must go into the window | A plug body larger than the window cannot go in completely. In the model a body of 16 x 9 mm hits the wall |
| D3 | The nearest posts are at 30, 150 and 270 degrees. Between 270 and 30 degrees, beside the connector, nothing holds the board | A cable that is pushed down bends the board and loads the solder |
| D4 | The three "snap hooks" are solid blocks on the wall. They cannot bend | The board goes in only if the wall bends. MECH-009 asks for 100 cycles |
| D5 | The board has a notch at 90 degrees against wrong assembly. The housing has no key for it | The board can turn, and then the connector is not in the window |

**Out of scope:** the light walls and the cap of ADR-0027, the springs of the button (ADR-0026), a rack mount, a wall clip, metal parts, injection moulding.

## 2. Constraints and assumptions

- C1: only plastic in the box of 15 mm around the antenna (MECH-003). The antenna end of the board is at 180 degrees; the USB connector is at 0 degrees.
- C2: the bayonet of ADR-0014 stays. An accessory leaves the centre with the label open (MECH-006).
- C3: the largest dimension stays 65.5 mm (MECH-001 allows 66 mm). The board does not change.
- C4: printed with 0.4 mm lines, without supports. Tolerances of `housing_params.py`: 0.30 mm, small features 0.20 mm.
- A1: the shell of J1 is 8.94 x 3.26 mm with round ends, and its mouth is at radius 31.70 mm (3D model of the board, not measured).
- A2: PETG: 1.27 g/cm3, E = 1500 MPa as in plan 17. The board with parts has [12] g. A print with little infill has about half the mass of the solid model.
- A3: a USB-C plug body is at most [16] x [9] mm for common cables. This is an estimate; the envelope of the Type-C specification is 12.35 x 6.5 mm (MECH-004).

## 3. Alternatives considered

ADR-0045 compares the options for the USB opening and for the accessories, with a recommendation for each.

## 4. Technical plan

Frame: the axis of the housing, +X to the USB connector, Z up from the back face. Angles from +X, against the clock when seen from the front.

### 4.1 USB side of the base

- **Flat face.** The wall is flat at X = [31.0] mm, from Z = [2.8] to [14.0] mm and [21] mm wide. The mouth of the connector then stands [0.7] mm in front of it. The wall is thicker inside, to X = [29.9] mm, so [1.1] mm of wall stays.
- **Opening.** [10.4] x [4.8] mm with round ends, centred on the connector: a gap of 0.7 mm at the sides and 0.77 mm above and below.
- The body of the plug stays outside. The flat face is centred on the connector and takes a body of up to [16] x [9] mm with 1.1 mm to spare above and below.

### 4.2 Holding the board

The review of revision 1 showed that a push of 20 N on the plug bent the spring hook and moved the connector behind the flat face. So the parts that stop the push and the parts that hold the board down are now separate.

| Part | Place (degrees) | Task |
|---|---|---|
| Two solid stops, 6 mm wide, up to 0.2 mm below the top of the board | [128] and [232] | Take the push on the plug. Gap [0.2] mm |
| Two solid lips over the edge | +30 and [-30] | Hold the board down beside the connector |
| Two spring hooks | 150 and 270 | Hold the other side down |
| Two more posts | [+17] and [-17] | Support the board below the connector |
| Key of radius [1.2] mm in the notch of the board | 90 | The board fits in one position only |

- **Spring hook:** a finger along the wall, [1.0] mm thick, [5.4] mm high and [12.5] mm of free length, with [0.7] mm of space behind it. It bends in the plane of the print layers. For a bend of 0.6 mm the strain is 0.6 % and the stress about 9 MPa (E = 1500 MPa); the assumed limit across layers is 20 MPa.
- **No play:** each lip and hook has a crush rib of [0.3] mm on its lower side, because the free height above the board is 0.4 mm.
- The board has no pads at the new places: checked in the board file for the posts at 17 degrees and for the lip at -30 degrees. The hooks use the places that the board keeps free. The stops touch only the edge.
- **Assembly:** connector first, other side up, then down until the hooks click. In the model this path has no overlap from 30 degrees to 0 degrees, with the hook noses bent away. The steps were 0.5 to 4 degrees.

### 4.3 The shared interface

- The lugs of `accessory_ring` in `bayonet_geometry.py` stay in place. Their arc grows from 20 to [26] degrees (`BAY_LUG_ARC_DEG`; the entry is 30 degrees), because the calculation of 4.8 needs it. All accessories use them.
- **Release tab (MECH-007 asks for it; it is not in the model today).** The accessory has a spring strip of [6.4] x [1.6] mm along a radius with a nub of [0.55] mm. After the turn of 30 degrees the nub falls into a pocket in the back face at radius [25] mm. There are 3 pockets, one for each lock position, [3.2] x [3.0] mm and [0.9] mm deep. Its free length is [17] mm from the inner edge of the ring. For the screw ring the strip ends [5] mm outside the housing. For the head it ends behind the housing, so it cannot be seen from the front. Pull it back to release.
- The floor above the pocket keeps 1.1 mm.

### 4.4 Style, and accessory 1: screw ring

**Style for all accessories:** the round shape of the light comes back in each part; edges that a person sees or touches have a radius of 1.5 to 5 mm; one dark colour, as the base; from the front, only what must be there is visible.

The screw ring is one part, [5] mm thick, the diameter of the housing. Three holes for a countersunk screw of [4] mm at radius [25.8] mm. In each lock position they are at 0, 120 and 240 degrees of the housing, so a screw head of 8.4 mm is at least 16.8 mm from the antenna end of the module in the model. The centre is open. Tape in place of screws is not part of this plan: nothing is known about its strength when warm.

### 4.5 The head for accessories 2 and 3

One generator makes the head for both: a ring of [56] mm with the lugs and the tab, and a flat arm. It prints flat, lugs up. The arm points to -90 degrees of the housing, so **the cable leaves to the side**. An arrow on the head shows where the cable goes, because the light also locks in two other positions.

| | Desk stand | Monitor mount |
|---|---|---|
| Arm | [18] mm wide, end at [47] mm from the centre | The ring flows into a neck of [26] mm wide, end at [35.5] mm |
| Joint | A slot in the turning plate, with a click edge | A slot in the front part, with a click edge |

### 4.6 Accessory 2: desk stand

- Three parts: head, turning plate of [60] mm, foot of [90] mm. The face of the light is [40] degrees from horizontal. The centre of the button is 46 mm above the desk and 2 mm behind the axis. All parts together have 112 g in a solid print, the light included.
- The turning plate has a cone seat in the foot and a snap edge below. It turns by hand and stops after [150] degrees to each side, so the cable cannot wind up.
- **Why so low.** The first concept (70 degrees, 84 mm high) and the second one (55 degrees, 52 mm high, 1.4 N) tipped when a person pushed the button, which needs 2 to 5 N (MECH-010). At 40 degrees the line of a push on the centre goes through the foot. A push of 5 N at the edge of the button (9 mm) also does not tip a solid print; with half the mass it is at the limit (a moment of 4 Nmm). So the parts are printed solid, or get a weight.
- **It can slide.** A push of 5 N gives 3.2 N sideways and 3.8 N down, so the foot needs a friction value of about 0.65. The foot has a ring-shaped recess for a **non-slip ring**, which is part of the accessory.
- **Cable:** a slot in the edge of the turning plate holds the cable [9] mm above the desk. A pull there tips the stand at about 5 N; a pull at the plug itself at 1.2 N.

### 4.7 Accessory 3: monitor mount

- **Look:** the light stands 4 mm above the monitor. From the front a person sees the light and a small round lip of [30] x [5] mm. All other parts are behind it.
- Three parts: the head, whose ring flows into the neck; a front part with the lip, a thin plate of [2.6] mm and a round socket behind the light; a rear jaw with a round end, [30] mm deep and [30] mm wide, on a tongue of [14] mm.
- It fits an edge from [8] to [40] mm thick. In the model the parts have no overlap at 8, 20 and 40 mm.
- The jaw locks in teeth of [1] mm; soft pads of [1] mm on the lip and the jaw take the rest of the play.
- A push of 5 N on the button, 37 mm above the edge, gives about 8 N at the jaw and 13 N at the lip. That is 0.09 MPa on the pad of the lip.
- **Limits, for the guide:** the frame around the picture must be at least [5] mm wide, else the lip presses on the picture. No strongly curved or sloped rear. No vent in the top edge at that place.

### 4.8 Non-functional

- **Safety:** the light can fall from a wall or a monitor. A pull of 10 N on the cable, away from the wall and 20 mm outside the housing, gives up to 13 N on the lug nearest the cable (head of 56 mm). MECH-008 gets two values from this: [15] N at that point, and [60] N straight, for three lugs. At 15 N the lip of the groove has a stress of about 21 MPa with lugs of 26 degrees. A harder pull may open the interface; nothing may break off with a sharp edge.
- **Hard push:** draft MECH-011 has a push of 20 N on the button. The stand then tips or slides, and the monitor mount may move. That is allowed, without damage. The guide says to hold the light with the other hand while the plug goes in.
- **Heat:** the screw ring and the head cover the back. The accessories do not touch the lid. TC-213 and TC-305 must also run with an accessory (M9).
- **Radio:** plastic near the antenna. TC-303 already asks for the range test with an accessory.
- **Making:** no supports, no glue, no metal except the screws of the owner of the wall.

## 5. Detailed implementation plan

| File | Change |
|---|---|
| `mech/analysis/housing_params.py` | The values of 4.1 to 4.3 |
| `mech/analysis/accessory_params.py` | The values of 4.4 to 4.7 |
| `mech/freecad/usb_side.py` | Flat face, opening, two posts, one lip, two stops, two spring hooks, key. Library for `housing.py` |
| `mech/freecad/housing.py` | Uses it; board, plug and shell checks |
| `mech/freecad/bayonet_geometry.py` | Pockets in the base, release tab for an accessory |
| `mech/freecad/accessory.py` | Lock check with the tab |
| `mech/freecad/accessory_screw_ring.py`, `accessory_head.py`, `accessory_desk_stand.py`, `accessory_monitor_mount.py` | One generator for each; STEP files in the build folder |
| `mech/freecad/coupons.py` | Coupons: spring hook, tab with one lug sector, USB corner with a part of the board edge |
| `mech/analysis/check_tolerance.py`, `check_accessories.py` | Stacks of the mouth and of the opening; load of the plug on the stops; tipping and sliding; lug load; hook strain; force and strain of the tab; forces of the monitor mount; screw distance |
| `mech/analysis/test_*.py` | Tests of the checks |
| `mech/analysis/render_views.py`, `mech/render_readme_images.sh` | Pictures of the accessories |
| `docs/site/explanation/housing.md`, new `docs/site/how-to/mount-lumnal.md`, `docs/user/glossary.md` | Explanation and guide, with the status "not printed yet" |
| `docs/regulatory/applicability.md`, `compliance-matrix.md`, `technical-file/`, `docs/risk/risk-register.md`, `CHANGELOG.md` | Section 8 |

Order: values and checks with tests, base, interface, screw ring, head, stand, monitor mount, coupons, documents, independent review.

## 6. Test and verification plan

| ID | Test | Requirement |
|---|---|---|
| M1 | Model: base against board, J1, plug of 12.35 x 6.5 mm, plug body of 16 x 9 mm, lid, disc: no overlap | MECH-004, MECH-016 |
| M2 | Model: the board goes in, from 30 degrees to 0 in steps of 0.5 degree, with the largest board (+0.2 mm); overlap only at the spring hooks, at most their bend | MECH-009 |
| M3 | Check: position of the mouth (radial, vertical, turn) against the flat face and the opening; a push of 20 N goes to the stops; 10 N across the plug on lips and posts; hook strain; wall and floor at least 2 lines (0.8 mm) | MECH-004, MECH-009 |
| M4 | Model: each accessory in entry and lock position, pull blocked, turn back blocked by the nub, all 3 positions. Check: tab strain, finger force, turning moment that releases it, load of a lug | MECH-007, MECH-008 |
| M5 | Check: tipping and sliding of the stand for a push of 5 N at each point of the button, up to 15 degrees out of square, for each turn of the plate, with the ring of the foot as support; a pull at the cable slot | MECH-017 |
| M6 | Model: jaw at 8, 20 and 40 mm; no overlap of the light with the monitor. Check: forces on lip and jaw | MECH-018 |
| M7 | Model: distance from each screw to the antenna box, in 3 lock positions | MECH-003, MECH-019 |
| M8 | Check: largest dimension 65.5 mm; label area free | MECH-001, MECH-006 |
| M9 | Print: coupons, then [3] housings and each accessory: TC-304, TC-307, TC-308, TC-309, TC-383 to TC-386; with an accessory: TC-213, TC-303, TC-305. The procedures of these test cases are written before the print | all |

M1 to M8 run in CI (`scripts/ci_mech.sh`). **M9 needs a printer; the assistant cannot run it.** No strength, feel or fit is shown before M9.

### Results of the concept model (2026-12-25, FreeCAD 1.1.4, throwaway script)
No overlap: base with board, shell of J1, lid, disc, plug and plug body of 16 x 9 mm; light with head, turning plate, foot and front part; jaw at 8, 20 and 40 mm. The board goes in without overlap (4.2). The present base overlaps the plug body of 16 x 9 mm by 11.7 mm3. Locked ring: overlap 0; a pull of 0.5 mm and a turn back of 5 degrees are blocked. **Not in the model:** crush ribs, click edges, stop of the turning plate, cable slot, recess for the non-slip ring, lugs of 26 degrees, arrow. Not checked: tolerances.

## 7. Risks and open questions

- RISK-069 (the light falls or tips). Existing risks of the interface: see MECH-007 and MECH-008 in the risk register.
- The spring hook prints as a bridge of 12 mm above the floor. The coupon shows if that is clean. Fallback: ribs in the lid that hold the board down.
- The lip of the bayonet groove is [0.4] mm thick, one of the weakest places. The coupon of ADR-0014 decides.
- **Q1:** approve ADR-0045: flat face with a small opening, and one shared head for the stand and the monitor mount? Recommended.
- **Q2:** approve MECH-016 to MECH-019 and the amendments of MECH-004 and MECH-008?
- **Q3:** the cable leaves to the side on the stand and the monitor. Is that acceptable? It keeps the stand low and stable.

## 8. Rollout / rollback and traceability

New: ADR-0045, MECH-016 to MECH-019, TC-383 to TC-386, RISK-069. Amended: MECH-004, MECH-008. The `regulatory-check` skill runs after the change: the marks on the label, the accessories in the technical file, small parts, and the general product safety of the mounts. The old housing stays in the history of the repository; no housing was printed for a user.
