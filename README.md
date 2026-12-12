<div align="center">

# busy-light

**A Wi-Fi status ring for desks, doors and build rooms.**
A ring of RGB LEDs that shows your Jenkins build status or any other level, with no app and no cloud account.

[![CI](https://github.com/spoorcc/busy-light/actions/workflows/ci.yml/badge.svg)](https://github.com/spoorcc/busy-light/actions/workflows/ci.yml)
![Status: design phase](https://img.shields.io/badge/status-design%20phase-orange)
![Zephyr 4.5.0](https://img.shields.io/badge/Zephyr-4.5.0-7e57c2?logo=zephyrproject&logoColor=white)
![ESP32-C3](https://img.shields.io/badge/MCU-ESP32--C3-e7352c?logo=espressif&logoColor=white)
![KiCad 10](https://img.shields.io/badge/KiCad-10-314cb0?logo=kicad&logoColor=white)
![FreeCAD 1.1](https://img.shields.io/badge/FreeCAD-1.1-ae1c28?logo=freecad&logoColor=white)
![Market: EU](https://img.shields.io/badge/market-EU%20(not%20certified)-003399)
[![Code: Apache-2.0](https://img.shields.io/badge/code-Apache--2.0-blue)](LICENSES/Apache-2.0.txt)
[![Docs, hardware, mechanics: CC BY-NC-SA 4.0](https://img.shields.io/badge/docs%20%C2%B7%20hardware%20%C2%B7%20mechanics-CC%20BY--NC--SA%204.0-lightgrey)](LICENSES/CC-BY-NC-SA-4.0.txt)
[![Issues and reviews welcome](https://img.shields.io/badge/issues%20%26%20reviews-welcome-brightgreen)](CONTRIBUTING.md)

[Documentation](docs/README.md) ·
[Requirements](docs/requirements/needs.md) ·
[Architecture decisions](docs/decisions/) ·
[Roadmap](#roadmap) ·
[Contributing](CONTRIBUTING.md) ·
[Security](SECURITY.md)

</div>

---

> **Honest status:** busy-light is in the **design phase**. There is no released firmware, no manufactured
> hardware and no complete approved requirement set yet (36 of 119 requirements are approved). A first prototype board (46 mm)
> was routed and checked by script, but a review (RV-016) found it **not ready to order**. On 2026-11-28 the owner decided a round
> 58.5 mm successor with 36 LEDs (ADR-0027). Its board (plan 11, without the hardware current gate of plan 13) is stored in the
> repository (hand-routed by script on 2026-12-12, plan 22 S5; it replaced the autorouted board of 2026-12-06); it passes the script
> checks and the hardware quality gate (26 rules pass, 0 fail; SQ-00 needs the CI netlist export and was not run locally; DQ-05 and DQ-06 were closed by the owner on 2026-12-12, D83 and D84), but it is **not an order candidate**: no bench test, housing fit or antenna range test has run, and owner decisions are
> open. Every order package that is not a published `hw-x.y.z` release is marked NOT-FOR-ORDER (plan 21, ADR-0034); no release exists. A live stock check on 2026-12-06 found 33 of 34 BOM lines buyable for 2 boards and **U5 (TPS3808G01DBVR) at stock 0** ([report](docs/verification/reports/sourcing-check-2026-12-06.md)). On 2026-11-29 four independent reviews (RV-021) answered NO-GO for the gate, the manufacturing package and the layout: see the [order readiness register](docs/verification/reports/order-readiness-p1.md).
> Everything below describes the **intended** product and
> what the project has already proved with desk studies, PC prototypes and CAD experiments.
> Nothing here is certified, and no conformity with any regulation is claimed.

## What is it?

busy-light is a small round device with a ring of individually controllable RGB LEDs. It joins your Wi-Fi,
listens to your build server or fetches its status over REST, and turns that into a colour or a level you can see
from across the room.

The first use case is a **Jenkins build light**: green, red, unstable, running, aborted. The second is a
**level gauge**: the ring fills like a dial from 0 to 100 percent for queue length, test pass rate, or any number
a REST endpoint can give.

The owner decided on 2026-11-28 (ADR-0027, accepted) that the next
prototype has 32 ring LEDs in two arcs plus 4 LEDs under a centre button, on a round 58.5 mm board in a housing of about
65.5 mm; the stored board and the housing model have these sizes (the housing model since 2026-12-07). The draft requirements SYS-001 and SYS-028 carry these figures in brackets until the owner approves them.

## Why another status light?

Most status lights need a vendor app, a cloud account or a USB cable to a PC. busy-light is designed around a
different set of goals.

| Goal | What it means |
|------|---------------|
| **Works on a shared, untrusted network** | Per-unit access point password, encrypted provisioning, authenticated and signed updates. |
| **No app, no cloud** | Set-up and configuration through a web page served by the device itself. |
| **Small enough to put anywhere** | About 65.5 mm across in the current housing model (MECH-001 allows at most 66 mm), powered over USB-C. |
| **Cheap to build** | Target assembled board cost of EUR 10 to 20 with a prototype shop. |
| **Source-available and reproducible** | Software, hardware and mechanics are all in this repository, with generated files and checks that anyone can rerun. Code is Apache-2.0. Documentation, hardware and mechanics are free to copy and build for non-commercial use. |
| **Built like a product** | Requirements, decisions, risks and tests are traced from the first line, with EU market access (CE) in mind from day one. |

## Planned features

These are **planned**, taken from the draft requirements in [`docs/requirements/`](docs/requirements/). None is released.

- **RGB LED ring** (the prototype has 32 LEDs in two arcs plus 4 under a centre button, ADR-0027; the draft requirement SYS-001 still carries the count in brackets) with status colours, animations and a level (gauge) mode
- **Jenkins first:** receive pushed build events, or poll the Jenkins REST API
- **Mapping without code:** pick a value in the JSON answer, map it to a state or scale it to a level
- **Own access point for set-up:** the device creates a Wi-Fi network with a unique password printed on a label, you open a web page and enter your Wi-Fi details
- **Web interface** served by the device, no app to install
- **WPA2 and WPA2-Enterprise** networks, with user-loadable certificates
- **Over-the-air updates** that are signed and can be checked before they run
- **USB-C power** with safe handling of the available current: a hardware current limit and a firmware limiter on LED brightness
- **Secure boot and flash encryption** (planned for production units)

```mermaid
flowchart LR
    J[Jenkins or other REST source] -- push or poll --> D((busy-light))
    P[Phone or laptop] -- set-up page over the device's own Wi-Fi --> D
    D --> R[LED ring]
    U[USB-C] -- power --> D
```

## What exists today

The project has requirements, decisions, a firmware module with host tests, a stored prototype board and a housing model, but **no released firmware and no manufactured hardware yet**.

| Area | State |
|------|-------|
| Requirements | Written for needs, system, software, hardware and mechanics (119 entries). **36 are approved by the owner** (10 of 14 mechanical, 15 hardware including the LED ring layout HW-001, the antenna keep-out HW-005, the shop rules HW-008, the local supply and layout rules HW-018, the quality gate HW-019, the supply-limit and readback texts HW-020 and HW-021, the board marking HW-024 (2026-12-08) and the GND reference under the USB pair HW-025 (2026-12-11), 7 software, 4 system); HW-010, the current-limit gate, is superseded by HW-020 and HW-021 (plan 13, 2026-12-05). The rest are drafts, among them SYS-047 and the centre-button texts MECH-010 to MECH-013. |
| Architecture decisions | 33 decision records. **29 are accepted** by the owner (ADR-0011, the housing, only for the prototype; ADR-0026, the centre-of-ring button, for its working direction only, 2026-11-29; ADR-0023 is partly superseded by ADR-0030), none is proposed and 4 are superseded (ADR-0009, ADR-0013, ADR-0020 by ADR-0028, ADR-0022). Recent decisions: the board revision is stamped at fab time, so the stored files carry no version (ADR-0034, accepted 2026-12-08); no hardware current gate, the firmware caps the LED current (ADR-0030, accepted 2026-12-05; it partly supersedes ADR-0010, ADR-0016, ADR-0023 and ADR-0024); the gate rework with a stocked hold-off supervisor (ADR-0024, ADR-0025) and the split LED ring on a round 58.5 mm board with the module at the board edge (ADR-0027, 2026-11-28). |
| Risk register | Open. Each risk has a mitigation and a verification link. |
| Reviews | 32 review records ([`docs/reviews/`](docs/reviews/)), from the system design to the built board (RV-016: not ready to order), the gate simplification ADR-0023 (RV-017: rejected as written), the centre-button plan (RV-018), the re-placement plan (RV-019) and the plan for the round 58.5 mm board (RV-020: the readiness pass answered GO for its first two steps; the owner approved plan 08 on 2026-11-29), and the order readiness of the stored board (RV-021: gate, manufacturing and layout NO-GO, schematic conditional GO) and plan 13, no hardware current gate (RV-024: the readiness passes 8 and 9 answered NO-GO; the owner approved the plan on 2026-12-05 without a GO verdict, `docs/journal/2026-12-05-owner-approval-plan-13.md`), a strict review of the whole repository (RV-027) and the goldfish reviews of plans 18, 20 and 21 (RV-028 to RV-030; plan 21 had readiness GO after five passes). All reviewers are AI reviewers; no human has reviewed the code. |
| Software | Zephyr 4.5.0 workspace pinned. The power-cap logic (`sw/app/src/power_cap.c`, which replaced the gate logic), the LED current limiter (`led_out.c`) and the Zephyr glue have **94 host unit tests that pass** on `native_sim` (59, 20 and 15, with gcov coverage and the sanitizers; the glue uses fakes for the reset cause, the retained store and the watchdog). The application **builds** for `native_sim`. It was **not built for the ESP32-C3** since the power cap was added (the last target build, of 2026-11-18, predates it), the real LED driver does not exist, and **nothing was flashed or run on a board**. A mapping extractor was tried as a PC-only prototype (results in the reports, code not in `sw/`). |
| Hardware | A scripted KiCad flow makes the full schematic (USB-C input, CC detection, ESP32-C3 module, 36 LEDs) and the **prototype board, plan 11**: round 58.5 mm, 4 layers, 131 parts, 32 ring LEDs in two arcs plus 4 under the centre switch (Omron B3U-1000P), every assembled part on the top side ([`hw/kicad/board/`](hw/kicad/board/README.md), stored 2026-12-12; ADR-0028; plan 13 removed the 20 hardware current-gate parts; the ESD array U16 replaced U6, TVS3 and TVS4, ADR-0035). **The board is hand-routed by script** (`hw/kicad/hand/`, plan 22 S5: exact clearance checks, 45 degree paths, no autorouter), because the autorouted board of 2026-12-06 did not meet the strict rules of the quality gate. Script checks pass on it: strict ERC 0 findings, strict DRC with **0 unconnected items** (only the 4 tolerated courtyard overlaps and 1 hook-area finding, DEV-004), 21 of 21 placement rules and both copper checks (2 vias at the switch output, HW-018), no via in a pad, supply drops of 5.4 to 10.9 mV on the main rails (analyst currents; the far +3V3 loads U2 and U10 show 39.5 and 32.3 mV, report only), GND reference under the USB pair (HW-025), and the quality gate (RQ-01 to RQ-07 included; DQ-05 waiver ceilings at the observed counts, DQ-06 two-layer trial evidence named, owner decisions D83 and D84). `scripts/fab.sh` builds a NOT-FOR-ORDER package for this board (exit 0, 33 BOM lines, 116 placed parts, panel 58.50 x 72.46 mm; Gerbers not opened; the CI job did not run on it yet). Since plan 21 (2026-12-08) the board carries the text `busy-light ${HW_REV}`: `fab.sh` writes the revision from git into the ordered copy, and only a clean build of an annotated `hw-x.y.z` release tag on `main` with its release record and every gate passed is orderable; any other package is marked NOT-FOR-ORDER (a rehearsal in a throwaway clone showed both cases; no release exists). The board is **not an order candidate** and **not approved by the owner as a design**: U5 has no stock (SW1 and R_ILIM1 are in stock on 2026-12-06; prices and fees not read), goldfish review of the changed text, bench tests, housing fit, antenna range test, regulatory items R1 and R2, JLCPCB DFM check. Test point labels TP5, TP7 and TP10 to TP12 are missing on the silkscreen. The images below were re-rendered from this board on 2026-12-12. |
| Mechanics | FreeCAD scripts generate the housing (base with USB-C window, PCB posts and snap hooks, annular back bayonet with lock lips and a mating accessory ring, lid with snap bumps and an aperture for the centre button, an 11 mm centre disc with a plunger and a split stop ring; plan 17, Draft), print coupons for the diffuser, the bayonet and the centre button, and a tolerance check with tests. **Nothing printed or fit-tested**; the tolerances are assumptions. Since 2026-12-07 the generators make the 65.5 mm housing of the stored round 58.5 mm board (MECH-001 allows at most 66 mm): hooks and posts sit in the places that the board keeps free, and the model checks that the board, J1, the module and the 36 LEDs clear every part (a model check only, **not a fit test**). Not built yet: the construction A cap, diffuser inserts and light walls of ADR-0027 that make the arc ends sharp (MECH-015). The centre button has a press model (off-centre presses, tolerances) and a FEM of the disc (gmsh and CalculiX); results in [`analysis-button-press-fem.md`](docs/verification/reports/analysis-button-press-fem.md): the disc carries the [20] N overload, but with the worst-case switch an edge press needs 7.3 N (draft target [5] N) and a short stop with a late switch never clicks. Analysis only, nothing measured. |
| Regulatory | Applicability analysis and compliance matrix started; the board changes, the plan for the 36-LED board and the board marking (plan 21: traceability, `technical-file/08-production-and-quality/board-traceability.md`; the product label is separate and open) have a regulatory check (RV-020: photobiological safety of 36 LEDs, antenna at the board edge, EMC of the long data links, thermal are open items); the matrix row for the antenna of the stored board says that the end LEDs are inside the vendor keep-out area and that the range test is open. No test evidence collected, no declaration made. |

The reports behind these lines are in [`docs/verification/reports/`](docs/verification/reports/).

### Gallery

All images are generated from text sources or tool exports; none is hand-drawn. None shows a product design: they show the proposal and the experiments.

**Proposed software blocks** (PlantUML source in [`docs/diagrams/plantuml/`](docs/diagrams/plantuml/), draft architecture):

![Proposed software blocks: Jenkins and a phone browser talk to the device; inside the device source adapters, mapping, display engine, network manager, web server and settings store](docs/diagrams/generated/plantuml/arch-system-blocks.svg)

**Prototype board, plan 11, the stored round 58.5 mm board with 36 LEDs (KiCad 10, generated and hand-routed by script, checked by script; stored 2026-12-12; not an order candidate, see the status above; the 46 mm board before it was not ready to order per RV-016):**

| Schematic, 1 of 4: USB-C input, CC detection, ESD array, hold-off supervisor |
|---|
| <a href="docs/verification/reports/images/board-schematic-1-input.png"><img src="docs/verification/reports/images/board-schematic-1-input.png" alt="Left part of the upper half of the board schematic: USB-C receptacle J1 with the TVS diode TVS1 on VBUS and the series resistors R24 and R25, the TUSB321 CC detection U1 with R21, the 74LVC1G04 inverter U2 with R1, R28 and the test pad TP9, the TPD4E05U06 ESD array U16 on D+, D- and the CC lines and the TPS3808G01 supervisor U5 with its divider R26, R27, R6 and capacitors" width="900"></a> |

| Schematic, 2 of 4: current limit, 3.3 V regulator, supply-pin protection, Kelvin shunt, test points |
|---|
| <a href="docs/verification/reports/images/board-schematic-2-power.png"><img src="docs/verification/reports/images/board-schematic-2-power.png" alt="Right part of the upper half of the board schematic: TPS2553 current limit U7 with the single resistor R_ILIM1, TLV75733 regulator U8, the series resistor R_SU1 with C26 and the zener DZ1, test points TP1 to TP3 and TP8 to TP10 and the four-pin Kelvin shunt R22 with TP11 and TP12" width="900"></a> |

| Schematic, 3 of 4: ESP32-C3 module, button, gate-OK AND, LED data buffer |
|---|
| <a href="docs/verification/reports/images/board-schematic-3-module.png"><img src="docs/verification/reports/images/board-schematic-3-module.png" alt="Left part of the lower half of the board schematic: ESP32-C3-MINI-1 module U9 with its pull-ups and test points, the button SW1 (B3U-1000P) with the ESD diode TVS2, the 74LVC1G08 gate-OK AND U10 and the 74AHCT1G125 LED data buffer U11" width="900"></a> |

| Schematic, 4 of 4: the chain of 36 LEDs |
|---|
| <a href="docs/verification/reports/images/board-schematic-4-leds.png"><img src="docs/verification/reports/images/board-schematic-4-leds.png" alt="Right part of the lower half of the board schematic: a chain of 36 LEDs in four rows of nine, each with its capacitor, and the two spare capacitors C4 and C32 crossed out as not fitted" width="900"></a> |

| One single-sheet schematic, exported with `kicad-cli` and cut into four images at the resolution of the export (1.27 mm text is 12 pixels high); **click an image to read it at full size**: a 483 mm wide sheet cannot be read at the width of this page. After ADR-0024 the hold-off output HOLD_OK and the limiter fault FAULT_N are combined by one AND gate (U10) into GATE_OK_RB, which goes to GPIO6 only. The sheet was made legible by script on 2026-12-07: the text of the PDF export has no overlapping words, no text crosses a wire or runs into a symbol body, and the check SQ-06 of the hardware quality gate passes on it (the other rules still fail, report only). Pin numbers of resistors, capacitors, diodes and test pads and the pin names of three library symbols are hidden; the numbers of J1 are hidden too (its tied pins print on top of each other). Not reviewed, not approved. |

| Board top (3D render) | Board bottom (3D render) |
|---|---|
| <img src="docs/verification/reports/images/board-pcb-top3d.png" alt="Round green 58.5 mm board seen from the top: 32 LED footprints in two arcs near the edge with a gap at the USB-C receptacle on the right and a gap at the ESP32-C3 module, which sits at the left edge, the centre switch SW1 with four LED footprints around it, the supply, current-limit and regulator parts in between, the labels J1, U9, SW1 and TVS2 and a notch at the top edge" width="420"> | <img src="docs/verification/reports/images/board-pcb-bottom3d.png" alt="Bottom of the board, mirrored: twelve round test points of which seven carry a label (TP1 to TP4, TP6, TP8, TP9), two empty spare capacitor footprints C4 and C32 (four rectangular pads), three fiducials, the identification text busy-light unreleased and the pads of the USB-C receptacle" width="420"> |
| Every assembled part is on the top. Placement by script and by hand (the LED ring cells and the poses of `hw/kicad/hand/plan.json`), routing by the hand flow of plan 22 S5 (no autorouter; the autorouted board of 2026-12-06 is in git history). Silkscreen designators only for J1, U9, SW1, TVS2 and seven test points (the other designators are on the Fab layer, 131 parts). | On the bottom: test points TP1 to TP12 (TP5, TP7 and TP10 to TP12 have no label: no room clear of copper), the spares C4 and C32 (not fitted, HW-016), three fiducials and the identification text, shown as `busy-light unreleased`: the stored board carries `busy-light ${HW_REV}`, and `scripts/fab.sh` writes the release tag into the ordered copy (HW-024, ADR-0034). |

| Board copper layers (seen from the top) | Order panel (3D render) |
|---|---|
| <a href="docs/verification/reports/images/board-pcb-layers.png"><img src="docs/verification/reports/images/board-pcb-layers.png" alt="Four copper layers of the board in a 2 by 2 grid: F.Cu with the LED pads and most tracks, In1.Cu as a ground plane with a cut-out at the antenna end, In2.Cu as a +5 V plane with a cut-out at the same place, B.Cu with tracks, the test point pads and vias" width="420"></a> | <img src="docs/verification/reports/images/board-panel-top3d.png" alt="The board in a panel of 58.5 by 72.5 mm: a rail above and below with two tooling holes on each rail and three fiducials, and four tabs with mouse bites that hold the round board" width="420"> |
| In1 is the GND plane; In2 is the +5V plane (no signal tracks on In1 or In2). 221 vias and 668 tracks (590 on F.Cu, 78 on B.Cu), no via in a pad, annular ring 0.15 mm (the minimum). Strict DRC: **0 unconnected items**, only the 5 tolerated findings at the ESP32 module (DEV-004). Supply drops (analyst currents): +3V3 8.3, +5V 8.6, VBUS 10.9, VBUS_IC 5.4 mV; ring cases up to 18.2 mV (screening bounds); the far +3V3 loads U2 and U10 show 39.5 and 32.3 mV (report only). | One board per panel with rails, four tooling holes, three panel fiducials and four mouse-bite tabs at 105, 217.5, 285 and 330 degrees (58.50 x 72.46 mm, KiKit 1.8.1, [`scripts/panel.json`](scripts/panel.json)). Made by [`scripts/fab.sh`](scripts/fab.sh), which also writes the JLCPCB Gerbers, BOM and placement file. |

Regenerate with [`hw/kicad/gen/render_board_readme_images.sh`](hw/kicad/gen/render_board_readme_images.sh) (the panel comes from `scripts/fab.sh`). The cut between the two crops is placed by the script in a white band of the sheet. The 3D renders have no component models for most parts and are not a fit check. Not run: housing fit, antenna range, thermal, JLCPCB DFM check and price, bench tests. Details: [`hw/kicad/board/README.md`](hw/kicad/board/README.md). The earlier 46 mm spike board (frozen 2026-11-18) was deleted in plan 18 S1; it is in git history (last commit with it: `46b16a2`).

| Housing model (FreeCAD script), exploded | Back of the base |
|---|---|
| <img src="docs/verification/reports/images/housing-model-exploded.png" alt="Exploded view of the generated housing model: from the top the centre disc with its plunger, the round lid with a centre aperture, the stop ring, the base cup with a USB-C window, PCB posts and hooks, and below it the accessory ring" width="480"> | <img src="docs/verification/reports/images/housing-model-back.png" alt="Back of the base with the annular bayonet groove: three entry sectors, lock lips and stops, and the open centre for the label" width="420"> |
| Generated by [`mech/freecad/housing.py`](mech/freecad/housing.py) and [`accessory.py`](mech/freecad/accessory.py), drawn by [`mech/render_readme_images.sh`](mech/render_readme_images.sh). Parts: centre disc with plunger, lid with snap bumps and centre aperture, split stop ring (plan 17 Draft and MECH-010 to MECH-013 Draft, working values; not force- or click-tested), base with USB-C window, posts, snap hooks and the bayonet groove with lock lips, stop and detent; the orange ring is the accessory with three T-lugs. The model passes its own checks (valid solids, no overlap, board fits, the lock holds and stops). **Nothing is printed or fit-tested**; the release tab is not modelled. Results: [`mech-housing-first-model.md`](docs/verification/reports/mech-housing-first-model.md). |

| Stored board in the housing model, exploded | Centre disc FEM: von Mises stress, view from below |
|---|---|
| <img src="docs/verification/reports/images/housing-board-exploded.png" alt="Exploded view from the top: the centre disc with its 4 mm plunger column, the lid with the centre aperture, the split stop ring, the round board with 32 red ring LEDs and 4 warm white centre LEDs, the base cup with the USB-C window behind the board's USB-C connector, and the accessory ring" width="420"> | <img src="docs/verification/reports/images/disc-fem-stress.png" alt="Two stress plots of the centre disc seen from below: left, a 20 N press at 9 mm from the centre dents the plate with the highest stress near the rim; right, a 6 N side load bends the plunger column with the highest stress at its root" width="480"> |
| The stored plan 11 board (kicad-cli GLB export of `hw/kicad/board`) above the 65.5 mm housing model, drawn by [`mech/render_board_images.sh`](mech/render_board_images.sh). The library has no 3D model for the WS2812B-2020 and the ESP32-C3 module, so the LEDs are drawn as 2.2 x 2.0 mm bodies in example colours and the module shows only its pads. An illustration, **not a fit test**. | Linear FEM of the disc in PETG (E 1500 MPa, working value): 20 N at the edge of the press zone (peak 12.7 MPa at a support edge, 5.3 MPa at the 99.5th percentile) and 6 N sideways on the 4 mm column (6.9 MPa at the root), deformation exaggerated. [`mech/analysis/fem_disc.py`](mech/analysis/fem_disc.py); off-centre presses: [`button_press.py`](mech/analysis/button_press.py); report [`analysis-button-press-fem.md`](docs/verification/reports/analysis-button-press-fem.md). Nothing measured. |

## Roadmap

| Phase | Goal | State |
|-------|------|-------|
| **0. Foundation** | Process, requirements, decisions, risks, regulatory outline, CI | in progress |
| **1. Spikes** | Prove the risky parts on a dev kit: Wi-Fi access point, web page, LED drive, power budget, secure boot | planned, waiting for approval of the spike plan |
| **2. Prototype** | 10 internal prototypes: schematic, board, housing, first firmware | started: the board of 46 mm was not ready to order (RV-016); the round 58.5 mm board with 36 LEDs, plan 11 without the hardware current gate (plans 08 and 11, approved 2026-11-29 and 2026-12-05), is placed, hand-routed by script (plan 22 S5, 2026-12-12) and stored and passes the script checks, and passes the quality gate rules (DQ-05, DQ-06 closed by the owner 2026-12-12) but is not an order candidate (owner decisions, bench, housing fit and antenna range test open); the release path for an order (plan 21: `hw-x.y.z` tag, release record, orderable package) exists but has not run on GitHub |
| **3. Verify** | Test cases against approved requirements, pre-compliance tests | planned |
| **4. Release candidate** | Signed firmware, documentation, technical file | planned |

Dates are deliberately not given. Phases start when the previous one has evidence.

## How the project works

busy-light is run like a small regulated company, because the goal is a product that could be sold.

- **Specification before implementation.** No firmware, board or housing change without an approved requirement it traces to.
- **Decisions are recorded.** Costly choices get an architecture decision record with real alternatives, weighted criteria and a critical review.
- **Evidence over claims.** A result is only reported with its test or analysis. What was not run is stated.
- **Everything is code.** Diagrams, hardware (KiCad files generated from scripts) and mechanics (FreeCAD from scripts) are text sources with checks in CI.
- **Documentation is part of the product.** User documentation follows a controlled-language standard (ASD-STE100 principles).
- **EU market access from the start.** Cyber Resilience Act, Radio Equipment Directive, RoHS and friends are tracked in [`docs/regulatory/`](docs/regulatory/README.md). The project states which evidence exists and never states that the product "is compliant".

The full process is in [`docs/process/README.md`](docs/process/README.md).

## Repository layout

| Path | Contents |
|------|----------|
| [`sw/`](sw/) | Zephyr application, west manifest, tests |
| [`hw/`](hw/) | KiCad project, simulation, fabrication outputs, datasheets |
| [`mech/`](mech/) | FreeCAD models, exports, drawings, analysis |
| [`docs/`](docs/README.md) | Process, requirements, architecture, decisions, risk, verification, regulatory, user docs, standards |
| [`scripts/`](scripts/) | Traceability, documentation and CI check scripts |

## Getting started (developers)

**Software** (needs the Zephyr SDK and `west`):

```sh
west init -l sw
west update
west build -b <board> sw/app
```

**Repository checks:**

```sh
python3 -m venv --system-site-packages .venv
.venv/bin/pip install --group dev --group hw
python3 -I scripts/check_traceability.py     # requirements, decisions, risks and tests are linked
python3 -I scripts/check_docs_style.py       # user documentation style
scripts/build_diagrams.sh --check            # diagrams are up to date
.venv/bin/ruff check . && .venv/bin/pytest   # Python tooling
```

**Hardware and mechanical checks** run in CI through `scripts/ci_hw.sh` (KiCad 10) and `scripts/ci_mech.sh` (FreeCAD).
`ci_hw.sh` runs the strict ERC and DRC on the stored board, the no-via-in-pad check, the power check and the hardware
quality gate (`scripts/hwq/`, report-only; the identity rules ID-01 and ID-02 pass, most other rules still fail).
`ci_mech.sh` generates the housing models and runs the tolerance check. A check without input reports
**NOT RUN** (for example the regeneration check, which has no generator file yet), so a skipped check is never mistaken
for a pass.

**Order package** (needs KiCad 10 with its Python, KiKit 1.8.1 from `scripts/requirements-fab.txt`, and git):

```sh
scripts/fab.sh hw/kicad/board/busy_light.kicad_pcb build/fab-package   # gates, panel, JLCPCB files
```

A package built this way carries the commit in its board text and is marked NOT-FOR-ORDER. An orderable package comes
only from the `fab-release` workflow on a published `hw-x.y.z` release (the steps are in process s.9).

## Contributing

Ideas, reviews and critical questions are welcome. Pull requests with code or documents are not accepted until the contributor terms have had a legal check. Please read [`CONTRIBUTING.md`](CONTRIBUTING.md) first.
A good first contribution is to challenge a draft requirement or a proposed decision in
[`docs/decisions/`](docs/decisions/): write down the alternative you would pick and why.

## Security

busy-light is designed for shared networks. To report a vulnerability, follow [`SECURITY.md`](SECURITY.md).
The planned vulnerability handling and key management are drafts under
[`docs/regulatory/technical-file/05-cybersecurity/`](docs/regulatory/technical-file/05-cybersecurity).

## License

| Part | Licence |
|------|---------|
| Code (firmware, scripts, generators, CI, assistant instructions in `.claude/`) | [Apache-2.0](LICENSES/Apache-2.0.txt) |
| Documentation, hardware, mechanics, images | [CC BY-NC-SA 4.0](LICENSES/CC-BY-NC-SA-4.0.txt) |
| Commercial use of the hardware, mechanics or documentation | Separate licence from the owner |

You may copy, study and build from the hardware and mechanical files for non-commercial purposes. Using a unit that you
bought is not restricted. The non-commercial parts are **source-available, not open source hardware**.
Details and the path-by-path map are in [`LICENSE.md`](LICENSE.md) and [`REUSE.toml`](REUSE.toml);
the decision is [ADR-0015](docs/decisions/ADR-0015-licensing-corrections.md). Third-party parts such as Zephyr keep their own licences.
This is not legal advice.
