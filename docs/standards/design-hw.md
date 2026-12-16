# Hardware Design Standard (KiCad / PCB) -- DFx

- **Status:** Draft

References (informative): IPC-2221/2222 (design), IPC-7351 (land patterns), IPC-A-600/610 (acceptability),
IPC-7711/7721 (rework), IPC-D-356 (netlist test), IEC 62368-1 (safety), IEC 61000 series (EMC), RoHS/REACH.

## 1. Design for Testability (DFT) -- mandatory
- Programming/debug access (SWD/JTAG) on every board revision, reachable in the **enclosed** product or via fixture; pogo-pin footprint option.
- Test points on all power rails, key signals, reset, boot-mode, and communication lines; >= 1.0 mm pad, labelled on silkscreen, on one side for fixture access, 2.54 mm grid where possible.
- Ability to power-cycle, isolate, and measure current per rail (0 ohm links / sense resistors where justified).
- Production test strategy defined **before layout** (ICT / flying probe / functional test) with a `TC-nnn` per check; self-test and manufacturing-test firmware mode specified as SW requirements.
- Unique identification: serial number, board revision readable by firmware (strap resistors / ID EEPROM) -- supports auditability.

## 2. Design for Manufacturing & Assembly (DFM/DFA)
- Design to the chosen fab's **published capabilities** (record fab + stackup in `hw/fabrication/README`); stay >= 20 % inside minimum limits.
- IPC-7351 land patterns, verified against datasheet (second-person check recorded); 3D models attached.
- Fiducials, panelisation/depaneling plan, tooling holes, keep-outs for pick-and-place; single-side SMT preferred; consistent component orientation; polarity and pin-1 marking.
- Minimise unique parts and package types; avoid parts that need special processes (BGA, hand-solder) without justification.
- Silkscreen: board name, revision, date code area, reference designators legible, no silk on pads.

## 3. Design for Reliability & Safety (DFR)
- Component derating (voltage <= 80 %, power <= 50-60 % of ratings; document exceptions); worst-case and thermal analysis.
- Protection: reverse polarity, over-current, over-voltage, ESD (IEC 61000-4-2) at every external interface.
- Power-up sequencing, brown-out, reset behaviour analysed; defined fail-safe states; LED drive current limits and thermal derating (photobiological safety considered).
- Creepage/clearance per applicable safety standard if mains/high voltage involved (otherwise state "SELV only").

## 4. Design for EMC / Compliance (DFEMC)
- Solid return paths, continuous reference plane where possible, decoupling per IC guidance, controlled loop areas, filtering on interfaces.
- Pre-compliance plan (near-field probing, conducted/radiated scan) in the verification plan; regulatory scope (CE/FCC, radio module certification) stated in SYS requirements.

## 4a. Regulatory design rules (CE) -- see `docs/regulatory/`
- Decide power source early: **SELV-only (e.g. USB-C) or certified external PSU** avoids mains design; mains inside the product brings LVD/EN 62368-1/EN 60598-1 creepage, clearance, insulation, fusing, flammability.
- EMC by design: pre-compliance plan, ESD/EFT/surge protection at ports, filtering, return paths, spread-spectrum/slew control for LED drivers, switching regulator layout. Keep margin >= 6 dB to limits in pre-scan.
- Radio: prefer pre-certified module with documented antenna/layout constraints (keep-outs, ground plane); retain grants/certificates in the technical file.
- Debug ports: secure or disable in production (CRA); document test-access trade-off with DFT.
- Labelling space reserved on PCB/enclosure for type/serial/rev; RoHS/REACH material declarations per BOM line; SVHC tracking.
- Photobiological safety of LEDs (EN 62471) assessed and limited by design (current, optics, diffuser).

## 5. Design for Cost / Supply chain (DFC)
- Every BOM line: MPN, manufacturer, lifecycle status (not NRND/EOL), >= 2 sources or a recorded risk acceptance (`RISK-nnn`), alternates listed.
- RoHS/REACH status recorded; open-source-friendly, widely available parts preferred.

