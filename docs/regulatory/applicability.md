# Regulatory Applicability Assessment (RAA-001)

- **Status:** Draft -- not reviewed; the owner has not approved it. Answers marked "issue" are open.
- **Date of this assessment:** 2026-12-24 (first version 2026-11-03)   **Owner / approver:** Ben Spoor   **Written by:** the assistant
- Re-run when: radio, battery, mains, cloud/app, data collection, new market, or new function is added.
- This is engineering guidance, **not legal advice**. All open points are in `open-issues.md`.

**How the law was read.** The acts marked "read" in section 2 were read in English on EUR-Lex on 2026-12-24, in the consolidated version named there. "Not read" means that the statement is from general knowledge and stays *(verify)*. No EN standard text was read: they are paid documents.

## 1. Product definition inputs (drive everything below)
| Question | Answer | Why it matters |
|----------|--------|----------------|
| Intended use, user, environment | Status light on a desk, stand or wall plate in an office or a home; users are consumers or professionals. **To confirm: issue #37** | GPSR residual duties, EMC class, standby scope, language |
| Power source | USB-C 5 V only. 500 mA by default; up to [1350] mA by firmware when the source advertises 1.5 A (SYS-020, SW-011); load switch limit 1.45 A to 1.72 A (HW-020). No mains, no battery. **No power supply and no cable in the box** | Safety basis, standby and power-supply ecodesign, batteries |
| Radio | Wi-Fi 2.4 GHz, module ESP32-C3-MINI-1-H4X. Bluetooth LE exists in the chip and is not used by any requirement | RED Art. 3(2), 3(3) |
| Network, update, cloud | LAN and Internet clients, web interface on the device, signed update through the web interface (SYS-029). No Lumnal cloud service | CRA, RED Art. 3(3)(d), (e), Data Act |
| Personal data | **Yes, on the device:** Jenkins user name (SYS-007); Teams presence and account token (SYS-055, Draft); optional author name in a flow (SYS-059). Nothing goes to the manufacturer. The answer "probably not" of 2026-11-03 is superseded | RED Art. 3(3)(e), GDPR; issue #61 |
| Light output | 36 RGB LEDs, tunable to white; estimate 6 lm at the default cap to 113 lm typical at the top cap (`technical-file/03-risk-and-safety/product-safety-risk-assessment.md` section 4.3) | Lighting ecodesign, EN 62471 |
| Target markets | EU only (owner, 2026-11-03). First member states not named | WEEE, packaging, language |
| Commercial status | Internal prototypes now (10 units, not placed on the market); option of about 1000 units per year; hardware and documents are source-available for non-commercial use (ADR-0013) | Role: plan for **manufacturer**, not open-source steward |
| Support period | 5 years after the last unit is supplied (SYS-045) | CRA Art. 13(8); issue #56 |
| Manufacturer | **Unknown.** Legal person and postal address: issue #36 | Every act below |

## 2. Legislation

### 2.1 Acts that apply when a unit is placed on the market
| Act (version read) | Why it applies | Dates that matter | Conformity route |
|--------------------|----------------|-------------------|------------------|
| **RED** 2014/53/EU (read, cons. 2024-12-28) | Intentional Wi-Fi transmitter, Art. 2(1)(1) | Now | Art. 17; see section 3 |
| **RED cybersecurity**, Delegated Regulation (EU) 2022/30 (read) | (d): connected to the Internet. (e): also processes personal data. (f): no transfer of money, so **not applicable** | Units placed from 1 Aug 2025 to 10 Dec 2027. Repealed from 11 Dec 2027 by Delegated Regulation (EU) 2026/339 (read) | Art. 17(3) or 17(4) |
| **CRA** (EU) 2024/2847 (read) | Product with digital elements and a network connection, Art. 2(1) | **Reporting (Art. 14) from 11 Sep 2026, also for units already sold (Art. 69(3))**; all other duties from 11 Dec 2027 | Default class (section 2.4): Module A, B+C or H by choice, Art. 32(1) |
| **RoHS** 2011/65/EU (read, cons. 2025-01-01, with (EU) 2025/1802, 2025/2363, 2025/2364) | Electrical equipment, Annex I category 11 or 3 | Now. Several lead exemptions end between 11 Dec 2026 and 31 Dec 2027 | Module A, EN IEC 63000 |
| **WEEE** 2012/19/EU (read, cons. 2024-04-08) | Electrical equipment, small IT or small equipment | Before the first sale in each member state | National registration; issue #60 |
| **REACH** (EC) 1907/2006 (not read) | Articles; Art. 33 information duty, Annex XVII limits; SCIP notification under the Waste Framework Directive | Now | No CE route; issue #59 |
| **PPWR** (EU) 2025/40 (read) | Sales and transport packaging | **Applies since 12 Aug 2026**; harmonised label from 12 Aug 2028 or later | Module A and its own EU declaration of conformity for the packaging, Art. 15 and Art. 39; issue #60 |
| **GPSR** (EU) 2023/988 (read) | Consumer product. For risks covered by the RED, Chapter II, Chapter III section 1, and Chapters V, VII and IX to XI do not apply (Art. 2(1)) | Now | No CE route. Distance-sales information (Art. 19), accident reports (Art. 20) and recall rules stay |
| **Market surveillance** (EU) 2019/1020 (read) | Art. 4: an economic operator in the EU is needed | Now | issue #36 |
| **Product liability** (EU) 2024/2853 (read) | Product, including its software | Units placed on the market after 9 Dec 2026 | No conformity route; issue #66 |

