# 17 -- Centre button in the housing model (design doc)

> **Path note of 2026-12-07 (plan 18 S2):** `hw/kicad/spike-gate/` moved: the board to `hw/kicad/v0/` (`busy_light_v0.*`), the generators and drivers to `hw/kicad/gen/`, the tests to `hw/kicad/tests/`, the models to `hw/kicad/sim/`. The old paths in this plan resolve through `hw/kicad/path-map.tsv`.
> **Names (note of 2026-12-07, plan 20):** see the plan 20 rename map (`docs/plans/20-version-free-names-one-board.md`, S3 item 2) and `hw/kicad/path-map.tsv`; the profile `r58r8` and the `P1` switch are gone.

- **Status:** Draft (revision 2 of 2026-12-07: revision 1 plus the resolutions of two goldfish reviews, section 9; not approved by the owner. The model and coupons of section 5 were built in the same session, before approval, at the request of the working session: see the journal `docs/journal/2026-12-07-centre-button-mechanics.md`)
- **Date:** 2026-12-07  **Owner:** Ben Spoor (author: assistant)
- **Area:** mech
- **Requirements addressed:** MECH-004 (Approved: finger access to the button), MECH-015 (Approved: sharp border of the centre button), MECH-002 and MECH-003 (Approved, read for constraints); MECH-010 to MECH-013 (Draft, entered from plan 09 section 4.7 with this plan; not approved, so nothing below is built against them)
- **Decisions used:** ADR-0026 (Accepted for the working direction: S2, Omron B3U-1000P at the board centre; disc, support and coupon gate open), ADR-0027 (Accepted: disc of about 11 mm radius, translucent, lit by 4 LEDs; construction A), plan 09 (Draft; sections 3.4, 4.1, 4.6, steps 3 and 5)
- **EGM review record:** section 9 (one antagonistic and one readiness goldfish, 2026-12-07; no `docs/reviews/` record, see section 9)

> **Note of 2026-12-07 (after revision 2; not a revision of the plan):** the generators now make the 65.5 mm housing of the stored r58r8 board (`housing_params.py`, `test_housing_r58.py`). A5 and the R2/R13 row no longer hold: `MOD_STANDIN_L` is the whole module (16.6 mm) and the board, J1 and the ring LEDs are stand-ins too. A2 holds with the hooks at 30, 150 and 270 degrees. Construction A (A4) is still not built. Same day, owner: "the stem to the bottom seems too weak and fragile": `PLUNGER_R` [2.0] mm (was [1.0]) with a cone of radius `PLUNGER_ROOT_R` [3.5] mm and height `PLUNGER_ROOT_H` [1.5] mm into the plate; section 4.4 still names the old value. The larger column shades the centre of the disc a little more (the actuator shadow is not modelled, ADR-0027).

## 1. Problem definition
The stored board is revision 8 (`hw/kicad/spike-gate/board-p1/`): SW1 is an Omron B3U-1000P at the board centre (footprint
`Button_Switch_SMD:SW_SPST_B3U-1000P` at (40, 40), rotation 0, front side; `SW1_POS_R58 = (0.0, 0.0)` in `src/pcb_full.py`).
The housing model had the side hole of plan 05 (`BTN_D` 7.0 mm, `BTN_DEG` 240, `BTN_Z_ABOVE_PCB` 1.0 in `mech/analysis/housing_params.py`;
the cut in `mech/freecad/housing.py`). The side hole has no switch behind it any more, and the board centre has no finger access.
This plan moves the button into the lid: a centre disc, its gap, retention, overload stop, a plunger onto the B3U actuator and the
wall ring of ADR-0027, plus the coupons of plan 09 step 3 that still apply.

Out of scope: the disc support springs (ADR-0026 leaves them open; coupons only), the board (plan 09 step 4: no file under `hw/` changes),
the 65.5 mm round housing with construction A (plan 05 revision; the generators keep the 53 mm concept B values, `test_the_generators_keep_the_46_mm_values_until_the_plan_05_revision`),
firmware, user documentation, approval of any requirement.

## 2. Constraints, facts and assumptions
Facts read from the repository (not measured):
- F1 SW1 is on the housing axis. The four centre LEDs D33 to D36 sit at r = 6.4 mm on the 45 degree diagonals; 0603 capacitors (C51 to C54) at r = 8.4 mm; the nearest
  front-side parts outside them are 0402 parts at r = 13.42 mm (R8, R26) and 13.45 mm (R12); TP2 at r = 2.24 mm is on the back. The module U9 runs from r = 11.9 mm (inner end) to the board edge on the -X side,
  body half width 6.6 mm, top at Z 9.0 (2.4 mm above the PCB top).
