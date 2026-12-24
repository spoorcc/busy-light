# Substances, waste and packaging: evidence plan

- **Status:** Draft. **No declaration has been collected** (issue #59, issue #60).
- **Date:** 2026-12-24   **Requirement:** HW-030 (Draft)   **Verification:** TC-382

## 1. RoHS (2011/65/EU, Annex II as amended)

Limits by weight in each homogeneous material: lead, mercury, hexavalent chromium, PBB, PBDE, DEHP, BBP, DBP and DIBP 0.1 %; cadmium 0.01 %.

Method (EN IEC 63000:2018, text not read): judge the risk per part and supplier; collect a declaration for each manufacturer part number; test where trust is low; keep the result with the date.

**Exemptions to watch.** An exempted use of lead is legal only until its date. The dates come from Delegated Directives (EU) 2025/1802, 2025/2363 and 2025/2364 (read).

| Exemption | Subject | Last date | Relevant for |
|-----------|---------|-----------|--------------|
| 6(a) | Lead in machining steel and galvanised steel, up to 0.35 % | 11 Dec 2026, **expired** | Connector shells; the split entries 6(a)-I and 6(a)-II run to 30 Jun 2027 |
| 6(b), 6(b)-I to -III | Lead in aluminium | 11 Dec 2026 to 30 Jun 2027, by entry and category | none expected |
| 6(c) | Lead in copper alloy, up to 4 % | 30 Jun 2027 | Connector contacts (J1), turned or stamped brass |
| 7(a) | High-melting solder with 85 % lead or more | 30 Jun 2027; 7(a)-I to -VII 31 Dec 2027 | Die attach in U7, U8, TVS1 |
| 7(c)-I | Lead in glass or ceramic, except capacitor dielectric | 30 Jun 2027; 7(c)-II, -V, -VI 31 Dec 2027 | Chip resistors and other passives |

**The mouthing exclusion.** The exemptions 6(a)-I, 6(a)-II, 6(b)-I to -III and 6(c) do **not** cover equipment for the general public if the equipment or an accessible part can be placed in the mouth by children. The text treats a part as such if it is smaller than 5 cm in one dimension. The unit is about 2 cm high. So for a consumer sale assume that **no accessible metal part may use these exemptions**, unless the low release rate is shown (0.05 ug/cm2 per hour). The first part to check is the shell and the contacts of J1.

Read the entry again when a supplier declares an exemption: some dates differ by equipment category. **A sale after mid-2027 needs parts without these exemptions or a renewed exemption.**

## 2. REACH, SCIP, persistent pollutants
- Ask for the Candidate List state with its date. The current list was not read: the ECHA site refuses automated access.
- An article above 0.1 % by weight of a listed substance: tell the customer (Art. 33) and notify SCIP before the first supply *(verify)*.
- Annex XVII limits and Regulation (EU) 2019/1021 (flame retardants in plastics): ask the housing material supplier *(verify)*.

## 3. What to collect

| Item | RoHS | REACH | Other | State |
|------|------|-------|-------|-------|
| Each record in `sourcing/avl/` | declaration or certificate | Candidate List statement | datasheet | none |
| Module ESP32-C3-MINI-1-H4X | yes | yes | EU declaration of conformity, radio, EMC, safety, exposure reports (issue #49) | EU-type certificate E1177-210536 found, for "ESP32-C3-MINI-1" |
| Bare board, finish, solder mask, ink | yes | yes | flammability V-0 and file number | none |
| Solder paste, hand solder, flux | yes | yes | alloy | none |
| Housing plastic, colour, diffuser | yes | yes | flammability at the wall thickness, heat deflection | material not chosen |
| Label, adhesive, feet | yes | yes | durability | not designed |
| Packaging | -- | -- | PPWR substance limits, recyclability | not designed |

Proposal: keep the date, source and result of each declaration in the part record. This needs a change of the record format (`docs/contributing/sourcing.md`) and an owner decision. It is not made here.

Which material needs which evidence: `material-assessment.md`.

## 4. WEEE
- Category: small IT and telecommunication equipment, or small equipment *(verify with the register)*.
- Register as a producer in **each** member state of sale before the first sale. A seller by distance in another member state appoints an authorised representative there.
- Mark the unit (EN 50419). Inform the user (Art. 14(2)). Give treatment facilities information on components within one year (Art. 15).

## 5. Packaging (PPWR (EU) 2025/40, applies since 12 August 2026)
- The packaging has its own technical documentation (Annex VII) and declaration of conformity (Annex VIII). One combined declaration is possible (Art. 39).
- Keep packaging minimal, of one material, recyclable. Register as a producer of packaging in each member state.
- Keep the records 5 years for single-use packaging.