### 2.2 Acts whose scope is not settled
| Act (version read) | Arguments | Working position until closed |
|--------------------|-----------|-------------------------------|
| **Standby and networked standby** (EU) 2023/826 (read, cons. 2025-07-01) | Annex II point 2: "information technology equipment intended primarily for use in the domestic environment"; it must depend on mains input to work as intended. For: it processes and displays data and is fed from a mains adapter. Against: its main place may be an office; it also works from a computer port | **Design to it** (SYS-071): networked standby at most 2.00 W, standby at most 0.50 W, power management. issue #57 |
| **Light sources** (EU) 2019/2020 (read, cons. 2021-09-01) and energy label (EU) 2019/2015 (read) | A light source has 60 lm to 82 000 lm **and** a white chromaticity to which it can be tuned. Estimate: above 60 lm at the top cap, near it at the interim cap. Annex III point 3(a) exempts sources designed for signalling | Expect "below 60 lm" or "signalling" to hold; measure. issue #58 |
| **Data Act** (EU) 2023/2854 (read) | Connected product. Art. 7(1): micro and small enterprises are exempt under conditions | Design duty Art. 3(1) for units placed after 12 Sep 2026: the data stays accessible to the user on the device. issue #61 |
| **GDPR** (EU) 2016/679 (not read) | The manufacturer gets no data, so it is probably neither controller nor processor. An employer who shows Teams presence of staff is a controller | Data protection by design; note for the user. issue #61 |

