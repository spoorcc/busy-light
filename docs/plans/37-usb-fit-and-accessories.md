# 37 -- USB fit of the housing, and three accessories (design doc)

- **Status:** Approved (owner, 2026-12-25, `docs/journal/2026-12-25-owner-approval-plans-36-37.md`), revision 5 (after three reviews and the remarks of the owner on the look and the cable).
- **Date:** 2026-12-25  **Owner:** Ben Spoor  **Author:** the assistant (Elephant)
- **Area:** mech
- **Requirements addressed:** MECH-001, MECH-003, MECH-004, MECH-006 to MECH-009 (Approved); MECH-016 to MECH-019 and the amendments of MECH-004 and MECH-008 (Draft, for approval with this plan)
- **EGM review record:** RV-049. **Decision record:** ADR-0045 (Proposed)

## 1. Problem definition

The owner asked on 2026-12-25 for two things: a housing in which the USB connector fits well, and two or three accessories:
1. a simple ring with screw holes, on which Lumnal mounts with a turn;
2. a desk stand on which Lumnal can turn;
3. a mount for the top of a monitor.

The owner saw pictures of the first concept on the same day and called the monitor mount angular and ugly. The owner asked for still more round shapes after the second one. Revision 4 has the third shape, and one style for all three accessories (4.4).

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

- **Flat face.** The wall is flat at X = [31.0] mm, from the back face to Z = [14.0] mm and [21] mm wide. An angled plug can then point to the back; with a face that starts at Z = 2.8 mm it hit the wall in the model. The mouth of the connector then stands [0.7] mm in front of it. The wall is thicker inside, to X = [29.9] mm, so [1.1] mm of wall stays.
- **Opening.** [10.6] x [5.0] mm with round ends, centred on the connector: a gap of 0.83 mm at the sides and 0.87 mm above and below. With the rule of `check_tolerance.py` (opening less 0.30 mm, less the part, at least twice the stack of 0.6 mm) the reserve is 0.16 mm and 0.24 mm.
- A push across the plug goes to the key, the stops and the lips of 4.2. The connector then moves at most 0.57 mm (calculated from the gaps of 0.2 mm), so it does not touch the opening. MECH-016 has a limit of [0.7] mm for this direction.
- The body of the plug stays outside. The flat face is centred on the connector and takes a body of up to [16] x [9] mm with 1.1 mm to spare above and below.

### 4.2 Holding the board

The review of revision 1 showed that a push of 20 N on the plug bent the spring hook and moved the connector behind the flat face. So the parts that stop the push and the parts that hold the board down are now separate.

| Part | Place (degrees) | Task |
|---|---|---|
| Two solid stops, 6 mm wide, up to 0.2 mm below the top of the board | [128] and [232] | Take the push on the plug. Gap [0.2] mm |
| Two solid lips over the edge | +30 and [-30] | Hold the board down beside the connector |
| Two spring hooks | 150 and 270 | Hold the other side down |
| Two more posts | [+17] and [-17] | Support the board below the connector |
| Key of radius [1.3] mm, up to the top of the board, in the notch of the board | 90 | The board fits in one position only. It stops a turn of the board, with a gap of 0.2 mm |

- **Spring hook:** a finger along the wall, [1.0] mm thick, [5.4] mm high and [12.5] mm of free length, with [0.7] mm of space behind it. The nose is at 150 or 270 degrees, [4] mm wide; the root is at 174 or 294 degrees; the finger is from Z = [2.4] to [7.8] mm. It bends in the plane of the print layers. For a bend of 0.6 mm the strain is 0.6 % and the stress about 9 MPa (E = 1500 MPa); the assumed limit across layers is 20 MPa.
- **Nose of the hook:** 0.6 mm over the board, with a slope of 45 degrees on top, so that the board bends it. The wall behind stops it after 0.7 mm. To open: push the nose to the wall with a flat tool of [2.5] mm from above, first at 150 and then at 270 degrees.
- **No play:** each lip and hook has one crush rib in its middle, [1] mm wide and [0.5] mm high, on its lower side. The free height above the board is 0.4 mm, so the rib is crushed by 0.1 mm at nominal size.
- The board has no pads at the new places: checked in the board file for the posts at 17 degrees and for the lip at -30 degrees. The hooks use the places that the board keeps free. The stops touch only the edge.
- **Assembly:** connector first, other side up, then down until the hooks click. In the model this path has no overlap from 30 degrees to 0 degrees (steps of 0.5 and 1 degree), with a board that is 0.2 mm larger and the hook noses bent away. Without crush ribs.

