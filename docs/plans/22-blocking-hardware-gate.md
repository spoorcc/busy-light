# 22 -- Blocking hardware quality gate, and a board that passes it (design doc)

- **Status:** **Approved** (owner, Ben Spoor, 2026-12-08, "Approve as written"; Q1 0.80, Q3 and Q4 as recommended;
  decisions D62 to D65 in `docs/journal/2026-12-08-plan-22-hardware-gate.md`; recorded by the assistant). Text: Draft 7
  (readiness **GO** on Draft 6, RV-031; section 5.1 adds its 12 non-blocking points and overrides the step text where
  they differ).
- **Date:** 2026-12-08  **Owner:** Ben Spoor
- **Area:** hw (schematic and board generators, the stored board, the quality gate); project (CI)
- **Requirements addressed:** HW-019 (Draft; amended and approved in S0, D52), HW-008 and HW-009 (Approved: shop rules,
  ERC/DRC results stored), HW-003 (Approved: ESD protection on VBUS and the data lines), HW-005 (Approved; DEV-004),
  HW-018 (Approved: local supply and layout rules, ESD part within [4] mm of the J1 VBUS pad, [2] vias to the +5V plane),
  HW-020 (Approved; owner note (3): VBUS and VBUS_IC at least 0.65 mm at the next redraft), HW-021 (Approved, item (4):
  R1 with R28), HW-024 (Approved, board marking). RV-027 C2, D2 (SQ-19, DQ-07; plan 18 section 4.3).
- **Decisions used:** owner decisions D44 to D61 (`docs/journal/2026-12-08-plan-22-hardware-gate.md`); ADR-0029
  (Proposed; accepted in S0), ADR-0033 (reserved by plan 18, written here), ADR-0028 (stackup; supersedes the layer part
  of ADR-0020), ADR-0024 decision 3A (CC protection; superseded by ADR-0035 if accepted), ADR-0034 (board identity),
  ADR-0026 and ADR-0027 (centre button, split LED ring). Plan 12 step S6 (the canary) is done here (S1b).
- **EGM review record:** RV-031

## 1. Problem definition

The hardware quality gate (`scripts/hwq/gate.py` and `scripts/hwq/drc_strict.py`) reports, but CI does not fail on it
(`scripts/ci_hw.sh`, `HWQ_BLOCKING` default 0). On the stored board the gate fails 19 of its 25 rules (SQ-01 to SQ-05,
SQ-07 to SQ-09, RQ-01 to RQ-06, DQ-01 to DQ-03, DQ-05, DQ-06; SQ-00, SQ-06, SQ-10, RQ-07, ID-01, ID-02 pass; record
`build/golden-21-s2`), and the strict DRC
(`drc_strict.py`, called DQ-04 in the standard) finds 604 items (record `build/golden-21-s0`). `drc_strict.py` can never
exit 0 today: it exits 2 on a clean run until the plan 12 S6 canary proves that KiCad loads the strict rule file
(`drc_strict.py:40`, `LOAD_PROVEN = False`). A defect therefore passes CI silently (RV-027 B3).

The owner wants one plan that makes the gate **block** and makes the board **pass** it (D45), by changing the design
only (D48): no rule is relaxed and no new waiver is written, with two exceptions that HW-019 already allows: DEV-004
(U9 courtyard, D53) and a new DEV-011 for the redundant pull-up R1 with R28 (D55).

| Group | Rule: count | Source of the findings |
|-------|-------------|------------------------|
| Schematic | SQ-01: 133, SQ-02: 83, SQ-03: 2, SQ-04: 3, SQ-05: 133, SQ-07: 1, SQ-08: 1, SQ-09: 1 | `layout_full.py` (no `Function` field, no block frames, hidden power names, nets without a drawn label); the box symbols of U7 and U8; R1 with R28; TVS3 and TVS4; the policy lists no exposed net |
| Routing | RQ-01: 7, RQ-02: 56, RQ-03: 28, RQ-04: 4, RQ-05: 3, RQ-06: 3 | RQ-02 and RQ-03 are mostly GND and +5V (37 + 15; 13 + 9): assumed to come from stitching and ring cells (A2); RQ-06 is the USB pair, routed freely |
| Settings | DQ-01: 33 (29 DRC and 4 ERC severities at `warning`), DQ-02: 6, DQ-03: 3, DQ-05: 3, DQ-06: 1 | `pcb_full.write_project`; DRU rules `spike_*` in `pcb_rules._DRU_RULES`; waiver ceilings above the observed counts; no two-layer trial |
| Strict DRC | 604: silk_overlap 199, silk_over_copper 144, text_thickness 128, text_height 128, courtyards_overlap 4, items_not_allowed 1 | footprint silkscreen outlines and reference texts (LEDs, capacitors, resistors); the reference texts `pcb_finish.py` puts on the silkscreen and the bottom map; the last 5 are DEV-004 |

Not built yet: SQ-19, DQ-07, ADR-0033, the `--base` and `--quality` modes of `ci_hw.sh`, the canary, two-layer
profiles in the tools.

**Out of scope:** the document and repository lints (plan 18 S4; last plan of part 2, D46); Python lint of `hw/kicad`
(plan 18 S3); software gates (plan 18 S6); a hardware release or order (D59); the MISRA tool (D47); EMC, ESD, thermal,
range and bench tests.

## 2. Constraints, facts and assumptions

- C1 Only the owner approves requirements, ADRs, deviations, the policy, the thresholds, the strict rule file and the
  waiver file (CLAUDE.md rule 1; HW-019 (5)). **Every** edit of `scripts/hwq/policy/busy-light.json`,
  `scripts/hwq/thresholds.py`, `scripts/hwq/rules/strict.kicad_dru` and `hw/kicad/board/known-open-violations.json` in
  this plan is shown to the owner as an exact diff, proved to load (`load_policy` and a gate dry run in a test), and
  approved with its SHA-256 at the step where it is made (owner gates G0 to G4, section 5). No edit is approved before
  its content exists.
- C2 CAD files change only through scripts (rule 12). The stored board is replaced only by `store_board.sh` from a
  generated run. `busy_light.kicad_sym` and `CUSTOM.pretty` are generator outputs (`layout_full.py` BOXES,
  `custom_fp.py`).
- C3 The housing interface is fixed: J1 position and mouth, U9 at the edge with the antenna strip (HW-005), SW1 at the
  centre (ADR-0026), the LED positions (ADR-0027), the outline, tabs and notches (MECH-009, `scripts/panel_tabs.py`).
  `ci_mech.sh` does not read the board, so S3 adds a fixed-part test (S3 item 11).
- C4 Plan 21 stays intact: `busy-light ${HW_REV}` on B.SilkS; ID-01 and ID-02 pass.
- C5 Freerouting 2.5.0 (pinned jar) is not deterministic; best-of-N with recorded seeds. `run_best.sh` also re-places per
  seed, so a trial board and the final board differ in placement.
- C6 The 50 mV rail drop of the power check is the analyst's target in `pcb_power_check.py`, not a requirement value; it
  is used as a criterion here as the owner approves it in G0.
- A1 *Assumption:* Freerouting 2.5.0 honours `(snap_angle fortyfive_degree)` in the DSN. S3 item 3 checks it with the
  pinned jar on a one-net board; if not honoured, `pcb_fix.octilinear_pass` (S3 item 3) is the fallback, decided
  before S4.
- A2 *Assumption:* the RQ-02/RQ-03 findings on GND and +5V come from `pcb_stitch.py` and `pcb_ring.py`. Measured in S1
  on **new runs** (the stored board cannot be re-tagged; C5), not on the stored copper.
- A3 *Assumption:* a part with ≥ 4 ESD channels exists that meets the S2b criteria. If none: S2b stops (section 4.2).
- A4 The silkscreen floors are 1.0 mm text height and 0.15 mm stroke (`thresholds.py`; JLCPCB minimum, plan 21 S0).
- A5 J1's hole-to-hole gap is exactly 0.45 mm, the new floor. A rounding finding is possible once `hole_to_hole` is an
  error. S3 item 2 measures it on the J1 footprint before S4.

## 3. Alternatives considered

