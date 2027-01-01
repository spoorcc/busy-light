# Compliance Matrix

- **Status:** Draft

Maps every applicable legal requirement or standard clause to a project requirement and evidence. No row may stay
uncovered at the release gate. Example row format:

| Legal / standard reference | Requirement (what must be met) | Project requirement ID | Verification (TC) | Evidence file | Status |
|----------------------------|--------------------------------|------------------------|-------------------|---------------|--------|
| CRA Annex I Part I (2)(a) | No known exploitable vulnerabilities at placing on market | SW-000 | TC-000 | `technical-file/05-cybersecurity/...` | Open |
| CRA Annex I Part II (1) | SBOM in machine-readable format | SW-000 | TC-000 | `technical-file/05-cybersecurity/sbom/` | Open |
| EMCD Annex I 1(a) | Emissions limited so radio/telecom equipment can operate as intended | HW-000 | TC-000 | test report | Open |
| RoHS Art. 4 | No restricted substances above limits | HW-000 | -- (supplier declarations) | `07-supplier-declarations/` | Open |

## Rows from the system design (author's first draft, 2026-11-03; none verified, no evidence exists yet)
Legal clause numbers marked *(verify)* are from memory and must be checked against the legal text. Requirements are Draft.

| Legal / standard reference | Requirement (what must be met) | Project requirement ID | Verification (TC) | Evidence file | Status |
|----------------------------|--------------------------------|------------------------|-------------------|---------------|--------|
| CRA Annex I Part I (2)(b) *(verify)* | Secure by default configuration, no default password | SYS-013, SYS-016, SYS-039 | TC-013 | -- | Open |
| CRA Annex I Part I (2)(c) *(verify)* | Security updates, automatic where applicable | SYS-029 | TC-029 | `docs/verification/reports/update-board.md` (development kit, published test key) | Open: real power cuts, a private release key, and an automatic update or a message about a new version |
| CRA Annex I Part I (2)(d) *(verify)* | Protection from unauthorised access (authentication, access control) | SYS-004, SYS-016, SYS-039 | TC-004, TC-016, TC-039 | -- | Open |
| CRA Annex I Part I (2)(e), (f) *(verify)* | Confidentiality and integrity of stored and transmitted data | SYS-034, SYS-035, SYS-013, SYS-043 | TC-034, TC-035, TC-043 | -- | Open (prototype flash not protected, RISK-013) |
| CRA Annex I Part I (2)(h)-(j) *(verify)* | Minimise attack surface, resilience, limit impact of an incident | SYS-005, SYS-012, SYS-027, SW-001, SW-002, SW-003 | TC-005, TC-012, TC-027, TC-101, TC-102, TC-103 | -- | Open |
| CRA Annex I Part II (1) *(verify)* | SBOM in machine-readable format | SYS-044 | TC-044 | `technical-file/05-cybersecurity/sbom/` | Open |
| CRA Annex I Part II (2)-(8) *(verify)* | Vulnerability handling, disclosure policy, contact, update distribution | SYS-045 | TC-045 | `technical-file/05-cybersecurity/` | Open |
| RED Art. 3(3)(d), (e), (f) / DA 2022/30 *(verify)* | Network protection, personal data and privacy, fraud protection | SYS-013, SYS-016, SYS-034, SYS-035 | TC-013, TC-034 | -- | Open |
| EN 18031-1 *(verify harmonisation)* | Internet-connected radio equipment: cyber essential requirements | SYS-004, SYS-013, SYS-016, SYS-029, SYS-034, SYS-035 | -- | gap analysis to write | Open |
| RED Art. 3(2) / EN 300 328 *(verify)* | Efficient use of the 2.4 GHz spectrum | SYS-038 | TC-038 (range only; radio test is separate) | module test report plus product test | Open |
| RED Art. 3(1)(a) / EN 62368-1, EN 62311 *(verify)* | Safety and RF exposure | SYS-020, SYS-028 | TC-020 | -- | Open |
| RED Art. 3(1)(b) / EN 301 489-1, -17 *(verify)* | EMC | none yet (HW requirement to write) | -- | test report | Open |
| EN 62471 | Photobiological safety of the LED ring | SYS-001, SYS-020 | TC-001, TC-020 | `technical-file/03-risk-and-safety/` | Open, assessment after spike 7.5 |
| RoHS Art. 4, REACH Art. 33, WEEE | Substances, SVHC information, marking | none yet | -- | `technical-file/07-supplier-declarations/` | Open |
| CRA Art. 13 / Annex II *(verify)* | User information incl. support period | SYS-024 (manual requirement missing) | -- | `technical-file/06-user-information-and-labelling/` | Open |

## Regulatory check of the P1 board changes (2026-11-18)
Check by the assistant (`regulatory-check`) of: the HW-017 damping link R22 (0 ohm 1206, new net `VBUS` for J1, TVS1 and U6,
in series before `VBUS_IC` and the current-limit switch U7); HW-010 trim T1 (one 27.7 k 0.1 % 0805 replaces 27.4 k + 301 ohm);
the planned one-sided assembly at JLCPCB Economic PCBA, 4 layers, HASL lead-free (plan 08; journals of 2026-11-17 and
2026-11-18). Engineering guidance, not legal advice. **Nothing is built or measured:** P1 is not placed or routed, no part is
bought, no bench test has run. P1 units are prototypes for the owner and are not placed on the market (`applicability.md`
consequence 1), so this is design-for-CE for the product that follows. The applicability inputs do not change, so
`applicability.md` is unchanged; the route stays RED, safety under Art. 3(1)(a) and EMC under Art. 3(1)(b) *(verify)*.

