# Changelog

All notable changes to this project are documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

Scope: the changelog covers the product as a whole (software, hardware, mechanical and user-visible documentation).
Hardware and mechanical revisions are named in the entries (for example "hardware rev A").
Reviews, plan drafts, owner approvals and decision records are not listed: see `docs/reviews/`, `docs/plans/`,
`docs/journal/` and the document histories. Entries name a file by its path at the time; `hw/kicad/path-map.tsv` maps old
hardware paths to current ones.

## [Unreleased]

### Added

- **Lists on the documentation site became pictures** (SYS-054): the setup tutorial has a step flow, a phone-and-network diagram, a row of the six setup screens and a problem-and-action diagram. The Teams guide has a two-route diagram, the Jenkins and Teams light states are picture rows, and the LED data and regulatory pages have a data-path diagram and a grouped overview. Mermaid diagrams are built with a Chromium sandbox override (`scripts/diagrams/puppeteer-config.json`).
- **Requirement hierarchy and test cases on the site** (plan 28, SYS-054): a new "Requirement hierarchy" page shows every need, requirement and test case as one square in a row per level, joined to its parent by a line (point at a square to light its chain up to the need and down to the tests), with coverage tiles, a gap list, and a tree from each need down to its test cases. The new "Test cases" pages hold all 121 test cases with chips for level, procedure, automation and evidence, and a table of which test verifies which requirement. A test case ID in a requirement now links to its entry on these pages. Everything is generated from the `Parent`, `Verified by` and `Verifies` fields; no text was changed.
- **Evidence register reads like a datasheet** (plan 28, SYS-054): each part shows its maker, package and source document in one header, then one table per category (absolute maximum, recommended, electrical, timing) with Min, Typ, Max and Unit in their own columns, the source page and a status mark. Statements and formulas sit in a short facts table. No value or status changed.
- **Risk register and evidence register are on the documentation site** (plan 28, SYS-054): both registers are copied at each build into one page each. Every risk ID and every evidence claim named on a site page links to its entry. The incident-use risk (RISK-060) now states that Lumnal is not a safety-rated alarm.
- **Preview tutorial for setting up Lumnal on a Wi-Fi network** (plan 29, SYS-012, SYS-013, SYS-014, SYS-039): seven steps with pictures of the three setup screens and the result screen, a troubleshooting table and a "not available yet" banner. The pictures come from a design prototype, not from the device. The setup long press is 5 seconds and the setup network stops after 10 minutes. The web password minimum is not yet agreed.
- **LED data page describes the data protocol** (plan 28, SYS-054): the bit shapes, the timing limits, the 24 bits per LED and the reset are shown with a WaveDrom figure. The channel order is not yet confirmed.
- **Status pictures on the Jenkins and Teams guides** (plan 28, SYS-054): animated pictures of the LED ring show each Jenkins result and the suggested Teams colours. The colours and patterns are proposals, rendered from one script.
- **Project status is easier to scan** (plan 28, SYS-054): the status table is now one section per area with short bullets, the planned connections have a drawn diagram instead of a code block, and the processor pin figure shows its last label in full.
- **The logo marks the current page in the menu** (plan 28, SYS-054): it replaces the teal bar.
- **The planning diagram uses the project palette** (plan 28, SYS-054).
- **The block diagram is laid out without crossing lines** (plan 28, SYS-054): the user's arrow no longer runs through the device outline's title.
- **Requirement entries have visual cues** (plan 28, SYS-054): status, priority, category, verification method and regulatory scope show as coloured chips under each heading, the statement is set off as a quote, and the requirements index opens with counts and a status bar.
- **Requirements are easier to read on the site** (plan 28, SYS-054): each entry leads with its statement, and the amendment and review notes sit in one collapsed block per entry. The approved text is unchanged.
- **Power and signal diagram redrawn** (plan 28, SYS-054): the same blocks and connections, laid out so that the rails and the signal lines no longer cross.
- **Requirements are linked from the text**: every requirement ID named on a site page links to its entry, the requirements index lists all 128 requirements on one page, and the subject pages name the requirements their statements rest on (plan 28, SYS-054).
- **Requirement references on every site page that covers requirements** (plan 28, SYS-054): each page ends with the requirements it covers, linked to their entries.
- **All 128 requirements are on the documentation site** (plan 28, SYS-054): copied from `docs/requirements/` at each build, with a summary and one page per file. A test checks that no requirement is lost.
- **The README is an overview**: its status, state table, build and check instructions moved to the documentation site (project status and build and check pages); the logo and the main pictures stay in the README.
- **Three site pages**: a reference for the order package (where to find it, what each file is, when it is orderable), an explanation of sourcing (where the facts are, the rule of the design standard, the planned structure) and an explanation of the routing strategy (the hand flow, the RQ rules, the gates) (plan 28, SYS-054; HW-008, HW-025).
- **Five more site pages**: radio and antenna (ADR-0002, ADR-0003, spike 7.2 gate), housing and mounting (ADR-0011, ADR-0014, ADR-0026, MECH requirements), security (ADR-0006, ADR-0007, ADR-0008), regulatory and market access (applicability, compliance matrix, technical file) and verification (strategy, test case status) (plan 28, SYS-054).
- **The documentation site is published from `main`** (plan 28 S4, SYS-054): a CI job deploys it to GitHub Pages after every other job has passed. It has not run yet.
- **User how-to guides on the documentation site** (plan 28 amendment 2, SYS-054): previews of the Jenkins build light and the Teams status light. Neither function exists yet, and each page says so.
- **The reference pages for processor pins and test points show labels on a picture of the board** in place of tables (plan 28, TC-342).
- **Documentation site, first step** (plan 28, SYS-054): `docs/site/` builds a Diátaxis site with one explanation page per circuit block. Every part of the board netlist has its purpose and how it works (TC-349). Not published yet. The hardware CI job now fails when the stored netlist differs from the stored schematic (TC-347).
- **Interactive circuits on the documentation site** (plan 28, SYS-054, TC-340 to TC-346): a self-hosted, patched CircuitJS1 simulator (GPL-2.0-or-later, licence, source and patch published beside it) with two circuits, the USB input and the LED data line, and experiments with stated results. Their connections are checked against the netlist. A simulation is an explanation, not verification evidence. New tutorial and how-to.
- **Light and dark mode on the documentation site**, with the colours of `docs/design.md` (draft style guide); the simulations follow the mode.
- **Redesign of the documentation site** (plan 28, SYS-054): a home page with a ring illustration and a clickable board map, a highlighted board view on each block page, part cards, control panels with live values under each circuit, own fonts (Nunito and Inter, OFL-1.1) and a logo.
- **Product name checker and requirement drafts for the rename to Lumnal** (plan 25 S1, owner approval of the plan on 2026-12-13; SYS-048, SYS-049, NEED-023, RISK-060): `scripts/check_product_name.py` with `scripts/product_name.toml` and 24 tests (TC-321) find the former product name in live files and paths (511 findings in 151 files today, as expected before the rename). New drafts, not approved yet: NEED-023 (one product name), SYS-048 (one product name in live artefacts), SYS-049 (not a safety alarm), RISK-060, DEV-014 (rename of the stored KiCad files by a closed-pattern substitution), and the amendment of HW-024 (board text `lumnal <revision>`, status In Review). Nothing in `sw/`, `hw/kicad/` or `mech/` has changed yet; the rename of those waits for the owner to approve the drafts, and the hardware part also waits for plan 24 and for a KiCad environment.