| Option | For | Against |
|--------|-----|---------|
| **A. Generator fixes, then one full re-route (chosen, D50)** | Every fix is in a script; the stored board is reproducible | Hours of machine time; every layout evidence is new |
| B. Post-process the stored board | Small diff | The next generation brings the findings back; RQ-05/RQ-06 need real routing |
| C. Relax the rules or waive | Fast | Rejected by the owner (D48) |

The **two-layer trial runs before the final route** (S4 before S5): a pass switches the board (D58), so a four-layer
final route made first would be thrown away. Both layer counts get the same effort: 2 batches of 6 runs, seed offsets
0 and 96.

ADR-0033 records options A (fully blocking), B (ratchet) and C (report-only) of plan 18 section 3 (owner choice A,
2026-12-07). ADR-0035 records the ESD part (S2b); ADR-0036 the layer count (only if S4 passes).

## 4. Technical plan

### 4.1 Flow and owner gates
| Step | Content | Owner gate before the next step |
|------|---------|---------------------------------|
| S0 | Documents for approval; golden baseline `build/golden-22-s0` | **G0**: approves the items of S0 |
| S1 | SQ-19, DQ-07, producer tags (report-only) | - |
| S1b | Canary (plan 12 S6 items (a) to (g)) | **G1**: the owner sets `LOAD_PROVEN = True` himself after reading the canary report |
| S2a | Schematic hygiene (no change of parts or connections) | - |
| S2b | ESD part (circuit change) | **G2**: accepts ADR-0035 and approves the policy diff (`protection_refs`, `diff_pairs`) |
| S3 | Generator fixes and two-layer tool support | **G3**: approves the S4 criteria file, the `*-2l` waiver profiles, the tool hashes |
| S4 | Two-layer trial | **G4**: reads the report; accepts or rejects ADR-0036; approves the final policy diff (`layers`, evidence path) |
| S5 | Final route, finish, store | **G5**: approves the final waiver ceilings and their hashes |
| S6 | Blocking CI, documents | owner sets branch protection |

CI stays report-only until S6. At the S6 commit the gate is green on the stored board, so the switch to blocking does
not turn `main` red.

### 4.2 Failure behaviour
- A router batch with no winner that passes every check: the step stops, the results are recorded, the owner decides
  (D36 practice). No rule is relaxed.
- A finding that needs a rule change or a new waiver: stopped and recorded; owner decision.
- S2b: no part meets the criteria → TVS3 and TVS4 stay; the owner decides (a DEV for SQ-08, or another part).
- S4: a check that cannot run (exit 2) makes the trial **inconclusive**, not failed; the tool is fixed and the trial
  runs again.

### 4.3 NFRs
- **Testability:** every new or changed function has a test that fails before the change. DFT: TP1 to TP12 keep their
  references on the silkscreen.
- **Auditability:** `scripts/hwq/approved-hashes.json` (new) holds the SHA-256 of the policy, thresholds, strict rule
  file and waiver file as last approved, with the journal line of each approval; `scripts/tests/test_hwq_approved_hashes.py`
  fails when a file differs from its approved hash. The gate JSON holds the input hashes (HW-019 (4)).
- **Safety and EMC:** TVS2 stays (D57); the ESD part keeps protection on D+, D-, CC1, CC2 (HW-003); a two-layer switch
  needs an EMC argument and a `regulatory-check` run in ADR-0036.
- **Manufacturability:** via 0.6/0.3 mm, annular 0.15 mm, hole-to-hole 0.45 mm; silkscreen 1.0/0.15 mm; an assembly
  drawing in the fab package.
- **Resources:** the stored run routed in 257 s (1 thread); a batch of 6 runs plus finishing is estimated under 2 h
  (not measured). The assistant starts batches (D61).

## 5. Detailed implementation plan

### S0 Documents for approval (no code) → G0
1. `docs/standards/hw-quality-rules.md` Draft 2 → **Approved**, with these text changes written in S0:
   - new row **SQ-19**: every symbol that goes to the BOM (not `#PWR`, not `#FLG`, not excluded from the BOM) has
     non-empty `MPN` and `Manufacturer` fields;
   - new row **DQ-07**: no free silkscreen text (`gr_text`, `gr_text_box`, footprint user text on `F.SilkS`/`B.SilkS`)
     equals, after trimming, case folding and expanding `${REFERENCE}` to the owning footprint's reference, a reference
     designator of the board; footprint reference fields are not free texts. Implemented in `rules_dq.py` (group `dq`);
   - DQ-06 text: "the evidence file names `layers.board_file` exactly" (matches `rules_dq.py:107-146`, line 137); "only when the
     board has more than two copper layers" stays;
   - RQ-06 text: a listed net with no pad on the board makes the rule fail (S1 item 3);
   - the status line "nothing here is Approved" replaced.
2. **HW-019** amended, then Approved: criterion (5) names "the journal of the approval in plan 22" and
   `scripts/hwq/approved-hashes.json`; the statement covers "the stored board on `main` and each released revision";
   parent SYS-022 confirmed by the owner; priority **Must** (it blocks under ADR-0033). TC-218 updated to match.
3. **ADR-0029** → Accepted. **ADR-0033** "All quality gates block" (new): options A, B, C; the isolation and merge
   rules of plan 18 section 3; the report-only clause of ADR-0029 no longer applies; **a new rule is merged only
   together with a stored board that passes it** (rules of plans 14 and 16, HW-022, HW-023 included).
4. **DEV-011** "Redundant pull-up R1 with R28 on CC_OUT1_N (SQ-07)": reason HW-021 item (4) and plan 11 C1; names SQ-07
   and `CC_OUT1_N/VBUS_IC`; Status line for the owner. The owner sets it Approved **before** the item 6 policy commit,
   because `findings.apply_waivers` refuses a waiver whose DEV is not Approved (the dry-run test of item 6 needs it).
5. **DEV-004** brought up to date: Status line (Approved, owner), "spike only" and "max 14" replaced by "the stored board;
   ceilings in `known-open-violations.json`", HW-005 Approved. DEV-002 and DEV-003 get a Status line too. DEV-006
   (Proposed, declined; the `spike_silk_*` DRU waivers that S3 item 2 deletes) is set to Withdrawn by the owner.
6. Policy diff G0 (exact JSON; test `scripts/tests/test_hwq_policy_board.py::test_policy_loads_and_dry_runs`):
   ```json
   "exposed_nets": [{"net": "BUTTON", "reason": "air discharge through the gap of the centre button actuator (EN 61000-4-2); TVS2 (D57)"}],
   "waivers": [{"rule": "SQ-07", "where": "CC_OUT1_N/VBUS_IC", "dev": "DEV-011", "reason": "redundant pull-up of HW-021 item (4)"}],
   "layers": {"count": 4, "adr": "ADR-0028", ...}
   ```
   and `_comment` without "PROVISIONAL". (`layers.adr` today is ADR-0020, which ADR-0028 supersedes.) The existing
   assertions `test_hwq_policy_board.py:30` (`p.waivers == []`) and `:35` (`"PROVISIONAL"` in the file) change in the
   same commit to the G0 content.
7. **Question Q4** (owner answer 13 of 2026-11-17, the bottom map of every top reference on B.SilkS, conflicts with
   DQ-07 and with D49): recommendation: the assembly drawing (S3 item 7) replaces the bottom map.
8. Golden record `build/golden-22-s0`; every count of section 1 restated from it in the journal.
9. **Baseline hashes (G0):** the owner approves the current SHA-256 of `scripts/hwq/thresholds.py`,
   `scripts/hwq/rules/strict.kicad_dru` and `hw/kicad/board/known-open-violations.json` (content unchanged in S0) and of
   the policy after the item 6 diff. `scripts/hwq/approved-hashes.json` is created with these four entries, each
   `{"path", "sha256", "approved": "<journal file>#<decision id>"}`; `scripts/tests/test_hwq_approved_hashes.py` fails
   when a file differs from its entry or an entry has no journal reference. Every later gate (G2 to G5) updates the
   entry in the same commit as the file.
