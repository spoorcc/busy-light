# Essential requirements checklist

- **Status:** Draft. **No line has evidence; no line is a statement of conformity.**
- **Date:** 2026-12-24   **Written by:** the assistant   **Owner / approver:** Ben Spoor
- **Use:** one line for each essential requirement of the acts in `../../applicability.md`: does it apply, which project requirement carries it, which standard, which test case, what is missing. The legal texts were read (versions in the applicability assessment). The detailed working log of past design checks stays in `../../compliance-matrix.md`.

Status words: **Gap** = no approved requirement or a decision is missing. **Planned** = requirement and test case exist, no evidence. **N/A** = not applicable, with the reason. "Draft" after an ID means that the owner has not approved the requirement (issue #39).

## 1. RED Art. 3(1)(a): health and safety (with LVD Annex I)

| Requirement | Applies | Project requirement | Standard | Verification | Status, missing item |
|-------------|---------|---------------------|----------|--------------|----------------------|
| LVD 1(a) essential characteristics marked or in a document | Yes | SYS-069, SYS-070 (Draft) | EN IEC 62368-1 | TC-376, TC-377 | Gap: issue #62 |
| LVD 1(b), (c) safe assembly and connection; design for intended use | Yes | SYS-065 (Draft), HW-031, HW-003 | EN IEC 62368-1 | TC-372, TC-394 | Gap: issue #40 |
| LVD 2(a) electrical contact | Yes, low | SYS-065 (Draft) | EN IEC 62368-1 | TC-372 | Gap |
| LVD 2(b) temperature, arcs, radiation | Yes | SYS-065, SYS-066, SYS-067, SYS-075 (Draft); HW-013, SW-011 | EN IEC 62368-1, EN 62471, EN 50663 | TC-372, TC-373, TC-374, TC-385, TC-213 | Gap: issue #43, issue #47, issue #45 |
| LVD 2(c) non-electrical dangers | Yes | MECH-017 (Draft), SW-026, SYS-083, MECH-007, SYS-057 | EN IEC 62368-1; flash references | TC-384, TC-307, TC-354, TC-395, TC-399 | Gap: issue #44, issue #46 |
| LVD 2(d) insulation | Yes, functional only | SYS-065 (Draft) | EN IEC 62368-1 | TC-372 | Gap |
| LVD 3(a) mechanical | Yes | MECH-007 to MECH-011, MECH-017 (Draft) | EN IEC 62368-1 | TC-307 to TC-311, TC-384 | Planned |
| LVD 3(b) environment | Yes | MECH-005, HW-013 | EN IEC 62368-1 | TC-305, TC-213 | Gap: rated ambient, issue #43 |
| LVD 3(c) overload | Yes | HW-020, SW-011, SYS-065 (Draft), HW-031 | EN IEC 62368-1 | TC-219, TC-111, TC-372, TC-394 | Gap: issue #41, issue #70 |
| Health: electromagnetic fields | Yes | SYS-067 (Draft) | EN 50663 or EN IEC 62311 | TC-374 | Gap: issue #47 |

Energy sources, safeguards and single faults: `../03-risk-and-safety/safety-safeguards.md`.

## 2. RED Art. 3(1)(b): EMC (with EMCD Annex I)

| Requirement | Applies | Project requirement | Standard | Verification | Status, missing item |
|-------------|---------|---------------------|----------|--------------|----------------------|
| 1(a) emission does not disturb other equipment | Yes | SYS-064 (Draft) | EN 301 489-17, EN 55032 class B, EN 300 328 for the housing | TC-371 | Gap: issue #50 |
| 1(b) immunity to the expected disturbance | Yes | SYS-064 (Draft), SW-027, HW-003 | EN 301 489-17, EN 55035 | TC-371, TC-396 | Gap: issue #50 |
| 2 fixed installations | N/A | -- | -- | -- | Not a fixed installation |

Functions, noise sources, disturbances and measures: `emc-assessment.md`.

## 3. RED Art. 3(2), 3(3), 3(4) and Art. 10(2)

| Requirement | Applies | Project requirement | Standard | Verification | Status, missing item |
|-------------|---------|---------------------|----------|--------------|----------------------|
| 3(2) effective and efficient use of spectrum, no harmful interference | Yes | SYS-068 (Draft), HW-005, SYS-038 | EN 300 328 V2.2.2 | TC-375, TC-205, TC-038 | Gap: issue #48, issue #49. **At full datasheet power the module exceeds 20 dBm EIRP** |
| 3(3)(a) accessories, (b) networks, (c) Union-wide interfaces | N/A | -- | -- | -- | No delegated act names this product class *(verify)* |
| 3(3)(d) no harm to the network or misuse of its resources | Yes | See `../05-cybersecurity/cybersecurity-risk-assessment.md` | EN 18031-1 | several | Gap: issue #52 |
| 3(3)(e) protection of personal data and privacy | Yes | SYS-081; see `../05-cybersecurity/personal-data.md` | EN 18031-2 | TC-397, several | Gap: issue #52, issue #61 |
| 3(3)(f) protection from fraud | N/A | -- | EN 18031-3 | -- | No transfer of money, monetary value or virtual currency |
| 3(3)(g) emergency services, (h) users with a disability | N/A | -- | -- | -- | No delegated act names this product class *(verify)* |
| 3(3)(i) only compliant software can be loaded | N/A today | SYS-029, SYS-043 support it | -- | -- | No delegated act in force for this class *(verify)* |
| 3(4) common charger | N/A | -- | -- | -- | No rechargeable battery; not in Annex Ia Part I |
| 10(2) can operate in at least one member state | Yes | SYS-068 (Draft) | -- | TC-375 | Statement in the file: 2 400 to 2 483.5 MHz, channels 1 to 13 |

Clause by clause: `radio-assessment.md`. Data inventory: `../05-cybersecurity/personal-data.md`.

## 4. CRA Annex I

Part I and Part II have one line each per letter in `../05-cybersecurity/cybersecurity-risk-assessment.md` section 10. Summary: 13 letters and 8 process points apply. Open: automatic updates (issue #53), security log (issue #54), contact and reporting (issue #55), support period reason (issue #56).

## 5. Substances, waste, packaging, energy

| Requirement | Applies | Project requirement | Standard | Verification | Status, missing item |
|-------------|---------|---------------------|----------|--------------|----------------------|
| RoHS Art. 4(1), Annex II: ten substances in each homogeneous material | Yes | HW-030 (Draft), HW-008 | EN IEC 63000 | TC-382 | Gap: issue #59 |
| REACH Art. 33, Annex XVII; SCIP | Yes | HW-030 (Draft) | -- | TC-382 | Gap: issue #59 |
| WEEE Art. 14(2), 14(4), 15, 16 | Yes | SYS-069, SYS-070 (Draft) | EN 50419 | TC-376, TC-377 | Gap: issue #60 |
| PPWR Art. 5 to 12, 15, Annex VII | Yes | none | -- | -- | Gap: packaging not designed, issue #60 |
| (EU) 2023/826 Annex III | Not settled | SYS-071 (Draft), SYS-082 | EN 50643 | TC-378, TC-398 | Gap: issue #57 |
| (EU) 2019/2020, (EU) 2019/2015 | Not settled | SYS-084 (Draft): below 60 lm | -- | TC-385, TC-400 | Gap: issue #58 |

Materials: `../07-supplier-declarations/material-assessment.md`. Power and light source rules: `energy-assessment.md`.

## 6. Duties of the manufacturer

| Duty | Legal basis | Carried by | Status |
|------|-------------|------------|--------|
| Technical documentation before placing on the market | RED Art. 21, Annex V; CRA Art. 31, Annex VII; RoHS Art. 7(b) | `../INDEX.md` | Gap |
| Conformity assessment and EU declaration of conformity | RED Art. 17, 18; CRA Art. 28, 32 | `../09-declaration-of-conformity/DoC-template.md` | Gap |
| CE marking on the product or data plate, and on the packaging | RED Art. 20 | SYS-069 (Draft) | Gap: issue #62 |
| Type, batch or serial number; name and postal address | RED Art. 10(6), (7); CRA Art. 13(15), (16) | SYS-069 (Draft) | Gap: issue #36 |
| Instructions, safety information, frequency band, maximum power | RED Art. 10(8) | SYS-070 (Draft) | Gap |
| Series production stays in conformity | RED Art. 10(5); CRA Art. 13(14) | `../08-production-and-quality/production-control.md` | Gap: issue #65 |
| Complaint register, corrective action, recall | RED Art. 10(5), 10(11); GPSR Art. 35, 36 | same | Gap |
| Report of exploited vulnerabilities and severe incidents | CRA Art. 14 | `../05-cybersecurity/vulnerability-handling.md` | Gap: issue #55 |
| Report of accidents | GPSR Art. 20 | `../08-production-and-quality/production-control.md` | Gap |
| Records for 10 years or longer | RED Art. 10(4); CRA Art. 13(13) | git tags and an archive to define | Gap |