### 4.3 The shared interface

- The lugs of `accessory_ring` in `bayonet_geometry.py` stay in place. Their arc grows from 20 to [26] degrees (`BAY_LUG_ARC_DEG`; the entry is 30 degrees), because the calculation of 4.10 needs it. All accessories use them.
- **Release finger (MECH-007 asks for it; it is not in the model today).** An arc-shaped strip in the ring, outside the lugs, with a nub at its end. It bends **in the plane of the layers**, so it prints without support and needs no space behind it, also on a wall.
  - Strip: radius [25.8] mm, [1.5] mm thick, [4.7] mm high, [17] mm from root to nub. The nub is [2.0] mm wide and stands [1.0] mm above the ring.
  - The back face of the base has three tracks of [1.2] mm deep, one for each lock position, from radius 23.4 to 27.0 mm. The nub enters at the start of a track, passes a narrow place, and is then behind a straight face of [0.9] mm. With a tolerance of 0.4 mm, 0.5 mm holds.
  - The strip bends 0.9 mm: strain 0.7 %, about 11 MPa, force about 1 N. A turn back pulls the strip; it does not press it. So the strip cannot buckle.
  - A thumb pad stands [1.6] mm outside the screw ring, and [2.1] mm outside the head, behind the light. To release: press the pad in and turn.
- **End of the turn:** `LOCK_DEG` becomes the lug arc plus [3] degrees. The solid stop is then 1 degree after the lock position. The ridge in the groove (`DETENT_*`) goes away.
- The floor above a track keeps 0.8 mm (2 lines), as above the groove.

### 4.4 Style, and accessory 1: screw ring

**Style for all accessories:** the round shape of the light comes back in each part; edges that a person sees or touches have a radius of 1.5 to 5 mm; one dark colour, as the base; from the front, only what must be there is visible.

The screw ring is one part, [5] mm thick, the diameter of the housing. Three holes for a countersunk screw of [4] mm at radius [25.8] mm. The box of MECH-003 reaches to X = -7.4 mm and 21.6 mm to each side. Holes at equal angles would put a screw in that box, in some position. So the holes are at 0, 75 and 285 degrees of the housing in the **marked** position: an arrow on the ring shows where the cable goes. Each screw head is then at least 10 mm outside the box. In one of the two other lock positions a screw can come near the antenna. That makes the range smaller; it is not dangerous. The centre is open. Tape in place of screws is not part of this plan: nothing is known about its strength when warm.

### 4.5 The head for accessories 2 and 3

One generator makes the head for both: a ring of [56] mm with the lugs and the tab, and a flat arm. It prints flat, lugs up. The arm points to -90 degrees of the housing, so **the cable leaves to the side**. An arrow on the head shows where the cable goes, because the light also locks in two other positions.

| | Desk stand | Monitor mount |
|---|---|---|
| Arm | [18] mm wide, end at [47] mm from the centre | The ring flows into a neck of [26] mm wide, end at [35.5] mm |
| Joint | A slot in the turning plate, with a click edge | A slot in the front part, with a click edge |

### 4.6 Accessory 2: desk stand

- Three parts: head, turning plate of [60] mm, foot of [96] mm. The face of the light is [40] degrees from horizontal. The centre of the button is 52 mm above the desk and 2 mm behind the axis. All parts together have 137 g in a solid print, the light included.
- The turning plate has a cone seat in the foot and a snap edge below. It turns by hand and stops after [150] degrees to each side, so the cable cannot wind up.
- **Why so low.** The first concept (70 degrees, 84 mm high) and the second one (55 degrees, 52 mm high, 1.4 N) tipped when a person pushed the button, which needs 2 to 5 N (MECH-010). At 40 degrees the line of a push on the centre goes through the foot. Results for a push of 5 N, with the non-slip ring (radius 46 mm) as support, the worst of all directions:

