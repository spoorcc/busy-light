# Product safety risk assessment

- **Status:** Draft. Not reviewed. The owner has not accepted the risk criteria, any score or any residual risk (issue #38).
- **Date:** 2026-12-24   **Written by:** the assistant   **Owner / approver:** Ben Spoor   **Independent reviewer:** none yet
- **Legal basis:** Directive 2014/53/EU (RED) Art. 3(1)(a), Art. 17(1), Annex III (Module B) point 3 and Annex V. Residual aspects: Regulation (EU) 2023/988 (GPSR) Art. 6 as a checklist.
- **Design state assessed:** requirements, accepted ADRs, the stored prototype board (ADR-0027, ADR-0030) and part datasheets. **No product board, product housing or product firmware exists. No test has run. Every score is a judgement.**
- **Origin:** the method and several hazards come from the unmerged draft of 2026-11-10 in pull request 15, redone for the present design and checked against the legal texts.

This document covers harm to persons, domestic animals and property. The cybersecurity risk assessment is `../05-cybersecurity/cybersecurity-risk-assessment.md`; a security event that can cause physical harm is covered here as a cause. `safety-safeguards.md` shows the energy sources, each safeguard and the single faults.

## 1. Limits of the product

| Aspect | Basis for this assessment | Source |
|--------|---------------------------|--------|
| Function | Shows a status with 36 RGB LEDs; one button; Wi-Fi 2.4 GHz; configuration by a web interface | SYS-001, SYS-012, SYS-017 |
| Intended use | Indoor, dry, on a desk, a stand or a wall plate, in an office or a home, always powered | RAA-001; NEED-022 |
| Intended users | Adults without technical training and professionals | NEED-016; to confirm in issue #37 |
| Persons who can be near it | Children, elderly persons, persons with photosensitive epilepsy, pets | foreseeable in a home |
| Supply | A USB-C source and cable of the user, 5 V. **No supply and no cable in the box** | SYS-020 |
| Highest input power | 2.5 W at the default cap (500 mA); 4.25 W at the interim cap (850 mA); 6.75 W at the top cap (1350 mA); up to 8.6 W at the load switch limit (1.72 A at 5 V) after a firmware fault | SW-011, HW-020 |
| Size, housing | 65.5 mm diameter; PETG, printed, for the prototype. The material of sold units is not chosen | SYS-028, ADR-0011, issue #42 |
| Ambient | [35] degC maximum is a working value from HW-013; no rated range is approved | issue #43 |
| Life | 5 years after the last unit is a support promise, not a safety life | SYS-045 |
| Excluded uses | Safety alarm, outdoor or wet use, play, medical use, vehicles | SYS-049 |

### 1.1 Reasonably foreseeable misuse

RED Art. 17(1) asks for an assessment under reasonably foreseeable conditions as well as the intended ones.

| # | Misuse | Hazards |
|---|--------|---------|
| M1 | Poor, damaged or faulty charger or cable; a source that applies 9 V to 20 V by fault | H-02, H-03 |
| M2 | Covered by paper or cloth, in the sun, on a warm device, in a closed cabinet | H-02, H-04, H-05 |
| M3 | A child plays with it: it is ball-sized, round, colourful and lit | H-07, H-10, H-11 |
| M4 | People rely on it as an alarm or as proof that something is safe | H-13 |
| M5 | Mounted above a person with a home-made, damaged or wrong accessory | H-09 |
| M6 | Opened, repaired or modified; housing printed again by the user from another material | H-02, H-10, H-11 |
| M7 | Viewed from close range in a dark room at the highest brightness | H-06, H-07 |
| M8 | Flow from an unknown person, or software from an attacker, drives the light | H-02, H-07 |
| M9 | A drink is spilled on it; used in a bathroom or outdoors; cleaned with a wet cloth while powered | H-12 |
| M10 | Held in the hand, worn or put in a pocket while it transmits | H-08, H-04 |

## 2. Method

The steps follow the general sequence of ISO/IEC Guide 51 and EN ISO 12100: limits of the product, hazard identification, estimation, evaluation, reduction, and evaluation again. Neither text was read for this document. Hazards were found by four passes: the energy sources of EN IEC 62368-1 (electrical, power and fire, substances, mechanical, thermal, radiation; standard not read, issue #40); each safety objective of LVD Annex I (section 5); the aspects of GPSR Art. 6; and the risk register.

Risk reduction uses this order: (1) design that removes the hazard, (2) protective measure, (3) information to the user. Information alone is never the only measure for severity 4 or 5.

| Score | Severity | Likelihood over the life, with the measures that exist today |
|-------|----------|-------------------------------------------------------------|
| 1 | Discomfort | Needs several independent faults |
| 2 | Minor injury, first aid | Unlikely: one fault or a rare condition |
| 3 | Injury that needs treatment; damage to the unit or furniture | Possible: some units or users |
| 4 | Serious or lasting injury; property damage | Likely in normal use |
| 5 | Life-threatening; fire beyond the product | Almost certain |

Severity and likelihood use the same 1 to 5 scale as the risk register. **Proposed criteria (owner decision, issue #38):**

- Low (1 to 4): acceptable.
- Medium (5 to 9): acceptable only if reduced as far as practicable and accepted by the owner in writing.
- High (10 to 25): not acceptable for a unit on the market.
- Severity 5 always needs a design measure.
- A target score counts only after its test case has recorded evidence. Until then the initial score stands.

## 3. Hazards, initial risk and control

"Target" is the score expected after the named measures are verified. It is not a result.

| ID | Hazard and harm | Main causes | Initial S x L | Control measures | Verification | Target | Register |
|----|-----------------|-------------|---------------|------------------|--------------|--------|----------|
| H-01 | Electric shock | Touch of live parts, housing open | 1 x 1 = 1 Low | All circuits nominal 5 V; a faulty source with 20 V stays far below 60 V DC. The user's supply must isolate from the mains (information) | TC-372 table | 1 | -- |
| H-02 | Fire starts in the board or housing and spreads | Short circuit on VBUS before the load switch (no fuse); load switch fails short; firmware fault, wrong current model or hostile image holds the highest load; housing without a flammability rating; covered unit | 5 x 2 = **10 High** | Load switch limit 1.45 A to 1.72 A (HW-020); firmware cap (SW-011) with restart to the lowest cap (SW-010); classification and single-fault tests (SYS-065); rated housing (MECH-016); track and connector rating; signed firmware (SYS-029, SYS-043) | TC-372, TC-383, TC-219, TC-213 | 5 x 1 = 5 | RISK-068, RISK-003, RISK-057, RISK-058 |
| H-03 | Over-voltage from the source: parts overheat, then H-02 or H-04 | Faulty or non-compliant source, cable or hub applies more than 5.5 V | 4 x 2 = **8 Medium** | **No design measure for a lasting over-voltage.** TVS1 is for short pulses. Decision needed (issue #41) | TC-372 | open | RISK-073, RISK-046, RISK-056 |
| H-04 | Skin burn from the surface or the USB plug | High cap in a warm room; covered unit; firmware fault. Estimate in section 4.1: 58 degC to 97 degC at 35 degC ambient, from the default cap to the top cap | 2 x 4 = **8 Medium** | Limit for touchable surfaces (SYS-066); top cap stays locked until TC-213; cap lowered if the test fails; housing design | TC-373, TC-213 | 2 x 2 = 4 | RISK-069 |
| H-05 | Housing softens and exposes parts or falls from its mount | Same causes as H-04 with PETG | 3 x 3 = **9 Medium** | MECH-005 margin; material choice (issue #42) | TC-305, TC-213 | 3 x 1 = 3 | RISK-005, RISK-039 |
| H-06 | Eye hazard (blue light) or strong glare | Full output at 200 mm or less in the dark. Estimate in section 4.3: bare LEDs near the limit of the exempt group | 2 x 2 = 4 Low | Current cap; diffuser; dim default; assessment to EN 62471 (SYS-075) | TC-385 | 2 x 1 = 2 | RISK-021 |
| H-07 | Epileptic seizure from flashing light | User-built or imported flow; firmware fault; device patterns | 5 x 2 = **10 High** | Flash limit on the final frame that no flow can change (SYS-057); event limits (SW-020); warning in the manual (SYS-063). The numbers are not confirmed by a read standard (issue #46) | TC-354 | 5 x 1 = 5 | RISK-062 |
| H-08 | Radio-frequency exposure above the public limits | Body or hand at the housing while Wi-Fi transmits; wrong power setting | 2 x 2 = 4 Low | EU power limit (SYS-068); exposure assessment (SYS-067). Section 4.2: the low-power exclusion looks reachable | TC-374, TC-375 | 2 x 1 = 2 | RISK-071 |
| H-09 | Unit falls on a person | Bayonet lug creeps or breaks; wrong accessory; heat | 2 x 3 = 6 Medium | Mount retention (MECH-007); accessory limits in the manual. Mass is low | TC-307 | 2 x 2 = 4 | RISK-039 |
| H-10 | Choking on a small part | Button disc, lid, feet or accessory comes loose near a small child | 5 x 2 = **10 High** | No part that fits the small-parts cylinder comes loose after drop and pull tests (MECH-017); warning; not presented as a toy (issue #44) | TC-384 | 5 x 1 = 5 | RISK-070 |
| H-11 | Cut, pinch; trip over the cable | Sharp printed edge or broken housing; loose cable; unit pulled from the desk | 2 x 2 = 4 Low | Edge check and drop test (MECH-017); cable note in the manual | TC-384 | 2 x 1 = 2 | -- |
| H-12 | Liquid gets in: heating, corrosion, short circuit | Spill, wet cleaning, damp room | 3 x 3 = **9 Medium** | Indoor, dry use only; single-fault result of SYS-065 with bridged parts; cleaning instruction. No enclosure rating is claimed | TC-372, TC-377 | 3 x 2 = 6 | RISK-072 |
| H-13 | A person relies on a wrong, late or frozen indication | Dead source, hang, update, blocked network; use as an alarm | 4 x 2 = **8 Medium** | Statement SYS-049; stale and fault indications (SYS-010, SYS-033, SYS-058); start in "unknown" (SYS-011); restart (SYS-027) | TC-010, TC-033, TC-377 | 4 x 1 = 4 | RISK-001, RISK-002, RISK-060, RISK-064 |
| H-14 | Harmful substance in contact with the skin or released | Restricted substance in a part, solder, plastic, ink or the user's own print material | 3 x 2 = 6 Medium | Declarations per part and material (HW-030) | TC-382 | 3 x 1 = 3 | RISK-076 |
| H-15 | Unsafe behaviour after an update or an attack | Faulty or hostile firmware raises current, heat, flash rate or radio power | 5 x 2 = **10 High** | Signed images only (SYS-029); secure boot (SYS-043); hardware current ceiling (HW-020); **the remaining hazard at that ceiling must pass the tests of SYS-065 and SYS-066, because software is then not a safeguard** | TC-372, TC-373, TC-043 | 5 x 1 = 5 | RISK-057, RISK-006 |

Hazards considered and not present: mains voltage, battery fire, moving parts, laser, sound pressure, X-ray, explosive atmosphere, stored energy after removal of the supply (about 100 uF at 5 V, near 1 mJ).

## 4. Supporting estimates

Hand calculations to find out which hazards need attention. **They are not evidence for conformity.** Values marked *(verify)* are from memory, not from a read text.

### 4.1 Surface temperature

Model: a closed cylinder, 65.5 mm diameter and 20 mm high (height assumed), outer area 0.0109 m2, all input power becomes heat, all faces free in still air, combined heat transfer coefficient 10 to 15 W/(m2 K) (assumed). No hot spots, so local values are higher; one face on a desk makes it worse; emitted light makes it slightly better.

| Input current at 5 V | Power | Rise | Mean surface at 35 degC ambient |
|----------------------|-------|------|---------------------------------|
| 0.50 A (default cap) | 2.5 W | 15 to 23 K | 50 to 58 degC |
| 0.85 A (interim cap) | 4.25 W | 26 to 39 K | 61 to 74 degC |
| 1.35 A (top cap) | 6.75 W | 41 to 62 K | 76 to 97 degC |
| 1.72 A (load switch limit, fault) | 8.6 W | 53 to 79 K | 88 to 114 degC |

**Meaning.** A plastic surface that is touched for a short time has a limit in the order of 60 to 77 degC *(verify, EN IEC 62368-1 touch temperature table)*. PETG softens near 70 to 80 degC *(verify)*. The interim cap and the top cap can therefore fail both limits in a sealed housing at 35 degC. This is a reason to keep the top cap locked, and to test the interim cap before anyone uses it in the closed housing. Tracked in issue #43.

### 4.2 Radio-frequency exposure

Input: the EU-type examination certificate E1177-210536 of the module maker for "ESP32-C3-MINI-1" (NB 1177, 2 June 2021, read) gives 19.99 dBm EIRP for 802.11g/n with an antenna gain of 3.96 dBi. The conducted power is therefore about 16.0 dBm, or 40 mW.

- Far field at 20 cm: 100 mW / (4 pi x 0.2^2 m2) = 0.20 W/m2. The reference level for the general public is 10 W/m2 *(verify, Recommendation 1999/519/EC)*. The margin is a factor of 50.
- 10 W/m2 is reached at 2.8 cm. A finger on the button is closer, and the far-field formula is not valid there.
- Low-power route: if the average power is 20 mW or less, the basic restriction for head and trunk (2 W/kg in 10 g) cannot be exceeded: 2 W/kg x 0.01 kg = 20 mW. For the limbs (4 W/kg) the value is 40 mW *(verify, EN 62479 and EN 50663)*. A transmit duty cycle of 50 % or less gives 20 mW from 40 mW. A poll each 5 s to 300 s (SYS-006) uses far less.

**Meaning.** The low-power exclusion looks reachable without a minimum distance if SYS-068 limits the power and the duty cycle is measured. Tracked in issue #47.

### 4.3 Light output

LED datasheet WS2812B-2020-V6 at 12 mA per channel, typical: red 340, green 850, blue 260 mcd. Assumed: a Lambertian emitter, no loss in the diffuser. One LED at full white gives 1.45 cd x pi = 4.6 lm for 36 mA, so 127 lm/A. The maximum bin doubles it.

| LED budget (SW-011) | Typical flux | Maximum bin |
|---------------------|--------------|-------------|
| 46.4 mA (default cap) | 6 lm | 12 lm |
| 396.4 mA (interim cap) | 50 lm | 100 lm |
| 896.4 mA (top cap) | 113 lm | 227 lm |

- **Lighting ecodesign:** the lower limit of a "light source" is 60 lm. The product can pass it above the default cap (issue #58).
- **Blue light:** at 12 mA one blue LED gives about 0.26 cd / 62 lm/W = 4.2 mW/sr *(efficacy at 470 nm from memory)*. With five LEDs in the 100 mrad field of view at 200 mm (20 mm circle) and a hazard weight of 0.62 the radiance is about 41 W/(m2 sr), or 83 for the maximum bin. The limit of the exempt group is 100 W/(m2 sr) *(verify, EN 62471)*. The margin is small for bare LEDs, larger behind a diffuser (issue #45).

## 5. Check against the safety objectives of LVD Annex I

RED Art. 3(1)(a) applies these objectives with no voltage limit. The text was read.

| Objective | Subject | Covered by |
|-----------|---------|------------|
| 1(a) | Characteristics for safe use are marked or in a document | SYS-069, SYS-070 |
| 1(b) | Safe and proper assembly and connection | One USB-C connector, no other assembly by the user |
| 1(c) | Protection against the hazards of points 2 and 3 when used and maintained as intended | This assessment |
| 2(a) | Injury by direct or indirect electrical contact | H-01 |
| 2(b) | Dangerous temperatures, arcs, radiation | H-02, H-04, H-06, H-08 |
| 2(c) | Non-electrical dangers that experience shows | H-07, H-09 to H-14 |
| 2(d) | Insulation suitable for foreseeable conditions | H-01: functional insulation only; the user's supply gives the isolation from the mains |
| 3(a) | Mechanical requirements | H-05, H-09, H-10, H-11 |
| 3(b) | Resistance to non-mechanical influences in the expected environment | H-04, H-05, H-12 |
| 3(c) | No danger in foreseeable overload | H-02, H-03, H-15 |

GPSR Art. 6 aspects used as a second checklist: effect on other products (EMC, SYS-064); presentation, labels and warnings (SYS-069, SYS-070); vulnerable consumers (H-07, H-10); appearance that invites a child to play (H-10); cybersecurity needed for safety (H-15); functions that change by update or by a user flow (H-07, H-15).

## 6. Evaluation

| Class, initial | Items |
|----------------|-------|
| High | H-02 fire, H-07 seizure, H-10 choking, H-15 unsafe after update or attack |
| Medium | H-03, H-04, H-05, H-09, H-12, H-13, H-14 |
| Low | H-01, H-06, H-08, H-11 |

1. **No risk is shown as reduced.** No test case has evidence.
2. **The design cannot go to an assessment with the current current-limiting argument.** A laboratory will ask why firmware is a safeguard. The strongest answer is to show that the unit is safe at the hardware ceiling of 1.72 A. That needs a rated housing and a passed fault test, or a lower hardware ceiling.
3. **H-03 has no measure.** It feeds H-02.
4. **H-10 was missing from the risk register.** The size and look of the product make it relevant.
5. **Residual risks for the owner to accept or reject** after evidence exists: H-02, H-07, H-10, H-12, H-15.

## 7. Actions

| # | Action | Closes | Tracked in |
|---|--------|--------|------------|
| A1 | Accept or change the risk criteria | section 2 | issue #38 |
| A2 | Obtain EN IEC 62368-1, classify each circuit, write the fault list | H-01, H-02, H-15 | issue #40 |
| A3 | Decide the protection against over-voltage | H-03 | issue #41 |
| A4 | Choose the material and process of the product housing | H-02, H-05 | issue #42 |
| A5 | Measure surface and part temperatures; fix the rated ambient | H-04, H-05 | issue #43 |
| A6 | Check loose parts and the toy-like look | H-10, H-11 | issue #44 |
| A7 | Confirm the flash limit against a read text | H-07 | issue #46 |
| A8 | Assess the optical radiation | H-06 | issue #45 |
| A9 | Assess the RF exposure | H-08 | issue #47 |
| A10 | Independent review by a competent person | all | issue #51 |

## 8. Information that the risk control needs

The list of texts is in `../06-user-information-and-labelling/labelling-and-user-information.md`. Safety items from this assessment: supply type and rating (H-02, H-03); do not cover, ambient limit (H-02, H-04); indoor and dry use, cleaning (H-12); not a toy, small parts (H-10); flashing light (H-07); not an alarm (H-13); accessories and mounting (H-09); do not open or modify, or print the housing from another material (H-02).

## 9. When to do this again

At each gate; when a board, housing, supply concept, radio setting, LED, accessory or user-programmable function changes; when a test result differs from a score; when a complaint, accident or security event is reported.
