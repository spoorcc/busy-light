# Hardware quality rules: schematic, routing and DRC settings

- **Status:** **Approved** (owner, Ben Spoor, 2026-12-08, plan 22 gate G0, decision D66 in `docs/journal/2026-12-08-plan-22-hardware-gate.md`; recorded by the
  assistant). Text: Draft 3 (plan 22 S0: rows SQ-19 and DQ-07 added, DQ-06 and RQ-06 texts aligned with the checks).
- **Date:** 2026-11-30, revised 2026-12-02 after RV-023
- **Amendment 2026-12-16 (RV-037, plan 27 D4):** the owner approved adding SQ-20, RQ-08 to RQ-14 and the stricter SQ-10, and
  then the seven new numbers (decision D86 in `docs/journal/2026-12-16-design-review-decisions.md`).
- **Origin:** an external design review of the P1 board (2026-11-30; reviewer not named at the owner's request) and the
  measurements of plan 12. Plan: `docs/plans/12-stricter-hw-quality-gate.md`. Review record: `docs/reviews/RV-023-plan-12-quality-gate-goldfish.md`.
- **Traces:** HW-019 (new, Draft), HW-009 (not changed), HW-008, HW-006, HW-010, ADR-0020, ADR-0029 (Proposed); `docs/standards/design-hw.md` section 7;
  `docs/process/hw-generated-design-guardrails.md`.

**Why.** The old gate asks "is the design legal": ERC and DRC clean, fab limits met. A board can pass that and still be
sloppy: unreadable schematic, parts nobody can explain, tracks that change width in the middle of a run. This standard adds
rules for "is the design tidy and explained". Every rule has a check in `scripts/hwq/` that reads the KiCad files and imports
nothing from the generators (guardrails section 2). A rule without a check is a review item, listed in section 5.

Labels: **[review]** the number or rule comes from the external review; **[measured]** the threshold was set from numbers
measured on the stored P1 board (plan 12 section 2); **[project]** a project choice without outside source; **[doc]** from a
document that was read (named in the guardrails). All thresholds are project choices: no fabricator or standard demands them.
Thresholds live in `scripts/hwq/thresholds.py`; the "Threshold" column and the floors table below are checked against that file
by a test (the other numbers in the text are not). The policy file and the thresholds were written by the assistant and are
provisional until the owner approves them: until then a pass of the gate is not independent evidence (guardrails section 2).

## 1. Schematic rules (SQ)

| Rule | Statement | Threshold | Label | Check |
|------|-----------|-----------|-------|-------|
| SQ-01 | Every part except power symbols and `PWR_FLAG` has a `Function` field: one sentence that says why the part exists. The field is visible on the sheet for protection parts (TVS, ESD array, zener), pull and series resistors, and do-not-populate parts; it may be hidden for the other parts (it still goes to the BOM). Protection parts cite at least one ID (`HW-`, `SYS-`, `NEED-`, `SW-`, `ARCH-`, `ADR-`, `RISK-`, `DEV-`); the gate checks the form of the ID, not that it exists. | 20 to 80 characters; not equal to Value, Description or Reference; no `tbd`, `todo`, `xxx`, `???` | [review] [project] | `hwq.rules_sch.sq01_function` |
| SQ-02 | The Value text of every power symbol is visible (the `hide` flag as an atom, as `(hide yes)` in `effects` and as `(hide yes)` under the property all count), except on ground nets. A symbol that hides its name makes `VBUS`, `VBUS_IC` and `+5V` look the same. | 0 hidden on non-ground rails | [review] | `sq02_power_labels` |
| SQ-03 | A rail whose source is a part listed in the policy has that source pin typed `power_out`, and then carries no `PWR_FLAG`. A `PWR_FLAG` is allowed only on a net with no `power_out` pin (connector-fed rails, rails behind a series part), at most one per net. | 0 | [review] | `sq03_power_flags` |
| SQ-04 | Every net with three or more pins has a name from a label or a power symbol. No auto-named `Net-(...)`. Two-pin series nodes may stay unnamed. | 0 unnamed nets with 3 or more pins | [review] [project] | `sq04_net_names` |
| SQ-05 | The schematic is split into function blocks. Each block is a frame (rectangle) or a hierarchical sheet with a title text and a note that starts with `Function:`. Every part lies inside exactly one frame. A hierarchical sheet is not read by the loader: the schematic is refused and every SQ rule is NOT RUN. | 0 parts outside a block; at most 40 parts per frame | [review] [project] | `sq05_blocks` |
| SQ-06 | Text and symbols are readable: visible text at least 1.27 mm high; no two visible texts overlap; no two symbol bodies overlap; no wire crosses a foreign symbol body. | font 1.27 mm; overlap tolerance 0.1 mm | [review] [project] | `sq06_legibility` |
| SQ-07 | One node has one pull resistor per rail. Two resistors from one net to the same rail need a waiver (`DEV-nnn`, Approved, naming SQ-07) that says why. | 0 | [review] | `sq07_parallel_pulls` |
| SQ-08 | One multi-channel ESD array protects the signal lines of one connector. Two or more single-channel TVS diodes on the signal lines of the same connector are a finding. Rail clamps (VBUS) are not signal lines. A deliberate choice recorded in an Accepted ADR needs a waiver like any other. | 0 | [review] | `sq08_esd_consolidation` |
| SQ-09 | Every ESD or TVS part is listed in the policy, and at least one of its non-ground nets reaches a connector pad listed in the policy or is a net the policy lists as exposed with a written reason (a button actuator, an antenna). A pass-through array may have one such net on each side. Otherwise the part has no recorded exposure. | 0 | [review] | `sq09_protection_exposure` |
| SQ-10 | Debug pins of the MCU module (UART0) reach a test point or a debug connector, and carry nothing else except a pull resistor to a rail. Strap pins carry only a pull resistor, a test point or a boot switch. Any other use is a finding, and the message names the unused GPIO pins. | 0 | [review] | `sq10_pin_policy` |
| SQ-19 | Every symbol that goes to the BOM (not a `#PWR` or `#FLG` symbol, not marked `(in_bom no)`) has non-empty `MPN` and `Manufacturer` fields (RV-027 C2; plan 18 section 4.3). | 0 | [review] [project] | `sq19_sourcing` |
| SQ-20 | Ground symbols point down, supply symbols point up, and labels are horizontal (RV-037). | 0 | [review] | `sq20_orientation` |

Notes.
- SQ-00 (not a design rule) checks that the net model of the gate equals the KiCad netlist export when `--netlist` is given. A
  difference means the checker is wrong, and the other SQ results are then not trusted.
- SQ-03 is about pin types, not about ERC. A flag that silences ERC on a rail with a mistyped source hides a wrong
  symbol. The fix is the pin type.
- SQ-05 counts a frame as a closed `rectangle` graphic with a title text inside its top band and a `Function:` note inside.
  The block rule replaces "hierarchical" in `design-hw.md` section 7 for a flat sheet. A hierarchical design needs the loader extended first.
- SQ-08 and SQ-09 need the connector list of the policy. They do not decide whether protection is needed; they decide
  whether the reason is written down. The owner decides the protection (see plan 12 section 7, question 2).
- A series damping or filter resistor between an MCU debug pin and its net is not allowed by SQ-10: the pin still carries
  a functional signal.
- SQ-07 and SQ-08 can meet Approved texts: HW-010 (Approved) states the parallel pull-downs R2 with R18 and R3 with R19 as an
  owner decision of 2026-11-05, and ADR-0024 (Accepted) chose two single-channel diodes for CC1 and CC2. A finding there is not
  "wrong" in the sense of the review; the owner either changes the design (amending HW-010 or ADR-0024) or approves a
  deviation that names the rule. Plan 12 section 7, question 2.
- Limits of the SQ checks (proxies): SQ-01 and SQ-06 are hygiene, not proof of quality (a generator can fill the text
  fields; the owner reads the `Function` texts). SQ-06 does not model the justification of rotated text. The loader refuses
  a schematic file version other than 20231120, any element that can join nets (`sheet`, `bus`, `bus_entry`,
  `hierarchical_label`, `netclass_flag`, `directive_label`) or any element outside its list, and a symbol that is mirrored and rotated by
  90 or 270 degrees (the order of mirror and rotation is not validated against KiCad). Each of these makes the SQ rules
  NOT RUN, never a pass.

## 2. Routing and placement rules (RQ)

Read from the `.kicad_pcb` file (KiCad 10 format). A run is a chain of same-net, same-layer segments that meet at nodes with
exactly two segment ends and no pad or via.

| Rule | Statement | Threshold | Label | Check |
|------|-----------|-----------|-------|-------|
| RQ-01 | A run keeps one width. A width change is allowed only at a pad or a via, or as a neck-down: the narrower piece is at most 0.6 mm long and ends in a pad. | 0 changes; neck 0.6 mm | [review] [measured] | `hwq.rules_pcb.rq01_width_continuity` |
| RQ-02 | Segments run at multiples of 45 degrees. A segment off the grid is allowed only if it is at most 0.3 mm long (a pad alignment jog; the check does not test that a pad is near). | tolerance 0.5 degrees; jog at most 0.3 mm | [measured] | `rq02_angles` |
| RQ-03 | No hairpin: the angle between two consecutive segments of one net is at least 90 degrees. | 90 degrees (tolerance 0.5) | [measured] | `rq03_acute_corners` |
| RQ-04 | A straight run is one segment: no two collinear segments of the same width meet at a node without pad or via. | 0 | [measured] | `rq04_fragmentation` |
| RQ-05 | A two-pad signal net is routed at most 1.5 times its pad-to-pad distance, when the pads are more than 3 mm apart. Rails and ground are not counted. | ratio 1.5; distance 3 mm | [measured] [project] | `rq05_detour` |
| RQ-06 | A differential pair listed in the policy has matched length, the same via count and the same set of layers. A leg is a chain of nets when a part (an ESD array) splits it; the lengths, vias and layers of the chain are added. A listed net that has no pad on the board is a finding (it is not counted as 0 mm). | skew at most 0.5 mm; via count equal | [project] | `rq06_diff_pair` |
| RQ-07 | An ESD or TVS part sits close to the connector pad of the line it protects. | pad to pad at most 10 mm, straight line | [project] | `rq07_protection_distance` |
| RQ-08 | A track is not narrower than the preferred width, except a short neck that ends at a pad (RV-037). | signal and rail width 0.2 mm; neck at most 1.0 mm | [review] [project] | `rq08_preferred_width` |
| RQ-09 | A differential pair listed in the policy is coupled along its run. | gap at most 0.25 mm over at least 80 % | [review] [project] | `rq09_pair_coupling` |
| RQ-10 | Each IC supply pin on a rail has a capacitor near it, and the nearest one is a small one. A DNP capacitor does not count; rail source pins are not checked. | capacitor within 4 mm; small means at most 100 nF | [review] [project] | `rq10_decoupling` |
| RQ-11 | A protection array of four pads or more has each line on two of its pads, so that the line passes through. | 0 open | [review] [doc] | `rq11_flow_through` |
| RQ-12 | No acute fork where three or more track ends meet (RQ-03 covers two). | 90 degrees (tolerance 0.5) | [review] | `rq12_acute_forks` |
| RQ-13 | On a net with three or more pads, two pads that the copper joins without a third pad in between are joined at most 1.5 times their distance (RQ-05 ratio). Ground is not counted. | pads more than 1 mm apart | [review] [project] | `rq13_pad_detour` |
| RQ-14 | No surface-mount footprint on the bottom side; test points, fiducials and holes excepted (HW-008). | 0 | [review] | `rq14_bottom_smd` |

Notes.
- The old tidiness numbers (`pcb_quality.py`) only ranked boards that had the same gate score. RQ-01 to RQ-04 are limits.
- The minimum width of a power path stays in `pcb_power_check.py` (voltage drop, full-width path, HW-017). A flat minimum
  width per net would fail the small branches of a rail that carry a few milliamperes; RQ-01 finds the visible defect.
- RQ-06 uses 0.5 mm because the project has no better source. USB full speed does not need length matching by the USB
  standard; the Espressif and TI guides ask for a matched pair (guardrails section 3). The number is a project choice and
  can change by owner decision.
- Limits of the RQ checks (proxies): the board loader reads straight segments, vias, footprints and pads (a pad touches a
  track end of its own net within half of its larger side plus 0.01 mm). RQ-01, RQ-03 and RQ-04 see only nodes with exactly two
  segment ends, so a width step or hairpin at a node with three ends is not seen. RQ-05 sees only nets with exactly two pads, so
  a test point on a net exempts it. Arc tracks, zones, silk graphics and silk stroke width are not read: a board with arc
  tracks is refused (NOT RUN). The board file version must be 20260206.
- The KiCad 10 manual may list native constraints for track angle and segment length. They are not used until a read of
  that manual confirms the names (guardrails section 7).

## 2a. Draft rules of plan 34 (not blocking)

**Status: Draft.** The owner approved the plan that adds these rules (2026-12-24). The owner has not decided that they block. They report only.
RQ and SQ rules: `scripts/hwq/draft_rules.py` with the policy `scripts/hwq/policy/lumnal-draft.json`. The approved gate, policy and
thresholds do not contain them. The board before plan 34 fails each of them.

| Draft rule | Statement | Threshold | Check |
|------|-----------|-----------|-------|
| RQ-15 | Each polarised part of the policy list has a mark (dot or line) on the top silkscreen. The nearest pad of the mark, over all polarised parts, is pin 1 or the cathode of that part. The part does not cover the mark. | at most 2 mm from the pad; at least 0.15 mm from each pad | `rq15_marks` |
| RQ-16 | A via has a copper ring that is 20 % above the minimum of the shop. | 0.18 mm | `rq16_via_ring` |
| RQ-17 | A ground test pad is near each reset and boot test pad. | 10 mm | `rq17_probe_ground` |
| SQ-21 | A processor pin does not connect directly to an open-drain output. A resistor is in series. | 330 ohm | `sq21_open_drain` |
| SQ-22 | A part that the owner removed is not in the schematic. | 0 | `sq22_removed` |
| SQ-23 | The enable pin of the load switch connects only to one resistor, and that resistor goes to `VBUS_IC`. | 270 kohm | `sq23_enable` |
| PC-1 | The supply of each IC stays between its minimum and its maximum at 4.75, 5.0 and 5.5 V input, without load and with full load. At 4.5 V the check gives no verdict (ADR-0016, M4). | datasheet range; 5.55 V for the LEDs (owner, 2026-12-24) | `hw/sim/scripts/supply_windows.py` |

A panel tab is at least 5 mm wide: `scripts/panel_tabs.py` refuses a smaller one. This check blocks the order package.

Limits. RQ-15 reads circles and straight lines of the board, not of a footprint. It takes the body from the fabrication layer; a part without
one has no body check. PC-1 is a calculation, not a measurement.

## 3. DRC and project settings (DQ)

| Rule | Statement | Threshold | Label | Check |
|------|-----------|-----------|-------|-------|
| DQ-01 | Every DRC and ERC rule severity stated in the `.kicad_pro` file is `error`; none is `warning` or `ignore`; every DRC key of `scripts/hwq/rules/drc_severity_keys.txt` is stated (an absent key falls back to a KiCad default the gate cannot see); `drc_exclusions` is empty. The set of ERC keys is not checked (KiCad key names unverified). | 0 other, 0 missing, 0 excluded | [project] | `hwq.rules_dq.dq01_severities` |
| DQ-02 | The design-rule minima in the `.kicad_pro` file are not looser than the floors of the table below. | table | [doc] [project] | `dq02_setting_floors` |
| DQ-03 | The board has a `.kicad_dru` file that parses, and every minimum stated in it is at least as strict as the floor of the same constraint (mapping in the floors table). It does not require a rule for every floor: coverage comes from DQ-02 and DQ-04. | table | [project] | `dq03_dru_floors` |
| DQ-04 | The DRC runs with `scripts/hwq/rules/strict.kicad_dru` instead of the board's rule file, with all severities and the zone refill. The run is on a copy of the whole board folder (project, library tables, `*.pretty`, schematic for the parity check). The result has no finding outside the ratchet of DQ-05, and an allowance with `refs` or `refs_any` holds only for findings that name such a reference. A clean run exits 2 (NOT RUN) while the load of the rule file is not proven. | 0 | [project] | `scripts/hwq/drc_strict.py` (needs `kicad-cli`) |
| DQ-05 | A waiver ceiling in `known-open-violations.json` (`strict_allow`) is not above the count in the DRC report of the same run (CI), or, without one, in the newest stored `docs/verification/reports/hw-drc/drc_pass<N>.json` (plan 18 S2) (which has no board hash; a changed board with a stale report is compared with stale counts). A class that the report does not show has ceiling 0. The ceilings belong to a DRC profile (`stitched-4l`); the gate runs only for the v0 board (`hw/kicad/board`). | ceiling at most the observed count | [measured] | `dq05_waiver_ratchet` |
| DQ-06 | The copper layer count equals the policy value, and, when the board has more than two copper layers, the policy names the ADR and a stored two-layer trial under `docs/verification/reports/`. The evidence file names `layers.board_file` of the policy exactly; it is not checked that the trial's result is favourable. | evidence file names the board file | [review] | `dq06_layer_evidence` |
| DQ-07 | No free silkscreen text (`gr_text`, `gr_text_box`, footprint user text on `F.SilkS` or `B.SilkS`) equals, after trimming, case folding and expanding `${REFERENCE}` to the owning footprint's reference, a reference designator of the board. Footprint reference fields are not free texts (RV-027 D2; plan 18 section 4.3). | 0 | [review] | `dq07_silk_refs` |

Floors (millimetres):

| Setting | `.kicad_pro` key | Floor | Basis |
|---------|------------------|-------|-------|
| Clearance | `min_clearance` | 0.15 | guardrails section 3 (fab 0.10 plus margin) |
| Track width | `min_track_width` | 0.15 | owner choice 2026-11-17 (ADR-0020) |
| Via diameter | `min_via_diameter` | 0.6 | via of the board is 0.6 / 0.2 (plan 34 L3) |
| Via annular ring | `min_via_annular_width` | 0.15 | multilayer minimum cited by ADR-0020; guardrails section 3 records 0.18 as the two-layer minimum and 0.25 as a suggestion; board ring is 0.20 (RQ-16 asks for 0.18 at each via) |
| Hole to hole | `min_hole_to_hole` | 0.45 | fab 0.45 (guardrails section 3); the stored board's via-to-via gap is at least 0.467, and the J1 through-hole pads (0.85 mm pitch, 0.4 mm drill) give 0.45, no margin |
| Hole clearance | `min_hole_clearance` | 0.25 | value already in use; guardrails section 3 records 0.28 as the fab value for a plated hole to a track (suggestion 0.35), so this floor is below the fab value |
| Copper to edge | `min_copper_edge_clearance` | 0.3 | guardrails section 3 |
| Silk clearance | `min_silk_clearance` | 0.15 | fab 0.15, pad to silkscreen (guardrails section 3); the strict rule leaves out tracks and tented vias, which may carry silk (D96) |
| Text height | `min_text_height` | 1.0 | fab 1.0 (guardrails section 3) |
| Text thickness | `min_text_thickness` | 0.15 | fab silk line 0.15 (guardrails section 3) |
| Through hole | `min_through_hole_diameter` | 0.2 | via hole of plan 34 L3; the fab page read on 2026-12-24 named no extra cost |

The fab numbers come from the capability page that the guardrails record (read 2026-11-05 and 2026-11-08). They were not
read again for this standard. **The floors are not the 20 % margin of `design-hw.md` section 2.** Several equal the fab limit
(0 % margin) and the hole clearance floor is below it; they say what a setting may not be loosened beyond, so that the gate does not
reject the stored board for its present values. The stated rule "stay at least 20 % inside the fab limit" is a design
target that no check measures. Whether to raise each floor to the fab value plus 20 %, or to record a deviation per floor,
is the owner's decision (plan 12 section 7, question 4).

`strict.kicad_dru` is generated from this table by `scripts/hwq/make_dru.py` (a test compares the file with the generated text).
Constraint to floor key: `clearance` to `min_clearance`, `track_width` to `min_track_width`, `via_diameter` to
`min_via_diameter`, `annular_width` to `min_via_annular_width`, `hole_to_hole` to `min_hole_to_hole`, `hole_clearance` to
`min_hole_clearance`, `edge_clearance` to `min_copper_edge_clearance`, `silk_clearance` to `min_silk_clearance`,
`text_height` to `min_text_height`, `text_thickness` to `min_text_thickness`, `hole_size` to `min_through_hole_diameter`.

Rules written in `strict.kicad_dru` use only constraint names from the KiCad custom-rule documentation (the name list was
written from memory; it is not recorded in the guardrails and is not proven by the canary yet). A rule file that KiCad rejects can look like a clean run (guardrails rule 4). Until a canary board with known
violations has shown that the file loads (plan 12 step S6), a clean DQ-04 run exits 2 (NOT RUN, "rule file load not proven");
TC-218 stays "not passed". A finding still exits 1. Predicted on the stored board (static read, not run): `text_height` and
`text_thickness` findings (ten visible F.SilkS designators are 0.8 mm high with 0.12 mm thickness against 1.0 and 0.15; the
B.SilkS identification text is 0.8 mm high with 0.15 mm thickness, so only its height is below the floor) and silk clearance findings (floor 0.15, the stored setting is 0.0). The baseline report does
not list them: DQ-04 was not run.

Implementation tolerances (they set how a check measures; they are not rules): title band 6 mm (SQ-05); wire shrink 0.3 mm
(SQ-06: a wire crosses a body only inside the body shrunk by this much); character width 0.85 of the height (SQ-06 text
box estimate); collinear above 179.9 degrees (RQ-04); node tolerance 0.05 mm (a pad or via touches a track end within this
distance, or within half the pad size when that is larger).

A shrink is applied to each box on every side, so a box shrunk by 0.1 mm is 0.2 mm smaller in each dimension (SQ-06 overlap
tolerance 0.1 mm per side).

Fixed constants in the code (not in `thresholds.py`, not rules; they set how a check measures): schematic points are keyed at 0.01 mm and a point lies on a
wire within 0.011 mm (net model, SQ-00); a wire end touches a pin within 0.02 mm and wires are sampled every 0.1 mm (SQ-06); track nodes are rounded
to 0.001 mm; widths are equal within 0.000001 mm (RQ-01, RQ-04); acute corners are measured with a tolerance of 0.5 degrees
(RQ-03). Part classes come from name patterns: a part is protection when its library ID or value contains `TVS`, `ESD`, `USBLC`
or `ZENER` (SQ-01), and an ESD or TVS part for SQ-08 to SQ-10 when it contains `TVS`, `ESD` or `USBLC`; a resistor is a
two-pin symbol whose library name starts with `R`; a test point is a reference starting with `TP`; a strap switch starts with
`SW`. A protection part that matches none of the patterns (for example an SRV05-4) is not recognised as protection. DQ-03
also fails a rule without a name, an unknown constraint and a value without a unit. DQ-06 asks for evidence only when the board
has more than two copper layers. `--root` defaults to the current directory; DQ-06 looks for the ADR and the evidence file under it.

## 3a. Identity rules (ID)

Plan 21, HW-024, ADR-0034. The stored design files carry no revision; `scripts/fab_identity.py` writes the revision into
the work copy of an order package. The rules read the files with `sexpr.parse` and JSON only.

| Rule | Statement | Threshold | Label | Check |
|------|-----------|-----------|-------|-------|
| ID-01 | The schematic and board title blocks have title `lumnal`, revision `${HW_REV}`, an empty date (an absent `date` node counts as empty), company `lumnal`, comment 1 `Revision: the hw-x.y.z tag of the fab package (ADR-0034)` and no other comment; no title-block field contains `spike` or `exploratory` (any case). The project file sets `text_variables.HW_REV` to `unreleased`. A missing schematic, board or project file, or an untested file version, is NOT RUN. | 0 | [project] | `hwq.rules_id.id01_title_blocks` |
| ID-02 | Exactly one board-level `gr_text` on B.SilkS equals `lumnal ${HW_REV}`; it is mirrored, at least 1.0 mm high and at least 0.15 mm stroke (JLCPCB legend minimum, read 2026-12-08). No other board-level `gr_text` or `gr_text_box` on any layer contains `lumnal`. Needs only the board. | 0 | [project] | `hwq.rules_id.id02_board_text` |

## 4. Waivers

A waiver is an entry in the `waivers` list of the policy file with `rule`, `where`, `dev` and `reason`.
- `dev` is a `DEV-nnn` in `deviations.md` whose Status line begins `Approved` or `Accepted`, and whose entry names the waived rule ID.
  A Proposed, Withdrawn or status-less entry does not count (in the stored register DEV-002, DEV-003 and DEV-004 have no
  Status line; reading them as approved is the owner's edit of the register, not the gate's guess). A rule ID that does not exist is an
  error (exit 2).
- `where` equals the `where` of the finding, character for character (the gate prints `where`, a colon and the message; `where`
  itself can contain a colon, for example `pcb:connection_width`). A waiver that matches no finding of a rule that ran is
  listed as unused and the exit code is 1 (a stale waiver could hide a later finding).
- The gate prints waived findings and counts them; it does not hide them. Only the owner adds a waiver (CLAUDE.md rule 1).
  An assistant never adds one to get a pass.
- A second channel exists for DRC classes: the `strict_allow` ceilings of `known-open-violations.json` (DEV-002, DEV-003, DEV-004
  of the old gate). DQ-05 only lowers them.
- Nothing in the repository enforces who changes the policy: there is no `CODEOWNERS` file and no CI check on protected
  paths (guardrails section 6, open decision 5). The control is that the owner reads the policy diff.

## 5. What automation does not check (review items)

These stay in the human or reviewer-agent review (`design-review` skill). Render every block (`kicad-cli sch export svg`) and
read the pictures, not the files.

- Signal flow runs left to right; power rails at the top, ground at the bottom; no wire loops back across a block.
- A block has one job. Parts of one job sit together; reference designators are grouped by block.
- Every wire that leaves a block has a label at both ends; labels read the same on both sheets.
- A decoupling capacitor is drawn next to the pin it serves, and its `Function` names that pin.
- A part whose function cannot be written in one sentence is a candidate for removal. Remove it or write the reason.
- Pull-ups, pull-downs, series resistors and clamps state the value basis (datasheet page, `HW-nnn`) in `Function` or in a note.
- Spare, do-not-populate and test-only parts say so in `Function`.
- Layout: copper looks planned. Same-net runs are short and direct, vias sit where a person would put them, and a
  neck-down has a reason. Compare the 3D render and the layer pictures with the schematic blocks.
- Layer count: the board revision has a recorded two-layer trial (DQ-06) and the cost difference.

## 6. Where the checks run

`python3 -I scripts/hwq/gate.py` runs SQ, RQ and DQ-01, 02, 03, 05, 06 on files only. `scripts/hwq/drc_strict.py` runs DQ-04 and
needs `kicad-cli`. `scripts/ci_hw.sh` runs both on the stored P1 board, report-only until the owner answers plan 12 question 1
(`HWQ_BLOCKING=1` makes the job fail after every step has run).

Exit codes of the gate: 0 every rule passes; 1 a rule has a finding, or a waiver is unused; 2 no rule failed but one is NOT RUN
(a missing or unreadable input, an unsupported file or element, or no `--netlist`, which leaves SQ-00 NOT RUN). A finding
outranks NOT RUN. A missing input is never a pass. `--only` limits the groups and the JSON report records `groups_run`; the
acceptance run of HW-019 uses no `--only`. The summary line prints the policy hash and the counts of its lists, so a policy
that switched a rule off by emptying a list can be seen.