- F2 B3U-1000P (`hw/evidence/parts/sw-b3u-1000p.yaml`): body 3.0 x 2.5 mm, operating force 1.50 +- 0.49 N, pre-travel 0.15 +0.2/-0.1 mm, plunger diameter 1.5 mm (drawing, not text-checked),
  height 1.6 mm to the plunger top (type table), 1.2 mm in the headline. No total travel, no over-travel, no force-travel curve.
- F3 Z chain of the model (`housing_params.py`): PCB top Z 6.6, LED top 7.25, lid underside 15.25, lid plate 1.2 mm, lid top 16.45. The hook lip is 0.4 mm above the board top (`housing.py`).
- F4 Owner decision D10 of plan 09 (2026-11-28) reverses D7: the disc is translucent and lit by the 4 centre LEDs; radius about [11] mm. The "dark disc", its opaque coupon and its transmission limit of plan 09 section 4.4 are void.
  The light requirement at the button border is MECH-015 (Approved): ring light must not reach the disc and centre light must not reach the cap.
- F5 MECH-003: plastic only; the disc, plunger, stop ring and wall ring are plastic.

Assumptions (goldfish: challenge):
- A1 B3U free travel beyond the plunger top to the body top is [0.4] mm (1.6 - 1.2 mm, two readings of one sheet). Not measured.
- A2 The board is located radially by three hook arms at 120 degrees with [0.2] mm clearance each, as in the 46 mm model (hook arm at `HOOK_R` + 0.2); a shift between two hooks is then 0.2 / cos 60 = 0.4 mm. The 65.5 mm housing is not designed yet.
- A3 PETG E = 1500 MPa (plan 09 A2); FDM +-0.30 mm on features, +-0.20 mm on small features (`TOL_FDM`, `TOL_FDM_FINE`).
- A4 Construction A of ADR-0027: the cap around the aperture and the wall ring are opaque; the disc is translucent. The 53 mm model has one concept B lid; the model shows the geometry only, not the material.
- A5 The B3U, the module end and the centre LEDs are placed in the 53 mm model as stand-ins near the axis only (`MOD_STANDIN_L` 6.0 mm of the module from its inner end), because the 58.5 mm board does not fit the 53 mm housing.

## 3. Alternatives considered
### 3.1 Retention and overload stop of the separate disc (the disc goes in from below: its flange is wider than the aperture)
| Option | Idea | Verdict |
|---|---|---|
| R1 Flexible catches on the wall ring | Three inward catches; the flange snaps past them from below | Rejected: a closed wall ring does not flex; slots to make it flex leak light (MECH-015) |
| R2 Bayonet flange | Notched flange, three lugs, turn 60 degrees | Rejected: the notches leak light and a turned-back disc falls out |
| **R3 Split stop ring** | The disc goes in from below; a split ring (slot [2.0] mm) is squeezed, pushed into the bore and springs out so that three bumps engage a groove of the bore; the flange stops on it after the stop travel | **Chosen**: the ring is inside the light barrier, so its slot does not leak to the cap; a closed ledge of 1.4 mm under the flange carries the [20] N overload |
| R4 Do nothing | Keep the side hole | Rejected: no switch behind the hole (F1), ADR-0026 |

### 3.2 Support of the disc (open in ADR-0026; coupons only)
- M1 Three compliant bridges (plan 09): F = OF + 3 k x. Arm coupons measure k (section 4.6).
- M0 Free disc on the switch only: a press at radius r rocks the disc about the far flange contact (radius about 11.7 mm), so F = OF x 11.7 / (11.7 + r):
  1.50 N at the centre, 0.85 N at r = 9 mm (0.57 to 1.13 N with the tolerance), below the [2] N working minimum, and nothing holds the disc against the lid at rest (it can rattle by the stop travel).
  Not chosen; listed because it has the shortest visible travel (about 0.26 mm at r = 9 mm).
- The model shows no spring: the disc is drawn at rest with the flange against the lid underside.