| Push | Reserve, solid print | Reserve, half the mass |
|---|---|---|
| Square, on the centre | 59 Nmm | 36 Nmm |
| Square, 9 mm from the centre | 14 Nmm | -9 Nmm: tips |
| 15 degrees out of square, on the centre | -29 Nmm: tips | -52 Nmm: tips |

So the parts of the stand are printed solid. A push that is not square can tip the stand. A person feels that and holds the light; it falls 52 mm at most.
- **It can slide.** A push of 5 N gives 3.2 N sideways and 3.8 N down, so the foot needs a friction value of about 0.65. The foot has a ring-shaped recess for a **non-slip ring**, which is part of the accessory.
- **Cable:** the owner said that a cable that is held tight stops the turn. So the cable has a loose loop, and it goes through the middle:
  - from the plug with a loop of about [30] mm spare length to a hole of [20] mm in the turning plate, 10.5 mm behind the axis;
  - below the plate to a channel at the rear of the foot, open below, with two round noses that hold the cable.
  - When the plate turns, the loop turns with it. The hole moves at most 21 mm further from the channel, and the loop gives that length. The cable on the desk does not move.
  - The hole takes the plug of the cable, so the cable goes in without tools. A plug body of up to 24 x 11 mm goes through lengthwise.
  - A pull on the cable acts 2.4 mm above the desk, so it slides the stand and does not tip it.

### 4.7 Accessory 3: monitor mount

- **Look:** the light stands 4 mm above the monitor. From the front a person sees the light and a **crescent**: a band of [7] mm that follows the circle of the light at a distance of 2 mm, with round ends. It hangs [5] mm over the frame. All other parts are behind the light.
- Three parts: the head, whose ring flows with hollow curves into the neck; a front part with the crescent and one oval, domed pod behind the light; a rear jaw, a round disc of [30] mm that flows into an oval sleeve on a tongue of [14] mm. The teeth and the spring are on the lower side, out of sight.
- The sleeve is [6] mm behind the disc, so that it passes the pod on a thin monitor.
- **Cable:** an open hook at the side of the jaw, inner diameter [5] mm with a mouth of [3.4] mm, leads the cable down behind the monitor. The cable slides in it, so a loop can stay loose.
- It fits an edge from [8] to [40] mm thick. In the model the parts have no overlap at 8.4, 20.4 and 40.4 mm. (An earlier text said the same of the second shape. That was wrong at 8 mm: the output filter hid it.)
- The jaw locks in teeth of [1] mm; soft pads of [1] mm on the lip and the jaw take the rest of the play.
- A push of 5 N on the button, 37 mm above the edge, gives about 8 N at the jaw and 13 N at the lip. That is 0.1 MPa on the pad of the crescent (133 mm2).
- **Limits, for the guide:** the frame around the picture must be at least [5] mm wide, else the lip presses on the picture. No strongly curved or sloped rear. No vent in the top edge at that place.

### 4.8 Dimensions of the accessories

All values are working values, in mm. The complete geometry, with the place of each part, is in the concept script [37-concept-model.py.txt](37-concept-model.py.txt); it runs in FreeCAD 1.1.4 on the STEP files of the present base. The generators take their values from it. Joints have a play of 0.15 on each side.

