# 2026-12-07: centre button mechanics in the housing model (plan 17)

Owner request in the working session: "start with updated mechanics for the button". The owner asked for no questions for a while, so the open decisions are listed below with a recommendation.
Work by a subagent of the working session; nothing committed.

## What changed
- `docs/plans/17-centre-button-housing.md` (new, Draft revision 2): design note for the centre disc, the gap, the split stop ring, the wall ring with a notch over the module, the plunger placeholder and the coupons. Two stateless goldfish reviewed revision 1 (readiness NO-GO; antagonistic 1 Critical, 4 High). Section 9 records every finding and its resolution. No second readiness pass. No `docs/reviews/` RV record: that path was outside this task.
- `docs/requirements/mech.md`: MECH-010 to MECH-013 entered as **Draft** from plan 09 section 4.7. MECH-010 uses a press radius of [9] mm (11 mm disc) instead of [13] mm. `docs/verification/test-cases-hw-mech.md`: stubs TC-310, TC-311, TC-313 and TC-315, numbered as in plan 09 section 6.
- `mech/analysis/housing_params.py`: `BTN_D`, `BTN_DEG` and `BTN_Z_ABOVE_PCB` removed (superseded by ADR-0026); a centre button block added (SW1 on the axis, the B3U values, the disc, flange, bore, wall ring, notch, stop ring, plunger, and the stand-ins of the board).
- `mech/analysis/check_tolerance.py`: informational functions, not in `run()`: located lateral chain, stop chain and stop window, disc gap range, bump shear, `button_geometry_checks` (14 rules).
- `mech/freecad/button_geometry.py` (new library), `housing.py` (no side hole; lid with wall ring and aperture; new parts `disc` and `stop_ring`; interference with stand-ins of the B3U, the module end and the 4 centre LEDs; probe at the old hole place), `coupons.py` (frame, 6 discs, stop ring, 3 arm coupons).
- Tests: `mech/analysis/test_housing_params.py` (new), additions to `test_check_tolerance.py`. Also `mech/analysis/README.md` and `CHANGELOG.md`.
- Other users of the removed constants: none in `hw/`, `scripts/` or the tests (grep). `scripts/tests/test_panel_tabs.py` reads only `HOOK_W` and `POST_DEG`: 20 passed. `hw/kicad/spike-gate/src/mech_outline.py` keeps its own `BTN_AZ` 240 ("side-actuated button"). Left unchanged: plan 09 step 4.

## Observed (this host)
- Red first: 28 failures before the parameters existed; red again for each later change (resolutions, slot, bump height). Final result: `pytest mech/analysis` **119 passed** (pytest and ruff installed into the scratchpad, `PYTHONPATH`).
- `ruff check mech` all passed; `ruff format --check mech` 17 files formatted.
- `scripts/ci_mech.sh` with `MECH_BUILD_DIR` in the scratchpad: exit 0. accessory, coupons and housing each printed "OK"; no traceback; `check_tolerance.py` RESULT PASS.
  - Housing: base, lid, disc and stop ring do not overlap. The stand-ins are clear of every part. The old hole probe is all material. The pad is 0.10 mm above the switch.
  - Coupons: discs and stop ring clear of the frame; recess 0 / 0.15 / 0.30 mm confirmed in the model.
- Negative checks (scratch script, not kept):
  - The old hole cut leaves 0.0 of the 1.0 mm3 probe.
  - A plunger 0.3 mm too long clashes with the switch (0.53 mm3).
  - A wall ring without the notch clashes with the module (10.36 mm3).
- **Finding outside this task:** on this host `echo "assert False" | freecad -c` exits **0**, so `scripts/ci_mech.sh` does not fail when a generator assertion fails. The evidence here is the "OK" line each generator prints after its last assertion. Recommend a fix in `ci_mech.sh` (fail when a generator does not print its OK line, or when the log has a traceback). Not changed: `scripts/` was out of scope.
- `check_traceability.py`: 314 items, 0 errors, 0 warnings. `check_docs_style.py`: no findings.

## Not run
CI; any print, fit or force measurement; FEM; light model of the leak paths; README renders (`mech/render_readme_images.sh`); `reuse lint` (not installed); the full root pytest. The root `README.md` still says "button hole" (lines 101, 148, 149) and its housing images show the hole. The README belongs to the working session: run `readme-refresh` after this change.

## Conflicts found (not papered over)
1. **D7 is void.** The task named "light from the ring only, owner decision D7". The owner reversed D7 on 2026-11-28 (D10, ADR-0027): the disc is translucent and lit by 4 LEDs. The light seal is therefore the opaque wall ring of the MECH-015 border, not a dark disc. The opaque disc coupon is not made.
2. **Disc size.** Plan 09 sections 4.1 and 4.7 use a 15 mm disc and a 13 mm press radius. ADR-0027 sets about 11 mm. The model uses 11 mm and MECH-010 uses [9] mm.
3. **Wall ring.** ADR-0027 says about [11.2] mm. With the 11 mm disc, a 0.4 mm gap, a flange and a centring play, the bore is at 12.8 mm and the ring reaches 13.6 mm. The module inner end is at 11.9 mm, so the ring needs a notch over the module. That notch is a light path into the antenna gap.
4. **Plunger.** The B3U leaves about 0.05 mm between its largest click travel (0.35 mm) and its body (assumption 1.6 - 1.2 mm). The vertical chain is +-1.01 mm. A rigid plunger cannot both always click and never bottom the switch (click margin -1.16 mm, switch margin -1.61 mm). This confirms plan 09 section 3.4.
5. **Lateral chain.** Plan 09's `BUTTON_LATERAL` takes the whole wall gap. The located chain is 2.713 mm worst case, so the pad is 5.6 mm in diameter and also covers the switch body.
6. **Housing.** The housing model is still the 53 mm concept B one. ADR-0027 construction A on the 65.5 mm housing (plan 05 revision) is not built. The centre features are on the axis, so they carry over.
7. **Process.** Plan 17 is Draft and was not approved before the build. The working session asked for the build; the owner decides.

## Open owner decisions (short choices; recommendation first)
- **O1 Disc and wall ring:** (a) keep the 11 mm disc with the notch over the module (recommended: it keeps your disc size) or (b) a disc of about 7.8 mm radius without a notch.
- **O2 Plunger:** (a) measure the B3U total travel and end force on the bench first, then design a compliant plunger (recommended) or (b) a rigid plunger with a shim per unit.
- **O3 Disc support:** (a) print the three arm coupons and choose after them (recommended) or (b) choose the three bridges (M1) now.
- **O4 Wall foot:** (a) add a keep-out ring under the wall on the board in the next board revision, so the wall reaches the PCB (recommended) or (b) accept the 1.3 mm light slit and let TC-317 decide.
- **O5 Plan 17 and MECH-010 to MECH-013:** approve, change or reject (the drafts are not approved; the model and the coupons of commit `dbb4ee1` were built against Draft plan 17 in the working session, conflict 7, and are reverted if the owner rejects it).
- **O6 Gap:** (a) keep 0.4 mm for the look and accept that FDM can touch on one side (recommended for the appearance sample in a finer process) or (b) 0.8 mm for FDM prototypes.

## Next
1. Working session: fix the exit code of `ci_mech.sh` (finding above); refresh the README housing text and images.
2. Owner: O1 to O6.
3. Write an RV record for the plan 17 review, and run a readiness pass on revision 2.