### 3.3 Plunger to switch (plan 09 section 3.4)
- P1 Rigid plunger with a fixed length. Section 4.4 shows it cannot close: the B3U leaves [0.05] mm between the largest click travel (0.35 mm) and its body (A1), against a vertical chain of +-1.01 mm worst case.
- P2 Rigid plunger, length chosen per unit (shim). Narrows the chain to the shim step, but the 0.05 mm window still does not hold the click spread. **Dropped** (review finding A8): no shim coupons.
- **P3 Compliance in series** (plan 09 mechanism b): a flexure in the plunger, so the switch may reach its end of travel and the lid stop limits the force on the switch. **Recommended**; it needs the bench values of O2 first.
- The model draws P1 as the geometry placeholder (a column with a pad).

## 4. Technical plan (working values in brackets; all in `housing_params.py`)
### 4.1 Lid aperture, disc and gap (MECH-004, plan 09 section 4.1, ADR-0027)
- Disc radius `DISC_R` [11.0] mm, gap `DISC_GAP` [0.4] mm, so aperture radius `AP_R` = 11.4 mm through the lid plate.
- Disc plate `DISC_T` = `LID_T` 1.2 mm, top recessed `DISC_RECESS` [0.3] mm below the lid top: disc top Z 16.15, plate underside Z 14.95.
- Rim: a ring from `FLANGE_R_IN` [10.0] mm to the disc radius from the lid underside up to the disc top, so the flange stays joined to a thinner plate (review finding A5).
- Flange under the lid plate from `FLANGE_R_IN` to `FLANGE_R_OUT` = `AP_R` + `FLANGE_OVERLAP` [1.0] = 12.4 mm, thickness `FLANGE_T` [0.8] mm (Z 14.45 to 15.25). It retains the disc upwards and closes the gap as a labyrinth;
  the overlap is larger than the largest disc shift (`CENTRE_CLEAR` + `TOL_FDM` = 0.7 mm), so the flange always covers the aperture.
- Bore of the wall ring `BORE_R` = `FLANGE_R_OUT` + `CENTRE_CLEAR` [0.4] = 12.8 mm. 0.4 mm is above `TOL_FDM` (bore and flange each off by half), so the disc does not bind at worst case (review finding A4).

### 4.2 Wall ring (MECH-015 border of the centre button, ADR-0027 "wall ring")
- Wall ring from `BORE_R` 12.8 to 12.8 + `WALL_RING_T` [0.8] = 13.6 mm, from the lid underside down to `WALL_RING_GAP` [1.3] mm above the PCB top (Z 7.9). The gap clears the 0402 parts at r = 13.4 mm
  (height `H_SMALL_PART` [0.5] mm) against the chain post + ledge (0.66 mm).
- Module notch: on the -X side the ring stops `MODULE_CLEAR` [1.0] mm above the module top (Z 10.0, against the chain post + ledge + module height [0.1] = 0.76 mm), over the module width plus `NOTCH_SIDE` [2.0] mm each side
  (|y| <= 8.6 mm; the module lateral chain is 1.525 mm, section 4.4).
- Light paths not closed by this geometry: under the ring foot (1.3 mm above the PCB, 0.65 mm above the LED top) and over the module through the notch (into the antenna gap, MECH-015 "no light in a gap").
  A wall foot down to the PCB needs a keep-out ring on the board (plan 09 step 4; owner decision O5). The frame coupon has the full-height ring, so a coupon on a lit board shows the leak under the foot (TC-317).
- ADR-0027 says the wall ring is "at about [11.2] mm"; with the owner's 11 mm disc, a 0.4 mm gap, a flange and a centring play the bore is at 12.8 mm. Owner decision O1.

### 4.3 Stop ring (overload, plan 09 section 4.1 "a stop inside the lid")
- Split ring from `STOP_R_IN` [11.0] to `BORE_R` - `STOP_OUTER_CLEAR` [0.15] mm, height `STOP_H` [1.0] mm, top `STOP_TRAVEL` [0.5] mm below the flange underside (Z 13.95), slot `STOP_SLOT` [2.0] mm at azimuth 0.
- Three bumps of `STOP_BUMP` [0.3] mm, `STOP_BUMP_W` [2.0] mm wide, `STOP_BUMP_H` = `STOP_GROOVE_H` - 0.1 = 0.4 mm high, at 60, 180 and 300 degrees, in an annular groove of the bore (Z 13.2 to 13.7, depth `GROOVE_DEPTH` 0.35 mm).
  The slot must close by at least 2 pi x 0.3 = 1.9 mm to pass the bumps through the bore. Mean shear in the bump roots at [20] N: 8.3 MPa against an assumed yield of 40 MPa (`stop_bump_shear_mpa`).