### Changed

- **Part datasheet claims checked against the datasheets** (hw/evidence, 2026-12-18): 467 of 470 unverified claims are `verified` by a separate AI check (not a human review); 2 are `disputed` and 1 stays unverified. Three claims were corrected to the datasheet and one mislabelled thermal claim was removed. Details and the open items: `docs/journal/2026-12-18-goldfish-evidence-check.md`.
- **Part evidence cross-checked against the vendor datasheets** (hw/evidence, 2026-12-18): the TPS3808G01 threshold row and the WS2812B operating current are confirmed against the datasheet copies in the register, and a distributor copy of the WS2812B datasheet is recorded as a different revision. The TPS3808E EG01 threshold option is recorded. Two duplicate status keys from the earlier correction are removed. The ESP32 TX peak (350 mA) is stored as a maximum, backed by the datasheet's 100 % duty-cycle rating. Open: the TPS3808E threshold label and the WS2812B typical value. Details: `docs/journal/2026-12-18-web-source-check.md`.
- **Part lifecycle states are dated** (plan 26 S3, HW-026, HW-028): 33 part records that were `unknown` are `active`, checked on 2026-12-18 against the LCSC part pages (`sourcing/snapshots/sourcing-check-2026-12-18.md`). The sourcing check now gives no warning.
- **Radio module U9 is the ESP32-C3-MINI-1-H4X** (HW-008, owner decision D102, 2026-12-18): the N4X had no stock at JLCPCB or LCSC. Same pin table, land pattern and size; the chip revision is v1.1 as before; rated to 105 degC. The radio certificates of the module family do not name this variant, and the owner accepts that for the proto phase (`docs/journal/2026-12-18-u9-h4x.md`).
- **Part records and offline sourcing check** (plan 26 S2 and S3, ADR-0037, HW-026 to HW-029): the BOM order numbers and part data are one record per part in `sourcing/avl/`; `scripts/check_sourcing.py` checks the stored schematic against them. The stored schematic and board are unchanged.
- **Sourcing folder** (plan 26 S1, ADR-0037, HW-026 to HW-029): the sourcing reports move to `sourcing/snapshots/` and the order waiver lists to `sourcing/waivers/`; the five shop records are in `sourcing/suppliers/`, read by `scripts/avl.py`. The order files and checks read the new paths; no stored board or schematic byte changes.
- **Block pages show where each part and its signal traces are** (plan 28, SYS-054): the board picture is cropped to the block and lights its parts, their outlines and their signal traces; each signal net is named on the board, and each part has a text block with its designator and value, joined by a leader line to the edge of the part. A block with more than 24 parts (the LED ring) numbers its LEDs in ring order, with a key under the picture; its other parts are listed without numbers. A net with one output pin and an input pin carries a small arrow from the output (taken from the pin types in the schematic); a bidirectional GPIO pin gets no arrow, because its direction is set by the firmware. The stored schematic sheet with the block is shown beside it. Each picture opens enlarged. Power and ground traces are not lit.
- **The software block diagram is restyled** (plan 28, SYS-054): flat boxes in the colours of `docs/design.md`, no shadows and no default styling. Its boxes, labels and arrows are unchanged.
- **The documentation site describes the product.** The pages for people who build the project (checks, site build, circuit simulations, order package, sourcing, routing, verification, project documents) moved to `docs/contributing/`. The site keeps the product explanation, use, reference and requirements.
- **The product is renamed from busy-light to Lumnal** (plan 25, NEED-023, SYS-048, SYS-049): mechanics, documentation, README, package and licence metadata now carry the new name, and the README names the first use cases and the future directions (not built). Lumnal is an indicator, not a safety-rated alarm. CI fails when a live file carries the former name. The name is not cleared as a trade mark. The repository URL and the board images are not changed yet.
- **Hardware names are now `lumnal`** (plan 25 S3, SYS-048, HW-024, DEV-014): the stored KiCad files are `hw/kicad/board/lumnal.*`, the symbol library is `lumnal`, the board text is `lumnal ${HW_REV}`, and the gate policy is `scripts/hwq/policy/lumnal.json`. Only names changed on the board. The datasheet folder variable is `LUMNAL_DATASHEETS`; `BUSY_LIGHT_DATASHEETS` is deprecated and still read.
- **Firmware names are now `lumnal`** (plan 25 S2, SYS-048, D98): Kconfig symbols `CONFIG_LUMNAL_*` in `sw/app/Kconfig.lumnal`, devicetree compatible `lumnal,pins` and node label `lumnal_pins`, project name, start log message and test names. An overlay or configuration outside the repository that uses the old names must be changed. The hardware, mechanical and most documentation names are not changed yet.
- **U9 is now the ESP32-C3-MINI-1-N4X** (HW-008, owner decision D85 of 2026-12-16): the N4 is not recommended for new designs. Same pins and footprint; chip revision v1.1. JLCPCB and LCSC had no stock on 2026-12-16. Radio certificates and a firmware boot on v1.1 are not checked. The hand-routing flow now takes part numbers from the stored schematic.
- The 3D images of the board show the LEDs, the ESP32-C3 module and the small packages that had no model; these are drawn by a project script and are not vendor models (HW-008).
- **New stored board** with the design-review changes (HW-019): hand-routed again, no open connection, no via in a
  solder pad. One rule waiver, DEV-012 (CC2 behind the near pin row of the receptacle). Seven test points have no
  label.