### 2.3 Acts assessed as not applicable
| Act | Reason |
|-----|--------|
| **LVD** 2014/35/EU (read) | RED Art. 1(4): radio equipment is outside the LVD. Its safety objectives apply through RED Art. 3(1)(a) with no voltage limit |
| **EMCD** 2014/30/EU (read) | Radio equipment is outside it. The same essential requirements apply through RED Art. 3(1)(b) |
| **RED common charger**, Art. 3(4), Annex Ia (read) | Listed categories with a rechargeable battery. No battery here |
| **External power supplies** (EU) 2025/2052 (read; replaces (EU) 2019/1782) | No supply and no cable is sold with the product. **Adding a cable or charger to the box changes this** |
| **Batteries** (EU) 2023/1542 (not read) | No battery (re-assess for NEED-015) |
| **Toy safety** 2009/48/EC (not read) | Not designed or intended for play. Marketing and packaging must not suggest play (issue #44) |
| **Machinery, medical devices, ATEX, AI Act, European Accessibility Act, NIS2** (not read) | No drive system; no medical purpose; not for explosive atmospheres; no AI system; not in the product list of the Accessibility Act *(verify)*; NIS2 addresses entities, not products |

### 2.4 CRA class
Annex III and the technical descriptions in Implementing Regulation (EU) 2025/2392 were read. The class follows the **core function** of the product. An integrated chip, operating system or network interface does not make the product "important".

- The core function is a status display. It matches no entry of Annex III or IV, so the **default class** is the reading.
- **Warning:** Annex III class I, "smart home products with security functionalities", covers alarm systems for the physical security of consumers. A future incident or alarm function (NEED future directions) can change the class. SYS-049 must stay true.

## 3. Conformity route and the role of a notified body
| Essential requirement | Is a cited harmonised standard available? | Route allowed (Art. 17) | Working choice |
|-----------------------|-------------------------------------------|-------------------------|----------------|
| Art. 3(1)(a) safety | **No** EN 62368-1 edition is cited under the RED | Module A always allowed (Art. 17(2)) | A, or voluntary B |
| Art. 3(1)(b) EMC | EN 301 489-17 V3.3.1 and EN 55035:2017 cited, with limits. EN 301 489-1 and EN 55032 **not** cited | Module A always allowed | A, or voluntary B |
| Art. 3(2) spectrum | EN 300 328 V2.2.2 cited | A only if the standard is applied; else a notified body is **mandatory** (Art. 17(4)) | A with the standard in full |
| Art. 3(3)(d), (e) cybersecurity | EN 18031-1:2024 and EN 18031-2:2024 cited with restrictions | Same as Art. 3(2) | A with the standards in full, or B |
| CRA (from 11 Dec 2027) | None cited; secondary sources, Nov 2026 *(verify)* | Default class: A allowed without a standard | A |

A notified body is therefore **not mandatory** if EN 300 328 and EN 18031-1 and -2 are applied in full. The technical file is prepared as for a voluntary EU-type examination (Module B), because the owner asked for that level. A certificate covers only the articles for which the body is notified. The plan and the application checklist are in `technical-file/01-general/notified-body-dossier.md`; the choice is open in issue #51. Module B is always followed by Module C.

An EU-type certificate for cybersecurity under other law stays valid under the CRA until 11 June 2028 at the latest (CRA Art. 69).

## 4. When the duties start and who has them
- The 10 internal prototypes are not placed on the market. They need the label "prototype, not for sale or field use".
- The first supply to another person in the course of a commercial activity starts the **manufacturer** duties for that unit. Free supply can count.
- **No unit may be supplied before** a legal manufacturer with an EU address exists (issue #36) **and** the CRA reporting procedure runs (issue #55).
- Records: RED, RoHS 10 years; CRA 10 years or the support period, if longer (Art. 13(13)); PPWR 5 years for single-use packaging. Security updates stay available for at least 10 years or the rest of the support period, whichever is longer (CRA Art. 13(9)).
- Sale on a date before 11 December 2027 needs the RED cybersecurity evidence. Sale from that date needs the CRA evidence. **Plan the first sale so that one set is enough, or make both.**

## 5. Derived consequences
Author's first assessment of 2026-11-03 from the design plan 02 and ADR-0002 to ADR-0008; the numbers are kept because other documents cite them. **Where this table and sections 1 to 4 differ, sections 1 to 4 are newer.** Main corrections of 2026-12-24: item 3, (e) applies too; item 4, no "steward" route is planned; items 8 and 9, EN 62368-1 and EN 301 489-1 are not cited under the RED; item 10, personal data is processed on the device.

| # | Consequence | Source | Action |
|---|-------------|--------|--------|
| 1 | The 10 prototypes are for the owner and are not placed on the market. Manufacturer duties start when units are supplied to others (about 1000 per year later). Prototypes must carry a "prototype, not for sale or field use" label. | owner round 2 | Label text in the key-management and manual work; owner confirms the 10-unit scope |
| 2 | RED applies from the first unit placed on the market. The Wi-Fi module's own radio test reports help, but the finished product (antenna placement, housing, LED noise, software) needs its own assessment. ADR-0003 option A (module inside the ring) and option C (bare chip) change this a lot: a bare chip needs the full radio test. | ADR-0002, ADR-0003 | Keep the module (A or B) in the baseline; record the radio route in an ADR when the topology is chosen |
| 3 | RED delegated act 2022/30 (cyber, Art. 3(3)(d), (e), (f)) and EN 18031-1 apply to internet-connected radio equipment. Net effect: access control, secure update, secure storage, no default password, logging. The design has per-unit passphrase, web login, signed updates; it lacks secure storage on prototypes. | RV-001 item 12; ADR-0006, 0007 | Gap analysis against EN 18031-1 clauses before the first unit is sold *(verify whether the standard is harmonised at that date)* |
| 4 | CRA: self-assessment is the expected route for a default-class product *(verify)*. Needs SBOM, vulnerability handling, security update for the support period, secure by default, reporting duty to CSIRT/ENISA for exploited vulnerabilities. Open-source steward rules apply if the project is published without commercial supply *(verify)*. | ADR-0007, SYS-024, SYS-029 | SBOM requirement; vulnerability-handling document; support period decision by the owner |
| 5 | Physical attack on prototypes: flash is readable (no secure boot, no flash encryption). The claims in SYS-034 and SYS-035 are limited to network, web interface and access point. Units placed on the market need the secure-boot decision (ADR-0007 item 7) or a documented justification under EN 18031 / CRA *(verify)*. | RV-001 item 12 | Follow-up ADR on secure boot before volume production |
| 6 | Unit passphrase on a label is a shared secret. It is not a "default password" in the sense of a common password (each unit differs), which is the point of the per-unit design. *(verify with EN 18031-1 / ETSI EN 303 645 5.1)* | ADR-0006 | Include in the cyber gap analysis |
| 7 | LED ring: EN 62471 photobiological assessment for a ring that is visible to the eye. Likely low risk group for 16 small LEDs at limited current, but not measured. *Note 2026-11-28: the round board has 36 LEDs (32 ring in two arcs plus 4 under the centre button, ADR-0027); the budget of the source is unchanged, the per-LED current basis is unverified; the statement is not measured.* | SYS-001, SYS-020, RISK-021 | Assessment after spike 7.5 |
| 8 | Safety (EN 62368-1 via RED): USB-C SELV, no battery, plastic housing; thermal and flammability of the printed shell for prototypes; material for sold units to be rated *(verify)*. | RISK-005 | Thermal check in spike 7.5; housing material decision later |
| 9 | EMC: EN 301 489-1/-17 plus EN 55032/55035 *(verify exact set)*. LED data line (800 kHz class) and USB-C are emission paths. Layout and ESD are DFx items. *Note 2026-11-28: the round board adds two long data links (about 21.6 mm and 26 mm) and puts the module at the board edge; no pre-compliance plan yet.* | ARCH-001, ARCH-003 | Pre-compliance plan with the first board revision |
| 10 | Privacy: no personal data by design. The Wi-Fi password and the Jenkins token are secrets but not personal data in themselves. GDPR is likely not triggered *(verify)*. | owner confirm | Owner confirms that no logs leave the device |
| 11 | RoHS, REACH, WEEE: apply to units placed on the market. Supplier declarations for the shop's parts are needed; WEEE registration is per country. | RoHS, REACH | Collect declarations with the real BOM (spike 7.4) |
| 12 | Labelling: manufacturer name and address, type/serial, CE mark, WEEE symbol, the Wi-Fi band and power. The housing is about 53 mm, so label space is tight (AS4). *Note 2026-11-28: the round-board housing is 65.5 mm (ADR-0027).* | MECH | Label drawing when the housing is designed |
| 13 | Time and certificates: the product does not ship a trusted time source and uses a device-generated certificate with a pinned fingerprint; this is a design choice and not a compliance item, but the user information must explain the pin. | ADR-0008 | Manual |

### Owner answers of 2026-11-03
- Market: EU only for now. Use: internal tool, designed so that it can be sold later.
- Distribution: start as open source; keep the professional-product route open. Which CRA role applies (open-source steward or manufacturer) depends on the first supply to others *(verify)*; the design plans for the manufacturer role.
- Support period: 5 years.
- Security: **secure boot and flash encryption are wanted.** This replaces "later with the door open" (round 2) for units that are sold. Consequence: ADR-0007 option C moves from "later" to a planned step. The author's working default is in ADR-0007 (new section "Owner input of 2026-11-03"): no irreversible chip step on the first prototypes until the procedure is proven on a sacrificial board; secure boot and flash encryption enabled before any unit leaves the owner's control. The owner must confirm that split.
- The 10 prototypes stay internal (owner, 2026-11-03). They are not placed on the market and are not supplied to others.
- Manufacturer (legal person and postal address) on the label: deferred by the owner. It must be decided before the first unit is supplied to anyone outside the owner's control.

### Open compliance questions for the owner (answered ones are in the list above)
1. ~~Prototypes stay internal.~~ Answered: yes.
2. ~~Which markets: EU only, or also UK, US, Switzerland?~~ Answered: EU only for now. The first member states are open (issue #37).
3. ~~What support period will you commit to?~~ Answered: 5 years. The written reason for the period is open (issue #56).
4. Is the project published as open source with no commercial supply, or sold? This changes the CRA role (steward or manufacturer) *(verify)*. Since ADR-0013 (2026-11-04) the hardware and documents are source-available under CC BY-NC-SA 4.0 and the owner may sell commercial licences. The open-source steward path therefore cannot be assumed; plan for the manufacturer role (RV-005, needs a lawyer).
5. Do you accept that units placed on the market need secure boot and flash encryption, or a written justification?
6. Who will be the manufacturer (legal person and postal address) on the label for the first sold units? Deferred by the owner; needed before the first supply to others (issue #36).

## 6. Review
An independent regulatory review is recommended before the architecture gate and again before test-lab booking (issue #51, issue #66). No review has been done.
