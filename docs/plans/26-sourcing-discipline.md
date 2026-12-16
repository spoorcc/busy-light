# 26 -- Sourcing as its own discipline: `sourcing/` with approved-parts records (design doc)

- **Status:** Draft 4 (2026-12-12). Draft 1 went through a comprehension review; Draft 2 through three antagonistic reviews (failure modes and
  migration, testability and process, integration and scope; 64 findings in total); Draft 3 through a readiness review (NO-GO only for the missing owner
  approvals and U9 decision; S0a GO; five detail gaps, closed in this draft; no second readiness pass was run). Record: RV-036. Only the owner sets `Approved`.
- **Numbering:** drafted as plan 25 and RV-035; renumbered on 2026-12-16 because the Lumnal rebrand plan (PR #19), which the owner approved, has those numbers.
- **Date:** 2026-12-12 **Owner:** Ben Spoor (decides); written by the assistant
- **Area:** project (hw, docs and CI are touched; no schematic output, board or firmware change)
- **Requirements addressed:** HW-008 (Approved: shop manufacturability), SYS-021 (unit cost), SYS-022 (orderable from a prototype shop). New, drafted in
  section 4.2 and not Approved: SRC-001 to SRC-009 (core). SRC-010 to SRC-012 are drafted at S4 if the owner takes S4. Related: HW-009, HW-012, ADR-0017
  (part evidence stays in `hw/`).
- **Would amend if approved:** `docs/process/README.md` (prefix row `SRC-`), `CLAUDE.md` (layout line and one rule), `docs/requirements/hw.md` (HW-008:
  a pointer line only; the owner approves this edit at S0), `scripts/check_traceability.py` and `scripts/readme_facts.py` (prefix `SRC`),
  `scripts/ref_closure.py` (snapshots are historic), `scripts/check_license_map.py` (allow `sourcing/avl/`), `hw/kicad/path-map.tsv`,
  `hw/kicad/gen/sourcing.py` (data moves out; API stays), `scripts/fab.sh`, `scripts/requirements-fab.txt` (one hashed line), `.github/workflows/ci.yml`
  and `fab-release.yml`. **Not edited:** hash-controlled files (`scripts/hwq/approved-hashes.json`: `pcb_power_check.py`, `pcb_layout_check.py`,
  `gnd_coverage.py`, the policy, the waiver file); a stale comment in `pcb_power_check.py:159` stays.
- **Context:** owner request of 2026-12-12 after the PCBWay investigation ("at a real company this is called sourcing ... shouldn't we create a
  separate folder for this discipline, with its own info check etc. next to sw, hw and mechanics"). Owner decisions of the same day (chat): top-level
  `sourcing/`; plan and migrate; the order-package scripts stay in `scripts/`; the approved-parts records are the single source of MPN, manufacturer
  and LCSC number; commodity parts by specification; supplier records for JLCPCB and PCBWay. Evidence: `docs/verification/reports/sourcing-check-2026-12-12.md`.
- **EGM review record:** RV-036 (`docs/reviews/RV-036-plan-26-goldfish.md`)

## 1. Problem definition
Sourcing facts are spread over five places and are partly code:
- `hw/kicad/gen/sourcing.py` holds MPN, manufacturer and LCSC number of 53 keys (42 by value, 11 by value and footprint) with an evidence note per key, as
  Python data. The generator `hw/kicad/gen/layout_full.py` reads it. `scripts/tests/test_hw_set_identity.py` (`test_the_schematic_is_what_the_generator_writes`,
  `test_the_stored_schematic_is_what_the_generator_writes`) tests that the stored schematic equals the generator output. (`scripts/ci_hw.sh` has a
  "regeneration check" that is NOT RUN today, because `hw/kicad/src/generate.py` does not exist; see R10.)
- `scripts/sourcing_check.py` (live shop lookup), `scripts/fab_missing_lcsc.txt`, `scripts/fab_owner_waivers.txt` (both hold only comments today) and
  `docs/verification/reports/sourcing-check-*.md` have no common home, no schema and no check that ties them to the BOM.
- Facts the owner must decide are not recorded as data: lifecycle state (ESP32-C3-MINI-1-N4 is NRND at Mouser Europe, 2026-12-12), a second source for a part,
  shop capabilities (PCBWay pages, 2026-12-12), supplier declarations for `docs/regulatory/technical-file/07-supplier-declarations/` (status Open).
- Seen on 2026-12-12: U5 has no JLCPCB stock; U9 is NRND; the WS2812B-2020 LEDs have no checked second source; PCBWay needs MPN lines, not LCSC numbers; the
  evidence file `hw/evidence/parts/sn74lvc1g08.yaml` names `SN74LVC1G08DBVR` (SOT-23-5) while the BOM part is `SN74LVC1G08DCKR` (SC-70, ADR-0024).

**Goal.** A folder `sourcing/` with one record per BOM key (the single source of MPN, manufacturer, LCSC number and lifecycle state) and dated snapshots; one
offline check that ties the records to the stored schematic; the existing sourcing material migrated; a short process. Later increments (S4, S5), taken only
after the core is merged and green, add supplier records, specification-based records for commodity parts, alternates, and the waiver files.
**Out of scope:** choosing PCBWay or another shop (an ADR after a real quote); the order-package scripts (`fab.sh`, panel, release notes) except one added
step; `hw/evidence/parts/` (datasheet facts, ADR-0017); per-part supplier availability (stays in snapshots); the stored board's footprint fields (the control
stays `hw/kicad/gen/pcb_sourcing.py` plus `scripts/fab_check.py`; see 4.3); buying anything; sending files to a shop; changing any part (U5, U9, LEDs, U10
evidence): those are owner decisions this plan makes visible.

## 2. Constraints and assumptions
- A1. The schematic stays generator output (plan 22 S3, plan 20). The records feed the generator, so the stored schematic is byte-identical after S2. Proof:
  the two identity tests above (they run only where `pcbnew` and `kiutils` exist: the `hardware` job and the `fab-release` test job, not `python-tools`)
  plus a one-time golden comparison (6).
- A2. Key and resolution. A **record key** is the symbol Value text, optionally with a footprint name (the part of the footprint field after the library
  prefix). **Resolution** of a symbol: the record with its Value **and** footprint name first; else the record with its Value and no footprint (the order of
  `sourcing_fields()`). 8 values exist in both forms (`100k`, `10k`, `1k`, `330`, `470`, `150k`, `1u`, `100n`). The measured population (2026-12-12): 42 value keys +
  11 value-and-footprint keys = 53 records; 19 of them are not resolved by any symbol of the stored schematic (older 0603 variants and parts that left the board).
- A3. **Populated symbol** = the predicate of `scripts/hwq/rules_sch.py` SQ-19 (not a power symbol, not a flag, `in_bom`, reference not starting with `#`) and
  not `dnp`. Test points (12) and the two spare capacitors C4 and C32 are therefore not populated.
- A4. **Dependencies are not assumed.** PyYAML is hash-pinned in `scripts/requirements-fab-test.txt` only; `jsonschema` is not hash-pinned anywhere;
  the `fab-release` package job installs only `scripts/requirements-fab.txt`. Decisions: records are validated by plain Python in `scripts/avl.py` (no
  `jsonschema`); the generator-side loader needs PyYAML only; S2.0 proves PyYAML in the container of the `hardware` job; S3 adds the existing hashed `pyyaml==6.0.3`
  line to `scripts/requirements-fab.txt`. Missing PyYAML makes the check exit 2 (NOT RUN), never a pass.
- A5. Live data (stock, price) is evidence with a date, never a gate. Decisions (lifecycle decisions, later approved alternates) are controlled.
- A6. Accepted ADRs and finished reviews are immutable. Old paths of moved files stay resolvable through `hw/kicad/path-map.tsv` (read by `scripts/ref_closure.py`;
  no CI step enforces it, so a human reviews references in S1). No Accepted ADR or RV text is edited.
- A7. Public data only in records and snapshots (no account data, order numbers, personal data).
- A8. Regulatory: no compliance claim is made. The `declarations` field (S4) points to supplier declarations under the technical file; null means not collected.
- A9. Callers of `sourcing`: `hw/kicad/gen/pcb_full.py`, `layout_full.py`, `pcb_spare_caps.py`, tests (`hw/kicad/tests/test_sourcing.py` reads the `Evidence` key);
  `hw/kicad/sim/vdd_u1_clamp.py` mentions it in a comment; `scripts/hwq/rules_sch.py` SQ-19 reads schematic fields only. S2.0 re-measures; the loader keeps
  `FIELDS`, `SOURCING`, `SOURCING_BY_FP`, `sourcing_fields` and the `Evidence` key.
- A10. `hw/kicad/gen/*.py` already import from `scripts/` by `sys.path.insert` (`rq_attrib.py`, `golden_fixtures.py`); `sourcing.py` will do the same for `scripts/avl.py`.
- A11. The owner works alone: one YAML file per record, one offline check, no service. The check does not use the network.

## 3. Alternatives considered
| Option | For | Against |
|---|---|---|
| **A. Top-level `sourcing/` (owner decision, 2026-12-12)** | Peer of `sw/ hw/ mech/`; covers purchased mechanical parts and shop records; one place for data and checks | New ID prefix and layout change; migration cost; second-source-of-truth risk (4.3) |
| B. `hw/sourcing/` | Smaller change | Mechanical purchases and shop records fit badly |
| C. Docs and one script, data stays in `sourcing.py` | Least work | Data stays in code; lifecycle and decisions still unrecorded |
| D. Do nothing | No cost | The 2026-12-12 findings stay in a report that no check reads |
| A-lite (tested by the reviews) | Core only: records, check, snapshots | Leaves out what the owner asked for (shops, commodity specs, waivers); kept as the order of work, see 5 |

Decision record: ADR-0037 (written at S0a). ADR-0036 stays unused on purpose: plan 22 named it "only if the two-layer trial passes" and never wrote it.
Licence of `sourcing/`: data files follow the repository default (CC-BY-NC-SA-4.0, as `hw/evidence/`); code stays in `scripts/` (Apache-2.0). Recorded in the ADR.

## 4. Technical plan
### 4.1 Layout
```
sourcing/
  README.md             what is here, the field table, the rules, how to add a record
  avl/<slug>.yaml       one record per record key
  snapshots/            dated stock and price reports (moved from docs/verification/reports/)
  suppliers/            (S4) jlcpcb.yaml, pcbway.yaml
  waivers/              (S5, optional) fab_missing_lcsc.txt, fab_owner_waivers.txt
scripts/avl.py          library: load_records(), resolve(), populated() helpers, validate()
scripts/check_sourcing.py   the offline check (4.4)
scripts/sourcing_check.py   stays: the live shop lookup (S1 adds a default --out-md under sourcing/snapshots/)
docs/process/sourcing.md    the process (4.5)
docs/requirements/src.md    SRC-001 to SRC-009
docs/verification/test-cases-src.md   TC-330 to TC-336 (unused today, checked)
```
`hw/kicad/gen/sourcing.py` keeps its module name and API but fills `SOURCING` and `SOURCING_BY_FP` with the **active** records only (same dictionary shapes,
`Evidence` = `provenance`), and `RETIRED` with the retired ones. A symbol that resolves only to a retired record gets empty fields, so SQ-19 fails loudly.

**Loader contract (fail closed).** `avl.load_records(root)`: the root comes from `__file__`, never from the working directory. It raises `AvlError` on a missing
folder, zero records, a YAML parse error, a field of the wrong type, an unknown field, a duplicate (key, footprint), or two keys that give the same file name.
No silent fallback; each case has a test.

**File names.** `<slug(key)>.yaml`, or `<slug(key)>--<slug(footprint)>.yaml`; slug = case-folded, every character outside `a-z 0-9` becomes `-`, repeated `-`
collapse, ends trimmed (`47.0k 0.1%` -> `47-0k-0-1.yaml`; `100n C0G 5% 50V` -> `100n-c0g-5-50v.yaml`). Case folding could merge `5m` and `5M`; the loader
rejects any collision (none among the 53 today).

**YAML typing.** All scalars of a record are quoted strings (keys `100` and `330` would load as integers, an unquoted date as a date). The migration writes
them quoted; the loader checks the type of every field; fixtures cover an integer key and an unquoted date. An empty old `LCSC` ("") becomes `lcsc: null` with a
reason and returns to `""` in the dictionaries.

### 4.1a Record fields (core; described in `sourcing/README.md`, validated by `avl.validate()`)
```yaml
schema_version: "1"
key: "TPS3808G01"              # the symbol Value text
footprint: null                # footprint name for a value-and-footprint key
status: "active"               # active | retired
retired: null                  # for retired: {on: "2026-12-12", reason: "no symbol of the stored schematic uses it"}
primary: {mpn: "TPS3808G01DBVR", manufacturer: "Texas Instruments", lcsc: "C19653", lcsc_absent_reason: null}
lifecycle: {state: "unknown", basis: "none", checked_on: null, source: null, decision: null}
                               # state: active | nrnd | eol | unknown. basis: manufacturer | distributor-listing | none.
                               # A state other than unknown needs basis, checked_on and source (a snapshot path under sourcing/snapshots/ or a URL).
                               # `active` is never derived from stock. decision: ADR-nnnn | <journal file>#Dn | null
provenance: "the old Evidence text, verbatim"
part_evidence: null            # or the part.key of a file under hw/evidence/parts/ (the file is key.lower() + .yaml, as check_part_evidence.py requires); mapping rule below
```
`lcsc: null` needs `lcsc_absent_reason`. **`part_evidence` mapping (the migration proposes, S2.0 lists the result for the owner):** for each record, the evidence files whose
`part.key` equals the record key (case-folded) or whose `part.mpn` equals the record MPN; if none, the files whose `part.mpn` is a prefix of the record MPN; if exactly one file is
left, it is linked; if none or more than one, `null` and the case is listed (expected: `WS2812B` has `ws2812b-2020-v6.yaml` by exact MPN, so the prefix match `ws2812b.yaml` is not used;
family files such as `capacitors.yaml` and `resistors.yaml` stay `null`). A **concrete** evidence MPN contains no space (so `family (...)`, `not chosen` and `none (PCB pad)` are not concrete).
Optional fields of S4 (`class`, `spec`, `alternates`, `declarations`) are rejected until the S4 schema change, so the core stays small.

### 4.2 Draft requirements (all core requirements have Parent: HW-008 (Approved), SYS-021, SYS-022; Category Process/Manufacturability, Regulatory none, Priority Must or Should, Status Draft)
Each has one "shall", a rationale and an acceptance criterion; verification by TC in section 6.
- **SRC-001** Every populated symbol of the stored schematic shall resolve to exactly one approved-parts record. *Rationale:* a part without a record has no recorded source or lifecycle. *Accept:* `check_sourcing.py` finds no SC-01 on the stored schematic; fixtures with an unknown value, a footprint-specific value and a duplicate fail. [TC-330]
- **SRC-002** A symbol of the stored schematic shall not resolve to a record whose status is `retired`. *Rationale:* a retired record may hold a stale number. *Accept:* no SC-02; fixture with a symbol on a retired key fails. [TC-330]
- **SRC-003** Every record with status `active` shall be the resolution of at least one populated symbol. *Rationale:* an unused record hides a removed part. *Accept:* no SC-03. [TC-330]
- **SRC-004** The MPN, manufacturer and LCSC fields of a populated symbol shall equal those of its record. *Rationale:* detects a hand edit that bypasses the generator (a second line of defence next to the identity tests). *Accept:* no SC-04; a mutation fixture with an edited LCSC fails. [TC-330]
- **SRC-005** Each record shall have the fields and types of section 4.1a. *Accept:* no SC-05; fixtures for a missing field, an integer key, a date, an unknown field and an `lcsc: null` without reason fail. [TC-331]
- **SRC-006** Each record shall state a lifecycle state, with basis, date and source when the state is not `unknown`. *Rationale:* NRND parts (U9) must be visible. *Accept:* no SC-05 lifecycle finding; `active` without a source fails. [TC-332]
- **SRC-007** A record whose lifecycle state is `nrnd` or `eol` shall name an owner decision. *Accept:* SC-06 error without one. [TC-332]
- **SRC-008** A decision named by a record shall exist: an ADR file with status Accepted, or a journal file with exactly one table row `| Dn |` (the rule of `scripts/tests/test_hwq_approved_hashes.py`). "Accepted" means the first `**Status:**` line of the ADR starts with `Accepted`. *Rationale:* an assistant-written note must not stand for an owner decision. *Accept:* SC-07; fixtures with a Proposed ADR, a missing file and a missing row fail. [TC-333]
- **SRC-009** A stock or price snapshot stored in `sourcing/snapshots/` shall state date, method and what was not read. *Rationale:* HW-008 acceptance "every BOM line shows stock and price" is met by these snapshots (inspection); no snapshot value decides a CI result. *Accept:* inspection of the three stored snapshots; `check_sourcing.py` only tests that a named snapshot exists (SC-07). [TC-334]

### 4.3 One source of truth, and what is not covered
For MPN, manufacturer and LCSC number the records are the source: they feed the generator, the generator writes the schematic and the BOM export. SC-04 reads
the record fields directly (not through the resolver of the generator) and compares them with the stored schematic, so it is an independent check of the resolver
and of hand edits; `resolve()` is tested against a hand-written table of (value, footprint) to record. **Not covered:** the footprint fields of the stored
**board**, from which the JLCPCB BOM is built (`kikit fab jlcpcb`). That control stays `pcb_sourcing.py` (copies the schematic fields to the board) and
`scripts/fab_check.py`; S2 runs the existing board tests unchanged (`hw/kicad/tests/test_pcb_sourcing.py`, `test_layout_full_board.py`, the `pcb_full` tests) to show
the board path is unchanged. Datasheet facts stay in `hw/evidence/parts/`; a record links them by `part_evidence`; SC-08 compares the MPNs (4.4).
`SQ-19` (hash-controlled) checks that MPN and Manufacturer are non-empty on every BOM symbol and stays untouched; SC-01 to SC-04 are stricter and run in CI, not in `ci_hw.sh`.

### 4.4 The check (`scripts/check_sourcing.py`)
Reads the stored schematic (the `hwq` schematic loader; S2.0 confirms it gives Value, footprint, `in_bom`, `dnp` and the three fields), `sourcing/avl/`, `hw/evidence/parts/`,
`docs/decisions/`, the journal files named by decisions, and `sourcing/snapshots/`. Rules: SC-01 symbol without record; SC-02 symbol on a retired record;
SC-03 active record without symbol; SC-04 field differs; SC-05 record error (schema, type, duplicate, slug collision, lifecycle consistency); SC-06 `nrnd` or `eol`
without decision; SC-07 a named decision or snapshot does not resolve (SRC-008, SRC-009); **warnings:** SC-08 `part_evidence` MPN differs from the record MPN (match:
equal, or the evidence MPN is a prefix of the record MPN, and only when the evidence MPN is a concrete part; the U10 case DBVR against DCKR is reported, not a
pass), SC-09 `checked_on` older than [90] days. Options: `--today YYYY-MM-DD` (tests are deterministic), `--order`.
Exit 0: no error. 1: errors. 2: input error or PyYAML missing (NOT RUN).
`--order` (used only by `scripts/fab.sh` when a release tag is given) makes these errors too: lifecycle `unknown` and SC-09. The `fab.sh` step adds a **not-orderable
reason** (the existing `reasons` mechanism that produces `NOT-FOR-ORDER.txt`; S3.0 confirms the code) and never adds to `failed`, so a sourcing finding cannot
turn CI or `fab-release` red or skip `publish` (`failed+=` gives exit 1 there). Without a release tag the step only prints.

### 4.5 Process (`docs/process/sourcing.md`, one page)
Add or change a part: edit the record in the same change as the schematic source; run the check; a state other than `unknown` needs a snapshot as source;
`nrnd` or `eol` needs an owner decision. Replace a part for sourcing reasons: ADR or owner decision, part evidence for the new part, then the primary changes.
Before an order: run `scripts/sourcing_check.py` (live), store the snapshot, set `lifecycle` and `checked_on` of the records it covers, run the check with `--order`.
Shop choice: ADR with a real quote (not part of this plan). The lifecycle table of `docs/process/README.md` does not change.

### 4.6 Non-functional
Testability: every rule has fixtures; golden comparison for the migration. Auditability: decisions are ids that must resolve to an Accepted ADR or an owner
decision row; snapshots are dated; git is the trail. Security and privacy: public data only; no network in the check; no secrets. Resources: about 53 small files.
DFx sourcing: lifecycle and single-source become visible at design time. Regulatory: pointer only (A8); skill `regulatory-check` run at S5 and recorded.

## 5. Detailed implementation plan
Order of work. Each increment ends with tests green, a CHANGELOG line where user-visible, a commit and a push. **Core: S0 to S3. S4 and S5 start only after S3
is merged and green, each with its own owner go.** (Recommendation from the reviews: S5 moves two files that hold only comments and touches the order scripts,
so its value is low; the owner decides at that gate.)
- **S0a drafts.** `docs/decisions/ADR-0037-sourcing-discipline.md` (Status Proposed; options A to D and A-lite), `docs/requirements/src.md` (SRC-001 to SRC-009,
  Status Draft), `docs/verification/test-cases-src.md` (TC-330 to TC-336 with `Verifies:`), the prefix row in `docs/process/README.md` (Draft marker), `SRC` in
  `scripts/check_traceability.py` (`ID`, `REQ`) and `scripts/readme_facts.py` (`REQ_HEAD`) with tests (an SRC without Parent is an error; the README count includes SRC),
  `check_traceability.py` and `check_docs_style.py` clean. These are docs and scripts only.
- **S0b owner approval.** The owner approves plan 26, ADR-0037, SRC-001 to SRC-009, the prefix row, the HW-008 pointer line (HW-008 stays unchanged otherwise), and the two
  `CLAUDE.md` edits (layout line `sourcing/`; rule: "every BOM line has an approved-parts record; run `scripts/check_sourcing.py`"). **Precondition of S3:** the owner decides
  U9 (keep ESP32-C3-MINI-1-N4 for the prototype and plan N4X, or switch), recorded as a journal decision row, because SC-06 needs a decision for the `nrnd` record.
- **S1 snapshots.** `git mv` the three `sourcing-check-*.md` reports to `sourcing/snapshots/` (same names); path-map rows; `sourcing/README.md`; `scripts/ref_closure.py`:
  `sourcing/snapshots/*` classed historic (test); `scripts/sourcing_check.py`: default `--out-md` `sourcing/snapshots/sourcing-check-<date>.md` when omitted (test, and
  `scripts/tests/test_sourcing_check.py` updated); repair references in current live texts (`README.md` line 36); the controlled and historic texts keep working through
  the path map (compliance matrix line 168, risk register line 604). `scripts/ref_closure.py` run recorded.
- **S2 records.**
  - S2.0 measure and record in the commit message: used and unused keys (expected 19 unused), the 8 overlap values, which tests name a key that becomes retired, the hwq
    schematic loader fields, PyYAML in the `hardware` job container, the SC-08 comparison table, the lifecycle population (all `unknown` except U9), the golden file.
  - Golden file `hw/kicad/tests/data/sourcing_golden.json`: a list of rows `[value, footprint or null, MPN, Manufacturer, LCSC, Evidence]` for all 53 keys (active
    and retired) in sorted order, written from the old module **before** the change. It is a one-time migration oracle, deleted at S3.0 (after which `check_sourcing`
    and the identity tests carry the load).
  - `scripts/avl.py` (`Record` dataclass, `load_records(root) -> list[Record]`, `resolve(records, value, footprint) -> Record | None`, `populated(symbols)`, `validate(raw)`),
    with the loader contract of 4.1.
  - Migration script `scripts/migrate_sourcing_to_avl.py` (deleted after S2): writes `sourcing/avl/*.yaml` from the old dictionaries with all strings quoted;
    `status` retired exactly for keys that no populated symbol resolves to (it uses `avl.resolve()` and `avl.populated()`, so the rule exists once); `lifecycle` all
    `unknown` except `ESP32-C3-MINI-1` (`nrnd`, basis `distributor-listing`, source `sourcing/snapshots/sourcing-check-2026-12-12.md`, decision filled at S3 from the owner's row);
    the TUSB321 note "LCSC notes not recommended for new designs" stays in `provenance`.
  - Rewrite `hw/kicad/gen/sourcing.py` to load through `scripts/avl.py` (A10). Acceptance: golden equal; `scripts/tests/test_hw_set_identity.py` (both schematic tests)
    green in the container; `hw/kicad/tests/test_sourcing.py`, `test_pcb_sourcing.py`, `test_layout_full_board.py` and the `pcb_full` tests green (tests that name a
    retired key are not deleted: an integrity test (every entry has MPN and evidence) runs over active and retired entries together; a test of a specific retired value moves to `RETIRED`;
    each case is listed in S2.0); a loader test per failure case.
  - `scripts/check_license_map.py`: `ALLOW` matches exact paths today, so a small prefix rule is added for `sourcing/avl/` with a reason, and a test.
- **S3 the check.** S3.0: delete the golden file; confirm the `fab.sh` `reasons` mechanism and the `python-tools` environment; confirm in the container that the `hardware` job accepts the same hashed `pyyaml==6.0.3` line in both requirements files
  (one `pip install --require-hashes` call). `scripts/check_sourcing.py` with SC-01 to SC-09,
  `scripts/tests/test_avl.py`, `scripts/tests/test_check_sourcing.py` (fixtures under `scripts/tests/data/sourcing/`: the cases of 6); a test that runs the check on the real
  repository (expected: exit 0; warnings listed: SC-08 for the evidence MPNs that differ, among them U10; lifecycle `unknown` count printed); CI step in `python-tools` (non-strict) and in
  the `hardware` job; `fab.sh` step (reason only, `--order` only with a release tag) and `scripts/tests/test_fab_script.py` cases; `pyyaml==6.0.3` hashed line in
  `scripts/requirements-fab.txt`; `sourcing/**` in the `paths` filter of `fab-release.yml` (`scripts/tests/test_fab_release_workflow.py`); CHANGELOG.
- **S4 (optional, owner go): shops and commodity records.** `sourcing/suppliers/jlcpcb.yaml` and `pcbway.yaml` (each statement with source page and date; a list of what is
  not stated; status `used` or `candidate`; quote `none`), plain-Python validation in `avl.py`; the optional record fields `class: generic`, `spec`, `alternates`,
  `declarations`; requirements SRC-010 (supplier record fields), SRC-011 (a `generic` record only for a plain resistor or capacitor with tolerance no tighter than 1 %,
  a stated dielectric for capacitors, no threshold-setting or current-limiting role, and a `spec` whose package and rating the primary MPN meets), SRC-012 (an alternate is
  `approved` only with a decision and an evidence path; ceramic capacitors carry a derating note). The generic list is measured then; `887k` and `910k 1%` set the
  supervisor threshold and are an owner decision. Spec values come from the cited listing or part evidence, never from memory.
- **S5 (optional, owner go): waivers and final docs.** `git mv` the two waiver files to `sourcing/waivers/` (format unchanged), after `git grep -n "fab_missing_lcsc\|fab_owner_waivers"`:
  fix current code, tests and live documents: `scripts/fab.sh`, `scripts/fab_check.py` (messages that say "put the number into sourcing.py" are rewritten to name the record),
  `scripts/fab_release_notes.sh`, `scripts/check_version_names.py` (`CONTENT_EXCLUDE` lines 66-67), the three fab tests, `hw/kicad/gen/pcb_sourcing.py` header,
  `hw/evidence/parts/tps3808e.yaml`, `docs/verification/p1-bring-up-procedure.md` (live text, class c). Not edited: Accepted ADRs, `RV-*`, plans, hash-controlled files, controlled
  documents (the path map keeps them valid). Rule: every ref in the missing-LCSC list resolves to a record with `lcsc: null`. `sourcing/**` in the `scripts/fab*` filter equivalent;
  `docs/process/sourcing.md` final; CHANGELOG; `README.md` layout (skill `readme-refresh`); `regulatory-check` run recorded.

## 6. Test and verification plan
| TC | Verifies | Level | Pass criteria |
|---|---|---|---|
| TC-330 | SRC-001 to SRC-004 | unit and stored files | stored schematic: no SC-01 to SC-04; fixtures: unknown value, value-and-footprint precedence (a value-only record shadowed by a footprint record), DNP symbol, test point, retired-key symbol, unused active record, mutation of an LCSC field in a copied schematic, footprint with and without library prefix, Value with trailing space |
| TC-331 | SRC-005 | unit | each type error of 4.1a fails; integer key and unquoted date fixtures; `lcsc: null` without reason; slug collision |
| TC-332 | SRC-006, SRC-007 | unit | `active` without source fails; `nrnd` without decision fails; `unknown` passes; `--order` makes `unknown` and a stale date errors; `--today` fixes the date |
| TC-333 | SRC-008 | unit | Proposed ADR, missing file, missing or duplicate `\| Dn \|` row each fail; an Accepted ADR and one row pass |
| TC-334 | SRC-009 | inspection | the three snapshots show date, method and not-read list; the check only tests existence of a named snapshot |
| TC-335 | migration | tests | golden equal (once); both identity tests; hw sourcing, pcb and layout tests; loader failure cases; `ref_closure.py`, `check_traceability.py`, `check_docs_style.py`, `check_version_names.py`, `ruff`, `mypy scripts` clean |
| TC-336 | integration | tests | `fab.sh` sourcing finding adds only a reason (exit code unchanged); `fab-release.yml` path filter; license map; `readme_facts` counts SRC; traceability prefix |
Hardware and mechanical simulations: none apply (no electrical or mechanical change). **Not run in this plan:** `scripts/fab.sh` end to end in the container (the `fab-release` CI job does it;
reports will say so), live shop lookups, any shop upload. S2 acceptance names where each proof runs (identity tests in the container only).

## 7. Risks and open questions
| # | Risk | Mitigation |
|---|---|---|
| R1 | The records feed the generator; a data slip changes the schematic or BOM | One-time golden; identity tests; board tests unchanged; loader fails closed |
| R2 | Moving files breaks the order flow (S5) | S5 is optional and last; `git grep` of every path; fab tests; `fab-release` job before merge |
| R3 | Immutable or controlled documents point at old paths | Path map; no edits to them; human review in S1 (A6) |
| R4 | Too much process for one person | Core is 9 requirements, one check, no new service; S4 and S5 are separate owner decisions |
| R5 | Records go stale | SC-09 warning; `--order` at release; the live tool stays the update path |
| R6 | The first run shows old facts (U9 NRND, U10 evidence package) | Wanted; U9 decision is a precondition of S3; U10 is reported as an owner finding |
| R7 | Key collisions and resolution surprises | A2 precedence; fixtures; loader rejects duplicates and slug collisions |
| R8 | Generic-by-spec lets a shop pick an unusable part (S4) | SRC-011 limits it; ceramic derating note; no substitute without owner approval |
| R9 | PyYAML missing where the generator, the check or `fab.sh` runs | A4: proved in S2.0; hashed pin in `requirements-fab.txt`; exit 2 = NOT RUN |
| R10 | `ci_hw.sh` regeneration check is NOT RUN today | Out of scope; reported; S2 relies on the identity tests and says where they run |
| R11 | Rollback after data edits | S2 to S4 revert as a unit; after the first later record edit the old `sourcing.py` is stale, so rollback becomes a forward fix |
| R12 | Lifecycle facts invented by the migration | Default `unknown`; `active` only with a source that states it; never from stock |

Open questions for the owner: (1) the U9 decision before S3 (keep N4 and plan N4X, or switch); (2) stale limit: 90 days unless the owner changes it at S0b; (3) after S3 merges: go for S4? go for S5
(recommendation: skip or postpone S5)? (4) wording of the `CLAUDE.md` rule and the HW-008 pointer; (5) the U10 evidence file names the DBV package while the BOM part is the DCK package
(the datasheet may cover both; to verify; not part of this plan).

## 8. Rollout / rollback and traceability
Created: SRC-001 to SRC-009 (SRC-010 to SRC-012 at S4), TC-330 to TC-336, ADR-0037, RV-036, `sourcing/`, `scripts/avl.py`, `scripts/check_sourcing.py`, one process page.
Changed: path map, CI, `fab.sh`, `requirements-fab.txt`, `ref_closure.py`, `readme_facts.py`, `check_traceability.py`, `check_license_map.py`, CLAUDE.md, process README, HW-008 pointer.
Rollback: S0a, S1 revert cleanly; S2 and S3 revert together while no record has changed since S2 (restore the old `sourcing.py` and delete `sourcing/avl`); later it is a
forward fix (R11). CHANGELOG: one entry per user-visible increment (S1 move, S3 CI step and check, S5 moves).

## 9. Resolution of the review findings (summary; full table in RV-036)
Accepted and fixed in this draft: wrong regeneration step (now the identity tests; R10); undefined populated symbol (A3); resolution precedence and shadowing (A2, SRC-001, SRC-002, TC-330);
retired records live in the generator (active-only dictionaries, SRC-002); golden file unbuildable and immortal (row format, one-time, deleted at S3.0); missing dependencies
(A4: plain-Python validation, hashed pyyaml line, exit 2); YAML typing traps (quoted strings, fixtures); fail-open loader (contract in 4.1); invented lifecycle facts (R12); strict mode
turning CI red and blocking `fab-release` (reason-only step, `--order` only with a release tag, no `--strict`); staleness as a time bomb (warning; error only under `--order`); SC-06 false claim
of "errors 0" (now SC-08 warning with a matching rule and the U10 case named); self-approval and the decision grammar (SRC-008); requirement quality (split into nine atomic requirements with
rationale and acceptance; Parent includes HW-008); the unverifiable "shop shall not be asked" sentence (dropped); circular S0 (S0a/S0b); HW-008 edit approval (S0b); hash-controlled file trap
(not edited); `fab-release` path filter, license map, `ref_closure.py`, `readme_facts.py` (listed); the invented `sourcing_check.py` default (made real in S1); lossy slugs (collision check);
wording errors in A8, A10, R1 (corrected).
Accepted in part: over-engineering. The reviews recommended cutting generic records, alternates, declarations, shop records and the waiver move. The owner chose them on 2026-12-12, so they stay
in the plan, but as optional increments S4 and S5 after a green, merged core, each with its own owner go, and with nothing of them in the S2 data or the core check.
Rejected with reasons: SC-02 is a tautology (it reads the fields independently of the generator's resolver and is a stated second line of defence, 4.3); S5 is dropped (kept as optional, see above);
"add a stored-board footprint rule" (out of scope; the control is `pcb_sourcing.py` and `fab_check.py`; the tests of the board path run in S2); a CI check enforcing the path map (separate change).