10. **Committed fixtures:** new `hw/kicad/gen/golden_fixtures.py <full dir> <board.kicad_pcb> <out dir>` writes
    `hw/kicad/tests/data/golden-22-s0-netgraph.json` (for every net: the sorted list of `ref.pin`; from the
    `run_full.sh` netlist) and `hw/kicad/tests/data/golden-22-s0-fixed.json` (position and rotation of J1, U9, SW1,
    D1 to D36; outline and tab cut-out segments; from the stored board). Both are committed, their SHA-256 in the
    journal; test `hw/kicad/tests/test_golden_fixtures.py` (round trip on `tests/data` fixtures). The S2a, S2b, S3 and
    S5 tests read these files, never `build/`. The script reads the board and netlist as text with `scripts/hwq/sexpr.py`
    (no pcbnew), so it runs on the host.

### S1 New rules, RQ-06 fix, producer tags (tests first)
1. `scripts/hwq/sch.py`: `Symbol` gains `in_bom: bool = True` (read from the symbol's `(in_bom no)`; the default keeps
   existing fixtures). `scripts/hwq/rules_sch.py`: `sq19_sourcing(sch, nets, policy, th) -> list[Finding]` in `RULES` as
   `"SQ-19"`; findings `"<ref>: no MPN"`, `"<ref>: no Manufacturer"`. Tests in `scripts/tests/test_hwq_rules_sch.py`
   and `test_hwq_sch.py`: pass, each missing field, `#PWR` and `in_bom no` skipped. `scripts/tests/test_hwq_gate.py`
   (lines 147 and 338 assert 25 rules) updated to 27; the clean fixture of `scripts/tests/hwq_fixtures.py` gains `MPN`
   and `Manufacturer` fields in the same commit.
2. `scripts/hwq/pcb.py`: the loader reads `gr_text`, `gr_text_box` and footprint user texts on silkscreen layers into
   `Board.silk_texts: tuple[SilkText, ...] = ()` (a field with a default, as `pcb.Board` is a frozen dataclass built
   positionally; `SilkText` has `text`, `layer`, `x`, `y`, `owner_ref: str | None`). `scripts/hwq/rules_dq.py`:
   `dq07_silk_refs(board) -> list[Finding]`, run in `gate.run_settings` and listed in `KNOWN_RULES`. Tests in
   `test_hwq_pcb.py` and `test_hwq_rules_dq.py`: a `gr_text "R1"` fails, `" r1 "` fails, a `gr_text_box "C3"` fails,
   a footprint user text `"U9"` fails, a reference field passes, `busy-light ${HW_REV}` passes.
3. `rules_pcb.rq06_diff_pair`: a listed net with no pad on the board is a finding `"<net>: not on the board"` (today a
   missing net counts as 0 mm). Test first in `test_hwq_rules_pcb.py`.
4. Producer tags: `pcb_stitch.py`, `pcb_ring.py`, `pcb_fix.py` and `pcb_dsn.py import` put their new segments in a
   KiCad group named `prod:stitch`, `prod:ring`, `prod:fix`, `prod:router` in work folders; `run_finish.sh` ungroups
   them before storing. `hw/kicad/gen/rq_attrib.py <board> <gate.json>` prints the RQ findings per producer. Tests:
   `hw/kicad/tests/test_rq_attrib.py` (synthetic board); `hw/kicad/tests/test_stored_board.py` asserts no `prod:` group
   in the stored board. A2 measured on one new 4-layer run of the S0 sources.
5. Gate run on the stored board: SQ-19 and DQ-07 counts recorded. A SQ-19 finding is fixed in S2a (sourcing fields in
   `layout_full.py`); DQ-07 findings are fixed in S3 item 7.

### S1b Canary (plan 12 step S6) → G1
`scripts/hwq/canary/` (new): `make_canary.py` builds boards with `pcbnew` and `test_canary.py` (guard
`skipIf(pcbnew is None)`) runs plan 12 S6 items (a) to (g) exactly as written there. Pass per item: (a) to (d) and (g)
 as written there; (e) passes when each native constraint name is recorded as loaded or rejected; (f) passes when the
 sets and names are equal or the loader's refusal stays in force. The CI step sets `HWQ_CANARY_REQUIRED=1`, under which
 the guard fails instead of skipping (the KiCad image has `pcbnew`). A step runs it in the `hardware` job of
`ci.yml` and in `fab-release.yml`. Report `docs/verification/reports/plan-22-canary.md` with a pass or fail per item.
`drc_strict.py` stays `LOAD_PROVEN = False` in every assistant commit; **G1**: the owner reads the report and makes the
one-line change himself (or tells the assistant to, recorded in the journal with the report hash). Guardrails section 7
updated by the result. If an item fails: the plan stops before S4 (S4 criterion 1 and TC-218 need `LOAD_PROVEN`); the
owner decides.

### S2a Schematic hygiene (no change of parts or connections)
All in `hw/kicad/gen/layout_full.py` and `hw/kicad/gen/write_sch.py` unless named. After each item `gate.py --only sch`
is run and SQ-06 must still pass (layout budget: the frames may grow the sheet from A2 to A1 if SQ-06 needs it).
1. **SQ-01:** `hw/kicad/gen/part_functions.py` with `FUNCTIONS: dict[str, str]` (every reference, one sentence of 20 to 80
   characters, an ID on protection parts), written by the assistant and spot-checked by the owner (D60). `layout_full.py`
   writes the `Function` field, visible for the SQ-01 classes, hidden otherwise. Test
   `hw/kicad/tests/test_part_functions.py`: every part of `layout_full` has an entry; lengths; not equal to Value,
   Description or Reference; IDs on protection parts; no `tbd`/`todo`/`xxx`/`???`.
2. **SQ-02:** the power-symbol writers `layout_full.py` `pw()` (line 406) and `layout_sch.py` `power()` (line 167) draw
   the net name visible.
3. **SQ-03:** in the `layout_full.py` BOXES definition, U7 pin 6 and U8 pin 5 become `power_out`; the PWR_FLAG symbols on
   `+5V` and `+3V3` are removed (ERC strict must stay 0; if KiCad then reports `power_pin_not_driven`, the step stops).
