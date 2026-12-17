# Project status

*Design phase. Nothing here is certified.*
The [README](repo:README.md) gives the overview. This page holds the full status: what is decided, what exists,
what was not run, and what the project does not claim.

## The current board

On 2026-11-28 the owner decided the next prototype (ADR-0027). It has 32 ring LEDs in two arcs and 4 LEDs under a centre button.

The board is round, 58.5 mm across, in a housing of about 65.5 mm. The stored board and the housing model have these sizes.

The draft requirements [SYS-001](requirements/system.md#sys-001-status-indicator-ring) and [SYS-028](requirements/system.md#sys-028-size) carry these figures in brackets until the owner approves them.

## Honest status

- **Design phase.** There is no released firmware and no manufactured hardware. The owner has approved 40 of 124 requirements.

- A first prototype board (46 mm) was checked by script. A review (RV-016) found it not ready to order.

- The stored 58.5 mm board passes the script checks and the 35 rules of the hardware quality gate, with two waivers.

- It is not an order candidate. No bench test, housing fit or antenna range test has run, and owner decisions are open.

- Every package that is not a published `hw-x.y.z` release is marked NOT-FOR-ORDER (plan 21, ADR-0034). No release exists.

- A stock check on 2026-12-06 found U5 (TPS3808G01DBVR) at stock 0. See the [report](repo:docs/verification/reports/sourcing-check-2026-12-06.md).

- On 2026-11-29 four independent reviews (RV-021) answered NO-GO for the gate, the manufacturing package and the layout. See the [order readiness register](repo:docs/verification/reports/order-readiness-p1.md).

Everything below describes the intended product. It shows what the project has tried with desk studies, PC prototypes and CAD experiments.

Nothing here is certified, and no conformity with any regulation is claimed.

## What exists today

The project has requirements, decisions, a firmware module with host tests, a stored prototype board and a housing model. It has **no released firmware and no manufactured hardware yet**.

### Requirements

- 124 entries, written for needs, system, software, hardware and mechanics.

- **40 are approved by the owner:** 10 of 14 mechanical, 15 hardware, 7 software, 7 system and 1 needs.

- Approved hardware:

  - the LED ring layout [HW-001](requirements/hardware.md#hw-001-led-ring-layout);

  - the antenna keep-out [HW-005](requirements/hardware.md#hw-005-antenna-keep-out);

  - the shop rules [HW-008](requirements/hardware.md#hw-008-shop-manufacturability);

  - the local supply and layout rules [HW-018](requirements/hardware.md#hw-018-local-supply-and-layout-rules-around-the-radio-module-and-the-connector);

  - the quality gate [HW-019](requirements/hardware.md#hw-019-hardware-quality-gate);

  - the supply-limit and readback texts [HW-020](requirements/hardware.md#hw-020-load-switch-with-soft-start-and-one-fixed-limit) and [HW-021](requirements/hardware.md#hw-021-advertised-current-level-and-supply-valid-readback);

  - the board marking [HW-024](requirements/hardware.md#hw-024-board-marking), 2026-12-08;

  - the GND reference under the USB pair [HW-025](requirements/hardware.md#hw-025-ground-reference-under-the-usb-data-pair), 2026-12-11.

- [HW-010](requirements/hardware.md#hw-010-hardware-current-limit-on-the-usb-input), the current-limit gate, is superseded by [HW-020](requirements/hardware.md#hw-020-load-switch-with-soft-start-and-one-fixed-limit) and [HW-021](requirements/hardware.md#hw-021-advertised-current-level-and-supply-valid-readback) (plan 13, 2026-12-05).

- The rest are drafts, among them [SYS-047](requirements/system.md#sys-047-automatic-ring-orientation) and the centre-button texts [MECH-010](requirements/mechanics.md#mech-010-button-actuation) to [MECH-013](requirements/mechanics.md#mech-013-button-click-and-life).

### Architecture decisions

- 35 decision records. **31 are accepted** by the owner. None has a proposed status line.

- ADR-0011 (the housing) is accepted only for the prototype. ADR-0026 (the centre-of-ring button) is accepted for its working direction only, 2026-11-29. ADR-0023 is partly superseded by ADR-0030.

- 4 are superseded: ADR-0009, ADR-0013, ADR-0020 (by ADR-0028) and ADR-0022.

- Recent decisions:
  - The processor reads the supply state and the load-switch fault on two pins, without an AND gate (ADR-0036, accepted 2026-12-16).
  - The board revision is stamped at fab time (ADR-0034, 2026-12-08).
  - No hardware current gate; the firmware caps the LED current (ADR-0030, 2026-12-05).
  - The split LED ring on a round 58.5 mm board, with the module at the board edge (ADR-0027, 2026-11-28).

### Risks and reviews

- The risk register is open. Each risk has a mitigation and a verification link.

- 36 review records are in `docs/reviews/`. The main outcomes:
  - RV-016: not ready to order (system design to built board).

  - RV-017: the gate simplification ADR-0023 rejected as written.

  - RV-018 and RV-019: the centre-button plan and the re-placement plan.

  - RV-020: the round 58.5 mm board plan. The readiness pass answered GO for its first two steps. The owner approved plan 08 on 2026-11-29.

  - RV-021: order readiness of the stored board. Gate, manufacturing and layout answered NO-GO; schematic conditional GO.

  - RV-024: plan 13, no hardware current gate. Readiness passes 8 and 9 answered NO-GO. The owner approved the plan on 2026-12-05 without a GO verdict (`docs/journal/2026-12-05-owner-approval-plan-13.md`).

  - RV-027: a strict review of the whole repository.

  - RV-028 to RV-030: goldfish reviews of plans 18, 20 and 21. Plan 21 had readiness GO after five passes.

  - RV-037: an external design review of the board (2026-12). It led to new gate rules, drawing conventions and the board of 2026-12-16.
- All these reviewers are AI reviewers. No human has reviewed the code.

### Software

- The Zephyr 4.5.0 workspace is pinned.

- The power-cap logic (`sw/app/src/power_cap.c`, which replaced the gate logic), the LED current limiter (`led_out.c`) and the Zephyr glue have **97 host test cases**.

- The counts per part are 59, 20 and 18.

- The last recorded run passed **94 of 94** cases with gcov and the sanitizers (`sw-power-cap-unit-tests.md`). The three cases not in that run are not yet explained.

- The glue uses fakes for the reset cause, the retained store and the watchdog.

- The application **builds** for `native_sim`.

- It was **not built for the ESP32-C3** since the power cap was added. The target build of 2026-12-05 was not run, because no RISC-V toolchain was available (`sw-target-build-2026-12-05.md`). The real LED driver does not exist.

- **Nothing was flashed or run on a board.**

- A mapping extractor was tried as a PC-only prototype. Its results are in the reports; the code is not in `sw/`.

### Hardware

- A scripted KiCad flow makes the full schematic: USB-C input, CC detection, ESP32-C3 module and 36 LEDs.

- The **stored prototype board** is round, 58.5 mm, with 4 layers and 133 parts. It has 32 ring LEDs in two arcs plus 4 under the centre switch (Omron B3U-1000P). Every assembled part is on the top side. It is stored in [`hw/kicad/board/`](repo:hw/kicad/board/README.md) (2026-12-16; ADR-0028, ADR-0035, ADR-0036).

- **The board is hand-routed by script** (`hw/kicad/hand/`): exact clearance checks, 45 degree paths and fixed tracks for the links that the search does not find. There is no autorouter.

- Script checks on the board:
  - strict ERC: 0 findings;
  - strict DRC: **0 unconnected items**, with only the 4 tolerated courtyard overlaps and 1 hook-area finding (DEV-004);
  - schematic and board match; 20 of 20 placement rules and both copper checks pass; no via in a pad;
  - supply drops of 4.8 to 10.6 mV on the main rails (analyst currents). The far +3V3 load U2 shows 40.5 mV (report only);
  - GND reference under the USB pair ([HW-025](requirements/hardware.md#hw-025-ground-reference-under-the-usb-data-pair));
  - all 35 rules of the quality gate, with the waivers DEV-011 and DEV-012. The two-layer evidence is a trial on the placement before the design-review changes.
- The order package job in CI builds a NOT-FOR-ORDER package for this board: 33 BOM lines, 116 placed parts, panel 58.50 x 72.46 mm. The Gerbers have not been opened.

- The board carries the text `lumnal ${HW_REV}`. `fab.sh` writes the revision from git into the ordered copy. Only a clean build of an annotated `hw-x.y.z` release tag on `main`, with its release record and every gate passed, is orderable. No release exists.

- **The board is not an order candidate and is not approved by the owner as a design.** Still open: stock and price on the order day, goldfish review of the changed text, bench tests, housing fit, antenna range test, regulatory items R1 and R2, and the JLCPCB DFM check.

### Mechanics

- FreeCAD scripts generate the housing (plan 17, Draft):
  - a base with a USB-C window, PCB posts and snap hooks;
  - an annular back bayonet with lock lips and a mating accessory ring;
  - a lid with snap bumps and an aperture for the centre button;
  - an 11 mm centre disc with a plunger and a split stop ring.
- Coupons are printed for the diffuser, the bayonet and the centre button. A tolerance check with tests exists.

- **Nothing has been printed or fit-tested.** The tolerances are assumptions.

- Since 2026-12-07 the generators make the 65.5 mm housing of the stored round 58.5 mm board ([MECH-001](requirements/mechanics.md#mech-001-housing-size) allows at most 66 mm).

- Hooks and posts sit where the board keeps free space.

- The model checks that the board, J1, the module and the 36 LEDs clear every part. This is a model check only, **not a fit test**.

- Not built yet: the construction A cap, the diffuser inserts and the light walls of ADR-0027 that make the arc ends sharp ([MECH-015](requirements/mechanics.md#mech-015-sharp-ends-of-the-light-arcs)).

- The centre button has a press model (off-centre presses, tolerances) and a FEM of the disc (gmsh and CalculiX). Results are in [`analysis-button-press-fem.md`](repo:docs/verification/reports/analysis-button-press-fem.md):
  - the disc carries the [20] N overload;
  - with the worst-case switch, an edge press needs 7.3 N (draft target [5] N);
  - a short stop with a late switch never clicks.
- This is analysis only. Nothing has been measured.

### Regulatory

- The applicability analysis and the compliance matrix are started.

- The board changes, the plan for the 36-LED board and the board marking have a regulatory check (plan 21: traceability, `technical-file/08-production-and-quality/board-traceability.md`). The product label is separate and open.

- Open items from RV-020: photobiological safety of the 36 LEDs, antenna at the board edge, EMC of the long data links and thermal.

- The matrix row for the antenna of the stored board says that the end LEDs are inside the vendor keep-out area.

- The same row says that the range test is open.

- No test evidence has been collected and no declaration has been made.

The reports behind these lines are in `docs/verification/reports/`.

## Planned features

These are **planned**, taken from the draft requirements in `docs/requirements/`. None is released.

- **RGB LED ring** (the prototype has 32 LEDs in two arcs plus 4 under a centre button, ADR-0027; the draft requirement [SYS-001](requirements/system.md#sys-001-status-indicator-ring) still carries the count in brackets) with status colours, animations and a level (gauge) mode
- **Jenkins first:** receive pushed build events, or poll the Jenkins REST API
- **Mapping without code:** pick a value in the JSON answer, map it to a state or scale it to a level
- **Own access point for set-up:** the device creates a Wi-Fi network with a unique password printed on a label, you open a web page and enter your Wi-Fi details
- **Web interface** served by the device, no app to install
- **WPA2 and WPA2-Enterprise** networks, with user-loadable certificates
- **Over-the-air updates** that are signed and can be checked before they run
- **USB-C power** with safe handling of the available current: a hardware current limit and a firmware limiter on LED brightness
- **Secure boot and flash encryption** (planned for production units)

![A Jenkins or other REST source pushes or is polled by the device. A phone or laptop sets it up over its own Wi-Fi. USB-C supplies the power, and the device drives the LED ring.](../../diagrams/generated/plantuml/planned-device-context.svg)

*Figure: planned connections of the device (not built). Source: [planned-device-context.puml](repo:docs/diagrams/plantuml/planned-device-context.puml).*

<!-- requirements:start -->

## Requirements

The requirements this page covers. Their text is on the [requirement pages](requirements/index.md).

- [HW-001](requirements/hardware.md#hw-001-led-ring-layout) LED ring layout
- [HW-005](requirements/hardware.md#hw-005-antenna-keep-out) Antenna keep-out
- [HW-008](requirements/hardware.md#hw-008-shop-manufacturability) Shop manufacturability
- [HW-010](requirements/hardware.md#hw-010-hardware-current-limit-on-the-usb-input) Hardware current limit on the USB input
- [HW-018](requirements/hardware.md#hw-018-local-supply-and-layout-rules-around-the-radio-module-and-the-connector) Local supply and layout rules around the radio module and the connector
- [HW-019](requirements/hardware.md#hw-019-hardware-quality-gate) Hardware quality gate
- [HW-020](requirements/hardware.md#hw-020-load-switch-with-soft-start-and-one-fixed-limit) Load switch with soft-start and one fixed limit
- [HW-021](requirements/hardware.md#hw-021-advertised-current-level-and-supply-valid-readback) Advertised-current level and supply-valid readback
- [HW-024](requirements/hardware.md#hw-024-board-marking) Board marking
- [HW-025](requirements/hardware.md#hw-025-ground-reference-under-the-usb-data-pair) Ground reference under the USB data pair
- [MECH-001](requirements/mechanics.md#mech-001-housing-size) Housing size
- [MECH-010](requirements/mechanics.md#mech-010-button-actuation) Button actuation
- [MECH-013](requirements/mechanics.md#mech-013-button-click-and-life) Button click and life
- [MECH-015](requirements/mechanics.md#mech-015-sharp-ends-of-the-light-arcs) Sharp ends of the light arcs
- [SYS-001](requirements/system.md#sys-001-status-indicator-ring) Status indicator ring
- [SYS-028](requirements/system.md#sys-028-size) Size
- [SYS-047](requirements/system.md#sys-047-automatic-ring-orientation) Automatic ring orientation

<!-- requirements:end -->