| Legal / standard reference | Requirement (what must be met) | Project requirement ID | Verification (TC) | Evidence file | Status |
|----------------------------|--------------------------------|------------------------|-------------------|---------------|--------|
| RED Art. 3(1)(a) / EN 62368-1 *(verify)* | Input path J1 - `VBUS` - R22 - `VBUS_IC` - U7 rated for the input current; a single fault before the limit (R22, C2, U5, supply-pin parts) is limited only by the external source (no fuse) | HW-003, HW-017 (both `Regulatory: none`, finding F1) | TC-203, TC-217 (board part) | Exists: per-net main-path rules in `pcb_rules.py` (0.6 mm, outer layers) with unit tests; netlist test `DampingLink`. Missing: R22 part and datasheet ([3] A, [10] mohm not shown); rating calculation of the new path in `hw/sim/`; split of `pcb_power_check.py` (F3); single-fault analysis of the segment before U7 | Open |
| RED Art. 3(1)(a) / EN 62368-1 *(verify)* | Hardware current limit keeps the HW-010 step windows after T1 (step 3 within 1366 to 1577 mA) | HW-010 | TC-210 | Exists: desk calculation `hw/kicad/sim/ilim_steps.py` and test `TrimT1` (step 3 1381.2 to 1566.7 mA; 1 V on ILIM assumed; temperature coefficient and ageing not modelled). Missing: bench; fault rows for an open or shorted ILIM resistor (F5); owner confirmation of T1 | Open (analysis only) **Superseded 2026-12-05 by HW-020 (one fixed limit, bracket [1.45] to [1.72] A) and TC-219; the step windows and TC-210 no longer apply (HW-010 is Superseded). No evidence for HW-020 exists; `ilim_steps.py` is kept as a desk check for the one limit.:** **Note 2026-12-25: the switch is the TPS25200 (ADR-0043), bracket [1.39] to [1.76] A. The desk check is `hw/sim/scripts/load_switch.py`; `ilim_steps.py` is removed. No measurement exists.** |
| RED Art. 3(1)(a) / EN 62368-1 *(verify)* | Parts inside their ratings at hot-plug; part and surface temperatures in the closed housing | HW-010 crit. 4, HW-013, HW-017, ADR-0021, RISK-046 | TC-210 step 4, TC-213, TC-217 (bench) | Exists: ngspice analysis of the supply pins, `docs/verification/reports/analysis-supply-pin-surge.md`. Missing: every measurement; TC-213 procedure. One side puts U1, U7 and U8 on the LED side (thermal coupling changes, not assessed). T1 moves the step 3 maximum by 0.1 mA (no thermal effect) | Open **Updated 2026-12-05:** HW-010 criterion 4 and TC-210 step 4 are replaced by HW-020 and TC-213 step 4 (cap-not-applied run at the HW-020 maximum); the parts that carry the gate go with plan 13. |
| RED Art. 3(1)(b) / EN 301 489-1, -17; ESD to EN 61000-4-2 *(verify)* | ESD and EMC of the USB-C input: TVS1 and the ESD array U16 (in the generator; U6 on the stored board until S5) at the connector, before the series element | none (EMC requirement missing, F2); HW-003 statement, HW-017 criterion | none for EMC; TC-217 checks the nets only | Exists: `DampingLink` test (TVS1 and U6 on `VBUS`). Missing: placement rules TVS1, U6, R22 to J1 (plan 08 step 5, not done; today a 9 mm group around U7); the P1 layout; any pre-compliance scan or ESD test. A ferrite at R22 (ADR-0021 option S3) changes the input filter and needs an EMC re-check. Plan 22 S2b (2026-12-09): the generator replaces U6, TVS3 and TVS4 by one array U16 (TPD4E05U06DQAR, ADR-0035 Accepted by the owner on 2026-12-09, D71); evidence is the datasheet only (`hw/evidence/parts/tpd4e05u06.yaml`, status unverified); no ESD test; the stored board keeps U6, TVS3 and TVS4 until S5 | Open |
| RoHS Art. 4, REACH Art. 33 / EN IEC 63000 *(verify)* | No restricted substance above the limits in parts, bare PCB (HASL lead-free) and solder (paste; hand-soldered J1); SVHC information | HW-008 | TC-208 (no declaration step, F6) | Exists: owner choice of HASL lead-free (answer 10). Missing: every declaration (`technical-file/07-supplier-declarations/` is empty); shop declaration for finish and paste (shop site not read); R22 and seven part types have no MPN or LCSC number; 27.7 k part (Yageo RT0805BRD0727K7L) not collected | Open |
| RED Art. 3(2) *(verify)* | Module antenna keep-out kept | HW-005 | TC-205, SYS-038 | **Changed on 2026-11-29 (stored board r58, ADR-0027):** the module sits at the board edge with its antenna end on the circle; the antenna strip (4.6 mm) is free of copper, parts and wire on every layer (rule area, strict DRC 0 findings, one tolerated `items_not_allowed` for U9 in the hook rule area, DEV-004). The vendor 15 mm keep-out lies mostly off the board, and the end LEDs D16 and D17 are 2.40 mm (courtyard) to 2.95 mm (body) from the strip, inside that area. Evidence: layout only (`docs/verification/reports/p1-board.md`); no range test, no radio measurement | Open: range test (SYS-038, RISK-011) decides; HW-005 text Approved 2026-11-29 with the range test as acceptance criterion |
| CRA Annex I; RED Art. 3(3)(d)-(f) *(verify)* | -- | -- | -- | Not touched: pin map, firmware, interfaces and data unchanged (plan 08 A5); the CI order-file release is build tooling, not product software | No change |

Findings (severity for the product; the P1 prototype has no conformity duty):
- **F1 Medium.** HW-017 has `Regulatory: none`, but it sets the rating of a series part in the input path before the
  current limit, and keeps TVS1 and U6 on the connector side. Proposed field: "RED Art. 3(1)(a) / EN 62368-1 *(verify)*;
  RED Art. 3(1)(b) / EN 301 489-1 *(verify)*". HW-003 (input rating, ESD parts) also has `none`; SYS-020 has `TBD`.
  Not edited: the owner decides.
- **F2 Medium.** No requirement covers RED Art. 3(1)(b) EMC and ESD (open since 2026-11-03).
- **F3 Medium.** `pcb_power_check.py` still has one `VBUS_IC` case from J1 to U7 pin 1. J1 is now on `VBUS`, so the
  input-path drop for HW-003 and TC-217 cannot be produced until the case is split (plan 08 step 3; not in `aa4438a`).
- **F4 Medium.** R22 has no part: the HW-017 [3] A and [10] mohm are not shown, and common 1206 jumpers may be about 2 A
  (general knowledge, not verified). R22 sits before the limit with no fuse. P1 mitigation: lab supply first (TC-217, O7).
- **F5 Low.** The TC-210 fault table has no row for an open or shorted ILIM resistor (before T1 too); T1 makes it one part.
- **F6 Medium.** HW-008 cites RoHS, but neither its criteria nor TC-208 collect declarations. J1 hand soldering needs
  lead-free solder; the Economic PCBA paste type is not read.
- **F7 Low.** The order checklist (plan 08 O0 to O8) does not name the prototype label of `applicability.md` consequence 1.
- **F8 Info.** P1 order files go to CI releases, not `hw/fabrication/<rev>/` (answer 17): for a product, the release tag and
  manifest hashes are the design record of the technical file.
- **F9 Info.** HASL on U1 (0.4 mm pitch, plan 08 R2) has no RISK entry yet. A bridge on U1 is a fault at the gate input of
  the limit; the TC-210 rows "IC output shorted high and low" cover it in part.

Checks behind this section: the T1 and `DampingLink` tests were re-run on 2026-11-18 in the `kicad/kicad:10.0` image (7 passed).
Not run: bench, SPICE of the new path, power check, any EMC, ESD, thermal or RoHS evidence.

## Regulatory check of the stored r58 board (2026-11-29)
Check by the assistant against the matrix lines above, after plan 08 S6a stored the round 58.5 mm board (ADR-0027). Engineering
guidance, not legal advice; the P1 board is a prototype for the owner and is not placed on the market (`applicability.md`
consequence 1). The full regulatory pass of section S is recorded in RV-020 and is not repeated here.
- **Exists (layout evidence only):** strict DRC without a FAIL line, 22 of 22 placement rules met, power-check drops (input path
  J1 to U7 14.7 mV of 100 mV), bottom paste layer empty, one-sided assembly, 134 assembled refs equal in BOM and CPL
  (`docs/verification/reports/p1-board.md`, `p1-routing-r58.md`). It supports the design-for-CE rows of RED Art. 3(1)(a) (input path)
  and RoHS/REACH (HASL lead-free, HW-008) only as layout inputs.
- **Changed against the section above:** the antenna row (RED Art. 3(2)): the end LEDs are inside the vendor keep-out area; the
  antenna strip is kept. The range test decides.
- **New for the 36-LED ring (not assessed):** photobiological safety of 36 LEDs behind a diffuser (EN 62471 / IEC 62471 *(verify)*)
  and the LED current basis (owner gate (d)); EMC of the long data links (D32 to D1, D16 to D33, input to D17); thermal of the 1.577 A ring
  bound. No requirement or test covers them yet except TC-205 and SYS-038 for the antenna.
- **Not run:** bench, EMC, ESD, thermal, antenna range, JLCPCB DFM, any declaration or label.