4. **SQ-04:** visible labels for the three nets without a drawn label: `USB_DP_RAW` and `USB_DN_RAW` (J1.A6/A7, the
   generator's internal names, `layout_full.py:558`) and `CHIP_EN` at C7.1 (`layout_full.py:764`).
5. **SQ-05:** one frame per block: USB input, CC detection, power path, 3V3, supervisor, MCU, LED ring left, LED ring
   right, button, test points; title in the top band and a `Function:` note; every part in one frame; at most 40 parts
   (each ring half 18 LEDs + 18 capacitors = 36).
6. **Verification:** ERC strict 0; SQ-01 to SQ-06, SQ-10, SQ-19 pass; `hw/kicad/tests/test_netlist_equivalence.py`
   compares the connectivity graph (component pins per net) of the new netlist with
   `hw/kicad/tests/data/golden-22-s0-netgraph.json` and allows
   exactly the renames `Net-(J1-D+-PadA6)` → `USB_DP_RAW`, `Net-(J1-D--PadA7)` → `USB_DN_RAW`, `Net-(U9-EN)` → `CHIP_EN`,
   and the removal of `#FLG` nodes on `+5V` and `+3V3` where the netlist lists them; any other difference fails;
   `run_full.sh` determinism holds.
7. **Tests that follow the generator (B3):** `hw/kicad/tests/data/board.net` is the expected generator netlist; it is
   refreshed in S2a, S2b and S3 (the `CUSTOM:` footprint fields) from `run_full.sh` (commit message lists the diff). Every test that reads the **stored**
   board or stored schematic and compares it with `board.net` (found by `git grep -l board.net hw/kicad/tests
   scripts/tests`, list in the commit) reads instead `hw/kicad/tests/data/board-stored.net`, a frozen copy of the S0
   `board.net`, until S5 makes both equal again and deletes the copy. `test_layout_full_board.py:77` (A2 sheet) changes
   with item 5 if the sheet grows. `scripts/tests/test_hwq_policy_board.py` (lines 17, 36-51: the policy refs,
   `diff_pairs` and `protection_refs` must be in `board.net`) is staged: the S2a and S2b generator commits point it at
   `board-stored.net`; the G2 policy commit points it back at `board.net` (the S2b generator netlist). From G2 on, the
   policy describes the generator netlist; the stored board meets it again at S5. Net names in the netgraph and the
   allow lists are compared with the leading `/` stripped (the netlist spells `/USB_DP_RAW`). CI stays green at every
   commit.

### S2b ESD part (circuit change) → G2
1. Selection in **ADR-0035** "ESD protection of the USB-C signal lines" (supersedes ADR-0024 decision 3A; ADR-0024's
   status line names it, as done for ADR-0030). Options: (a) one ≥ 4-channel part for D+, D-, CC1, CC2 replacing U6,
   TVS3, TVS4; (b) U6 kept and a 2-channel part for CC1/CC2; (c) today's parts with a DEV for SQ-08. Criteria, each with
   its source read from datasheets (evidence under `hw/evidence/parts/`, HW-012 practice, Draft; a second agent
   verifies). Flow-through is not required:
   - clamp voltage at the IEC 61000-4-2 8 kV contact pulse (datasheet figure) below the absolute maximum of the TUSB321
     CC pins and the ESP32-C3 USB pins;
   - working voltage covers a CC line held at VBUS (adjacent receptacle pins A4/A5; a faulty cable): at least 5.5 V,
     and the behaviour at 5.5 V (leakage) recorded;
   - leakage on CC below 1 µA at 5 V (against the 5.1 kΩ Rd of HW-021; read the TUSB321 threshold margin);
   - capacitance on D+/D-: within the USB 2.0 full-speed budget (the datasheet value of USBLC6-2P6 is the reference);
     on CC within the TUSB321 limit;
   - JLCPCB stock; package SOT-23-6 or smaller; failure rows (part shorted, part open) added to the fault list of HW-021
     (an amendment of an Approved requirement: approved by the owner at G2).
   The box symbol is named `ESD_<part number>` (the value stays the part number, which `sourcing.py:323-328` looks up),
   so `ESD_RE` (`rules_sch.py:19-20`, matches the lib_id) classes it as protection.
   ADR-0035 gets a `design-review` pass before G2.
2. `layout_full.py`: the part in place of U6, TVS3, TVS4 on the **connector side** of R24/R25 (nets CC1, CC2, not
   CC1_IC, CC2_IC); `pcb_rules._BLOCKS`, `scripts/fab_check.py` `MUST_PLACE` (lines 67-69; the new reference is
   added, as an ESD part must be placed), `pcb_full._INPUT_PATH_RULES`
   (lines 236-238: U6, TVS3, TVS4 → the new reference) and `proximity_room.py` (lines 95, 111) updated; the HW-018
   rule (within [4] mm of the J1 VBUS pad) applies to the new part. If the part is not flow-through, `USB_DP_RAW` merges
   with `USB_DP` and `USB_DN_RAW` with `USB_DN`.
3. Policy diff G2: `protection_refs` (TVS1, TVS2, the new reference), `diff_pairs` with the new net chain; proved by the
   load test and a gate dry run on the S2b sheet.
4. Tests `hw/kicad/tests/test_esd_array.py`: each of D+, D-, CC1, CC2 reaches an I/O pin; the CC pins are on CC1/CC2,
   not CC1_IC/CC2_IC; GND (and VBUS if the part has it) pins; U6, TVS3, TVS4 gone; the gate classes the part as
   protection and SQ-08 passes. `test_netlist_equivalence.py` with an S2b allow list: only the parts U6, TVS3, TVS4,
   the new part and their pins differ, plus the two net merges of item 2 when the part is not flow-through (then the
   G2 `diff_pairs` chain is the single nets `USB_DP` and `USB_DN`). Existing tests of ADR-0024 decision 3A change in
   the same commit: `hw/kicad/tests/test_layout_full.py:240-254` (TVS3/TVS4 per CC line) and `:270-273` (U6.5 on
   VBUS) are rewritten for the new part. Also changed in the same commit, where they name U6, TVS3 or TVS4:
   `hw/kicad/tests/test_pcb_full.py:73-103`, `test_led_cells_kicad.py:289`, `test_sourcing.py:126`,
   `test_proximity_room.py:70-77`, `test_pcb_rules.py:191,551`. `sourcing.py` gets an entry for the new part (else
   SQ-19 fails). **VBUS capacitance analysis:** `hw/sim/scripts/dc_bias_caps.py:124-152` counts U6 (35 pF, assumed) in
   the VBUS budget and has `u6_vbus_break_even()`; the entry is replaced by the new part's VBUS-pin capacitance from its
   datasheet (or removed if the part has no VBUS pin), the analysis re-run, `test_dc_bias_caps.py` (lines 15, 90) and
   the stored result updated. `board.net` refreshed (S2a item 7).
5. Compliance matrix row RED Art. 3(1)(b) updated (evidence: datasheet only; no ESD test).

### S3 Generator fixes and two-layer tools → G3
1. **DQ-01:** `pcb_full.write_project` sets every DRC **and ERC** severity of `scripts/hwq/rules/drc_severity_keys.txt`
   (and the ERC keys DQ-01 reads) to `error`; ERC strict run afterwards; a new ERC finding is fixed in the generator.
2. **DQ-02/DQ-03:** `pcb_rules.py`: `MIN_VIA_DIA = 0.6`, `ANNULAR = 0.15`, `HOLE_TO_HOLE = 0.45`; `FLOOR` keeps literal values (no
   import of `scripts/hwq` in the container), equal to `scripts/hwq/thresholds._floors()` by the map `clearance←min_clearance`, `track←min_track_width`,
   `via_diameter←min_via_diameter`, `through_hole←min_through_hole_diameter`, `annular←min_via_annular_width`,
   `hole_clearance←min_hole_clearance`, `hole_to_hole←min_hole_to_hole`, `edge←min_copper_edge_clearance` (test
   `hw/kicad/tests/test_pcb_rules.py::test_floor_equals_thresholds`); the `SPIKE_PROFILE=fine` branch
   (`pcb_rules.py:47-51`, via 0.5 mm) is removed and a set `SPIKE_PROFILE` stops the tools with exit 2 (as `P1_PROFILE`);
   project `min_silk_clearance 0.15`, `min_text_height 1.0`, `min_text_thickness 0.15`; DRU rules `spike_via`,
   `spike_annular`, `spike_hole_to_hole` renamed `board_*`; `spike_silk_waiver` and `spike_silk_edge_waiver`
   (`severity ignore`) **deleted** (test: no DRU rule has `severity ignore`). J1 hole-to-hole measured (A5).
3. **RQ-02/RQ-03:** `pcb_rules.octilinear(a, b, bend_first: bool) -> list[tuple[float, float]]` (one diagonal and one
   axis-parallel segment; no corner below 90 degrees); `pcb_stitch.py` and `pcb_ring.py` use it; the `export`
   subcommand of `pcb_dsn.py` (lines 23-48, after `pcbnew.ExportSpecctraDSN`) post-processes the DSN text with new
   `pcb_dsn.add_snap_angle(text: str) -> str`, which inserts `(snap_angle fortyfive_degree)` as the last child of the
   `(structure ...)` block (test on a DSN fixture). A1 check: `hw/kicad/tests/test_freerouting_snap.py` routes a one-net DSN with
   the pinned jar (skipped without the jar; run once and recorded in the S3 report). If not honoured:
   `pcb_fix.octilinear_pass(board)` replaces off-grid router segments (test on a synthetic board).
4. **RQ-01/RQ-04:** `pcb_fix.merge_collinear(board)` and `pcb_fix.smooth_width_steps(board)` (width changes only at a
   pad, via or branch). Tests on synthetic boards.
5. **RQ-05/RQ-06:** `hw/kicad/gen/pcb_usb_pair.py` routes D+ and D- from the J1 tie points to the ESD part and to U9 as a
   pair with equal via count and layer set and skew ≤ 0.5 mm, locked before Freerouting (KEYFIRST pattern). The J1 ties
   (A6 to B6, A7 to B7 through the through-hole pads) are drawn symmetrically on B.Cu for both legs; they count in the
   leg length and layer set of both legs. Before coding, the J1 footprint geometry is checked (`custom_fp.py`) and the
   result written in the S3 report. Call site: `run_pcb.sh` runs `pcb_usb_pair.py` on the placed (and ring) board
   before the KEYFIRST stage-1 export, then `pcb_dsn.py lock`; covered by `test_run_pcb_script.py`. The nets `/CC1_IC`, `/CC2_IC` and `Net-(U9-GPIO8_(strap))` (netlist spellings, as `pcb_rules.NET_TRACK` uses) join
   `pcb_rules.ROUTE_FIRST`. Test
   `hw/kicad/tests/test_pcb_usb_pair.py` (synthetic board: RQ-06 of `scripts/hwq` passes on the output).
6. **HW-020 note (3):** `pcb_rules.NET_WIDTH` VBUS and VBUS_IC 0.65 mm (IPC-2221 width for 1.72 A at 10 K); test
   `test_pcb_rules.py::test_vbus_width_at_least_ipc`.
7. **Silkscreen (DQ-04, DQ-07, D49):**
   - Measured source of the 599 non-DEV-004 strict findings (stored board, `build/golden-21-s0`, grouped by footprint):
     the Fab-layer `${REFERENCE}` user texts of 0.4 to 0.8 mm (128 text_height and 128 text_thickness: C_0402, C_0603,
     C_0805, C_1206, R_0402, R_0603, R_1206_Kelvin, D_SOD-323, the LED WS2812B-2020, SOT-23-5, SOT-23-6, SOT-353,
     SOT-666, DCK-5, the J1 footprint); Value fields on F.Fab overlapping silk (silk_overlap "Value field of D9");
     footprint silk graphics over pads or over a neighbour's courtyard (C_0402 28, R_0402 64, LED 36 + 156, C_0603 21,
     test point 12, R_1206_Kelvin 4, SOT-353 7, SOT-23-5/6, DCK-5); U9 Fab items 2. The rule `strict_text_height`
     (`strict.kicad_dru:27-28`) has no layer condition, so Fab texts count. S0 item 8 records this table from
     `build/golden-22-s0`.
   - `hw/kicad/gen/custom_fp.py` writes project copies in `CUSTOM.pretty` of **all 17 footprint types** of the board
     **with strict findings** (the 15 above, `TestPoint_Pad_D1.5mm`, `ESP32-C3-MINI-1`; U9, J1 and the Kelvin part are
     already project footprints and are extended), and of the S2b ESD part. SW1 (`SW_SPST_B3U-1000P`), U1
     (`CUSTOM:X2QFN-12_RWB`) and the fiducials FID1 to FID6 have no strict finding and stay unchanged. Lookups by
     footprint name follow the rename: `scripts/check_part_evidence.py:292-295` (`EVIDENCE_REQUIRED_FOOTPRINTS`) and
     `mech/analysis/render_board_housing.py:32` (`LED_FP`) match on the name after `:`; test in
     `scripts/tests/test_check_part_evidence.py`: the reverse check still flags an LED without evidence after the
     rename. In each copy: silk graphics clipped 0.15 mm from pads and
     from the own courtyard (polarity and pin-1 marks kept); the `${REFERENCE}` user text on F.Fab/B.Fab removed (the
     Reference field carries the reference); the Value field hidden. The board uses these copies, so each board
     footprint equals its library footprint (no `lib_footprint_mismatch`); the schematic footprint fields point to
     `CUSTOM:` (so `board.net` changes in S3 too, see S2a item 7). Test `hw/kicad/tests/test_custom_fp_silk.py`:
     clearances, kept marks, no Fab user text, Value hidden, and a strict DRC (`drc_strict.py` rules) of a synthetic
     board with one footprint of each type, spaced apart (container): 0 findings.
   - `pcb_finish.py`: references stay on the Fab layer at 1.0/0.15 mm, except `KEY_REFS = ("J1", "SW1", "U9", "TP1", …,
     "TP12", "TVS2")` (explicit list; LEDs and TVS1 are not in it) at 1.0/0.15 mm on the silkscreen in free space; the
     bottom map is removed if the owner answers Q4 as recommended; otherwise the plan stops before this item (DQ-07
     cannot pass with the bottom map) and the owner decides. All three `run_finish.sh` passes use the same code.
     Tests in `hw/kicad/tests/test_pcb_finish.py`: no free silk text equal to a reference (DQ-07), key refs present,
     sizes. Fallback when 1.0 mm Fab references cannot all be placed without overlap: an overlapping reference is hidden
     on the Fab layer and listed in the finish report; the CPL file of the fab package carries every position, and the
     assembly drawing test then requires every reference in the PDF text **or** the list.
   - `scripts/fab.sh` keeps `assembly.pdf` (line 189, `F.Fab,F.SilkS,Edge.Cuts`) and adds `assembly-bottom.pdf`
     (`B.Fab,B.SilkS,Edge.Cuts`); `scripts/tests/test_fab_package.py` asserts both files and that every reference of
     the BOM appears in the text of one of them. A Fab-layer overlap check (`pcb_finish.fab_overlaps(board)`) reports
     overlapping Fab references; 0 required. CHANGELOG entry (fab package content).