| Part | Dimensions |
|---|---|
| Ring with lugs, all accessories | Thickness 5, inner radius 14. Lugs: 3, arc 26 degrees. Finger as in 4.3, nub at 180 degrees of the housing when locked, root at about 139 degrees |
| Tracks in the base | Nub places at 180, 300 and 60 degrees when locked, 30 degrees less at the start |
| Screw ring | Outer radius 32.75. Holes: diameter 4.2, countersink 90 degrees to 8.4, radius 25.8 |
| Arrow, screw ring and heads | 4 long, 0.4 deep, on the visible side, at the angle of the connector |
| Stand: head | Outer radius 28, arm 18 x 5, end 47 from the centre |
| Stand: turning plate | Radius 30, from 4.4 to 15 above the desk; cone from radius 25 at height 6 to radius 30 at height 11; slot for the arm at 40 degrees, its lower end 5.6 above the desk; snap edge of radius 26, height 1.2, with 4 slits of 2 wide and 4 deep; hole of radius 10, 10.5 behind the axis, upper edge radius 2 |
| Stand: foot | Radius 48, height 11, upper edge radius 4; cone seat with 0.3 play; recess of radius 27, height 5.9 |
| Stand: stop of the turn | A tooth of 8 degrees on the snap edge against a block of 52 degrees in the recess: 150 degrees to each side |
| Stand: cable channel | In the foot at the rear, 5.2 wide, 5 high, round at the top, open below; two noses of radius 1.1 leave a mouth of 3.8 |
| Stand: non-slip ring | Printed in TPU, radius 37 to 46, 1.6 thick, in a recess of 0.8, with a gap at the channel. It is a press fit with 0.2 of excess width |
| Monitor: head | Outer radius 27.5, hollow curves of radius 12.9 into a neck of 26 at 35.5 from the centre |
| Monitor: front part | Crescent from radius 35 to 42 around the axis of the light, 58 degrees, ends round, 2.2 thick; pod: half an ellipse of 36 x 21.4, 10.4 high, upper edge radius 4; the back of the light is 3 behind the front edge of the monitor |
| Monitor: tongue | 14 x 4, end 60 behind the front edge, round; teeth on the lower side, pitch 1, depth 0.8, width 6 |
| Monitor: jaw | Disc of radius 15, centre 17 below the edge, 2.6 thick; sleeve 21 x 15 x 10.8, 6 behind the disc; spring 6.2 wide between two slits of 0.7, with a round grip; cable hook at the side: inner diameter 5, wall 1.8, height 5, mouth 3.4 to the rear, with a slope of 45 degrees below it |
| Click edges of the arm joints | 0.3 high, over the full width, 3 from the end of the arm, slope 45 degrees; in the coupon first |

### 4.9 The cable

The owner asked on 2026-12-25 for an angled USB cable. The direction of the angle is important:

| Use | Plug at the light |
|---|---|
| Desk stand, monitor mount | Angled **up/down**: the cable leaves at right angles to the flat side of the plug, to the back. A plug angled left/right points along the housing and does not fit this path |
| Screw ring on a wall | Straight, or angled left/right. There is no space for an angle to the back |

Needs: USB-C at the light, USB 2.0 data (for the setup and the programming), 3 A, 1 m to 2 m, cable of at most 4.5 mm, plug body at most [16] x [9] mm at the flat face and [24] mm long to the back. A thin, soft cable is better than a fast one.

Candidate: Delock 80034 (USB-C to USB-C, 1 m, "angled up/down", 60 W; EUR 13.70 at HardwareWebwinkel.nl in a search result of 2026-12-25). It is a 10 Gbit/s cable, so it can be stiff. **Not checked:** the pages of the shops could not be opened from the work environment; the size of the plug, the diameter of the cable and whether one or two ends are angled are not known. Measure one cable before the print.

### 4.10 Non-functional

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
| `mech/freecad/usb_side.py` | New posts and lips get their own constants: `HOOK_DEG` and `POST_DEG` stay equal to `POST_AZ` of the board. Flat face, opening (replaces the window constants, `usb_window()` and `window_z()`), two posts, one lip, two stops, two spring hooks, key. Library for `housing.py` |
| `mech/freecad/housing.py` | Uses it; board, plug and shell checks |
| `mech/freecad/bayonet_geometry.py` | Tracks in the base, release finger for an accessory, stop |
| `mech/freecad/accessory.py` | Lock check with the finger |
| `mech/freecad/accessory_screw_ring.py`, `accessory_head.py`, `accessory_desk_stand.py`, `accessory_monitor_mount.py` | One generator for each; STEP files in the build folder |
| `mech/freecad/coupons.py` | Coupons: spring hook, finger with one lug sector and a track, USB corner with a part of the board edge, arm joint, jaw teeth |
| `mech/analysis/check_tolerance.py`, `check_accessories.py` | Stacks of the mouth and of the opening; load of the plug on the stops; tipping and sliding; lug load; hook strain; force and strain of the finger; forces of the monitor mount; screw distance |
| `mech/analysis/test_*.py` | Tests of the checks |
| `mech/analysis/render_dump_mesh.py`, `render_views.py`, `mech/render_readme_images.sh` | Pictures of the accessories |
| `docs/site/explanation/housing.md`, new `docs/site/how-to/mount-lumnal.md`, `docs/user/glossary.md` | Explanation and guide, with the status "not printed yet" |
| `docs/regulatory/applicability.md`, `compliance-matrix.md`, `technical-file/`, `docs/risk/risk-register.md`, `CHANGELOG.md` | Section 8 |

