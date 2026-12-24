# List of standards and specifications

- **Status:** Draft. A selection for planning. **No standard has been applied, and no EN or IEC text was read** (issue #40, issue #52).
- **Date of the citation check:** 2026-12-24   **Written by:** the assistant   **Owner / approver:** Ben Spoor
- **Origin:** builds on the draft of 2026-11-10 in pull request 15; the citation status there was not checked and is corrected here.

## 1. How the status was checked
- RED: Implementing Decision (EU) 2022/2191, text consolidated on 15 Nov 2026, and the later amendment (EU) 2026/2770 of 16 Dec 2026. Read on EUR-Lex.
- LVD: Implementing Decision (EU) 2023/2723 in its first version. Later amendments were not read *(verify)*.
- RoHS: Implementing Decision (EU) 2020/659 (EN IEC 63000:2018). Read.
- CRA: no citation found; the Commission page was not reachable *(verify)*.
- **Repeat this check** before a laboratory is booked and on the day the declaration of conformity is signed.

**Cited** means: the reference is published in the Official Journal under that act, so correct application gives a presumption of conformity within the limits named there. **SOTA** means: not cited; used as the state of the art, and the technical file must explain why it meets the essential requirement.

## 2. Selected standards

| Essential requirement | Standard and edition | Status under the RED | Planned use | Notes and restrictions |
|-----------------------|----------------------|----------------------|-------------|------------------------|
| RED 3(1)(a) safety | **EN IEC 62368-1:2020 + A11:2020** or **EN IEC 62368-1:2024 + A11:2024** | SOTA: **no edition is cited under the RED** | Full; one edition, chosen with the laboratory | The LVD list has the 2014 edition (first version read). Recommendation: the 2024 edition for a new design if the laboratory is accredited for it; decision in issue #40 |
| RED 3(1)(a) RF exposure | **EN 50663:2017** with **EN 62479:2010** (low power); else **EN IEC 62311:2020** with **EN 50665:2017** | SOTA: none cited for this type of product | One route | EN 50360, EN 50385 and EN 50566 are cited, but cover use at the ear, base stations, and use close to the body by design. issue #47 |
| RED 3(1)(a) optical | **EN 62471:2008**; IEC TR 62778 as method | SOTA | Assessment | issue #45 |
| RED 3(1)(a) flashing light | No product standard found. ISO 9241-391, WCAG 2.x criterion 2.3.1, ITU-R BT.1702 as references | SOTA | Reference | issue #46 |
| RED 3(1)(b) EMC, radio | **EN 301 489-17 V3.3.1** | **Cited** (row 169) | Full | Notice: no emission requirement below 9 kHz is covered; no presumption if clause 6 of the standard is applied. So the performance criteria are our own: `emc-assessment.md` section 1 |
| RED 3(1)(b) EMC, common | **EN 301 489-1 V2.2.3** | SOTA: **not cited** | Full | EN 301 489-17 refers to it; it names exactly this version (read 2026-12-24) |
| RED 3(1)(b) immunity | **EN 55035:2017** (+ A11:2020) | **Cited** (row 5) for the 2017 edition | Full | -- |
| RED 3(1)(b) emission | **EN 55032:2015 + A11:2020 + A1:2020**, class B | SOTA under the RED: **not cited** | Full | Class B because use at home is intended. **A pass does not prove the limit of EN 300 328 for the housing** (`emc-assessment.md` section 4) |
| RED 3(2) spectrum | **EN 300 328 V2.2.2** | **Cited** (row 16), no restriction shown | **Full. A partial use makes a notified body mandatory** | Read 2026-12-24, clause by clause in `radio-assessment.md`. 20 dBm EIRP limit; adaptivity; receiver blocking. **It also limits the noise of the housing.** issue #48, issue #49 |
| RED 3(3)(d) network | **EN 18031-1:2024** | **Cited** (row 164) with restrictions | **Full** | "Rationale" and "guidance" text gives no presumption. **No presumption if the user may choose not to set and use a password** (clauses 6.2.5.1 and 6.2.5.2). SYS-016 makes the password mandatory. issue #52 |
| RED 3(3)(e) personal data | **EN 18031-2:2024** | **Cited** (row 165) with the same restrictions | **Full** | A third notice concerns toys, childcare and wearables: not relevant |
| RED 3(3)(f) fraud | EN 18031-3:2024 | Cited (row 166) | Not applied | No transfer of money or value |
| CRA Annex I Part I (1), risk assessment | **EN 40000-1-2:2026** with the vocabulary EN 40000-1-1:2026 | **Not cited**; no citation expected *(secondary source)* | **Method** | Published 2026-11-18. The assessment follows its steps; the text was not read (issue #68). It gives no presumption of conformity |
| CRA Annex I Part I (2), controls | prEN 40000-1-4 | Draft, planned for 2027-10-30 | Checklist | Control families only, from public slides. Until a citation: argue directly on Annex I, with the EN 18031 results and ETSI EN 303 645 V3.1.3 *(verify)* |
| CRA Annex I Part II, vulnerabilities | FprEN 40000-1-3 | Under approval; ratification planned for 2027-01-18 *(secondary source)* | Follow | issue #55 |
| CRA Annex I Part II | ISO/IEC 29147, ISO/IEC 30111; SPDX 2.3 (ISO/IEC 5962) for the SBOM | SOTA | Process | `../05-cybersecurity/vulnerability-handling.md` |
| RoHS Art. 4, 7 | **EN IEC 63000:2018** | Cited under RoHS | Full | issue #59 |
| WEEE Art. 14(4) | **EN 50419:2022** | Named in the directive as preferred | Full | Bin symbol |
| (EU) 2023/826 | EN 50564:2011; EN 50643:2018 + A1:2020 *(verify)* | Not checked | If in scope | issue #57 |
| Method: risk | EN ISO 12100:2010, ISO/IEC Guide 51 | -- | Reference | Not read |

### 2.1 Supporting test methods
EN 61000-4-2 (electrostatic discharge), EN IEC 61000-4-3 (radiated field), EN 61000-4-4, -4-5, -4-6 only if the port rules ask for them; EN 55016 series (measurement); EN IEC 60695-11-10 (small flame, V classes); EN 71-1 small-parts cylinder as a check method only, because the product is not a toy. Editions follow from the calling standard.

### 2.2 Topics of EN IEC 62368-1 that shape the design
From general knowledge; **each line is to verify against the text** (issue #40).

| Topic | Meaning for Lumnal | Requirement |
|-------|--------------------|-------------|
| Electrical energy classes | 5 V is expected to be ES1 (limit 60 V DC) | SYS-065 |
| Power classes | PS1 up to 15 W. Behind the load switch at most 9.5 W (1.72 A at 5.5 V): PS1 is expected. Before the load switch the source decides: PS2 must be assumed | SYS-065 |
| Fire safeguards | PS2 circuits: board material V-1 or better, and separation or a fire enclosure | SYS-065, MECH-016 |
| Safeguards made by software | The firmware cap is probably not accepted as a safeguard without a functional-safety assessment of the software. **Show safety at the hardware limit instead** | SYS-065, HW-020 |
| Touch temperature | Limit by material and touch time | SYS-066 |
| Optical radiation | Calls EN 62471 for LEDs | SYS-075 |
| Supply from an external source | The instructions must name the type of supply; the supply needs its own approval | SYS-070 |
| Markings, instructions | Rating, symbols, language | SYS-069, SYS-070 |

## 3. Considered and not selected
| Standard | Reason |
|----------|--------|
| EN 60950-1 | Withdrawn and replaced by EN 62368-1 |
| EN IEC 60598-1, EN IEC 55015, EN 61547 (luminaires, lighting EMC) | The main function is indication, not lighting. Confirm with the laboratory (issue #58) |
| EN IEC 61000-3-2, EN 61000-3-3 | No mains port |
| EN IEC 61000-6-1, -6-3 (generic EMC) | Product standards exist |
| EN 60335 series | Not a household appliance of that type |
| EN 71 series, EN IEC 62115 | Not a toy |
| EN 62133-2 | No battery |
| EN 14604, EN 54, EN 50134 (alarms) | Not an alarm (SYS-049) |
| EN 301 893, EN 300 440 | No 5 GHz radio |
| EN IEC 62443-4-1, -4-2 | Industrial; process ideas only |

## 4. Rules that follow from the selection
1. The declaration of conformity must not say that EN 62368-1, EN 301 489-1, EN 55032 or an exposure standard is "harmonised under the RED". It can list them as other technical specifications.
2. For Art. 3(2) and 3(3), each clause that is not applied, or is applied in part, is recorded. One such clause changes the route to a notified body.
3. The report of the module maker uses EN 301 489-17 V3.2.4. The cited edition is V3.3.1.
4. A new edition or a changed citation starts a change impact record.