- The wall left behind the groove is 0.45 mm (one line); its light-tightness is a TC-317 item.

### 4.4 Plunger and switch (plan 09 section 3.4)
- Column radius `PLUNGER_R` [1.0] mm from the disc plate underside down to a pad of radius `PAD_R` and thickness `PAD_T` [0.6] mm; the pad bottom is `PLUNGER_GAP` [0.1] mm above the B3U plunger top (Z 8.3).
- Located lateral chain (`check_tolerance.BUTTON_LATERAL_LOCATED`, keys in this order): `hook_clearance` 0.40 (A2), `hook_position` 0.30, `pcb_outline` 0.075, `switch_placement` [0.10], `spigot_play` 0.65,
  `disc_in_bore` 0.70 (`CENTRE_CLEAR` + `TOL_FDM`), `tilt_walk` 0.188 (column length 6.65 mm x largest tilt (0.5 + 0.2) / 24.8), `plunger_tip` 0.30 = **2.713 mm worst case, 1.142 mm RSS** (review finding A1).
  The first five keys are the module chain `MODULE_LATERAL` = 1.525 mm. `BUTTON_LATERAL` (3.05 mm, plan 09) stays as the unlocated bound.
- `PAD_R` [2.8] mm is at least the located worst case, so the pad always covers the actuator centre; it then covers the switch body too (half diagonal 1.95 mm), whose top (Z 7.8) lies above the LED top (Z 7.25),
  so the pad cannot reach a centre LED even though the plan distance (6.4 - 1.41 - 2.8 = 2.19 mm) is below the lateral worst case.
- Stop window (`check_tolerance.button_stop_window`): chain `BUTTON_STOP` from the lid underside (disc rest contact) to the actuator top: `pcb_post` 0.36, `lid_ledge` 0.30, `disc_plunger` 0.20, `switch_height` 0.15 = +-1.01 mm worst case (0.531 RSS);
  stop travel spread `STOP_TOL` [0.20]; board float `BOARD_FLOAT` 0.4 mm (F3). rest_gap_min = gap - chain - float; click_margin = (stop - stop tol) - (gap + chain + click max);
  switch_margin = free travel - ((stop + stop tol) - rest_gap_min). With the working values: click margin -1.16 mm, switch margin -1.61 mm, rest gap -1.31 mm: **P1 does not close**, as plan 09 section 3.4 predicted,
  and with P1 the switch would be the end stop (against plan 09 section 4.1). A face-down unit can let the pad rest on the switch (MECH-012 draft).
- Light: the plunger column is in the translucent disc at the centre and may show as a spot; the centre LED centres are at r = 6.4 mm, 3.6 mm outside the pad edge, so the pad shades part of their light. Not modelled.

### 4.5 Gap evenness (plan 09 section 4.1, D8)
`check_tolerance.disc_gap_range` with `DISC_GAP_TOL`: `aperture` 0.15 (radius, half of `TOL_FDM`), `disc` 0.15, `centring` 0.40: gap 0.40 -0.70/+0.70 mm worst case, +-0.45 mm RSS.
At worst case the disc touches the aperture edge on one side. The D8 target of +-0.1 mm is not reachable in FDM (known; D9: the appearance sample uses a finer process). A larger `CENTRE_CLEAR` was needed against binding (4.1); this is the trade.

### 4.6 Coupons (plan 09 step 3, as far as it still applies)
In `mech/freecad/coupons.py`, built from the same functions as the housing (`mech/freecad/button_geometry.py`):
- One frame: a lid plate of radius `FRAME_R` [16] mm with the aperture, the groove and the full-height wall ring (no notch), so that it stands on a lit board at the model height.
- Six discs: recess 0, 0.15 and 0.30 mm (look); plate 0.8 and 1.6 mm at 0.30 mm (centre light, MECH-015); the 0.8 mm gap of plan 09 as a disc of radius 10.6 mm in the same frame.
- One split stop ring.
- Three arm coupons for M1: a hub of radius 4 mm on three radial arms of 8 mm length and 1.2 mm width to an outer ring of 2 mm width, hub and ring 2 mm thick, arm thickness 0.8, 1.0 and 1.2 mm:
  1.80, 3.52 and 6.07 N/mm per arm by `guided_beam_stiffness` at E = 1500 MPa; this spans the S2 band 2.20 to 6.69 N/mm of plan 09.