8. **Two-layer tools:** `known-open-violations.json` gains `placed-2l` and `routed-2l` profiles with the class lists
   and ceilings of `placed-4l` and `routed-4l` (intermediate boards of `run_pcb.sh:49,98`), and `stitched-2l` whose
   `strict_allow` (the key DQ-05 reads, `rules_dq.py:95`) holds the DEV-004 entries only: `courtyards_overlap` max 4
   and `items_not_allowed` max 1 (owner, G3). For the trial, the copy of
   the waiver file sets these two ceilings to the counts observed on the trial board when they are at or below 4 and 1
   (a rule frozen in the G3 criteria file), so DQ-05 checks the ratchet and criterion 1 the limits. The profile name
   `stitched-<n>l` is derived from the layer count in `ci_hw.sh`, `fab.sh`, `run_finish.sh` (line 39),
   `pcb_pick.strict_fails` (line 28), the `--drc-profile` default of `gate.py` (line 202, now from the policy),
   `pcb_fix.auto(..., profile=...)` (line 709; called by `run_pcb.sh:125` and `run_repass.sh:63`), the default of
   `drc_strict.py` (line 169), both calls in `fab.sh` (lines 90, 94) and the profile pattern of `golden_hw.py` (line 84).
   `pcb_power_check.py` and `pcb_layout_check.py` get a two-layer mode (no In1/In2 planes; the +5V via count of
   HW-018 (3) is reported as `not applicable: no +5V plane`); tests for each mode.
   **+5V of the LED ring on two layers (B2):** the ring cells (`pcb_ring.py`) reach +5V through the In2 plane, and the
   `RING` branch of `pcb_dsn.py export` (lines 37-43) hides the ring's +5V pads from the router. On two layers
   `run_pcb.sh` sets `RING=0` (the router routes the whole ring, as the existing switch does) and `pcb_dsn.py` applies
   the hiding only when the board has an In2 +5V zone. Tests: new `hw/kicad/tests/test_pcb_dsn.py` (two-layer board: no +5V pad
   hidden), new `hw/kicad/tests/test_run_pcb_script.py` (layer count 2 → `RING=0`; and `pcb_stitch.py` gets `GND`
   only, as `pcb_full.py:822-823` makes no `+5V` pour on two layers). The choices are frozen in the G3 file.
9. **`hw/kicad/gen/gnd_coverage.py`** (criterion 5 of S4): `coverage(board) -> Coverage` with `fraction` = filled GND
   copper area on B.Cu (KiCad filled polygons, after refill) divided by the board area minus the antenna strip;
   `islands` = number of GND filled polygons on B.Cu not connected to the main one through copper; `usb_pair_over_gnd`
   = True when every point of the D+/D- tracks, sampled every 0.1 mm, lies over filled GND on the adjacent layer. Test
   `hw/kicad/tests/test_gnd_coverage.py` with synthetic boards (full pour, a slot under the pair, an island).