## Regulatory check of plan 08 revision 7: round 58.5 mm board, 36 LEDs, module at the edge (2026-11-28)
Inputs that change (`applicability.md`): light output (16 to 36 LEDs, 32 in two arcs and 4 under the centre button; the LED current budget stays, the per-channel current basis is unverified), antenna environment (module at the board edge, end LEDs 2.40 to 2.95 mm from the antenna strip, housing wall 1.90 mm from the module corners, DEV-004), housing size (53 to 65.5 mm). Not changed: radio, power source (USB-C 5 V, at most [500] mA), connectivity, data, battery, markets. The conformity route does not change. P1 stays a prototype for the owner (no conformity duty).
| Rule | Touched by | Requirement / TC | Evidence | Status |
|---|---|---|---|---|
| EN 62471 | 36 LEDs instead of 16, bright centre button under a translucent cap | SYS-001, SYS-020, HW-001 (SYS-001 and HW-001 Approved 2026-11-29) | None for 36 LEDs; the consequence 7 text "16 small LEDs" is superseded; per-LED current is lower than before at the same budget but the basis is unverified | Open |
| RED Art. 3(2) / Art. 3(1)(b) *(verify)* | Antenna at the edge with LEDs, a 21.6 mm data link crossing the J1 gap and copper near the strip | HW-005 (amendment draft), SYS-038, TC-205 | Computed distances (plan 08 section S, pure Python, not KiCad); vendor keep-out lies off the board except a sliver; DEV-004 (courtyard kept, 4 LED overlaps); no range test, no EMC measurement | Open |
| RED Art. 3(1)(a) / EN 62368-1 *(verify)* | Full-white current of 36 LEDs against a 500 mA source | SYS-020, HW-010 | Paper budget only; no figure is verified (5 mA per channel for a WS2812C-2020 against 12 mA in the stored WS2812B-2020 footprint description, which would be about 1.3 A for 36 LEDs); the limit is firmware | Open **Updated 2026-12-05:** the limiter of SW-011 is the only limit of the LED current (SYS-020, HW-010 Superseded); the S1 budget table is not yet approved and the bench values are open (TC-219). |
| RED Art. 3(1)(a) / EN 62368-1 *(verify)* | Thermal and flammability of a larger printed housing with 36 LEDs | RISK-005 | None | Open |
| CRA, RED Art. 3(3)(d)-(f), GDPR, RoHS, REACH, WEEE | Board layout only | -- | Not touched: firmware, interfaces and data unchanged | No change |

Findings (the P1 prototype has no conformity duty):
- **F10 Medium.** The limit of the LED current is by firmware only. With 36 LEDs a firmware fault at full white could draw more than the source allows if the per-channel current is 12 mA; ADR-0004's review says a firmware-only limit is not a safety measure. The hardware limit of the TPS2553 (HW-010) bounds the source, not the LED frame. Owner decision pending (plan 08 gate (d)). **Dated note, 2026-12-05 (plan 13 approved):** the owner's words were "Approve all, commit and push and prepare to clear" and, on regulatory outcome (c), "Proceed under outcome (c) (Recommended)" (`docs/journal/2026-12-05-owner-approval-plan-13.md`). The approval covers the acceptance text of plan 13 section 7 (answer 1): on a source that advertises 500 mA the only hardware limit is the fixed limit of U7, at most [1.72] A, and the owner waives the trigger of ADR-0004 item 4 and this finding. F10 is closed as a decision item, not as a risk: the residual hazard stays in RISK-003, RISK-057 and RISK-058. Conditions that stay: HIGH stays locked until TC-213; the owner returns to option F if R1 or R2 shows that a firmware cap is not enough. No EN 62368-1 or USB Type-C text was read, and this note is no evidence that the product meets any requirement.
- **F11 Medium.** HW-005 says "no LED inside the keep-out"; the round board cannot meet that (end LEDs 2.40 to 2.95 mm from the strip). The amendment text is drafted (Draft); the range test and a pre-compliance scan decide. RISK-011 stays open.
- **F12 Low.** `applicability.md` consequence 7 ("16 small LEDs") and consequence 12 ("about 53 mm housing, label space is tight") are out of date: noted there.
- **F13 Low.** EMC: two long data links (21.6 mm across the J1 gap and about 20 mm to the centre) and the 800 kHz data line near the antenna strip: no pre-compliance plan yet (F2 stays open).
- **F14 Info.** No technical-file evidence is produced by this change; the computed geometry lives in plan 08 section S and RV-020 and is not filed under `technical-file/`.

Checks behind this section: reading of `applicability.md`, this matrix, ADR-0004, ADR-0027 and plan 08 section S. Not run: any measurement, simulation of the new geometry, EMC, thermal or photobiological assessment.

## Regulatory check of plan 13 Draft 3: no hardware current gate (2026-12-04)
Guidance, not legal advice. No compliance claim is made. Plan 13 and the annex are Draft and not approved, so **no existing row above changes yet**; the rows to change on approval are listed in F22. This section is the record that condition 1 of the owner's answer 3.1 asks for (R1 to R6 of plan 13 section 7, run before Q10).

**Texts read in this check.** TI TPS2552/TPS2553 datasheet SLVS841G, "revised October 2026", 46 pages, copy downloaded 2026-12-04 (SHA-256 `b6a2d18c...6445e`, **not** equal to the `edd76d15...a3385` in `hw/evidence/parts/tps2553.yaml`; F18). The WS2812B-2020-V6 read of S0a (page 3). Repository texts: `applicability.md`, this matrix, plan 13 and annex, ADR-0004, ADR-0030 (Proposed), `analysis-5v-bulk-capacitance.md` (F7, F8: USB 2.0 7.2.4.1 and the Device Capacitance ECN, read in an earlier session; the package is not in the repository), `spike-7-5-power-budget-paper.md` (secondary sources only, its section 2.3 says so).
**Texts not read, and not in the repository:** EN 62368-1 (any edition), the USB Type-C Cable and Connector Specification (any release), USB Power Delivery, USB BC 1.2, CRA and RED legal text, EN 18031. `usb.org` and `lcsc.com` are refused by the session proxy, and EN 62368-1 is a paid standard.

| Question | Answer | Status |
|----------|--------|--------|
| R1 Is a firmware cap acceptable as the safeguard for overcurrent and heating (EN 62368-1)? | **Cannot be answered from a read text.** Outcome (c) of plan 13 section 7. Only an unverified expectation is available (F15) | Open, owner note needed |
| R2 What does a Type-C source expect when a sink draws more than advertised, and how long does it tolerate it? | **Cannot be answered from a read text.** Outcome (c). The Type-C text is not read. One timing in the plan may conflict with it (F16) | Open, owner note needed |
| R3 Thermal and connector rating at the U7 fault current of up to [1.72] A | Paper figures from read datasheets: U7 exceeds its recommended continuous-current row at the limit (F17). Connector and track rows not closed | Open, partly analysed |
| R4 CRA: the cap is a safety-relevant function in firmware | Gap named (F19); no new evidence | Open |
| R5 RED Art. 3(1)(a) and 3(3) with a firmware-only limiter and the Wi-Fi radio | No radio parameter changes; one EMC test-configuration point (F20) | Open |
| R6 Records | Matrix, technical file index, plan 13 and the risk list: what changes now and on approval (F21, F22) | Done for this step |

Does the change alter an applicability input (`applicability.md` section 1)? **No.** Radio, power source (USB-C 5 V, at most 500 mA advertised), connectivity, data, battery and markets are unchanged. The LED light output goes down at a default source, not up. `applicability.md` is not edited.

