# 26 -- Sourcing as its own discipline: all sourcing information in `sourcing/`, not tied to one shop (design doc)

- **Status:** **Approved** as the plan, Draft 5 (owner, Ben Spoor, 2026-12-16, chat: "Accept"; recorded by the assistant in
  `docs/journal/2026-12-16-plan-26-approval.md`). The approval does **not** cover ADR-0037, HW-026 to HW-029, DEV-013, RISK-061 or the `CLAUDE.md` edits, which
  are drafted at S0a and approved at S0b. Reviews are recorded in RV-036; the fixes after the last review were not reviewed again.
- **Numbering:** drafted as plan 25 and RV-035; renumbered on 2026-12-16 because the Lumnal rebrand plan (PR #19), which the owner approved, has those numbers.
- **Date:** 2026-12-12, revised 2026-12-16. **Owner:** Ben Spoor (decides); written by the assistant.
- **Area:** project (hw, docs and CI are touched; no schematic output, board or firmware change)
- **Requirements addressed:** HW-008 (Approved: shop manufacturability), SYS-021 (unit cost), SYS-022 (orderable from a prototype shop). New, drafted in
  section 4.5 and not Approved: HW-026 to HW-029. Related: `docs/standards/design-hw.md` section 5 (see 4.6), HW-009, HW-012, ADR-0017 (part evidence stays in `hw/`).
- **Would amend if approved:** `CLAUDE.md` (layout line and one rule), `docs/requirements/hw.md`, `scripts/ref_closure.py` (snapshots are historic),
  `scripts/check_license_map.py` (allow `sourcing/avl/` and `sourcing/suppliers/`), `hw/kicad/path-map.tsv`, `hw/kicad/gen/sourcing.py` (data moves out; API stays),
  `scripts/fab.sh`, `scripts/fab_check.py`, `scripts/fab_release_notes.sh`, `scripts/check_version_names.py`, `scripts/sourcing_check.py` (default output folder),
  `scripts/requirements-fab.txt`, `scripts/tests/test_fab_release_workflow.py`, `docs/standards/deviations.md`, `docs/risk/risk-register.md`,
  `.github/workflows/ci.yml` and `fab-release.yml`. **Not edited:** hash-controlled files (`scripts/hwq/approved-hashes.json`).
- **Context:** owner request of 2026-12-12 after the PCBWay investigation ("at a real company this is called sourcing ... shouldn't we create a separate folder
  for this discipline"). Owner decisions of that day (chat): top-level `sourcing/`; plan and migrate; the order-package scripts stay in `scripts/`; the
  approved-parts records are the single source of MPN, manufacturer and LCSC number. Owner request of 2026-12-16 (chat): revise; "my goal is to not be too
  focussed on jlcpcb and have all sourcing info grouped". Evidence: `docs/verification/reports/sourcing-check-2026-12-12.md`.
- **EGM review record:** RV-036 (`docs/reviews/RV-036-plan-26-goldfish.md`)

## 1. Problem definition
- Sourcing facts are spread over several places and partly code: `hw/kicad/gen/sourcing.py` (MPN, manufacturer, LCSC number and an evidence note for 53 keys,
  as Python data), `scripts/fab_missing_lcsc.txt` and `scripts/fab_owner_waivers.txt` (comments only today), `docs/verification/reports/sourcing-check-*.md`,
  and journal entries.
- The data assumes one shop. A part has one order number and it is an LCSC number. What is known about PCBWay, Mouser and DigiKey exists only inside one report.
- Facts the owner must decide are not data: lifecycle (ESP32-C3-MINI-1-N4 is NRND at Mouser Europe, 2026-12-12) and where a part can be bought (U5 has no
  JLCPCB stock and Mouser Europe has 16,162).

**Goal.**
1. One folder, `sourcing/`, where a reader finds all sourcing information, or a link to it where it must stay elsewhere.
2. A part is identified by manufacturer and MPN. Shop order numbers are an attribute per shop, and no shop is built into the record format.
3. One offline check ties the records to the stored schematic.

**Out of scope:** choosing a shop (an ADR after a real quote); live lookups at shops other than JLCPCB and LCSC (see R5); the board's footprint fields and the
JLCPCB order files (`fab.sh`, `jlcpcb_bom.csv`) and board rules (ADR-0020); alternates (a second MPN for a part); specification-based records for commodity parts;
supplier declarations (they stay in the technical file); changing any part; buying anything; sending files to a shop.

## 2. Constraints and assumptions
- A1. The schematic stays generator output. The records feed the generator, so the stored schematic is byte-identical after S2. Proof: the two identity tests in
  `scripts/tests/test_hw_set_identity.py` (container jobs only) and a one-time golden comparison.
- A2. **Record key:** the symbol Value text, optionally with a footprint name (the footprint field after the library prefix). **Resolution:** the record with the
  Value and footprint name first, else the record with the Value and no footprint (the order of `sourcing_fields()`). Measured on 2026-12-12: 53 keys
  (42 value, 11 value and footprint); 19 are resolved by no symbol of the stored schematic; 8 values exist in both forms.
- A3. **Populated symbol:** the predicate of `scripts/hwq/rules_sch.py` SQ-19 (not a power symbol, not a flag, `in_bom`, reference not starting with `#`) and not `dnp`.
- A4. PyYAML is hash-pinned in `scripts/requirements-fab-test.txt` only, and **the `fab-release` build job needs it after S2**: `fab.sh` runs
  `pcb_layout_check.py` (hash-controlled, not edited), which imports `pcb_full`, which imports `sourcing`. S2 therefore adds the same hashed `pyyaml` line to
  `scripts/requirements-fab.txt`, and teaches `test_fab_requirements_cover_what_fab_runs` to follow local modules in `scripts/` (it would report `avl` as an
  unpinned third-party module). Records are validated by plain Python in `scripts/avl.py` (no `jsonschema`). Missing PyYAML makes the check exit 2 (NOT RUN).
- A5. Stock and price are evidence with a date, never a gate.
- A6. Accepted ADRs, finished reviews and journal entries are not edited. Old paths stay resolvable through `hw/kicad/path-map.tsv`.
- A7. Public data only (no account data, order numbers of purchases, personal data). No compliance claim is made.
- A8. `hw/kicad/gen/layout_full.py` and `pcb_full.py` import `sourcing`; `sourcing` imports `scripts/avl.py` by `sys.path.insert`, as other generator files do.
- A9. The owner works alone: one YAML file per record, one offline check, no service, no network in the check.

## 3. Alternatives considered
| Option | For | Against |
|---|---|---|
| **A. Top-level `sourcing/`, shop-neutral records, shop records, one check** | All information in one place; shops are data; peer of `sw/ hw/ mech/` | Migration cost; layout change |
| B. `hw/sourcing/` | Smaller change | Mechanical purchases fit badly |
| C. Add a lifecycle field to `sourcing.py`, one small check | Least work | Data stays code; information stays spread and LCSC-centred |
| D. Do nothing | No cost | Findings stay in a report that no check reads |

Record: ADR-0037 (written at S0a). ADR-0036 stays unused (plan 22 reserved it). Licence: data files follow the repository default (CC-BY-NC-SA-4.0); code stays in `scripts/` (Apache-2.0).

## 4. Technical plan
### 4.1 Layout
```
sourcing/
  README.md             index: where every kind of sourcing information is; field tables; how to add a part or a shop
  avl/<slug>.yaml       one record per record key that a symbol uses (about 34)
  suppliers/<name>.yaml one record per shop: jlcpcb, lcsc, mouser, digikey, pcbway
  snapshots/            dated stock and price reports (moved from docs/verification/reports/)
  waivers/              fab_missing_lcsc.txt, fab_owner_waivers.txt (moved from scripts/; same format, only the owner adds waiver lines)
scripts/avl.py          load_records(), load_suppliers(), resolve(), populated(), validate()
scripts/check_sourcing.py  the offline check (4.4)
scripts/sourcing_check.py  stays: the live JLCPCB and LCSC lookup (default --out-md under sourcing/snapshots/)
```
The README index also links what stays elsewhere: datasheet facts (`hw/evidence/parts/`; it notes the U10 package difference), supplier declarations
(`docs/regulatory/technical-file/07-supplier-declarations/`), order-package scripts (`scripts/fab*.sh`) and `hw/kicad/gen/pcb_sourcing.py` (copies fields to the board),
the reports `u5-tps3808e-assessment.md` and `order-readiness-p1.md`, the supply risks in the risk register, the order steps in `p1-bring-up-procedure.md`,
`design-hw.md` section 5, HW-008, SYS-021, SYS-022, the part-choice and fab-rule ADRs (ADR-0020, ADR-0025 and others), and the journal entries on sourcing.

### 4.2 Part record
```yaml
schema_version: "1"
key: "TPS3808G01"              # the symbol Value text
footprint: null                # footprint name for a value-and-footprint key
part: {manufacturer: "Texas Instruments", mpn: "TPS3808G01DBVR"}
order_numbers: {lcsc: "C19653"}   # key = name of a file in suppliers/; a number only when a source shows it
no_order_number_reason: null      # required only when order_numbers is empty; no shop is mandatory
lifecycle: {state: "unknown", checked_on: null, source: null, decision: null}
                               # state: active | nrnd | eol | unknown. A state other than unknown needs checked_on and source
                               # (a path under sourcing/snapshots/ or a URL). decision: ADR-nnnn | <journal file>#Dn | null
provenance: "the old Evidence text, verbatim"   # the API dictionaries still return it under the key Evidence
```
The generator fills the schematic fields `MPN` and `Manufacturer` from `part`, and `LCSC` from `order_numbers.lcsc` (empty string if absent). The schematic field
names do not change in this plan. All scalars are quoted strings (keys `100` and `330` would load as integers, a date as a date).
**File name:** `<slug(key)>.yaml` or `<slug(key)>--<slug(footprint)>.yaml`; slug = case-folded, other characters than `a-z 0-9` become one `-`, ends trimmed.
**Loader, fail closed:** root from `__file__`; raises `AvlError` on a missing folder, zero records, a parse error, a wrong type, an unknown field, a duplicate
(key, footprint), two records with one file name, or an `order_numbers` key with no supplier record.

### 4.3 Shop record
```yaml
schema_version: "1"
name: "mouser"
roles: ["distributor"]          # distributor | assembler | pcb-fab
status: "candidate"             # used | candidate
facts: [{text: "...", source: "URL or snapshot path", read_on: "2026-12-12", verified: "true"}]
not_read: ["shipping", "fees"]
```
The first content comes from the 2026-12-12 report and ADR-0020 (linked, not copied). DigiKey facts are `verified: "false"` (model-made page summaries).

### 4.4 The check (`scripts/check_sourcing.py`)
Reads the stored schematic (the `hwq` schematic loader), `sourcing/`, `docs/decisions/` and the journal files that a decision names.
**Errors:** SC-01 populated symbol without record; SC-02 `MPN`, `Manufacturer` or `LCSC` field differs from the record; SC-03 record used by no symbol;
SC-04 record or shop-record format error (includes a lifecycle state without date or source); SC-05 `nrnd` or `eol` without a decision that exists
(an ADR whose first `**Status:**` line starts with `Accepted`, or a journal file with exactly one table row `| Dn |`); SC-06 a named snapshot does not exist;
SC-07 a ref in `waivers/fab_missing_lcsc.txt` whose record has an `lcsc` number.
**Warning, never an error:** SC-08 lifecycle `unknown` or `checked_on` older than 90 days (one summary line with the count).
Whether an order may go ahead without an LCSC number stays the decision of `fab_check.py` (a JLCPCB rule).
There is no release-time strict mode and no step in `fab.sh`: unchecked lifecycle never blocks an order package.
Options: `--today YYYY-MM-DD`. Exit 0: no error. 1: errors. 2: input error or PyYAML missing (NOT RUN).

### 4.5 Draft requirements (Parent HW-008, SYS-022; Status Draft; verification by test)
- **HW-026** Every populated symbol of the stored schematic shall resolve to exactly one approved-parts record. *Rationale:* a part without a record has no
  recorded source. *Accept:* no SC-01 or SC-03 on the stored files; fixtures with an unknown value and a duplicate fail. [TC-330]
- **HW-027** The `MPN`, `Manufacturer` and `LCSC` fields of each populated symbol shall equal the values of its record. *Rationale:* a hand edit must not bypass
  the records. *Accept:* no SC-02; a fixture with an edited field fails. [TC-331]
- **HW-028** Every record with lifecycle state `nrnd` or `eol` shall name an existing owner decision. *Rationale:* a part that goes away needs a decision (U9).
  *Accept:* SC-05 fixtures fail; an Accepted ADR and one journal row pass. [TC-332]
- **HW-029** Every stated shop fact, lifecycle state and stock or price snapshot in `sourcing/` shall give its date and its source. *Rationale:* shop data ages.
  *Accept:* SC-04 and SC-06 fixtures fail; inspection of the snapshots. [TC-333]

**Process** (in `sourcing/README.md`, no separate document): change a part and its record in the same change; a lifecycle state other than `unknown` needs a
source; replacing a part for sourcing reasons needs an owner decision and part evidence; before an order, run the live check and store the snapshot.

### 4.6 Gap against the hardware design standard
`docs/standards/design-hw.md` section 5 requires, per BOM line, a lifecycle status that is not NRND or EOL, at least 2 sources or a recorded risk acceptance
(`RISK-nnn`), and listed alternates. This plan does not meet that: it records `unknown`, allows an NRND part with a decision, and has no alternates. S0a therefore
drafts `DEV-013` (prototype only; review at the first order of a product build) linked to `RISK-061` (single-source and NRND parts), both for the owner. PR #19
holds DEV-012 and RISK-060. If the owner rejects the deviation, an `alternates` field and a second-source check must be added to this plan first.

## 5. Implementation plan
Each increment ends with tests green, a commit and a push.
- **S0a drafts:** ADR-0037 (Proposed, options of section 3), HW-026 to HW-029 (Draft), DEV-013 (Proposed), RISK-061, and TC-330 to TC-334 in
  `docs/verification/test-cases-hw-mech.md`, each with `Verifies:` (the traceability check fails without it; TC-334 verifies HW-026 and HW-027).
- **S0b owner approval:** plan 26, ADR-0037, HW-026 to HW-029, DEV-013 with RISK-061, the two `CLAUDE.md` edits (layout line; rule "every BOM line has an approved-parts record").
- **S1 grouping (files move, no data change):** `git mv` the `sourcing-check-*.md` and `stock-check-*.md` reports to `sourcing/snapshots/` and the two waiver
  files to `sourcing/waivers/`;
  path-map rows; after `git grep` of every old path, fix current code, tests and live documents (`fab.sh`, `fab_check.py`, `fab_release_notes.sh`,
  `check_version_names.py`, the fab tests, `pcb_sourcing.py` header, `hw/evidence/parts/tps3808e.yaml`, `README.md`, the bring-up procedure);
  `ref_closure.py` classes snapshots historic; `sourcing_check.py` default output; `sourcing/**` in the `paths` filter of `fab-release.yml`;
  `sourcing/README.md` with the index and a test that its links resolve; `scripts/avl.py` with `load_suppliers()` and its tests; the five shop records;
  the `check_license_map.py` prefix rule for `sourcing/avl/` and `sourcing/suppliers/` with a test (`.yaml` counts as code, so CI fails without it).
- **S2 records:**
  - S2.0 measure and record: the used and unused keys (every symbol counts, also `dnp` ones), the tests that name an unused key, the `hwq` loader fields.
  - Golden file of rows `[value, footprint, MPN, Manufacturer, LCSC, Evidence]` for the **used** keys, written from the old module before the change; deleted at S3.
  - `avl.py` record loader and `resolve()`; a throwaway migration script writes `sourcing/avl/` for the used keys only. **Unused keys are not migrated**; git history
    keeps them. A test that only checks a removed key (for example the `Button` switch) is removed with it, and each one is listed in S2.0. The test that dead LCSC numbers do
    not return stays. Test boards built from `hw/kicad/tests/data/gate.net` use some unused keys and lose those fields; S2.0 lists them and the `pcb_full` tests must pass.
  - Lifecycle is `unknown` except `ESP32-C3-MINI-1`: U9 was the N4X (owner decision D85, 2026-12-16, PR #20) and is the H4X (owner decision D102, 2026-12-18), so its state is `active` with the Espressif module
    datasheet v2.3 as source. **PR #20 is merged before this increment**, so that the golden file holds the N4X.
  - `hw/kicad/gen/sourcing.py` keeps its name and API and fills `SOURCING` and `SOURCING_BY_FP` from the records. Acceptance: golden equal; both identity tests,
    sourcing, board and layout tests green in the container; a loader test per failure case; the two changes of A4; `scripts/avl.py` in the `paths` filter of `fab-release.yml`; the header of `fab_missing_lcsc.txt` and the
    `fab_check.py` docstring name the records instead of `sourcing.py`.
- **S3 the check:** `scripts/check_sourcing.py`, tests with fixtures, a test that runs it on the real repository (exit 0, warnings listed), CI step in
  `python-tools`, CHANGELOG, `regulatory-check` run recorded.

## 6. Test and verification plan
| TC | Verifies | Level | Pass criteria |
|---|---|---|---|
| TC-330 | HW-026 | unit and stored files | stored schematic clean; unknown value, footprint precedence, DNP symbol, test point, unused record, duplicate, footprint with and without library prefix, Value with trailing space |
| TC-331 | HW-027 | unit and stored files | stored schematic clean; an edited `LCSC`, `MPN` or `Manufacturer` in a copy fails; no order number gives an empty field |
| TC-332 | HW-028 | unit | `nrnd` without decision, Proposed ADR, missing file, missing or duplicate row fail; Accepted ADR and one row pass |
| TC-333 | HW-029 | unit and inspection | lifecycle state without date or source fails; shop fact without source or date fails; type errors, integer key, unquoted date, unknown field, slug collision, unknown shop name in `order_numbers` fail; SC-07 on a listed ref with an `lcsc` number; snapshots inspected |
| TC-334 | migration | tests | golden equal (once); identity, sourcing, board and layout tests; fab tests with the new waiver paths; `ref_closure.py`, `check_traceability.py`, `check_docs_style.py`, `check_version_names.py`, `ruff`, `mypy scripts` clean |

No hardware or mechanical simulation applies. **Not run in this plan:** `scripts/fab.sh` end to end locally (the `fab-release` job does it on `main`), live shop
lookups, any shop upload.

## 7. Risks and open questions
| # | Risk | Mitigation |
|---|---|---|
| R1 | A migration slip changes the schematic or BOM | Golden comparison; identity and board tests; loader fails closed |
| R2 | Moving the waiver files or the new import breaks the order package | `git grep` of each path; fab tests; the `fab-release` build job runs on the pull request (add `sourcing/**` to its paths and to `test_triggers`) |
| R3 | Old paths in immutable documents | Path map; no edits |
| R4 | Records go stale | SC-08 warning; dated snapshots |
| R5 | The plan stays JLCPCB-shaped where it is not data: the live check, the schematic `LCSC` field and the order files | Stated; records and shop files are neutral. A live lookup at another shop needs its own plan (access method and terms not checked) |
| R6 | PR #19 (rename) changes the same files | Merge one first and rebase the other; not tested |
| R7 | Invented facts | Lifecycle defaults to `unknown`; order numbers and shop facts only with a source |

Decided: U9 is the H4X (D102, 2026-12-18; it was the N4X, D85); no alternates in this plan, a deviation instead (4.6). Open for the owner at S0b: (1) the text of DEV-013 and RISK-061; (2) the
wording of the `CLAUDE.md` rule; (3) the U10
evidence file names the DBV package while the BOM part is the DCK package (to verify; not part of this plan).

## 8. Rollout, rollback, traceability
Created: HW-026 to HW-029, TC-330 to TC-334, DEV-013, RISK-061, ADR-0037, `sourcing/`, `scripts/avl.py`, `scripts/check_sourcing.py`. S1 reverts on its own. S2 and S3 revert
together while no record has changed since S2; later it is a forward fix. CHANGELOG: one entry for S1 and one for S3.

## 9. Changes from Draft 4
- **Release gate removed:** no `--order` mode and no `fab.sh` step; unknown or old lifecycle is a warning only. Draft 4 would have marked every package not
  orderable until all records were checked by hand.
- **Unused keys are not migrated:** no `retired` status.
- **Smaller paperwork:** four `HW` requirements in place of nine `SRC` ones; no new ID prefix, requirements file or process document.
- **Grouping and shop neutrality are now core:** shop records (five shops) and the waiver move were optional S4 and S5; order numbers are a per-shop map.
- **Dropped:** commodity parts by specification, alternates, supplier declarations, the link to part evidence and its mapping rule.