10. **`pcb_pick.py`:** new options `--full <dir>` (for `kicad.net`), `--policy <file>`, `--known-open <file>` and
    `--layers <n>`; `run_best.sh` passes them (`pcb_pick.py "$OUT" --full "$IN" --policy <policy> --known-open
    <waiver file> --layers "$LAYERS" $runs`). New key order `(gate_not_run, gate_failing_rules, strict_drc_count,
    power_fails, layout_misses, copper_fails, unconnected, tidiness)`, lowest wins; a run with a NOT RUN rule is never
    picked. `gate_failing_rules` is the number of rules with status FAIL in the JSON of `python3 -I scripts/hwq/gate.py
    --only sch --only pcb --only dq --policy <policy> --sch <run>/a/busy_light.kicad_sch --pcb <run>/a/final.kicad_pcb
    --pro <run>/a/final.kicad_pro --dru <run>/a/final.kicad_dru --netlist <full>/kicad.net --known-open <waiver file>
    --drc-profile stitched-<n>l --drc-report <run>/a/drc_final.json --out <run>/a/gate.json` (`<run>` = `run$i`,
    `pcb_pick.py:115`). On unfinished runs DQ-06 and DQ-07 fail alike for every run, so they do not change the order.
    `strict_drc_count` is `pcb_pick.strict_fails` (`kicad_strict.py`; `drc_strict.py` runs on the finished board only).
    Exit rule (replaces the index test at the end of `pcb_pick.main`): exit 0 when the winner has `gate_not_run = 0`,
    `strict_drc_count = 0` and `unconnected = 0`; else 1. Tests in `hw/kicad/tests/test_pcb_pick.py`: the key order, the
    exit rule and the CLI options.
11. **Fixed parts (C3):** `hw/kicad/tests/test_fixed_parts.py` compares position and rotation of J1, U9, SW1, D1 to D36,
    the outline and the tab cut-outs of any board with `hw/kicad/tests/data/golden-22-s0-fixed.json` (0.01 mm). Part
    heights are **not** checked: a KiCad footprint has no height field and the housing has no height table (listed as
    not covered).
12. **S4 criteria file** `docs/verification/plan-22-two-layer-criteria.md` written (text below); G3: the owner approves
    it and the SHA-256 of it, of `gnd_coverage.py`, `pcb_power_check.py` and `pcb_layout_check.py`.
13. Verification: unit tests; a dry run of the pipeline (four layers, one run, not stored) shows the RQ, DQ and silk
    counts per producer.

### S4 Two-layer trial → G4
Run: `run_best.sh <full dir> <out> 6 2 B`, SEED_OFFSET 0 and 96, then `run_finish.sh` on the winner.
**Criteria (the G3 file; all must hold on the finished two-layer board):**
1. 0 unconnected items; `python3 -I scripts/hwq/drc_strict.py <board> --allow <trial copy of the waiver file>
   --drc-profile stitched-2l` exits 0 (needs `LOAD_PROVEN` from G1): findings at most the DEV-004 classes and counts.
2. `gate.py` with no `--only` and a policy copy with `layers.count = 2` exits 0.
3. Power check (two-layer mode): every rail within 50 mV and a full-width path (C6).
4. HW-005 antenna strip check; HW-018 rules (1) and (2) and the U2/U10 capacitor and ESD-distance parts of the
   statement; the +5V via part of HW-018 is **not applicable** on two layers (no plane) and is replaced in the trial by
   criterion 3 for `+5V` (drop and full-width path from U7 pin 6); the HW-018 amendment is written in
   `docs/requirements/hw.md` for the owner (ADR-0036 cites it); the
   placement rules; `scripts/fab_check.py` PASS.
5. `gnd_coverage`: `fraction ≥ [0.80]` (Q1), `islands = 0`, `usb_pair_over_gnd = True`.
Exit 2 of any check: inconclusive (section 4.2). Report `docs/verification/reports/two-layer-trial.md`: runs, seeds,
jar and tool hashes, criterion results, and the exact text `hw/kicad/board/busy_light.kicad_pcb` as the board the
trial is for (DQ-06).
**G4:** all pass → ADR-0036 "Two copper layers" (supersedes ADR-0028 stackup; cites the HW-018 amendment in `hw.md`, which the owner approves with it; EMC argument;
`regulatory-check` result; cost), `design-review` pass, owner accepts or rejects. Policy diff G4: `layers.count`
and `layers.adr` (if switched), `two_layer_evidence` = the report path. Any criterion fails → four layers in S5.

### S5 Final route, finish, store → G5
1. `run_best.sh <full dir> <out> 6 <layers> <planes>` (four layers `inner`, two `B`), up to 2 batches; the winner by
   S3 item 10.
2. `run_finish.sh`, `store_board.sh`.
3. Verification on the stored board: `ci_hw.sh` shows `gate: 0 rule(s) fail, 0 not run`; `drc_strict.py` exit 0;
   ERC 0; power check pass; `test_fixed_parts.py`; `ci_mech.sh`; `hw/kicad/tests` and `scripts/tests`; golden record
   `build/golden-22-s5` with the differences listed.
4. G5: waiver ceilings set to the counts of the stored board (DQ-05), owner approves with hashes.
5. `readme-refresh` skill.

### S6 Blocking CI and documents
1. `scripts/ci_hw.sh`: modes `--base` (ERC, DRC, fab check, power check, BOM, part evidence `--netlist`) and `--quality`
   (gate, strict DRC); every step runs, worst exit code wins (`hwq_worse`); `HWQ_BLOCKING` removed; exit 2 fails in CI
   (`CI=true`); locally `--allow-not-run` turns 2 into 0 with a printed line; the datasheet-PDF check of the evidence
   checker stays the one accepted NOT RUN (plan 18 section 4.2). The dead regeneration check is replaced by a real
   one: `run_full.sh` output schematic and project settings compared byte for byte with the stored files (plan 21 S0
   proved the schematic reproduces). Tests in `scripts/tests/test_ci_hw_script.py`.
2. `.github/workflows/ci.yml`: `hardware` runs `--base`, new job `hardware-quality` runs `--quality`; neither has
   `continue-on-error`; `scripts/tests/test_ci_workflow.py` asserts it. `scripts/fab.sh` runs `gate.py` and
   `drc_strict.py` before packaging; an orderable package needs both at 0 (new `scripts/tests/test_fab_gates.py`).
3. Documents: `hw-quality-rules.md` (blocking), `docs/process/README.md` s.8, `verification-strategy.md`, `README.md`,
   `hw/kicad/README.md`, `CHANGELOG.md`, compliance matrix and technical file (HW-019 evidence), TC-218 result in
   `docs/verification/reports/plan-22-gate.md`.
4. Owner action: branch protection requires `hardware` and `hardware-quality` (journal).