Findings (numbers continue the list above; the P1 prototype has no conformity duty):
- **F15 High.** R1 and outcome (c). Condition 3 of the owner's answer says the assistant never treats (c) as (a). Unverified expectation from memory, not from a read text *(verify)*: EN 62368-1 expects a safeguard against fire from abnormal operation and single faults, and treats a software-controlled safeguard as acceptable only when the software itself is assessed as part of the safeguard; a firmware cap with no independent bound may therefore need that assessment, or an independent limit (option F of ADR-0030). The part-level marks in the TPS2553 datasheet (UL file E169910, NEMKO IEC60950-1) belong to the part, not to this product, and cite a withdrawn standard. The owner decides under plan 13 section 7: a named competent person or laboratory answers R1, or the owner accepts without an answer in a dated note in their own words.
- **F16 High.** R2 and outcome (c). **Timing conflict to check** *(verify)*: from memory the Type-C specification gives a sink about 60 ms (`tSinkAdj`) to reduce its draw after the source lowers its advertised current. Plan 13 reacts "within [100] ms of the edge at the pin" (owner's A-5) and the TUSB321 adds a debounce of 133 ms typical before the edge appears (`cc-ic-datasheet-evidence.md` items 8 and 9). If the 60 ms figure is right, the design cannot meet it by construction on a lowered advertisement, and the owner's 100 ms and "+20 %" need a second look. Read the Type-C text before approval. Not read: how long a 500 mA source tolerates 1.5 to 1.72 A, and what it does (fold-back, shutdown, droop). **Update 2027-01-01:** the text is read (USB Type-C Release 2.5, page 247): `tSinkAdj` is at most 60 ms (`hw/evidence/parts/usb-type-c.yaml`). Our limits are longer. The cases and the options are in `docs/verification/reports/esp32-c6-facts.md`, section 3. The owner keeps the design as a deviation (D148, DEV-016).
- **F17 High.** R3, U7. TPS2553 datasheet, read: recommended continuous output current 1.5 A at TJ up to 105 degC and 1.2 A at TJ up to 125 degC (section 6.3); RthJA 182.6 degC/W for the DBV package on the JEDEC board (section 6.4, this board's value is not known); rDS(on) 85 mohm typical at 25 degC and 135 mohm at 125 degC (section 6.5). At the HW-020 maximum of 1.72 A with a resistive load: P = 0.25 W (85 mohm) to 0.40 W (135 mohm), a rise of 46 to 73 K on the JEDEC value, so TJ is about 81 to 108 degC at 35 degC ambient. The worst case is above the 105 degC row. At the 1.5 A advertisement the same arithmetic gives 70 to 90 degC. So at the limit U7 runs outside its recommended operating row in the worst case, and HW-020 must say so or bound the time (its [1] h and [10] min criteria and TC-219 measure it). With a hard short behind U7 the switch is in current limit with about 5 V across it (about 8.6 W at 1.72 A); the datasheet says it turns off at 135 degC junction and cycles (section 8.3.1), so a short is bounded by thermal cycling, not by a steady current. Paper only; no bench run. Connector: the GCT drawing gives 5.00 A for the VBUS contacts together (evidence status unverified), against 1.72 A. Track width at 1.72 A is plan 14's table (not signed).
- **F17 dated note (2026-12-05).** The S1 report (`docs/verification/reports/power-budget-no-gate.md`) reruns the arithmetic with a rising rDS(on) and a script (`u7_thermal.py`): at 1.72 A and 35 degC the junction is 103.2 degC; at the limit maximum of 1687 mA it is within 10 K of the 135 degC shutdown from about 55 degC ambient (about 52 degC at 1.72 A), and above it at 70 degC; at the firmware maximum of 1.35 A the rule holds up to about 80 degC. R_thJA (182.6 K/W) and the shutdown value are still read from the copy of F18 and are unverified. Open question (3) is answered: the owner accepts these paper figures until TC-219 for the fault case and does not choose option F (`docs/journal/2026-12-05-owner-approval-s1.md`). This is not a compliance statement; the connector row of R3 (5.0 A rating, 2.9 times at 1.72 A, evidence unverified) and the track width (the owner wants the VBUS and VBUS_IC tracks widened in the plan 11 or 14 redraft) are still open.
- **F18 Medium.** TPS2553 evidence file. The downloaded copy has the same document number, revision text and 46 pages as `tps2553.yaml`, and `check_part_evidence.py` reports no quote error for the file, but the SHA-256 differs (the PDF was produced 2026-11-20, after the recorded retrieval of 2026-11-05). The bytes are not the file that was extracted from, and TI gives no change note for it. The evidence file is **not** changed here; the owner or the next evidence update decides whether to re-hash. Read in this copy: reverse-voltage comparator trips at VOUT minus VIN of 95 to 190 mV (135 typical) and turns the switch off after 3 to 7 ms; reverse current in that window is (VOUT minus VIN) over rDS(on); IREV at most 1 uA for VOUT of 6.5 V with VIN at 0 V. **The datasheet says nothing about an open ILIM pin and nothing about ILIM shorted to GND.** It gives the recommended range 15 to 232 kohm for a 1 % resistor (for loop stability), and ILIM tied to IN as 75 mA typical (50 to 100). So the failure of R_ILIM1 open or shorted is not covered by the datasheet; HW-020 must treat both as untested and TC-219 must show them on the bench.
- **F17 and F18 dated note (2026-12-25, plan 34, ADR-0043).** U7 is now the TPS25200. The two findings about the TPS2553 stay as a record. `hw/sim/scripts/u7_thermal.py` with 66.5 K/W (JEDEC board, SLVSCJ0F section 5.4) gives a junction of 50.4 degC at 1.718 A and 35 degC, and 87.8 degC at 70 degC. The limit for this calculation is 125 degC. This is a calculation; the resistance of this board is not measured (TC-219).
- **F19 Medium.** R4, CRA. With no hardware bound, the image is the only limiter: a compromised image, or a failed update, can overdraw a default source up to the U7 limit. This ties RISK-057 to the secure boot and flash encryption decision (ADR-0007 item 7, `applicability.md` consequence 5): those must be in place before any unit leaves the owner's control, and the lock on HIGH (HIGH_LOCKED until TC-213) does not protect against a signed-image bypass. CRA dates *(verify)*: from memory the reporting duties apply from 11 September 2026 and the main duties from 11 December 2027; prototypes are not placed on the market, so neither applies to the 10 units. No new evidence.
- **F20 Low.** R5, RED. The limiter changes no radio parameter (Wi-Fi module, antenna and keep-out are untouched). One point for the EMC plan: the worst-case LED pattern for EN 301 489 and EN 55032 tests is only reachable at HIGH, which stays locked until TC-213, so the test configuration must say which level was tested. Plan 07's Wi-Fi transmit-duty lever, if used to keep the budget, must be checked against the radio test configuration. No new evidence.
- **F21 Info.** The `technical-file/03-risk-and-safety/` folder still holds only `.gitkeep`. This check produces **no technical-file evidence**: it is a guidance record with open questions. `INDEX.md` gets a change note and every row stays `Open`.
- **F22 Info, rows to change on approval of plan 13 (not now):** the HW-010 rows near lines 47 to 49 of this file (step windows, TC-210) become HW-020 and TC-219; the F10 row and finding text ("firmware only; owner decision pending") get the owner's waiver wording and the outcome of R1 and R2; the "Full-white current of 36 LEDs" row names the limiter and SW-011; the EN 62471 row stays. **Dated note, 2026-12-05:** plan 13 is approved (`docs/journal/2026-12-05-owner-approval-plan-13.md`). The three rows below carry a dated line; the rows that name step windows and TC-210 are superseded by HW-020 and TC-219, and no evidence for them exists yet.

Open compliance questions for the owner: (1) R1 and R2: a named competent person or laboratory answers them, or you accept without an answer in a dated note in your own words (plan 13 section 7, outcome (c)); (2) is the Type-C `tSinkAdj` figure of about 60 ms right, and if so, do you keep 100 ms for A-5 (the assistant needs the text, or you can name a source for it); (3) HW-020 and the U7 limit above the 1.5 A recommended row of the TPS2553: accept the paper figures of F17 until TC-219, or ask for option F; (4) re-hash the TPS2553 evidence file (F18) or keep the old hash with a note.

Checks behind this section: TPS2553 datasheet text extraction and `check_part_evidence.py` with that one PDF in a scratch folder (no quote error for `tps2553.yaml`; the SHA-256 error is F18; the errors for the other part files are the missing PDFs); arithmetic of F17 in a one-off script (RthJA, rDS(on) and current as stated, no board data). Not run: any read of EN 62368-1, the Type-C or PD text, the stock of a 16.2 kohm 0.1 % AT or MCT part (`lcsc.com` is refused by the session proxy), any measurement, thermal simulation, EMC or photobiological assessment, or any CRA or RED legal text.

## Regulatory check of plan 11 Draft 5: board revision 8 (2026-12-05; assistant; drafts only, nothing built or measured)
Inputs that change (`applicability.md`): none. Radio (ESP32-C3 module), power source (USB-C 5 V), connectivity, data, battery, markets and light output are unchanged; the LED count stays 36. The 3.3 V regulator (U8), its output capacitor C6 and a new 100 nF capacitor C55 move next to the module's 3V3 pin, and 3.3 V copper is kept at least [3] mm from the antenna strip. The conformity route does not change.

| Rule | Touched by | Requirement / TC | Evidence | Status |
|---|---|---|---|---|
| RED Art. 3(2), Art. 3(1)(b) / EN 300 328, EN 301 489-17 *(verify)* | Regulator and 3.3 V copper next to the module and antenna strip (C2); more switching-free but closer supply copper; a `strip` copper check of [3] mm | HW-018 (Draft), HW-005, TC-205, SYS-038 | A layout check only (planned `copper_checks`); the bracketed limits are judgement values, no vendor figure was read; no range test, no conducted or radiated emission measurement | Open |
| RED Art. 3(1)(b) / EN 301 489-1; ESD EN 61000-4-2 *(verify)* | ESD part U6 moves to within [4] mm of the VBUS pad of J1 (C4) | HW-018 (Draft), HW-003; F2 stays open | A placement rule only; no ESD test | Open (improves layout; F2 unchanged) |
| EN 62368-1 *(verify)* | Kelvin split of the input shunt R22 (C5); a second via at the U7 output (C7); R28 as a second pull-up (C1) | HW-017 (amendment Draft), HW-018, HW-021 (4), TC-217, TC-219 | None; the via count is a design-rule count, not a current-capacity proof; R28 is a test condition only | Open |
| RoHS Art. 4, REACH Art. 33 *(verify)* | New parts: R28, C55, C56, C59 (passive 0402), B3U-1000P switch (replaces TL3342), five test pads | HW-008 | No supplier declaration for the new parts or the switch (rows of `07-supplier-declarations/` stay open) | Open |
| Labelling, stackup (ADR-0028) | Stackup statement and order condition; test points on the bottom | HW-008, ADR-0028 (Proposed) | None; the stackup identifier is not read yet | Open |
| CRA, GDPR, WEEE, EN 62471 | Board layout only | -- | Not touched: firmware, interfaces, data and light output unchanged | No change |

Findings (the P1 prototype has no conformity duty):
- **F23 Medium.** HW-018 moves a regulator and 3.3 V copper close to the antenna module. The limits ([8], [6], [4] and [3] mm) are judgement values with no vendor source; the range test of SYS-038 and a pre-compliance scan decide, not the layout check. RISK-011 stays open.
- **F24 Low.** The new test points are on the bottom and need the housing to leave probe access (plan 05); a pad is also a small antenna-side stub only if routed near the strip, which the `strip` check covers for 3.3 V copper alone.
- **F25 Low.** No supplier RoHS or REACH declarations exist for R28, C55, C56, C59 or the B3U-1000P; they are added with the others at order time.
- **F26 Info.** Plan 11 changes nothing in the Declaration of Conformity inputs; evidence produced by this check: this section only. No technical-file document is filed under `technical-file/` for revision 8.

Checks behind this section: reading of plan 11 sections 5 and 6, HW-018 (Draft), ADR-0028 (Proposed), `applicability.md` and this matrix. Not run: any measurement, simulation, EMC, ESD, thermal or standards text. Legal references are marked *(verify)*. The product is not stated to be compliant.

Open compliance questions for the owner: (1) do you want a pre-compliance scan of the revision 8 board next to the antenna before the range test; (2) does the housing leave probe access to the bottom test points (plan 05)?

## Update for the stored revision 8 board (2026-12-06; assistant; evidence listing, no compliance claim)
- **Evidence now on file:** the revision 8 board is stored (`hw/kicad/board/`, commit `233e9ff`). Layout evidence only: 21 of 21 placement rules, copper checks 2 of 2 (antenna strip 3.8 mm against 3.0 mm), strict DRC with the tolerated findings of DEV-004, fab check PASS (`docs/verification/reports/p1-placement-r58-rev8.md`, `p1-routing-r58-rev8.md`). This supports the design-for-CE rows (RED Art. 3(2) antenna keep-out, Art. 3(1)(a) input path) as layout evidence; the range test (SYS-038), pre-compliance scan, EMC, ESD and surge tests are **not run**.
- **F23 to F26 (above) stay open.** F23: the proximity limits are judgement values (U8 to the module 6.66 mm against 8.0, C55 2.28 against 4.0). F25: no supplier RoHS or REACH declarations for R28, C55, C56, C59 or the B3U-1000P (C231329).
- **F27 Low.** The live sourcing check of 2026-12-06 (`sourcing-check-2026-12-06.md`) found U5 (C19653) with stock 0; the supply-chain risk is recorded there for the owner. No substitution was made, so no RoHS or REACH input changed.

## Regulatory check of plan 20, one board and version-free names (2026-12-07; assistant; guidance, not legal advice)
Inputs that change (`applicability.md`): none. No radio, power, connectivity, data, battery, light-output or market input changes. The board files, the firmware and the requirements do not change.

Findings:
- **F28 Info.** Change control and traceability (technical file row 08): the layout-check report names the board by path, SHA-256 and `git describe` instead of a profile name (plan 20 section 4.4). This identifies the evidence more exactly; it produces no technical-file document.
- **F29 Info.** Production control: the profile guard goes; the fab flow keeps refusing a board of another outline through the existing radius check of `scripts/panel_tabs.py` (29.25 ± 0.5 mm), which plan 20 ties to the board geometry by a test (owner question Q3). Not built yet.
- **F30 Info.** Dated sections of this matrix and of `technical-file/INDEX.md` keep their words ("P1 prototype" is the stage that carries "no conformity duty"); plan 20 does not lint or edit `docs/regulatory/`.

Checks behind this section: reading of plan 20 Draft 2 and `applicability.md`. Not run: any measurement or standards text. No new evidence; no compliance claim.

## Regulatory check of plan 21, board identity stamped at fab time (2026-12-08; assistant; guidance, not legal advice)
Inputs that change (`applicability.md`): none. No radio, power, connectivity, data, battery, light-output or market input changes. The board copper, the firmware and the housing do not change; the bottom silkscreen text and the title blocks do.

| Legal / standard reference | Requirement (what must be met) | Project requirement ID | Verification (TC) | Evidence file | Status |
|----------------------------|--------------------------------|------------------------|-------------------|---------------|--------|
| RED Art. 10(6), EMCD Art. 7(5) type/batch/serial identification; RED Annex V / internal production control traceability *(verify)* | The bare board names the release of the design files it was made from (supports traceability; the product label of applicability row 12 is separate and still open) | HW-024 | TC-220, TC-221 | `docs/verification/reports/plan-21-identity.md` (S3: tests, release rehearsal); `technical-file/08-production-and-quality/board-traceability.md`; TC-220 not run (no board) | Open |

Findings:
- **F31 Info.** Change control and traceability (technical file row 08): every order package will record the commit, the board revision text, the stamped board and its SHA-256, and why it is not orderable when it is not. This is production-control evidence once built (plan 21 S3); no document exists yet.
- **F32 Info.** The board text is not the product marking. Type, batch or serial identification and the manufacturer's name and address belong on the product or its label (applicability row 12, open question 6, deferred by the owner); HW-024 does not meet them and does not claim to.
- **F33 Low.** Prototype units built from a non-release package carry a commit text (`<7 hex>` or `<7 hex>-dirty`) and are marked not for order; if such a board is ever built, its traceability rests on the package manifest, not on a tag.
- **CRA:** no change (no firmware, interface or update path changes). **EMC/safety:** silkscreen only; plan 21 requires the strict DRC of the stamped copy to equal the stored board's, so no copper or clearance change reaches an ordered board unnoticed.

Checks behind this section: reading of plan 21 (Approved), HW-024, ADR-0034, `applicability.md` consequences 1 and 12 and open question 6. Not run: any measurement or standards text. No new evidence; no compliance claim.

## Regulatory check of plan 30: flow-based programming of the light (2026-12-19)
Check by the assistant (`regulatory-check`) of `docs/plans/30-flow-programming.md` (Draft, not approved): user-programmable light effects and import of shared flows. Engineering guidance, not legal advice. **Nothing is built or measured.** No technical-file evidence exists for this change except the guidance record `technical-file/03-risk-and-safety/flow-flash-safety-basis.md`.

| Legal / standard reference | Requirement (what must be met) | Project requirement ID | Verification (TC) | Evidence file | Status |
|----------------------------|--------------------------------|------------------------|-------------------|---------------|--------|
| GPSR (EU) 2023/988 *(verify)* | Risk assessment of foreseeable hazards, including flashing light that can trigger photosensitive seizures | SYS-057 | T6 (plan 30) | `technical-file/03-risk-and-safety/flow-flash-safety-basis.md` | Partly open: BT.1702-3 and WCAG 2.2 read, limits set (`docs/verification/reports/analysis-flash-limit.md`); no text for a status light found; nothing measured |
| Flash and flicker guidance (WCAG 2.2 criterion 2.3.1, ITU-R BT.1702-3; lighting flicker reports *(verify)*) | Limit flashes per second, luminance change and red flash | SYS-057 | T6 | same file | Open: applicability to a status light not established |
| CRA Annex I Part I (2)(h)-(j) *(verify)* | Minimise attack surface; resilience. A flow file is a new untrusted input; a flow makes the device an HTTP client | SW-012, SW-013, SYS-060, SW-014, SW-018, SW-020 (drafts) | T1, T2, T10, T17 | -- | Open |
| CRA Annex I Part I (2)(d) *(verify)* | Access control: flow import, enable and delete need login and CSRF protection | SW-018 | T17 | -- | Open |
| CRA Annex I Part I (2)(e), (f) *(verify)* | Confidentiality of stored credentials; credentials never leave to another host and are not exported | SYS-059, SW-014, SYS-041 (amendment) | T10, T11, T19 | -- | Open |
| RED Art. 3(3)(d), (e) / EN 18031-1 *(verify)* | Network protection and privacy: the device contacts hosts named in a flow; flows may carry author text | SW-014, SW-022 | T10 | gap analysis to write | Open |
| GDPR *(verify)* | Personal data: `author` and `licence` in shared flows; flow names in logs | SYS-059, SW-016 | T11 | -- | Open: owner decision Q-F |
| CRA Annex I Part II (1) *(verify)* | SBOM: the flow parser is own code; any JSON library chosen in the spike is added | SYS-044 | TC-044 | `technical-file/05-cybersecurity/sbom/` | Open |
| CRA Annex I Part II (2)-(8) *(verify)* | Vulnerability handling now covers a new input parser and shared flows | SYS-045 | TC-045 | `technical-file/05-cybersecurity/vulnerability-handling.md` | Open |

Findings:
- **F34 High.** Photosensitivity has no home in the matrix or the risk register today. Which rule applies to a light indicator is not established. Owner decision of 2026-12-19: the plan's working basis (flashes counted on the final frame, 3 per second, 10 % luminance, 5 % red) is adopted as the design basis, with the numbers bracketed until the analysis is done. Owner decision of 2026-12-24: the numbers are now 6 changes per second, a ratio of 9/8 and a floor of 0.1 %, for red too.
- **F35 High.** Flow import is a new attack surface of the CRA type (parser, credentials, outbound requests to user-named hosts). The plan answers it with design rules; none is tested yet.
- **F36 Medium.** The user manual and `safety.md` need a warning about flashing light and about importing flows from unknown sources, once the analysis says what to write.
- **F37 Info.** `applicability.md` inputs: light output behaviour (now user-programmable) and data (flows, credentials slots) change. Radio, power source, markets: no change. The conformity route does not change on this evidence *(verify)*. Row 7 of the applicability table (EN 62471) still stands and is still not measured.
- **Open questions for the owner:** Q-F (author and licence in shared flows, personal data); whether a flashing-light warning is wanted on the product label or only in the manual.

Checks behind this section: reading of plan 30, `applicability.md`, this matrix and the technical-file index. Not run: any read of the standards named above, any measurement of luminance, any photobiological or flicker assessment, any CRA or GPSR legal text. No compliance claim is made.

## Regulatory check of the stored board of plan 34 (2026-12-25; assistant; guidance, not legal advice)
Inputs that change (`applicability.md`): none. Radio, supply source, connectivity, data, battery and market stay the same. The input circuit
and the routing of the board change (ADR-0043, HW-020, HW-021). **The board is not ordered and not built. Nothing is measured.**

| Legal / standard reference | Requirement (what must be met) | Project requirement ID | Verification (TC) | Evidence file | Status |
|----------------------------|--------------------------------|------------------------|-------------------|---------------|--------|
| RED Art. 3(1)(a), EN 62368-1 *(verify)* | A fault or an overvoltage at the input causes no hazard | HW-010, HW-017, HW-020, HW-021 | TC-210, TC-217, TC-219 | `docs/decisions/ADR-0043-load-switch-with-overvoltage-protection.md`; `hw/sim/scripts/board_supply_options.py` (calculation) | Open: calculation only; standard not read |
| RED Art. 3(1)(b), EN 301 489-1/-17 *(verify)* | Emission and immunity, with ESD at the connector and the button | None (F2 stays open) | None | `docs/reviews/RV-047-board-plan-34-independent-review.md`; quality gate report in `hw/kicad/board/README.md` (layout rules) | Open: no requirement, no test, no pre-compliance plan |
| RED Art. 3(2), EN 300 328 *(verify)* | Radio use of the finished product | SYS-038 | Range test | None | Open: the antenna area kept its rule; nothing is measured |
| RoHS 2011/65/EU, EN IEC 63000 *(verify)* | Material data of each part, the bare board and the solder | HW-008, HW-029 | TC-377 (list only) | `technical-file/07-supplier-declarations/parts-status.md` | Open: no declaration on file |
| RED Annex V, internal production control *(verify)* | The design data of a unit can be found | HW-024 | TC-220, TC-221 | `technical-file/08-production-and-quality/board-traceability.md` | Open: no release tag for this board |

Findings:
- **F38 Info.** The new load switch permits 20 V at its input and limits its output. By calculation the parts behind it stay below their maximum at a plug-in from zero. This helps RISK-046. A loose plug has no such limit, so TC-217 stays necessary.
- **F39 Medium.** The switch limits +5V to 5.25 to 5.55 V, and the LED maximum is 5.3 V (RISK-056). The owner accepted this for the first board. A product for sale needs a new decision.
- **F40 Medium.** The new routing has more ground vias at the board edge and a ground frame. The project's own layout rules pass, with the waiver DEV-012. These rules are design practice. They do not show that an EMC limit is met.
- **F41 Closed 2026-12-25.** The owner chose ENIG (D107). Earlier text in this file about HASL lead-free is history. The declaration of the shop for the bare board and its finish is still open (row 07). JLCPCB describes HASL with lead as not RoHS compliant ([finish page](https://jlcpcb.com/help/article/jlcpcb-surface-finish), read 2026-12-25). ENIG also answers F9, the flatness for the 0.4 mm pads of U1.
- **F42 Medium.** Public pages show a RoHS mark for most parts, but not for all. The gaps are in `parts-status.md`. A mark on a shop page is not a declaration of the maker.
- **F45 Info.** Two capacitors changed on 2026-12-25 (D108, D109). LCSC shows no RoHS mark for the FH part of C34; `parts-status.md` lists it as a gap. No conductor, insulation or clearance changed.
- **F43 Info.** The shop can now fit J1 (HW-008, amended). This changes F6: the hand soldering in the project's own hands can go away, and the solder of the shop then needs the declaration.
- **F44 Info.** Technical file: rows 01, 04 and 07 have a first draft. The standards list says "none applied", because no text was read.

Checks behind this section: reading of plan 34, ADR-0043, RV-047, the board README, `applicability.md` and this matrix, and the shop and maker pages named above. Not run: any measurement, any standards or legal text, a check of the harmonised status, a thermal or EMC analysis. No compliance claim is made.

## Regulatory check of the housing and the accessories of plan 37 (2026-12-25; assistant; guidance, not legal advice)
Inputs that change (`applicability.md`): the product can now hang on a wall or stand on a monitor, with three accessories. Radio, supply,
data, battery, light output and market stay the same. **Nothing is printed. Nothing is measured.**

| Legal / standard reference | Requirement (what must be met) | Project requirement ID | Verification (TC) | Evidence file | Status |
|----------------------------|--------------------------------|------------------------|-------------------|---------------|--------|
| GPSR (EU) 2023/988, RED Art. 3(1)(a), EN 62368-1 *(verify)* | The light does not fall or tip in normal use and in foreseeable misuse | MECH-008, MECH-017, MECH-018, MECH-019 | TC-308, TC-384 to TC-386 | `docs/verification/reports/mech-usb-and-accessories.md` (model and calculation) | Open: no print test; standards not read |
| RED Art. 3(1)(a), EN 62368-1 *(verify)* | A pull or a push on the cable causes no hazard at the connector | MECH-004, MECH-016 | TC-304, TC-383 | the same report | Open: no print test |
| RED Art. 3(1)(a), EN 62368-1 *(verify)* | Temperature and flammability of the closed housing, also with an accessory on the back | MECH-005, HW-013 | TC-213, TC-305, with an accessory | None | Open: nothing is measured; the material of units for sale is not chosen |
| RED Art. 3(2), EN 300 328 *(verify)* | Radio use of the finished product with each accessory | MECH-003, SYS-038 | TC-303, with an accessory | the same report (distance of the screws only) | Open: nothing is measured |
| RoHS 2011/65/EU, REACH *(verify)* | Material data of the filaments, PETG and TPU | MECH-005 | None | None | Open: no filament is chosen and no declaration is on file |
| GPSR, RED Annex V, labelling *(verify)* | The marks stay visible, and an accessory for sale has its own marks | MECH-006 | TC-306 | the same report (the centre stays free) | Open: no label drawing |

Findings:
- **F46 Medium.** The desk stand tips when a person pushes the button at an angle, or when the print is light. The guide says so (RISK-069). For units for sale, the instructions must also give the print fill, or the parts must be made in another way.
- **F47 Medium.** The accessories have small parts, for example the clip ring. If the light is sold to homes, a small child can swallow one. The owner must confirm the intended use. A warning in the manual is a candidate.
- **F48 Low.** In two of the three lock positions of the screw ring, a metal screw is in the antenna box. That can decrease the range. The arrow and the guide show the good position.
- **F49 Info.** The largest dimension stays 65.5 mm, and the label area stays 21 mm across. An accessory has a hole of 28 mm, so the label can be read. A wall behind the screw ring hides it until the light is taken off.
- **F50 Info.** A stronger grip on the plug helps the connector, but no standard for the forces was read. The values of MECH-016 are choices of the project.

Checks behind this section: reading of plan 37, its report, `applicability.md` and this matrix. Not run: any measurement, any standards or legal text. No compliance claim is made.

## Regulatory check of the push receiver of plan 36 (2026-12-25; assistant; guidance, not legal advice)
Inputs that change (`applicability.md`): **connectivity**. The firmware can now accept connections from the network, and it stores a private
key and a token. This runs only in the PC simulation. The image for the device has no network code. Radio, supply, battery, light
output and market stay the same. Row 3 of `applicability.md` already assumes an internet-connected product, so the conformity route does not change on this evidence *(verify)*.

| Legal / standard reference | Requirement (what must be met) | Project requirement ID | Verification (TC) | Evidence file | Status |
|----------------------------|--------------------------------|------------------------|-------------------|---------------|--------|
| CRA Annex I Part I (2)(b), (d), EN 18031-1 *(verify)* | No common default password; only a sender with a secret can change the light | SYS-004, SW-027 | TC-004, TC-382 | `docs/verification/reports/sw-push-unit-and-simulation-tests.md` | Partly: host and simulation. The user cannot replace the token yet |
| CRA Annex I Part I (2)(e), (f), RED Art. 3(3)(d) *(verify)* | Protected transfer and storage of secrets | SYS-034, SW-027 | TC-034, TC-382 | the same report | Partly: TLS 1.2 on the PC. The flash is not encrypted (RISK-013) |
| CRA Annex I Part I (2)(h) to (j) *(verify)* | The device keeps its function when somebody sends wrong or many messages | SYS-005, SW-002, SW-026 | TC-005, TC-102, TC-381 | the same report | Partly: host and simulation. Nothing is measured on a board |
| CRA Annex I Part II (1) *(verify)* | A list of the software components, with the TLS library | SYS-044 | TC-044 | None | Open: no list exists |
| CRA Annex II, instructions for the user *(verify)* | The user knows how to check the fingerprint and how to keep the token safe | SYS-034 | TC-034 | `docs/site/how-to/connect-jenkins.md`, `docs/contributing/simulation.md` (developers) | Open: the manual for the device waits for the web interface |

Findings:
- **F51 Medium.** The product now uses Mbed TLS and TF-PSA-Crypto of Zephyr v4.5.0. They must be in the list of components, and somebody must follow their security messages for the support period of 5 years.
- **F52 Medium.** A few clients that stop can delay a message by 10 s, and more clients can delay it longer. The owner accepted this for the first version. For units for sale, EN 18031-1 can ask for more *(verify)*. After 5 minutes the light shows that the state is old, so the user is not misled for a longer time.
- **F57 Medium, corrected.** A client without a token could hold the receiver for ever (RV-050 finding 1). This is a weak point of the libraries in use, and our code now limits it: follow it in each update of Zephyr.
- **F53 Medium.** A person with the device in hand can read the private key and the token from the flash. This is row 5 of `applicability.md` and waits for secure boot and flash encryption (ADR-0007).
- **F54 Info.** The image for the device makes no key, because good random numbers are not proven there. Nobody can turn this on by accident: it needs a build option.
- **F55 Info.** The keys of the simulation protect nothing, because its random numbers repeat. The page and the developer guide are for a PC only, and the port is open only for that PC.
- **F56 Info.** The certificate is valid to 2049 and has no name of a person. The log has the fingerprint, but not the token or the message.

Checks behind this section: reading of plan 36, ADR-0008, ADR-0044, `applicability.md` and this matrix, and the runs in the report. Not run: any legal or standards text, a gap analysis against EN 18031-1, a scan for known weak points of the libraries, a penetration test. No compliance claim is made.

## Regulatory check of the poll of plan 38 (2026-12-26; assistant; guidance, not legal advice)
Inputs that change (`applicability.md`): **connectivity**. The firmware can now connect to a server that the user chooses, and it stores a login
for that server. This runs only in the PC simulation. The image for the device has no network code. Radio, supply, battery, light
output and market stay the same. Row 3 of `applicability.md` already assumes an internet-connected product, so the conformity route does not change on this evidence *(verify)*.

| Legal / standard reference | Requirement (what must be met) | Project requirement ID | Verification (TC) | Evidence file | Status |
|----------------------------|--------------------------------|------------------------|-------------------|---------------|--------|
| CRA Annex I Part I (2)(e), RED Art. 3(3)(d), (e) *(verify)* | The login goes only to the server of the user, protected | SYS-007, SYS-030, SYS-031, SW-014 | TC-007, TC-030, TC-031, TC-358 | `docs/verification/reports/sw-poll-unit-and-simulation-tests.md` | Partly: TLS 1.2 on the PC, no HTTP. Nothing ran on a board |
| CRA Annex I Part I (2)(e), (m) *(verify)* | Stored secrets are protected, and the user can remove them | SW-029 | TC-388 | the same report | Partly: removal is tested in the simulation. The flash is not encrypted (RISK-013) |
| CRA Annex I Part I (2)(h) to (j) *(verify)* | A wrong or slow server does not stop the device, and the device does no harm to other systems | SYS-006, SYS-010, SW-028 | TC-006, TC-010, TC-387 | the same report | Partly: host and simulation |
| CRA Annex I Part II (1) *(verify)* | A list of the software components | SYS-044 | TC-044 | None | Open: no list exists |
| CRA Annex II, instructions for the user *(verify)* | The user knows how to limit the rights of the login and how to withdraw it | SYS-007 | TC-007 | `docs/site/how-to/connect-jenkins.md` | Partly: a draft guide. No person has tested it |

Findings:
- **F58 Medium.** The user name of a Jenkins account can be personal data, and it goes to a server that the user or the employer chose. The address of the time server gets the network address of the user. For units for sale, the manual must say which data goes where. Whether the GDPR gives the maker duties is a question for a specialist *(verify)*.
- **F59 Medium.** A person with the device in hand can read the login from the flash, also an old one: after a change, and after a removal until the next start. Same cause as F53. The guide recommends a user that can only read, and tells the user to withdraw the token.
- **F60 Medium.** The default time server in the simulation is `pool.ntp.org`. The pool asks makers of products for an own name *(verify)*. A product must have one, or no default.
- **F61 Medium, corrected.** Zephyr builds the TLS library without locks, so connections at the same time could break its memory (RV-052 finding 1). The firmware now turns them on. Follow this in each update of Zephyr. It is not tested on a board.
- **F62 Info.** The time has no protection (SNTP). A person on the network can make an expired certificate valid. Plan 38 section 4.4 records this as a known limit of SYS-031, and the report says it.

Checks behind this section: reading of plan 38, ADR-0046, RV-052, `applicability.md` and this matrix, and the runs in the report. Not run: any legal or standards text, a gap analysis against EN 18031-1, a scan for known weak points of the libraries, a penetration test. No compliance claim is made.

## Regulatory check of Wi-Fi, setup and the web interface of plan 39 (2026-12-26; assistant; guidance, not legal advice)
Inputs that change (`applicability.md`): **radio** and **connectivity**. The firmware now has code that uses the radio of the chip, with a setup network and a
web interface. This code runs only in the PC simulation, with a simulated radio. An image for a development board builds and never ran. The image for the
device has no Wi-Fi. `applicability.md` already assumes radio equipment that is connected to the Internet, so the conformity route does not change on this evidence *(verify)*.

| Legal / standard reference | Requirement (what must be met) | Project requirement ID | Verification (TC) | Evidence file | Status |
|----------------------------|--------------------------------|------------------------|-------------------|---------------|--------|
| CRA Annex I Part I (2)(b), EN 18031-1 *(verify)* | Secure by default; no common default password | SYS-013, SYS-016, SW-030, SW-033 | TC-013, TC-016, TC-389, TC-393 | `docs/verification/reports/sw-wifi-and-web-tests.md` | Partly: PC. Each unit makes its own passphrase, and the user must make a password. The random numbers need a board |
| CRA Annex I Part I (2)(d), RED Art. 3(3)(d) *(verify)* | Access only for the user | SYS-004, SYS-039, SW-031 | TC-004, TC-039, TC-390 | the same report | Partly: PC. Sessions, a wait after five wrong passwords, a new push token |
| CRA Annex I Part I (2)(e), (f), RED Art. 3(3)(e) *(verify)* | Protected transfer and storage | SYS-034, SW-030, SW-031, SW-038 | TC-034, TC-389, TC-390, TC-400 | the same report, and `docs/verification/reports/tls-mechanisms-board.md` | Partly: TLS in the network of the user, WPA2 or WPA3 during setup. The flash is not encrypted (RISK-013) |
| CRA Annex I Part I (2)(m) *(verify)* | The user can remove all data | SYS-041 | TC-391 | the same report | Partly: PC. A search of the flash found no secret after a factory reset. The area of the Wi-Fi library needs a board |
| CRA Annex I Part I (2)(l) *(verify)* | Record of security events | SW-036 | TC-396 | the same report | Partly: 32 events in RAM, which a restart clears. If this is enough is open |
| CRA Annex I Part I (2)(h) to (j) *(verify)* | The device keeps its function under attack | SW-032, SW-035 | TC-392, TC-395 | the same report | Partly: PC |
| CRA Annex I Part I (2)(k) *(verify)* | A smaller effect of an incident | SW-037 | TC-399 | `docs/verification/reports/stack-guard-board.md` | Partly: a development board, and not the closed Wi-Fi library |
| RED Art. 3(2), EN 300 328 *(verify)* | Use of the spectrum | none yet | none | None | Open: the radio never ran. The power limit of the module applies |
| CRA Annex I Part II (1) *(verify)* | A list of the software components | SYS-044 | TC-044 | `technical-file/05-cybersecurity/software-components.md` | Partly: a list by hand of one build, not from a release |
| CRA Annex II, instructions for the user *(verify)* | Setup, secure use, removal of data | SYS-012, SYS-017, SYS-041 | TC-397 | `docs/user/installation.md`, `docs/user/user-guide.md` | Partly: drafts. No person has tested them |

Findings:
- **F63 High.** An update over the network works on a development kit since 2027-01-01 (SYS-029), but the user must find and install the file. Lumnal does not tell that a new version exists, so a weak point in the Wi-Fi library or in the IP stack can stay in a unit (RISK-075). There is no private release key yet (DEV-015). For units for sale this is a gap *(verify)*.
- **F64 Medium.** Five libraries of Espressif are closed. We cannot read them, and we do not follow their security messages yet.
- **F65 Medium.** Everyone who holds the device can take it over with the button. The owner accepted this direction (ADR-0039). The manual must say it.
- **F66 Medium.** After "set up again" the login for Jenkins stays and the poll goes on. The guide says to use a factory reset before the device goes to another person.
- **F67 Medium, corrected.** The console of the image was on two pins that our board does not connect. The passphrase could not be read over USB, as SW-033 asks. It is now on the USB of the chip. It is not tested on a board.
- **F68 Info.** The name of the network and the last events are only visible after a login. They have no name of a person, but a network name can be personal data *(verify)*.

Checks behind this section: reading of plan 39, ADR-0047 to ADR-0049, `applicability.md` and this matrix, and the runs in the report. Not run: any legal or standards text, a gap analysis against EN 18031-1, a scan for known weak points, a penetration test, a radio measurement. No compliance claim is made.