- Not made (reasons in the journal): the stand-in board with one B3U (a board, plan 09 step 4), the S3 coupons with three B3U at r = 11 mm (S3 is the fallback; with an 11 mm disc they would sit under the gap),
  the opaque disc (void by D10), the plunger length steps (P2 dropped), the compliant plunger (P3: needs O2).

## 5. Detailed implementation plan (as built 2026-12-07)
- **Files:** `mech/analysis/housing_params.py` (centre button block; `BTN_D`, `BTN_DEG`, `BTN_Z_ABOVE_PCB` removed: no `hw/` or `scripts/` file uses them, grep of 2026-12-07; `mech_outline.py` keeps its own `BTN_AZ` 240, plan 09 step 4);
  `mech/freecad/button_geometry.py` (new library like `bayonet_geometry.py`; run alone it does nothing): `aperture_cut`, `wall_ring(z_bot, notch)`, `disc(recess, plate_t, disc_r)`, `stop_ring`, `board_standins`;
  `mech/freecad/housing.py` (no side hole; lid with wall ring and aperture; parts `disc` and `stop_ring`; checks below); `mech/freecad/coupons.py` (section 4.6);
  `mech/analysis/check_tolerance.py` (`BUTTON_LATERAL_LOCATED`, `MODULE_LATERAL`, `BUTTON_STOP`, `button_lateral_chain_located`, `button_stop_chain`, `button_stop_window`, `stop_bump_shear_mpa`, `DISC_GAP_TOL`, `disc_gap_range`, `button_geometry_checks`; informational, not in `run()`);
  tests `mech/analysis/test_housing_params.py` (new) and `test_check_tolerance.py`; `mech/analysis/README.md`; `docs/requirements/mech.md` (MECH-010 to MECH-013 Draft); `docs/verification/test-cases-hw-mech.md` (stubs TC-310, TC-311, TC-313, TC-315, the numbers of plan 09 section 6); `CHANGELOG.md`; journal.
- **SW1 on the axis:** `SW_XY = (0.0, 0.0)`; the test reads the text `SW1_POS_R58 = (0.0, 0.0)` from `pcb_full.py` (that module imports `pcbnew` and cannot be imported in a plain pytest run).
- **Order:** tests first (red), then parameters, checks, geometry library, housing, coupons; then `scripts/ci_mech.sh`.

## 6. Test and verification plan
| What | Level | Pass criterion |
|---|---|---|
| `test_housing_params.py` | Unit | side-hole constants gone; SW1 on the axis; derived radii and Z values; `button_geometry_checks` empty, and each of 13 broken values gives its finding |
| `test_check_tolerance.py` additions | Unit | located lateral chain 2.713 / 1.142 mm and its ties to the housing values; stop chain 1.01 / 0.531 mm; stop window margins (working values, zero-tolerance case, board float, sum identity); gap range; bump shear; not part of `run()` |
| `housing.py` in `scripts/ci_mech.sh` | Model check (FreeCAD) | every part valid and one solid; no overlap between base, lid, disc and stop ring; switch, module-end and centre-LED stand-ins touch no part; a 1 mm probe at the old hole place (240 degrees, 1.0 mm above the PCB) is all material; pad above the switch at rest |
| `coupons.py` in `scripts/ci_mech.sh` | Model check | every coupon valid, one solid, volume above zero; discs and stop ring clear of the frame; recess values in the model; the arm stiffness printed |
| TC-310, TC-311, TC-313, TC-315 | Coupon, prototype | stubs only (MECH-010 to MECH-013 are Draft) |
Not planned now: any print, any force measurement, FEM, the r58 housing. Known gap: `freecad -c` exits 0 after an assertion error on this host, so `ci_mech.sh` does not fail on a generator assertion; the evidence is the "OK" line that each generator prints after its last assertion (journal).