### 5.1 Amendments from the readiness review of Draft 6 (binding; they override the step text above)
1. **S5 order:** G5 (waiver ceilings set to the stored board's counts, owner approval with hashes) runs **before** the
   S5 item 3 check. Until G5, DQ-05 is the only rule expected to fail (`stitched-4l` ceilings 93, 16, 14 against 0, 0, 4).
2. **USB pair router (S3 item 5):** method: the A* grid search of `hw/kicad/gen/route_grid.py` on the placed board
   (pads, locked ring cells and the board outline as obstacles; grid 0.05 mm; 45-degree moves only), D+ routed first,
   D- routed as the offset copy of D+ at the pair spacing (track 0.15 mm, gap 0.15 mm), falling back to an independent
   A* run with the skew corrected by a serpentine on the shorter leg. If no pair meets the RQ-06 limits,
   `pcb_usb_pair.py` exits 1, `run_pcb.sh` sets `STATUS=1`, the run cannot be picked, and section 4.2 applies.
3. **S6 regeneration check:** the schematic from `run_full.sh` is compared byte for byte with the stored schematic;
   the `.kicad_pro` design settings and rule severities are compared as JSON with the output of
   `pcb_full.write_project` (`run_pcb.sh:39-41`), not byte for byte (pcbnew saves may reorder the file).
4. **More tests that change:** `hw/kicad/tests/test_board_counts.py:40,44` (133 parts, 118 assembled references) in
   S2b item 4; `hw/kicad/tests/test_pcb_sourcing.py:57-61` (edits C15999 and reads U6 on the stored board) in S5.
5. **S4 criterion 2 command:** `python3 -I scripts/hwq/gate.py --policy <trial policy copy> --sch <work>/busy_light.kicad_sch
   --pcb <work>/busy_light.kicad_pcb --pro <work>/busy_light.kicad_pro --dru <work>/busy_light.kicad_dru --netlist
   <full>/kicad.net --known-open <trial waiver copy> --drc-profile stitched-2l --drc-report <work>/drc3.json --out
   <work>/gate.json`, `<work>` being the `run_finish.sh` work folder.
6. **Canary lint:** `pyproject.toml` gets a mypy override (`module = ["hwq.canary.*"]`, `ignore_missing_imports` for
   `pcbnew`) and ruff per-file ignores for `scripts/hwq/canary/*` (PLC0415 for the lazy `pcbnew` import), as plan 12 S6
   asked; `ci.yml:47` (`mypy scripts`) stays green.
7. **Parameter names:** new layer-count helpers take `layers: int`, never a parameter named `*profile*`
   (`scripts/tests/test_profile_scope_repo.py`); a function that must take a profile name is added to
   `profile_scope.F3_FUNCTIONS` in the same commit.
8. **U9 and D15 to D18:** the U9 silkscreen in its project copy is clipped to the module body outline, and
   `test_custom_fp_silk.py` has a second case with U9 and D15 to D18 at their stored positions (from
   `golden-22-s0-fixed.json`): 0 `silk_overlap`.
9. **One library source:** `CUSTOM.pretty` of the run folder and of the netlist folder both come from
   `custom_fp.write_library` (`pcb_full.py:596`); `hw/kicad/tests/test_stored_board.py` asserts that the stored
   `CUSTOM.pretty` holds the 17 types and the S2b ESD part.
10. **`stitched-2l` entries:** copy `max`, `dev` and `refs_any` (`["U9"]`) of the `stitched-4l` DEV-004 entries.
11. **`pcb_pick.py` CLI:** `main` changes to argparse, with `out` positional, the S3 item 10 options, and `runs` as
    `nargs="+"`; tested in `test_pcb_pick.py`.
12. **Smaller points:** the `SPIKE_PROFILE` stop is written in `pcb_rules.py` (the `P1_PROFILE` refusal lives in
    `mech_outline.py:227`); `test_pcb_rules.py:468-482` (FINE profile) is deleted with the branch; `dc_bias_caps.py:174`
    (printed U6 assumption) changes with lines 124-152; `test_gnd_coverage.py` runs in the container (zone refill needs
    pcbnew; skipped without it, required in CI like the canary); the antenna strip for `fraction` is the keep-out rule
    area on the board (`pcb_full`, HW-005); the two-layer `pcb_layout_check` reports "not applicable" items outside
    `missing` and `copper_failed`, which `scripts/layout_gate.py:27-30` reads.

## 6. Test and verification plan

| Step | Check | Pass |
|------|-------|------|
| S0 | policy load and gate dry run test; approved-hashes test | pass |
| S1 | SQ-19, DQ-07, RQ-06 tests; `test_rq_attrib.py`; no `prod:` group stored | pass; A2 counts recorded |
| S1b | canary items (a) to (g) | each recorded; all pass for G1 |
| S2a | ERC strict; SQ rules; netlist equivalence with the allow list; determinism | 0; pass; equal; identical |
| S2b | `test_esd_array.py`; bounded netlist diff; part evidence verified by a second agent | pass |
| S3 | tests of items 1 to 11; Freerouting snap check with the jar | pass; A1 recorded |
| S4 | criteria 1 to 5 | recorded |
| S5 | TC-218; power check; fixed parts; `ci_mech.sh`; suites | all pass |
| S6 | `test_ci_hw_script.py`, `test_ci_workflow.py`, `test_fab_gates.py`; a CI run on the PR | pass; `hardware-quality` green |

**Analysis:** the power check is re-run on the new copper. No SPICE model includes U6, TVS3 or TVS4; the VBUS capacitance
budget of `hw/sim/scripts/dc_bias_caps.py` does (U6) and is re-run in S2b. **Not run in this plan:** EMC, ESD, thermal, antenna range, bench, JLCPCB DFM upload.

## 7. Risks and open questions

- R1 No run passes every check (crowded U1/J1 corner). *Mitigation:* key nets and the USB pair route first, locked;
  2 batches; then the owner (4.2).
- R2 A clipped silkscreen removes a mark assembly needs. *Mitigation:* kept-mark test; assembly drawing with every
  reference (tested).
- R3 Two layers pass the gate but are worse for EMC or the antenna. *Mitigation:* criterion 5; ADR-0036 with EMC
  argument, `regulatory-check` and owner acceptance.
- R4 The ESD part changes USB signal quality. *Mitigation:* capacitance criterion against the full-speed budget.
- R5 The owner approves rules without reading each. *Mitigation:* G0 lists every failing rule and its fix (section 1).
- R6 The re-route invalidates earlier layout evidence. *Mitigation:* S5 re-runs the checks; old reports stay as history.
- R7 The canary fails an item. *Mitigation:* the plan stops before S5; owner decision.
- R8 A rounding finding at J1 hole-to-hole (A5). *Mitigation:* measured in S3 item 2; a footprint fix by script.

Open questions (recommendation first):
- Q1 Criterion 5 coverage: 0.80, a proposal; refined after an EMC pre-scan.
- Q2 ESD part: decided in ADR-0035; recommendation (a).
- Q3 KEY_REFS: J1, SW1, U9, TP1 to TP12, TVS2.
- Q4 Bottom map (owner answer 13 of 2026-11-17) removed in favour of the assembly drawing (DQ-07, D49).

## 8. Rollout / rollback and traceability

- New: ADR-0033, ADR-0035, ADR-0036 (only if S4 passes), DEV-011, RV-031, SQ-19, DQ-07, `approved-hashes.json`.
  Changed: HW-019 (text and status), TC-218, ADR-0029 (status), ADR-0024 (status line names ADR-0035), DEV-002 to DEV-004
  (status lines), the policy, the waiver file.
- Commits per step, pushed, CI green at each. A checker change (`scripts/hwq`, thresholds, policy, waiver file) and a
  generator change are never in the same commit (`docs/process/hw-generated-design-guardrails.md` line 38): S1, S2b and
  S3 are each split into a checker commit and a generator commit. The stored board changes only in S5 (revert restores
  the plan 21 board). The branch merges to `main` only after S6, so ADR-0033's clause (a new rule only with a board that
  passes it) holds on `main`.
- Commits reference HW-019, ADR-0033 and the step.

## 9. Review resolutions (RV-031, Draft 1)

C = comprehension, A = antagonistic lens A (failure, integration), B = lens B (tests, audit, process).

| Finding | Resolution |
|---------|------------|
| A1, B1, C1 canary missing (Critical) | Step S1b and gate G1; the owner sets `LOAD_PROVEN` |
| A2 `pcb_finish` puts references back and writes the bottom map | S3 item 7 changes `pcb_finish.py`; Q4 for the bottom map |
| A3 clipping in the board gives `lib_footprint_mismatch` | Clipped copies in `CUSTOM.pretty` via `custom_fp.py` |
| A4, B2 no two-layer profiles or modes | S3 item 8; NOT RUN = inconclusive (4.2) |
| A5 HW-018 missing; +5V vias on two layers | HW-018 in the header; S4 criterion 4; ADR-0036 amendment |
| A6 ERC severities in DQ-01 | S3 item 1 |
| A7, B3c, C2 `exposed_nets` format; waiver `reason` | S0 item 6 exact JSON with a load test |
| A8, B3a, C3 `diff_pairs` after renames; RQ-06 counts a missing net as 0 | G2 diff; S1 item 3 |
| A9, B11 USB pair on one layer impossible at J1 | S3 item 5: symmetric B.Cu ties, geometry check first |
| A10, B6 the gate may not class the new part | Value contains `ESD`; test |
| A11, B12 ESD criteria | S2b item 1 rewritten from downstream absolute maxima, CC short, leakage, capacitance |
| A12 array side of R24/R25, placement | S2b items 2 and 4 |
| A13 `ci_mech.sh` does not read the board | S3 item 11 |
| A14, B14 ceilings after the re-route; DEV-004 stale | G5; S0 item 5 |
| A15 DQ-06 text vs code | S0 item 1; S4 report names `board_file` |
| A16, B4, C4 approvals before content exists | Gates G0 to G5 with diffs and hashes; `approved-hashes.json` and test |
| A17 `fab.sh` bypasses the gate | S6 item 2 |
| A18 regeneration check removed | S6 item 1: real regenerate-and-compare |
| A19 new rules block at once | ADR-0033 clause (S0 item 3) |
| A20 KEY_REFS ambiguous | Explicit list (Q3) |
| A21 `pcb_pick` keys | S3 item 10 |
| A22 SQ-06 after S2a | `--only sch` after each item; sheet may grow |
| A23, B19, C8 hand edit of `.kicad_sym`; net names | S2a items 3, 4 in the generator; `USB_DP_RAW`, `CHIP_EN` |
| A24 hidden `severity ignore` DRU rules | Deleted in S3 item 2, test |
| A25, C7 DQ-07 location, loader, fab tests | `rules_dq.py`, loader extension, `test_fab_package.py` |
| B5 criterion 5 tool after the freeze | `gnd_coverage.py` in S3 item 9 with exact definitions; G3 freezes file and hashes |
| B7 HW-019 text | S0 item 2 amendment |
| B8 frozen-criteria gaps | "at most"; one criteria file and hash; equal effort; report names the board file |
| B9 A2 on a rebuild | A2 measured on new runs, stated |
| B10, C13 netlist test | Explicit allow lists (S2a, S2b) |
| B13 VBUS width 0.65 mm | S3 item 6 |
| B15 assembly drawing untested | S3 item 7 tests; Fab overlap check; CHANGELOG |
| B16 A1 not checked with the jar | S3 item 3 jar test |
| B17 ADRs without review | `design-review` before G2 and G4; ADR-0024 status line |
| B18 evidence path | `hw/evidence/parts/`; HW-012 cited as Draft practice |
| B20 DQ-07 scope | `gr_text_box`, user texts, case and trim |
| B21 groups in the stored board | `test_stored_board.py` |
| B22 SQ-19/DQ-07 fixes | S1 item 5 |
| B23 mixed baselines | S0 item 8 |
| B24 50 mV basis; regulatory check | C6; ADR-0036 |
| C5 `layers.adr` ADR-0020 | G0 diff to ADR-0028 |
| C6 DQ-06 with two layers | the rule text already exempts ≤ 2 layers (`rules_dq` "more than two") |
| C9 `items_not_allowed` | DEV-004 covers it; ceilings at G5 |
| C10 rule count | Section 1 lists the 25 rules |
| C11 `--allow-not-run`, datasheet NOT RUN | S6 item 1 |
| C12 merge rule | S6 item 4; ADR-0033 |

