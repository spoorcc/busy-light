# 2026-12-07: housing model sized for the stored r58r8 board

Owner request in the session: "Update mechanics so it fits r58v8" (read as the profile r58r8, the stored revision 8 board).

## Done
- `housing_params.py`: D_OUT 65.5 mm and D_PCB 58.5 mm (mech_outline r58r8; ADR-0027; MECH-001 allows 66 mm). Hooks and posts at 30, 150 and 270 degrees in the keep-outs that the board reserves (`hook_keepouts`, `post_keepouts`): posts at r 27.25 mm, 2.0 x 4.0 mm; hook lip 0.6 mm (was 0.8; the board keeps 0.6 mm free). The module stand-in is the whole module (16.6 mm). The USB-C window is centred on the J1 shell of the stored board (Z 8.4 mm instead of 8.25 mm; from the kicad-cli GLB export).
- `housing.py`: hooks from `HOOK_DEG`; new interference checks for the J1 shell and the 32 ring LEDs; the board cylinder is checked against the lid, disc and stop ring too.
- Tests first (`mech/analysis/test_housing_r58.py`, 5 of 6 failed before the change). The test that pinned the 46 mm values is replaced; the binding test is relative to the board.
- README mechanics text, plan 17 dated note, README housing images re-rendered.

## Observed (this host)
`pytest mech/analysis`: 124 passed. `scripts/ci_mech.sh`: exit 0; base 65.5 x 65.5 x 15.2 mm; no overlap between the parts; J1, the 32 ring LEDs, the module, the switch and the centre LEDs clear every part; board/base interference 0; J1 mouth at r 31.70 mm, wall inner face at 31.15 mm. Tolerance check: board gap 1.90 nominal, 1.38 worst case; hook lip 0.6 mm with +0.78 mm worst-case margin. Root pytest 835 passed; ruff, ruff format, REUSE and the license map clean. `mypy scripts` reports 3 findings at `scripts/panel_tabs.py:259` in the scratch venv only, because that venv can see `pcbnew`; the file is not changed. Not committed (commit only when the owner asks).

## Not done
- ADR-0027 construction A: opaque cap with two windows, diffuser inserts, light walls at the arc ends (needed for the sharp ends of MECH-015, gated by the TC-317 coupons). The lid is still one plate.
- No print or fit test. The accessory ring grows with D_OUT; the bayonet radii are unchanged.
- `scripts/panel_tabs.py` still keeps the panel tabs away from the old hook angles 60, 180 and 300 degrees (more conservative than needed). Not changed: it would change the fab panel.

## Plunger column (same day)
Owner: "The stem to the bottom seems too weak and fragile". Load case (assumptions): the [20] N overload of the MECH-013 draft with a side share of 0.3 at the tip; PETG E 1500 MPa and yield 40 MPa (plan 09 A2); half of that across FDM layers. The old column (radius 1.0 mm, 6.05 mm long) gives 46.2 MPa at the root: it breaks. New: radius 2.0 mm with a cone (radius 3.5 mm, 1.5 mm high) into the plate: 5.8 MPa (safety 3.5 on 20 MPa), Euler load about 1270 N. Tests first (`test_button_disc.py`, 3 failed before). `pytest mech/analysis` 127 passed, `scripts/ci_mech.sh` exit 0 (pad 0.10 mm above the switch, every stand-in clear). Not modelled: the shadow of the thicker column in the lit disc. The compliant plunger (plan 17 O2) is still open.

## Off-centre press and FEM (same day)
Owner: "Do mechanic simulation also consider if the button is pressed off centre". New `button_press.py` (rigid contact model, 8 tests) and `fem_disc.py` (gmsh + CalculiX inside FreeCAD, 5 tests for the parts without a solver; run by hand, 40 s, 49,061 nodes). Report `docs/verification/reports/analysis-button-press-fem.md`. `pytest mech/analysis` 140 passed; ruff and ruff format clean. Not committed.

Open owner decisions (recommendation first):
1. **Stop travel:** raise it above gap + largest pre-travel (for example [0.7] mm) after the bench measurement of the B3U (recommended), or keep 0.5 mm and accept that some switches never click.
2. **Disc support (plan 17 O3):** a guide that keeps the disc level (recommended), or bridges (they raise the click force), or a smaller press zone of about [6] mm.