## 6. Design for Serviceability / Repair (DFS)
- Accessible connectors, socketed/ replaceable parts where justified, documented rework notes, no hidden single-use fasteners on the PCB.

## 7. Design process and quality gates
- Schematic: function blocks (a frame per block; the quality gate does not read hierarchical sheets yet and marks the SQ rules NOT RUN for a schematic that has one), ERC clean (zero unexplained warnings), net names meaningful, notes for non-obvious choices referencing `HW-nnn`/`ADR`.
- Schematic quality gate (proposed; rules, numbers and checks in `docs/standards/hw-quality-rules.md`, run by `scripts/hwq/gate.py`):
  - Every part has a `Function` field: one sentence that says why it exists. It is visible for protection, pull, series and do-not-populate parts. A part with no stated function is a candidate for removal.
  - Every block has a title and a `Function:` note, at most 40 parts. Power names are visible on every rail except ground. A net with three or more pins has a name.
  - A rail source pin is typed `power_out`; a `PWR_FLAG` is added only where no pin drives the rail. One pull resistor per node and rail. One ESD array per connector. Each protection part names its exposure. Debug pins stay free for test.
- Layout: DRC clean with fab rules loaded; length/impedance rules where relevant; peer review of schematic **before** layout and of layout **before** release.
- Layout quality gate (proposed; same standard): one track width per run except at pads, vias and short neck-downs; 45 degree routing; no hairpin corners; no split straight runs; matched USB pair; protection close to the connector; a recorded two-layer trial before a four-layer board.
- Project settings (proposed; same standard): every DRC and ERC severity is `error`; minima are at or above the floors of the standard; the DRC also runs with the strict rule file `scripts/hwq/rules/strict.kicad_dru`.
- Release package per revision `hw/fabrication/<rev>/`: Gerbers, drill, BOM, PnP, schematic PDF, ERC/DRC reports, STEP, assembly drawing, checksums.
- Bring-up plan and first-article inspection recorded in `docs/verification/reports/`.
- Libraries: project-local symbols/footprints in `hw/kicad/libs/`, each part with datasheet link, MPN, lifecycle fields.

## 7a. Drawing and layout conventions (from RV-037)

Schematic:
- Ground symbols point down. Supply symbols point up. A part to ground hangs below its node.
- Net labels and text are horizontal. Signals run from left to right.
- Draw each decoupling capacitor next to the pin that it serves, also when it sits near another part on the board.
- For each part, ask: who reads this signal, and what is the simplest circuit that does the job? Say on the sheet why a simpler part is not enough.
- When an ADR removes a function, check every part, pin assignment and decision that existed only for it.

Layout:
- Start from the vendor reference circuit and layout (module, ESD array, regulator). Record each deviation and its reason.
- Fab minima and the gate floors are limits, not defaults. Signal tracks 0.2 mm or wider; 0.15 mm only as a short neck at a fine-pitch pad.
- Place parts in the order of the signal, so that the track runs straight. Turn two-pad parts so that equal nets face each other.
- Smallest decoupling capacitor nearest to the pin, then the larger ones.
- Flow-through ESD arrays: the line enters one side and leaves the other. No stub.
- Differential pair: set width and gap from a recorded impedance calculation, keep the legs together, fix skew at the source. Do not add meanders to pass a check.
- Join tracks without acute forks or jogs.
- All surface-mount footprints on the top side, also unpopulated ones.
- Use inner layers for the rails where their loads are.

## 8. Review checklist (use in `design-review`)
DFT hooks present? Test coverage by TC? Fab limits respected? Footprints verified? Derating done? Protection at interfaces?
Second sources? ERC/DRC clean? Revision/serial identifiable? Mechanical fit checked against STEP (see mechanical standard)?
Quality gate output stored (`scripts/hwq/gate.py`, `drc_strict.py`)? Does every part state its function? Rendered blocks read as pictures, not only as files (standard `hw-quality-rules.md` section 5)?