### Readiness on Draft 2: NO-GO (2 blocking, 17 non-blocking), resolved in Draft 3

| Finding | Resolution |
|---------|------------|
| Blocking 1: no approved starting hashes for thresholds, strict rule file, waiver file | S0 item 9: G0 approves the current hashes; `approved-hashes.json` format; updated at each gate |
| Blocking 2: tests compare with the git-ignored `build/` | S0 item 10: committed fixtures in `hw/kicad/tests/data/` by `golden_fixtures.py` |
| 1 SQ-02 writer file | `layout_full.pw()` and `layout_sch.power()` |
| 2 `MUST_PLACE` path; HW-018 rule location | `scripts/fab_check.py`; `pcb_full._INPUT_PATH_RULES`; `proximity_room.py` |
| 3 `pcb_dsn.export` | `add_snap_angle()` in the `export` subcommand |
| 4 `FLOOR` key map; FINE profile | explicit map; FINE removed, exit 2 |
| 5 three more `stitched-4l` places | added to S3 item 8 |
| 6 `*-2l` ceilings | 4 and 1; trial ceilings rule |
| 7 SQ-19 loader | `Symbol.in_bom` |
| 8 rule count tests | `test_hwq_gate.py` to 27 |
| 9 existing `assembly.pdf` | kept; `assembly-bottom.pdf` added |
| 10 `test_fab_sh.py` | new `test_fab_gates.py` |
| 11 flow-through vs 4 channels | not required; net merges in the allow list and `diff_pairs` |
| 12 value `ESD` vs sourcing | box symbol `ESD_<part>`, value = part number |
| 13 height table | SW1 only; others not covered |
| 14 RV-031 record | written (`docs/reviews/RV-031-plan-22-goldfish.md`) |
| 15 rule list | the 19 failing rules listed |
| 16, 17 citations | fixed |

### Readiness on Draft 3: NO-GO (3 blocking, 14 non-blocking), resolved in Draft 4

| Finding | Resolution |
|---------|------------|
| B1 criterion 4 fails by construction (HW-018 +5V vias on two layers) | Not applicable on two layers; replaced by criterion 3 for `+5V`; amendment in ADR-0036 |
| B2 ring +5V pads hidden from the router on two layers | S3 item 8: `RING=0` on two layers; hiding only with an In2 +5V zone; tests; frozen at G3 |
| B3 tests that compare with `board.net` go red from S2a | S2a item 7: `board.net` refreshed; stored-board tests read a frozen `board-stored.net` until S5 |
| 1 policy tests assert `waivers == []` and PROVISIONAL | S0 item 6 |
| 2 checker and generator in one commit | Section 8: split commits |
| 3 ADR-0033 clause vs early rules | Branch merges after S6 only |
| 4 `MUST_PLACE` | new reference added |
| 5 ADR-0024 3A tests; sheet size test | S2b item 4; S2a item 7 |
| 6 line 558 | fixed |
| 7 SW1 height source | height check dropped; not covered |
| 8 canary pass for (e), (f); skip in CI | S1b pass rules; `HWQ_CANARY_REQUIRED` |
| 9 `gate_exit` inputs | S3 item 10 command line |
| 10 HW-021 amendment | G2 approval |
| 11 DEV-006 | Withdrawn in S0 item 5 |
| 12 `${REFERENCE}` on silk | DQ-07 expands it |
| 13 net spellings | exact netlist names |
| 14 allow-list map | explicit renames |

The two-layer probe running outside the repository (journal) used `RING=1` and showed the same gap as B2; it was
restarted with `RING=0`.

### Readiness on Draft 4: NO-GO (2 blocking, 9 non-blocking), resolved in Draft 5

| Finding | Resolution |
|---------|------------|
| B1 most strict findings come from Fab `${REFERENCE}` texts, Value fields and 17 footprint types, not only 0402/0603 silk | S3 item 7: measured table; copies of all 17 types (Fab user text removed, Value hidden, silk clipped); strict DRC on a synthetic board with every type; Fab overlap fallback |
| B2 policy test red in S2a/S2b | S2a item 7: staging of `test_hwq_policy_board.py` |
| 1 more `stitched-4l` places | S3 item 8 list extended |
| 2 more tests broken by S2b; sourcing entry | S2b item 4 list; `sourcing.py` entry |
| 3 clean fixture lacks MPN | S1 item 1 |
| 4 DEV-011 approval order | S0 item 4 |
| 5 `<run>` path; `gate_exit` cannot rank; strict tool | S3 item 10: failing-rule count, `run$i/a`, `kicad_strict` count |
| 6 `LOAD_PROVEN` on the wrong criterion | S4 criteria 1 and 2 |
| 7 `board.net` changes in S3 | S2a item 7 |
| 8 `/` net prefix | stripped in comparisons |
| 9 new test files | marked new |

### Readiness on Draft 5: NO-GO (1 blocking, 12 non-blocking), resolved in Draft 6

| Finding | Resolution |
|---------|------------|
| B1 picker command invalid (`--only` appends), picker lacks inputs, exit rule indexes the old tuple | S3 item 10: `--only sch --only pcb --only dq`; `pcb_pick.py` options passed by `run_best.sh`; exit rule; tests |
| 1 footprint-name lookups after the `CUSTOM:` rename | `check_part_evidence.py`, `render_board_housing.py`; test |
| 2 `dc_bias_caps.py` counts U6 | S2b item 4; section 6 |
| 3 not every footprint type | "with strict findings"; SW1, U1, fiducials unchanged |
| 4 two-layer profiles | `placed-2l`/`routed-2l` copy the 4l lists; DEV-004 under `strict_allow` |
| 5 `pcb_usb_pair.py` call site | `run_pcb.sh` before stage 1, then lock |
| 6 Q4 fallback | plan stops before S3 item 7 |
| 7 `FLOOR` import | literal values, equality by test |
| 8 HW-018 amendment place | `hw.md`, cited by ADR-0036 |
| 9 canary failure and S4 | plan stops before S4 |
| 10 two-layer stitching | GND only |
| 11 citations | fixed; `test_pcb_sourcing.py` dropped from the list |
| 12 helper details | `golden_fixtures.py` reads with `sexpr.py`; `silk_texts` default |

### Readiness on Draft 6: GO (0 blocking, 12 non-blocking), added in Draft 7 section 5.1