- The READMEs and their board images describe the board of 2026-12-16.
- All 14 test points have a silkscreen label. Silkscreen may now cross covered tracks and tented vias; the strict rule keeps its 0.15 mm to exposed pads and silkscreen (HW-008, D96). A test point label reads as the label of its own pad, and TP13 and TP14 were added to the label list.
- Top silkscreen names the first and last LED of each ring arc (D1, D16, D17, D32), the four middle LEDs (D33 to D36), the ICs, the diodes, R22 and R_ILIM1, for easier measuring (HW-008, D96).
- Schematic: net labels sit above their wires and no longer cross texts or parts (HW-008).
- Quality gate: DQ-05 and DQ-06 pass after owner decisions (lower waiver ceilings; the two-layer trial of 2026-12-09 as evidence); the power check no longer reports the removed U10 (HW-019).
- The board name text on the bottom takes its place before the part references, so a reference label cannot take
  its space (HW-024).
- **The AND gate U10 is gone** (ADR-0036, HW-021, SW-009): the processor reads the hold-off state on GPIO6, through
  a divider (R6, new R29 180 kohm), and the fault of the load switch on GPIO10. Firmware takes the AND. U10 and C59 removed.
- Schematic and placement follow the checks of the design review (HW-019): the USB and CC lines pass through the ESD array
  U16, a 100 nF capacitor C60 at the LED buffer U11, UART0 test points TP13 and TP14, the spare footprints C4 and C32 on the
  top side, horizontal labels and upright ground symbols.