Order: values and checks with tests, base, interface, screw ring, head, stand, monitor mount, coupons, documents, independent review.

## 6. Test and verification plan

| ID | Test | Requirement |
|---|---|---|
| M1 | Model: base against board, J1, plug of 12.35 x 6.5 mm, plug body of 16 x 9 mm, lid, disc: no overlap | MECH-004, MECH-016 |
| M2 | Model: the board goes in, from 30 degrees to 0 in steps of 0.5 degree, with the largest board (+0.2 mm); overlap only at the spring hooks, at most their bend | MECH-009 |
| M3 | Check: position of the mouth (radial, vertical, turn) against the flat face and the opening; a push of 20 N goes to the stops; 10 N across the plug on lips and posts; hook strain; wall and floor at least 2 lines (0.8 mm) | MECH-004, MECH-009 |
| M4 | Model: each accessory in entry and lock position, pull blocked, turn back blocked by the nub, a further turn of 3 degrees blocked, the finger bends at most 1.1 mm on the way, all 3 positions. Check: strain and force of the finger, load of a lug | MECH-007, MECH-008 |
| M5 | Check: tipping and sliding of the stand for a square push of 5 N at each point of the button, for each turn of the plate, solid print, with the non-slip ring as support: no tipping. The push 15 degrees out of square is reported, without a limit; a pull at the cable channel | MECH-017 |
| M6 | Model: jaw at 8, 20 and 40 mm; no overlap of the light with the monitor. Check: forces on lip and jaw | MECH-018 |
| M7 | Model: distance from each screw to the antenna box, in 3 lock positions | MECH-003, MECH-019 |
| M8 | Check: largest dimension 65.5 mm; label area free | MECH-001, MECH-006 |
| M10 | Model: the plate turns 150 degrees to each side and stops; the arm, the snap edge and the jaw teeth hold a pull (overlap at 0.5 mm of pull); an angled plug and a cable of 4.5 mm have a free path; the spare length of the loop for each turn of the plate | MECH-017, MECH-018 |
| M9 | Print: coupons, then [3] housings and each accessory: TC-304, TC-307, TC-308, TC-309, TC-383 to TC-386; with an accessory: TC-213, TC-303, TC-305. The procedures of these test cases are written before the print | all |

Pass limits: overlap below 0.001 mm3 with the largest board and with the plug moved by the stack; movement of the mouth at most 0.5 mm, across the plug 0.7 mm; stress at most 20 MPa; at least 0.4 mm of nub; at least 45 degrees for each surface without support, or a bridge of at most 13 mm. The spring hook is an exception: it starts 0.4 mm above the floor and the coupon decides. M1 to M8 and M10 run in CI (`scripts/ci_mech.sh`). **M9 needs a printer; the assistant cannot run it.** No strength, feel or fit is shown before M9.

### Results of the concept model (2026-12-25, FreeCAD 1.1.4, the script of 4.8)
- No overlap: base with board, shell of J1, lid, disc, plug and plug body of 16 x 9 mm; light with head, turning plate, foot and front part; jaw at 8.4, 20.4 and 40.4 mm. The present base overlaps the plug body of 16 x 9 mm by 11.7 mm3.
- The board goes in without overlap (4.2).
- Locked ring: overlap 0 in all 3 positions. A pull of 0.5 mm, a turn back of 2.5 degrees and a further turn of 3 degrees are blocked. On the way the nub touches the narrow place from 18 to 27 degrees; there the finger bends.
- Angled plug of 10.9 x 10.5 x 17.8 mm: no overlap with base, head, plate and front part. A cable of 3.8 mm has a free path; it touches only the edge of the hole. The smallest bend radius of the drawn path is 8 mm on the stand and 12 mm on the monitor mount.
- Screw heads: 10.3 mm outside the box of MECH-003 in the marked position.
- **Not in the model:** the movement of the cable when the plate turns, crush ribs, slopes of the hooks, click edges, arrow, pads; the teeth have a pitch of 2 mm there. **Not checked:** tolerances, apart from the size of the board.

