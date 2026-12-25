# Mechanical analysis

Tolerance stack-ups, interference checks (against KiCad STEP), FEM setups and results. Reproducible scripts preferred.

| File | Content |
|------|---------|
| `housing_params.py` | Working dimensions of the housing (concept B) and of the centre button (plan 17); one source for the FreeCAD generators and the checks |
| `test_housing_params.py` | Unit tests of the centre button values and of the geometry rules (plan 17) |
| `accessory_params.py` | Working dimensions of the screw ring, the desk stand and the monitor mount (plan 37) |
| `check_accessories.py`, `test_check_accessories.py` | Loads of the USB plug, the lock and the accessories; tipping of the stand (MECH-008, MECH-009, MECH-016 to MECH-018, plan 37); `scripts/ci_mech.sh` runs it |
| `check_tolerance.py` | Tolerance stack and fit checks (MECH-006, MECH-007, MECH-009); `scripts/ci_mech.sh` runs it. The centre button chains, stop window, gap range and geometry rules (plan 09, plan 17) are informational and not part of `run()` |
| `test_check_tolerance.py` | Unit tests of the checks (`pytest`), including the informational centre button chains |
| `button_disc.py`, `test_button_disc.py` | Rigid disc on springs and switches, bridge stiffness bands, beam, plate and guide formulas (plan 09, analysis only) |
| `button_light.py`, `test_button_light.py` | Light spill of the LED ring onto the centre disc (plan 09 section 4.4) |
| `light_edge.py`, `test_light_edge.py` | Luminance at the end of an LED arc behind an absorbing or white light wall (ADR-0027, MECH-015 Approved; the light-edge gate of plan 08 runs on the round board, analysis only) |
| `render_dump_accessories.py`, `render_accessories.py` | Pictures of the accessories for the site (`mech/render_accessory_images.sh`) |
| `render_dump_mesh.py`, `render_views.py` | README views of the housing model (`mech/render_readme_images.sh`) |

The S2 and S3 zone search of the centre button is `hw/kicad/gen/button_zone.py` (tests in `hw/kicad/tests/test_button_zone.py`);
it reads a frozen copy of the 46 mm board (`tests/data/board-46mm.kicad_pcb`) until plan 09 revision 10 repeats the search for the round board;
results in `docs/verification/reports/analysis-button-disc.md`.

Not done: an interference check of the board (`hw/kicad/board/`) against the housing, FEM, and any
print or fit test. All dimensions are working values, not measured.