- **Stored board replaced by the hand-routed board** (plan 22 S5, owner request of 2026-12-12 "store and make this the real board"; HW-018, HW-019, HW-020, HW-025, ADR-0035): `hw/kicad/board/` now holds the output of `hw/kicad/hand/run_hand.sh` and `run_finish.sh` (131 parts: the ESD array U16 replaces U6, TVS3 and TVS4; 221 vias, 668 tracks; no autorouter). Checks on the stored files: strict ERC 0 findings; strict DRC 5 tolerated findings (DEV-004), 0 unconnected items, 0 findings in pass 1 of the finishing except the 5; fab check PASS; 21 of 21 placement rules and both copper checks (`vias` is 2 at U7 pad 6); power check within 50 mV with a full-width path on all four supply nets; quality gate 25 of 27 rules pass, among them RQ-01 to RQ-07 and the SQ rows; **DQ-05 and DQ-06 still fail and need the owner**; `scripts/fab.sh` builds a NOT-FOR-ORDER package (33 BOM lines, 116 placed parts, panel 58.50 x 72.46 mm). Fixes made on the way: a second +5V via at U7 pad 6 (`route_all.MULTI_VIA`; the first hand board had one via, HW-018 (3)); C55 moved to 4.0 mm or less from U9 pin 3 (`plan.json`); the finishing step keeps silkscreen designators off tracks and vias (`pcb_finish.copper_boxes`; J1 and U9 had no designator, 7 of 12 test point labels were missing, now 5 of 12); `proximity_room.py` reads U16. Tests that pinned the old board follow it: 131 parts, 68 nets, `board.net` regenerated, the policy test passes SQ-09 on the stored sheet. README images re-rendered. Not approved by the owner; not an order candidate.
- Hand-routing flow moved into the repository (plan 22 S5, owner request of 2026-12-11; the stored board was replaced by its output on 2026-12-12, see the next entry): `hw/kicad/hand/` holds the clearance kit, hand placement, router, via pruning, kink remover, the USB GND patch step (plan 24, HW-025) and `run_hand.sh`; `hw/kicad/tests/test_hand_flow.py` (27 tests). Fixes found by the tests: the patch step now returns its error exit code, hand placement skips follower parts that are not on the board, and the return via rule can be met on a tight layout. A full run gives a board whose USB pair passes the HW-025 check (0 points not over GND, return via within 2 mm); `repair.py` joins the islands of every net, removes dangling tracks, and the via check counts the drilled pad holes. Ground pads that later nets would wall in (U7 pin 2, U1 pin 4) get their via early, and the test point search reaches up to 4 mm from the net's copper, so a crowded test point (TP6) is no longer left off the board. On the last full run (stage C onward on the early-fan-out board) the strict DRC of the finishing passes reports 5 allowed findings and no FAIL line (0 unconnected items); the USB pair has 0 points beyond the 0.35 mm ring that are not over GND. Owner review of the picture (2026-12-11): the repair step gave a VBUS island the 0.2 mm branch width although it held main-path pads (a 0.2 mm piece in the VBUS path of J1 to TVS1); it now uses the full width and a narrow neck only where the full width does not fit, and a new step `widen.py` widens narrow pieces of VBUS, VBUS_IC and +3V3 where the clearance allows; the kink remover skipped chains of two segments (a V between two ground pads of the module); `connect()` searches again with a middle leg up to 8 mm when the first path is more than 10 % longer than the straight line (the arc at the top of the board fell from 31.6 to 29.5 mm); test points keep out of the strip reserved for the identification text. 34 tests; strict DRC of the finishing passes: no FAIL line, 0 unconnected items, USB pair 0 points not over GND. A new step `merge_exits.py` turns two tracks that leave one pad side by side (two stages drew them; seen at U16 pin 4 of the /CC1 net) into one exit with a short branch, and `widen.py` now widens whole chains only and leaves a chain alone when a pad at its end is narrower than the track. 37 tests. Second owner review: tracks now keep a preferred gap of 0.21 mm to other copper where a path at most 10 % longer allows it (11 places at 0.15 to 0.17 mm became 4 on the finished board; the gap between footprint pads at J1 is fixed by the part), a new step `drop_loops.py` removes the longer of two paths of one net between the same two pads or vias (the +3V3 loop at C59/U10 and the VBUS_IC loop at U7), and the kink remover joins two pads by one straight track when they are at most 7 degrees off the 45 degree grid and 3 mm apart (first value 12 degrees looked wrong on a 2.9 mm link at 11.7 degrees: owner review) (no more jog between the diamond pads); `FROM=S` restarts the flow at the kink remover. 47 tests; strict DRC of the finishing passes: no FAIL line, 0 unconnected items, USB pair 0 points not over GND. Checks run on the hand-routed board (t41, in the work folder, not stored): ERC full 0 findings; strict DRC stitched-4l 5 tolerated findings (4 courtyard overlaps, 1 hook rule area); fab check PASS (0 vias in SMD pads); power check: every net within 50 mV and a full-width path on all four supply nets after `widen.py` gave the +5V stubs on U7 pin 6 and U8 pin 1 the full width (they were 0.25 mm, `full_width_path` false); quality gate (report-only): 8 rules fail on this board against 20 on the stored board (RQ-01 2, RQ-02 17, RQ-03 6, RQ-04 8, RQ-05 2, RQ-06 USB skew 1.50 mm, DQ-05 and DQ-06 as on the stored board); nothing was waived or loosened. Fixes for the quality gate findings of that run ("Fix all", 2026-12-11): the straight links off the 45 degree grid are off (`kit.DIRECT_DEG` = 0; RQ-02 allows an off-grid segment of at most 0.3 mm, so the owner's wish for a straight link between rotated pads conflicts with the rule); a new step `tidy.py` joins overlapping and collinear pieces, moves a piece that lies within 0.12 mm beside a parallel piece of its net onto it, and gives a plain node with two widths the narrower width (RQ-01, RQ-03, RQ-04); `merge_exits.py` no longer blocks a split with an index from another net and also merges a short exit that stays beside the first one; a new step `pair_match.py` adds 45 degree bumps to the shorter leg of the USB pair (skew 2.04 mm to 0.15 mm, RQ-06). On the finished board (t46, in the work folder, not stored): quality gate RQ-01 to RQ-04, RQ-06, RQ-07 and SQ rows pass; RQ-05 still fails for two nets (ILIM 7.3 mm for pads 4.2 mm apart, the strap net of U9 pin 5 6.5 mm for 3.8 mm) because the pads are boxed in; DQ-05 and DQ-06 fail as on the stored board (waiver ceilings above the observed counts, no stored two-layer trial) and need the owner; strict DRC 5 tolerated findings, ERC 0, fab check PASS, power check within 50 mV with a full-width path on all four supply nets, USB pair 0 points beyond the ring. 60 tests. The input board of the flow is stored with a `.src` suffix, so the CI DRC loop and the project-shape test no longer take it for a product board (CI failure of 8cbfc40 fixed). Owner request "Fix RQ-05": the strap net of U9 pin 5 is routed before the long nets (`EARLY_NETS`; the long +3V3 net had walled it in, now it passes between the pads of C6: 3.8 mm for pads 3.8 mm apart), R_ILIM1 moved west of U7 next to pin 5 (`plan.json`: 49.25, 32.0, 180; ILIM is a straight 1.8 mm link instead of 7.3 mm), the test point search refuses a stub that meets a track end of its net under 90 degrees (RQ-03) and prefers positions within 2.9 mm of a pad of the net (RQ-05), and the model of a round test pad is a polygon that contains the disc (the diamond used before left 0.2 mm of it outside and one stub ended 0.13 mm from a test pad). Full run t52: gate RQ-01 to RQ-07 and all SQ rows pass, only DQ-05 and DQ-06 fail (owner); strict DRC 5 tolerated findings, 0 unconnected items, fab check PASS, power check within 50 mV, USB pair 0 points beyond the ring. 65 tests. The stored board is still unchanged.
- Ground reference under the USB pair (HW-025, owner decisions D80 to D82 of 2026-12-11; plan 24): new requirement HW-025 (every point of the pair copper over filled GND on an adjacent layer, with a GND return via at each layer change), with an Approved amendment that exempts the plane's clearance holes (0.35 mm around the pair's own vias and pads, and the through-hole pad field of the connector); `hw/kicad/gen/gnd_coverage.py` implements the amendment (5 new tests; its new hash is approved as D82). With it the stored board gives 0 points not over GND; the generator's pair on the hand-placed board still fails (125 points), so the GND patch under the hop is still to be built.
- Return-path check fixed (plan 24 part B, owner decision P24-D3 of 2026-12-11; `hw/kicad/gen/gnd_coverage.py` is hash-controlled and its new hash waits for the owner's approval): the check looked for the pair nets as `USB_DP` and `USB_DN`, but the boards name them `/USB_DP` and `/USB_DN`, so it found no pair track and always returned `usb_pair_over_gnd True`. It now accepts both spellings, reports `pair_tracks` and **fails when it finds no pair track**; four regression tests in `hw/kicad/tests/test_gnd_coverage.py`. Criterion 5 of the two-layer trial is corrected in `docs/verification/reports/two-layer-trial.md` (the pair is not over GND: 420 points; the trial result is unchanged). On the stored four-layer board the fixed check finds 19 pair tracks and 14 points not over GND.
- Finishing of the board (plan 22 S5, owner D78): the finishing passes run the gate's strict DRC (`scripts/hwq/drc_strict.py`, with the silk clearance) instead of the project rules, and take every silkscreen graphic off the footprints of `CUSTOM.pretty` (board and library copy); the key references, test points and board text stay. The stored board is unchanged until S5 stores a new one.
- Clean-up after the router (plan 22 S5, owner option 2 of 2026-12-10; the stored board is unchanged until S5 stores a new one): a step that replaces track pieces of 0.3 to 1.5 mm that are off the 45 degree grid (router pad exits at the LED pads: RQ-02) by a diagonal and an axis-parallel piece, kept only when the clearance and the DRC findings do not get worse; the USB pair router uses finer margins and prefers a result without clearance findings (the clean-up ripped up a pair with findings and broke the length match: RQ-06), and the clean-up lays the pair again when it no longer meets the limits; a corner step removes fold-backs, copies and tiny stubs at acute corners of one net (RQ-03; not near vias, not on the USB pair), kept under the same DRC rule; the duplicated clean-up functions in `pcb_fix.py` are removed; the switch footprint SW1 is a project copy without silk in `CUSTOM.pretty` (its silk lay on a routed GND track).
- Width smoothing per chain (plan 22 S5, owner choice of 2026-12-11; the stored board is unchanged): `pcb_fix.smooth_width_steps` widens a chain of a current-rated power net only where every piece that gets wider keeps the clearance to other-net copper (a neck of at most 0.6 mm at a pad may stay narrow), so one chain that does not fit no longer makes the DRC comparison of `tidy_tracks` reject the whole step. On the 12 finals of the batches d288 and d0 RQ-01 falls from 194 to 116 findings; the rest are chains that the router narrowed because the full width does not fit (HW-019, ADR-0033).
- Two-layer trial of plan 22 S4 (HW-019): 12 routing runs and the five frozen criteria; the trial failed (report `docs/verification/reports/two-layer-trial.md`), so the board stays on four layers. The stored board is unchanged.
- Two-layer trial criteria frozen (plan 22 gate G3, HW-019): the criteria file `docs/verification/plan-22-two-layer-criteria.md` is Approved; the waiver file gains the profiles `placed-2l`, `routed-2l` and `stitched-2l`; the criteria file, `gnd_coverage.py`, `pcb_power_check.py` and `pcb_layout_check.py` join the controlled files of `scripts/hwq/approved-hashes.json`. The trial (S4) has not run.
- Strict DRC (plan 22 gate G1, HW-019): `LOAD_PROVEN` is `True` in `scripts/hwq/drc_strict.py` after the canary of plan 22 S1b (report `docs/verification/reports/plan-22-canary.md`); a clean strict run now exits 0, and a report without the sentinel finding still exits 2.
- Board generator and routing tools (plan 22 S3, HW-019; the stored board is unchanged until S5): via 0.6 mm with 0.15 mm annular ring and hole-to-hole 0.45 mm, project silk and text floors of the quality gate, every DRC and ERC severity `error`, VBUS and VBUS_IC tracks 0.65 mm (IPC-2221 at 1.72 A), the silk waiver rules and the `SPIKE_PROFILE` switch removed; 45 degree tracks from the ring cells and the stitcher, `snap_angle` in the router input, clean-up of width steps and collinear fragments; the picker ranks runs by the quality gate and takes the policy, waiver file and layer count as options; two-layer modes of the power and layout checks and of the finishing script; the router never uses In1 or In2 of a two-layer board; the waiver profile of the strict DRC (`stitched-<n>l`) follows the copper layer count in `gate.py`, `drc_strict.py`, `ci_hw.sh`, `fab.sh` and `run_finish.sh`.
- Silkscreen and text of the board (plan 22 S3 item 7, owner decisions D49 and D63; the stored board is unchanged until S5): project copies of 16 stock footprints in `CUSTOM.pretty` (same names; no Fab reference text or small notes, Value field hidden, silk kept 0.15 mm from pads and courtyard, pin 1 marks moved or shrunk to fit, no silk on the LEDs); references are 1.0 mm text on the Fab layer except J1, SW1, U9, TP1 to TP12 and TVS2 on the silkscreen; the bottom map of the references is removed; the fab package gets `assembly-bottom.pdf` next to `assembly.pdf`.

### Removed

- **"Add a circuit simulation" contributor page** (plan 28): the page and its row in the contributing index are removed.

### Fixed

- **Board pictures on the documentation site fit a phone screen**: the lit-board figures on block pages no longer have a minimum width of 620 px, so they scale to the card and are not cut off.

### Added

- Tools of plan 22 S3: `gnd_coverage.py` (GND coverage of the back layer, islands, USB pair over GND), `test_fixed_parts.py` (housing-fixed parts and outline equal the golden record), `pcb_usb_pair.py` (routes D+ and D- as a pair, J1 ties on opposite layers, equal vias and layers, skew bumps), `scripts/hwq/boardlayers.py` (copper layer count of a board file).
- ESD array of the USB-C signal lines: one TPD4E05U06DQAR (U16) replaces U6, TVS3 and TVS4 in the schematic generator, with a generated USON-10 footprint, evidence file `tpd4e05u06.yaml` and sourcing entry C138714; the stored board is unchanged until plan 22 S5 (HW-019 SQ-08, HW-003; ADR-0035 Accepted; plan 22 S2b). Owner gate G2 (D71, D72): the quality-gate policy lists U16 in `protection_refs` and the single nets `USB_DP` and `USB_DN` as the differential pair (hash in `approved-hashes.json`); HW-003, HW-017 and HW-021 amended.
- Board revision stamped at fab time: `scripts/fab_identity.py` (revision from git, stamp of a work copy, panel and DRC-parity checks); `fab.sh` marks every package that is not an orderable release with `NOT-FOR-ORDER.txt`; `fab-release` publishes a release only for an orderable `hw-x.y.z` package (HW-024, ADR-0034; plan 21 S3).
- Hardware quality gate: identity rules ID-01 (title blocks, project variable `HW_REV`) and ID-02 (one board text `busy-light ${HW_REV}`), report-only (HW-024; plan 21 S1).
- Version-name lint `scripts/check_version_names.py` (rules VN-00 to VN-05, allow list with reasons) (plan 20 S3).
- `scripts/golden_hw.py` (digests and text items of every hardware output, to prove a refactor changes nothing) and `scripts/profile_scope.py` (plan 20 S0).
- README pictures of the board in the housing and of the centre-disc FEM, drawn by `mech/render_board_images.sh`.
- Off-centre press and FEM analysis of the centre disc: `mech/analysis/button_press.py`, `mech/analysis/fem_disc.py` (MECH-004, MECH-010, MECH-013; plan 17).
- Centre button in the housing model: lid aperture, `disc` and `stop_ring` parts from `mech/freecad/button_geometry.py`, interference and tolerance checks, coupons (MECH-004, MECH-015; ADR-0026, ADR-0027; plan 17).
- U5 fallback analysis: evidence `tps3808e.yaml`, `sim/vdd_u1_clamp.py`, `tps3808e_window` (HW-021, ADR-0025).
- Copper checks `strip` and `vias`, picker key and `MULTI_VIA` stitcher (HW-018; plan 11 S3).
- LED power-cap firmware: `power_cap`, `led_out` (single LED output point, total-current limiter), Zephyr glue, hardware seam, Kconfig values, binding and overlays for `native_sim` and `esp32c3_devkitm`; 94 ztest cases (SW-005 to SW-011; plan 13 S2).
- Software checks `scripts/check_led_choke_point.py`, `scripts/check_power_budgets.py` and `scripts/run_mutants.sh`; `scripts/ci_sw.sh` also runs a `-Werror` host build, clang-tidy, coverage thresholds and sanitizers (SW-011).
- Power analysis `hw/sim/scripts/power_budget.py`, `u7_thermal.py`, `ampacity.py` and the budget table `docs/verification/power-budgets.json` (SYS-020, SW-011, HW-020).
- Hardware quality gate `scripts/hwq/` (23 schematic, routing and DRC-settings rules; report-only in `scripts/ci_hw.sh`) and `drc_strict.py` (HW-019, ADR-0029; plan 12).
- `scripts/sourcing_check.py`: live check of MPN, life cycle and stock for each BOM line (HW-008).
- Draft bring-up procedure `docs/verification/p1-bring-up-procedure.md` (plan 10).
- Round 58.5 mm board (ADR-0027): 32 ring LEDs in two arcs and 4 centre LEDs, module at the board edge, J1 on the board; generator, placement, routing and fab tools; stored board (HW-001, HW-005, HW-008; plan 08 section S).
- `mech/analysis/light_edge.py`: luminance model of the LED arc ends (MECH-015, ADR-0027).
- Placement-only runs `run_place_best.sh` and `place_table.py`; rule cost `PLACE_RULE_PEN` (plan 08).
- Repository scripts `run_in_kicad.sh`, `run_finish.sh`, `store_p1.sh` and `src/merge_drc.py` (plan 08 section R).
- Centre-button analysis `mech/analysis/button_disc.py`, `button_light.py`, button chains in `check_tolerance.py`, and `button_zone.py` (ADR-0026; plan 09).
- Switch evidence `sw-tl3342.yaml`, `sw-b3u-1000p.yaml` and `sw-ksc221.yaml` (plan 09).
- Supervisor analysis `sim/supervisor_options.py` and TPS3808 evidence (ADR-0025).
- ILIM drift analysis `sim/ilim_steps.py` and evidence `ilim-resistors.yaml` (HW-010).
- Skill `readme-refresh` and `scripts/readme_facts.py` (counts the README quotes, images that no page shows).
- `render_p1_images.sh`: README images of the board and its order panel; `test_readme_images.py` (HW-008, HW-009).
- Stored one-sided P1 board `board-p1/` (ADR-0023; HW-008, HW-010, HW-016, HW-017).
- `run_repass.sh`: second Freerouting pass with the existing copper locked (HW-008).
- `scripts/ci_hw.sh` runs the fab check without via-in-pad and the power check on the stored board (HW-008, HW-010).
- Power check `full_width_path`: each supply case is solved again without thin tracks (HW-008, HW-010).
- CI workflow `fab-release.yml`: builds the order package and refreshes the draft release `fab-latest` (HW-008, HW-009, DEV-007).
- Pre-route stitching `PRESTITCH=1` and `pcb_stitch.py --reuse-max` (HW-008).
- Order package scripts `scripts/fab_p1.sh`, `fab_package.py`, `fab_check.py` and `panel_tabs.py` (KiKit panel) (HW-008, HW-009).
- Generator switch `P1=1`: every assembled part on the top side (HW-008).
- Capacitor part numbers and the DC-bias bound script `hw/sim/scripts/dc_bias_caps.py` (HW-014, HW-015).
- Part evidence for TVS1, BZX84-C5V1, J1 and TVS2 (HW-012).
- BOM sourcing fields (`MPN`, `Manufacturer`, `LCSC`) from `sourcing.py`; `pcb_fabreview.py` lists parts without an MPN (HW-008).
- Board tooling: tidiness score `pcb_quality.py`, placement grid and antenna keep-out, `pcb_finish.py` (designators, fiducials), `pcb_rename.py`, fabricator-minimum check `pcb_fabcheck.py`; `scripts/ci_hw.sh` uses the strict waiver wrapper (HW-010, ADR-0020, DEV-004).
- Skill `pcb-route-and-gate`.
- Bulk-capacitance bound script `hw/sim/scripts/bulk_cap_bounds.py` (HW-014).
- Experiment profile `SPIKE_PROFILE=fine` (0.1 mm track and space) (ADR-0020).
- `run_best.sh` (best of N routing runs), `pcb_power_check.py` (voltage drop, plane cuts) and router rule `OUTER_ONLY`; TLV75733P 3.3 V regulator (HW-010, ADR-0019).
- `mech/render_readme_images.sh`: housing images for the README (MECH-007).
- Datasheet evidence for the BZX84C5V1, SN74LVC1G08, TLV75733P and TMUX1101 (HW-012).
- Housing model: lid spigot, snap bumps, PCB posts, bayonet detent and a tolerance check (MECH-001, MECH-004, MECH-005, MECH-007, MECH-009).
- FreeCAD coupon generator for the diffuser and the bayonet; model check of the bayonet lock (MECH-002, MECH-007, ADR-0014).
- First FreeCAD housing generator with shared dimensions and a tolerance check (MECH-001, MECH-004, MECH-006, MECH-007, MECH-009).
- Gate logic `sw/app/src/gate.c` with 20 unit tests (SW-005 to SW-010; plan 07).
- ztest smoke test; `scripts/ci_sw.sh` runs twister on `native_sim/native/64` (plan 07).
- Regulator heat analysis `hw/sim/scripts/regulator_heat.py` (HW-013).
- Supply-pin surge analysis in ngspice (HW-010, ADR-0016).
- `hw/sim/scripts/amendment2_numbers.py`: hold-off and ILIM numbers (ADR-0016).
- Generated KiCad project file and library tables (plan 06).
- Router option `planes=inner` (plan 06).
- PCB rule numbers in `pcb_rules.py` and a generated `.kicad_dru` (plan 06).
- `run_pcb.sh`: Freerouting jar hash check, stitching and `run_meta.json` (plan 06).
- LED stand-in footprints and a largest-dimension check (plan 06).
- README gallery images of the spike board by `render_readme_images.sh` (ADR-0012).
- Datasheet evidence format `hw/evidence/` (JSON Schema, per-part YAML) and `scripts/check_part_evidence.py` (HW-012, ADR-0017).
- Full-board schematic and script-generated PCB (ADR-0012).
- Process rules for generated hardware designs; strict ERC and DRC with a visible waiver list.
- `scripts/check_license_map.py`.
- Licences: Apache-2.0 for code, CC BY-NC-SA 4.0 for documentation, hardware and mechanics; `LICENSE.md`, `NOTICE`, SPDX headers, `reuse lint` in CI (ADR-0015).
- CI workflow `ci.yml`: documentation, Python tools, hardware, mechanical and software jobs.
- README as the project front page.
- Draft vulnerability handling process and key-management document in the technical file.
- Requirements baseline (NEED, SYS, SW, HW, MECH), architecture blocks, risk register and ADRs under `docs/`.
- Project structure for Zephyr software (`sw/`), KiCad hardware (`hw/`) and FreeCAD mechanics (`mech/`).
- Engineering process: lifecycle with gates, Elephant-Goldfish planning, document control, verification strategy.
- Standards: C coding (CERT C and MISRA C subset), hardware and mechanical design-for-X, writing (ASD-STE100 based), diagrams as code.
- Regulatory scaffolding for EU market access: applicability assessment, compliance matrix, technical-file index.
- Traceability check, documentation style check and diagram build scripts.
- Draft user documentation skeleton, `CONTRIBUTING.md` and `SECURITY.md`.
- Claude Code project instructions and skills (`CLAUDE.md`, `.claude/skills/`).

### Changed

- READMEs brought in line with the repository on 2026-12-08: requirement, ADR and review counts (34 of 118 approved, 31 ADRs, 28 reviews), the 36-LED prototype instead of 16 LEDs, the board identity and order release path (plan 21), board images re-rendered (the bottom reads `busy-light unreleased`).
- CI actions on Node.js 24: `actions/checkout` v7.0.1, `actions/setup-python` v7.1.0, `actions/upload-artifact` v7.0.2 (pinned by SHA); the `fab-release` test step no longer names the deleted spike gate.
- Board identity without a version: bottom text `busy-light ${HW_REV}` and both title blocks carry the placeholder; the project sets `HW_REV = unreleased`; symbol library `busylight_gate` renamed `busy_light`; `scripts/hw_set_identity.py` (HW-024, ADR-0034; plan 21 S2).
- No version labels in live names: `scripts/fab.sh`, `busy-light.json`, `tests/data/board.net`, `board-*.png`, CI artefacts `fab-package` and `fab-notes` (plan 20 S3).
- Hardware tests run on the board; shared builds `board_build.py` and `sheet_build.py` (plan 20 S1a).
- The stored board is `hw/kicad/board/busy_light.*`; a board version is a git tag.
- Hardware tree: generators in `hw/kicad/gen/`, tests in `hw/kicad/tests/`, models in `hw/kicad/sim/`; `fab-release.yml` fails when the board file is missing (plan 18 S2).
- Plunger column under the centre disc 4 mm across with a cone into the plate (MECH-013).
- Housing model 65.5 mm around the 58.5 mm board, hooks and posts in the board keep-outs (MECH-001, MECH-004, MECH-009; ADR-0027).
- README housing images show the centre disc (MECH-004).
- Schematic legibility: re-laid sheet, four schematic images, pin numbers of passives hidden (HW-019).
- Board revision 8: 133 parts, no hardware current gate, Omron B3U-1000P centre button, R_ILIM1 16.2 kohm (HW-001, HW-006, HW-017, HW-018, HW-020; ADR-0028, ADR-0030).
- Power check at the HW-020 maximum of 1.72 A; bulk and DC-bias bounds for the no-gate design (HW-020).
- BOM: LED Worldsemi WS2812B-2020-V6, R21 Yageo AC0603FR-07887KL, SW1 TS5215A (HW-008, HW-012, ADR-0025).
- U5 is the TPS3808G01DBVR with a 910 k / 100 k divider and 68 nF; R_ILIM3 54.9 k (ADR-0025).
- Placer keeps the seed with the fewest rule misses (plan 08).
- Gate rework: AND gate U10 restored, 10 kohm on GPIO0, ESD diode and 100 ohm on each CC line, test pad on FAULT_N (ADR-0024; HW-003, HW-010).
- R22 is the RLM12FTCMR005 5 mohm current-sense resistor (HW-017).
- Placement keeps the module courtyard free, module 5 mm nearer the antenna edge, eight parts in 0402 (ADR-0023; HW-005, HW-010).
- Schematic simplified for one-sided placement: 97 parts (ADR-0023; HW-010, HW-016).
- Power check splits VBUS and VBUS_IC (HW-017).
- R22 damping link between VBUS and VBUS_IC; R_ILIM3 27.7 k (HW-010, HW-017).
- TVS1 is the Nexperia PESD5V0S1BA (HW-010).
- J1 is the GCT USB4085-GF-A and TVS2 the Nexperia PESD3V3L1BA (HW-008, HW-012).
- Capacitor values set; C4 and C32 are do-not-populate spares, applied by `pcb_spare_caps.py` (HW-014, HW-015, HW-016).
- ILIM resistors are Yageo RT parts (HW-010).
- J1 to U7 drop gated at 100 mV by `pcb_power_check.py`, `fab_p1.sh` and the board test (HW-017).
- Placer enforces the input-path rules; `pcb_finish.py` writes a bottom silkscreen map and an identification text (HW-003, HW-008, HW-017).
- Do-not-populate spares get no solder paste (HW-016).
- Order package: full BOM lists the spares; `fab-release.yml` builds on pull requests without publishing; `fab_release_notes.sh`; a published release is not overwritten (HW-008, HW-009, HW-016).
- Order gates: exact ILIM values, must-place parts, `fab_owner_waivers.txt`, empty bottom paste, `pcb_layout_check.py`; `ci.yml` runs the hardware tests on every push (HW-008, HW-010, HW-016, HW-017; ADR-0016, ADR-0023).
- The default `pytest` run includes `hw/sim/scripts`; CI installs ngspice.
- A report image that no page shows fails a test.
- Spares C4 and C32 on the bottom within 7.5 mm of U7; LED capacitors keep out of the panel tabs; `pcb_sourcing.py` (HW-008, HW-016).
- U6 USBLC6-2P6 has LCSC C15999 (HW-008).
- No via in an SMD pad (`pcb_rules.via_hits_smd_pad`) (HW-008).
- Strict waiver limits lowered to the observed counts (DEV-002, DEV-004).
- U1 and U9 symbols carry the datasheet pad numbers (HW-010, DEV-002).
- Placement soft ties for the VBUS_IC and +3V3 current paths (HW-010).
- PCB flow: 0.15 mm default track, stitcher reuses ground vias, 4.6 mm antenna strip, `KEYFIRST` main path, clean-up `pcb_fix.py` (HW-005, HW-010; ADR-0012).
- ERC and DRC project files enable the default-ignored checks (HW-010, DEV-002).
- Schematic: SN74LVC1G08 AND gate for GATE_OK_RB; series resistor, 100 nF and zener at the TUSB321 and TMUX1101 supply pins (HW-010, HW-012; ADR-0016, ADR-0018).
- Generators use the approved HW-010 values (HW-010, ADR-0016).
- Diagrams: the check compares structure, not coordinates; explicit Noto Sans font; PlantUML pinned by SHA-256.
- Zephyr pin in `sw/west.yml` moved from v4.2.0 to v4.5.0.

### Removed

- The legacy gate-fragment schematic writer in `layout_sch.py` (PLACE, build, write) and its netlist fixture `tests/data/gate.net`. The board schematic is drawn by `layout_full.py`; the hold-off set C27 to C31 stays removed (ADR-0025). The writer and holdoff tests now read the board netlist.
- The commit-based board text `busy-light P1 <commit>`, its `BOARD_ID` override and the 0.8 mm and short-text fallbacks of `pcb_finish.py` (plan 21 S2).
- Board-profile machinery and the `P1` switch; a set `P1_PROFILE` stops the tools (plan 20 S2).
- The old `r58` board profile and its test data (plan 20 S1b).
- The 46 mm spike board, the hardware current-gate fragment and the gate-only models (plan 18 S1; ADR-0027, ADR-0030).
- Firmware `gate.{c,h}` and its tests, replaced by `power_cap` (SW-011; plan 13 S2).
- The 46 mm `r46` profile (plan 08 S6b).

### Fixed

- `fab-release` test job: git refused the checkout in the root container; the job sets `safe.directory` (plan 18 S2).
- `scripts/ci_mech.sh` did not fail on a generator error (`freecad -c` exits 0); generators run in `mech_run_generator.py`.
- SQ-06 legibility check: character width and the text angle of turned parts (HW-019).
- `render_p1_images.sh` cut rule with ImageMagick 7 and a comma-decimal locale.
- `scripts/ci_sw.sh` builds for `native_sim/native/64`; `sw-b3u-1000p.yaml` parses again.
- `fab-release` publish job: the KiKit warnings file is never empty (HW-008, HW-009).
- Board tools: orientations rounded to 0.001 degree, `pcb_full.mm` rounds to the nearest nanometre, U9 silkscreen cut at the edge, a via for each ring-cell island, outline arcs of at most 180 degrees (plan 08 section S).
- Paste on the spares C4 and C32 removed by a footprint-level override, so KiCad reports no library mismatch.
- Container wrapper mounts and `HOME`; `run_pcb.sh` and `run_repass.sh` keep `PYTHONPATH`; `run_finish.sh` stops on a crashed pass (plan 08 section R).
- `scripts/check_license_map.py` lists the new evidence files.
- `scripts/requirements-fab.txt` pins scipy (HW-008).
- `pcb_finish.py` places fiducials before the designators (HW-010).
- CI installs pip from apt with `--ignore-installed` in the KiCad image (HW-008, HW-009).
- Clean-up router points sit on the 0.1 um Specctra grid (HW-008).
- `fab_p1.sh`: via-in-pad and the power check fail the package (HW-008, HW-010).
- `pcb_ring.py` lays the data chain before the power stubs (HW-008).
- `pcb_fix.py`: re-routed supply pieces keep their current-based width (HW-008, HW-010).
- Stitch vias sit on the Specctra grid; ground on fine-pitch pads is retried at 0.15 mm (HW-008).
- The copper reader skipped locked tracks; one reader `pcb_rules.read_segments` (HW-008).
- Spare capacitors excluded from the BOM on the symbol too (HW-016).
- Datasheet footprints: TUSB321 X2QFN-12 redrawn, WS2812B-2020 pin pairing (HW-010, ADR-0019).
- CI after the first GitHub run: npm lockfile, root user in the KiCad container, pinned FreeCAD AppImage, virtual environment.

[Unreleased]: https://github.com/spoorcc/busy-light/commits/main