## 7. Risks and open questions
- O1 Wall ring position: ADR-0027 [11.2] mm against a bore of 12.8 mm with the owner's 11 mm disc. Choices: keep the 11 mm disc with the notch over the module (recommended: it keeps the owner's disc), or a disc of about 7.8 mm radius so that the ring clears the module without a notch.
- O2 B3U total travel and bottoming force: measure on the bench (a step before TC-310, with the force gauge of plan 09 section 5 step 5) before the plunger is designed (P3).
- O3 Disc support M1 against M0 (ADR-0026 open): the arm coupons give k; the owner chooses after them.
- O4 R_use with the 11 mm disc: [9] mm (2 mm edge zone as plan 09) in the MECH-010 draft; the plan 09 [13] mm is for a 15 mm disc.
- O5 Board keep-out ring under the wall foot so the ring can reach the PCB (plan 09 step 4, hw).
- Risks: the gap can close at worst case (4.5); the notch and the ring foot leak light; the plunger spot in the lit disc; the thin wall behind the groove; the whole model sits in the 53 mm concept B housing that the plan 05 revision replaces.

## 8. Rollout / rollback and traceability
IDs: MECH-010 to MECH-013 (Draft), TC-310, TC-311, TC-313, TC-315 (stubs). No ID is approved by this plan. Rollback: restore the side-hole constants and cut from git (the fallback of plan 09 section 5 also needs a board change).

## 9. EGM review record (2026-12-07)
Two stateless goldfish (general-purpose subagents, given only the path of revision 1 and the protocol prompt). The review is recorded here and not in `docs/reviews/`, because the working session limited this task to `mech/`, this plan, `mech.md`, the test cases, the journal and the changelog; an RV record is open work.

Readiness: **NO-GO** on revision 1. Antagonistic: 1 Critical, 4 High, 4 Medium, 3 Low. Resolutions (A = antagonistic, R = readiness):
| # | Sev | Finding (short) | Resolution |
|---|---|---|---|
| A1 | Critical | Located lateral chain too small: three hooks give 0.4 mm, tilt walk is for a 2 mm plunger, disc play in the bore missing; `PAD_R` 1.9 too small | Fixed: hook term 0.4, tilt from the column length and the stop travel, `disc_in_bore` added; 2.713 mm; `PAD_R` 2.8; LED clearance argued by the switch body (4.4) |
| A2 | High | O1 recommendation against the owner's accepted value; the 10.2 mm fallback does not clear the module | Recomputed: about 7.8 mm without a notch; O1 is put as an owner choice; the recommendation keeps the owner's 11 mm disc |
| A3 | High | Light passes under the ring foot; the coupon ring was shortened | Frame coupon has the full-height ring; leak paths stated (4.2); keep-out ring is O5 |
| A4 | High | Closed stop ring cannot snap in (same flaw as R1); 0.05 mm clearance; no bump shear; `CENTRE_CLEAR` below FDM | Split ring with a 2 mm slot and a check; clearance 0.15; shear function; `CENTRE_CLEAR` 0.4 and overlap 1.0 |
| A5 | High | 0.8 mm plate disc comes apart from the flange | Rim from the flange to the disc top; every disc variant is one solid (model check) |
| A6 / R2 / R13 | Medium / High | Module stand-in does not fit the 53 mm model | `MOD_STANDIN_L` 6.0 mm (A5) |
| A7 | Medium | Board float not in the rest gap | `BOARD_FLOAT` 0.4 in `button_stop_window` |
| A8 | Medium | Shim coupons test a mechanism shown not to work; O2 has no step | Shim coupons dropped; O2 is a bench step before TC-310 |
| A9 / R1 | Medium / High | Implementation started while the plan is Draft | Not resolved by the assistant: the working session asked for the build; the owner decides on the plan (journal) |
| A10, A11 | Low | F1 incomplete; 4.4 vs 4.5 mm | F1 completed; distances corrected |
| A12 | Low | `mech_outline.py` `BTN_AZ` 240 still there | Recorded (5, journal); plan 09 step 4 |
| R3 | High | Check "wall ring clear of the module in plan" contradicts the geometry | Replaced by the notch checks (height and width) |
| R4 | Medium | TC mapping and stale deliverables | Fixed (TC-310, 311, 313, 315 as plan 09 section 6) |
| R5, R6 | Medium | Formulas and names missing | Formulas in 4.4, names in 4 and 5 |
| R7 | Medium | Source of the "SW1 on the axis" test | Text check of `pcb_full.py` (5) |
| R8 | Medium | 0.8 mm gap coupon ambiguous | Made by a 10.6 mm disc in the same frame |
| R9 | Medium | Stop ring snap-in | As A4 |
| R10 to R12 | Low | 4.4 mm, arm ring size, old-hole probe values | Fixed in 4.4, 4.6 and 6 |
No second readiness pass was run on revision 2.