## 7. Risks and open questions

- RISK-069 (the light falls or tips). Existing risks of the interface: see MECH-007 and MECH-008 in the risk register.
- The spring hook prints as a free end of 12 mm, 0.4 mm above the floor. The coupon shows if that is clean. Fallback: ribs in the lid that hold the board down.
- The lip of the bayonet groove is [0.4] mm thick, one of the weakest places. The coupon of ADR-0014 decides.
- **Q1:** approve ADR-0045: flat face with a small opening, and one shared head for the stand and the monitor mount? Recommended.
- **Q2:** approve MECH-016 to MECH-019 and the amendments of MECH-004 and MECH-008?
- **Q3:** the plug is at the side of the light on the stand and the monitor. With an angled plug the cable goes to the back at once. Is that acceptable?

## 8. Rollout / rollback and traceability

New: ADR-0045, MECH-016 to MECH-019, TC-383 to TC-386, RISK-069. Amended: MECH-004, MECH-008. The `regulatory-check` skill runs after the change: the marks on the label, the accessories in the technical file, small parts, and the general product safety of the mounts. The old housing stays in the history of the repository; no housing was printed for a user.

## 9. Notes of the implementation (2026-12-25)

The generators of section 5 exist. The work showed errors in the concept model. The approved intent stays; these details differ from sections 4.1 to 4.8. The files `housing_params.py` and `accessory_params.py` have the values that count.

| Note | Concept | Now | Reason |
|---|---|---|---|
| N1 | Flat face at X = 31.0, mouth 0.7 mm in front | 31.2, 0.5 mm in front | With the play of the board the mouth is at -0.07 to +1.07 mm. The approved range is [0] to [1] mm; the print decides |
| N2 | The click edge of the turning plate bends into the foot | A separate open **clip ring** in a groove of the plate. It also has the tooth that ends the turn. The stand has 4 printed parts and the non-slip ring | The edge was solid: it could not bend by the necessary 0.7 mm |
| N3 | The seats and recesses of the stand have flat ceilings | Slopes of 45 degrees | Print without supports |
| N4 | Plate 4.4 mm above the desk | 4.7 mm, and 0.8 mm more from the non-slip ring. The button is 54 mm high | Space for a cable of 4.5 mm |
| N5 | Slot for the neck of the monitor mount without a wall in front | A front wall of 4.2 mm, and a rib in the middle of the slot; the neck has a slit for it | Nothing stopped the neck to the front, and the bridge in the print was 26 mm |
| N6 | Tongue 14 mm wide, end at 60 mm | 12 mm, 64 mm | Bridge of at most 13 mm; the pawl must reach the last tooth on a 40 mm monitor with pads |
| N7 | Pawl on a strip 3 mm thick | Spring of 1.4 mm thick and 12.5 mm long | The thick strip would have a strain of about 3 % |
| N8 | Sleeve of the jaw starts square | Slope of 45 degrees at its front | Print without supports |
| N9 | Arrow 4 mm long | 2.4 mm long, 4 mm wide | The screw heads need the space |

Exceptions to the limits of section 6:
- The slot of the arm leans 40 degrees, so its ceiling is 50 degrees from the vertical, not 45. The coupon shows if it is clean.
- The lips, the hooks and the lugs have flat undersides of up to 1.2 mm.
- The lip of the groove has a stress of 22 MPa. That stress is in the plane of the layers, so the check uses an assumed limit of 30 MPa for it, and 20 MPa across the layers.
- An angled plug and its cable on a monitor thinner than about 15 mm are not checked.

Results: [mech-usb-and-accessories.md](../verification/reports/mech-usb-and-accessories.md).
