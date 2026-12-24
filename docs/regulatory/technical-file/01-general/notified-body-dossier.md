# Conformity route and dossier for a notified body

- **Status:** Draft. No notified body or laboratory has been contacted. The choice is the owner's (issue #51).
- **Date:** 2026-12-24   **Legal basis:** RED Art. 17, 21, Annex III and Annex V (read); CRA Art. 32, Annex VIII (read)

## 1. Is a notified body needed?
**No, if** EN 300 328 V2.2.2, EN 18031-1:2024 and EN 18031-2:2024 are applied in full, within the restrictions of their citation. Then Module A is allowed for every article (Art. 17(2), (3)).

**Yes, mandatory,** for the article concerned, if one of these happens (Art. 17(4)):
- a clause of these three standards is not applied or is applied in part;
- a citation is withdrawn or restricted so that it no longer covers the product;
- the password rule of the EN 18031 citation cannot be kept.

| Option | For | Against |
|--------|-----|---------|
| 1. Module A for all | Lowest cost and time; the owner controls the evidence | No outside view on safety, where **no** cited standard exists |
| 2. **Module B + C for Art. 3(1)(a), 3(1)(b), 3(2); Module A for 3(3)** (recommendation) | Outside examination of the weakest arguments: software current cap, printed housing, exposure at contact, reuse of module data | Cost; the certificate must be kept current after each relevant change |
| 3. Module B + C for all, including 3(3)(d), (e) | One certificate; useful until 11 June 2028 for the CRA | Fewer bodies cover 3(3); a security update may need a review each time |
| 4. Module H | Good for many products | Needs a certified quality system; not proportionate |

Reason for option 2: the design has two arguments that a manufacturer should not judge alone, and it has no in-house laboratory. Option 1 stays possible if a laboratory gives a written safety report. A cost estimate does not exist; quotations are needed.

A module certificate is input to the file. It does not cover the product: the antenna surroundings, the housing, the LED currents and the firmware settings are different.

## 2. Contents of the application (RED Annex III, Module B)

| Item asked for | Where | State |
|----------------|-------|-------|
| Name and address of the manufacturer, and of the authorised representative | -- | **Missing** (issue #36) |
| Written declaration that the same application is not lodged with another body | to sign with the application | Missing |
| Technical documentation of Annex V | table below | Incomplete |
| Adequate analysis and assessment of the risks | `../03-risk-and-safety/product-safety-risk-assessment.md`, `../05-cybersecurity/cybersecurity-risk-assessment.md` | Draft, not reviewed |
| Applicable requirements, and the design, manufacture and operation as far as relevant | `../04-standards-and-testing/essential-requirements-checklist.md` | Draft |
| Supporting evidence for solutions where cited standards were not applied in full | test reports, analyses | **Missing** (no test has run) |

## 3. Technical documentation (RED Annex V)

| Annex V | Content | Where | State |
|---------|---------|-------|-------|
| (a) | General description | `product-description.md` | Draft |
| (a)(i) | Photographs or illustrations: outside, marking, inside | -- | Missing |
| (a)(ii) | Firmware or software versions that affect conformity | release records, SBOM | Missing: no release |
| (a)(iii) | User information and installation instructions | `docs/user/`, list in `../06-user-information-and-labelling/labelling-and-user-information.md` | Missing: manual is a placeholder |
| (b) | Design and manufacturing drawings, schemes of components, sub-assemblies, circuits | `hw/kicad/`, `mech/`, release packages | Prototype only |
| (c) | Descriptions to understand them and the operation | `docs/architecture/`, `docs/decisions/` | Draft |
| (d) | List of cited standards applied in full or part, and the solutions otherwise | `../04-standards-and-testing/standards-list.md` | Draft |
| (e) | Copy of the EU declaration of conformity | `../09-declaration-of-conformity/DoC-template.md` | Template |
| (f) | EU-type examination certificate and annexes, if Module B is used | -- | Missing |
| (g) | Results of design calculations and examinations | `docs/verification/reports/`, `hw/sim/` | Partly: hardware analyses only |
| (h) | Test reports | `../04-standards-and-testing/conformity-test-plan.md` | **Missing** |
| (i) | How Art. 10(2) is met; whether Art. 10(10) packaging information applies | checklist section 3; labelling list | Draft |

The CRA adds (Annex VII): vulnerability handling, cybersecurity risk assessment, reason for the support period, SBOM on request. One single file can serve several acts (CRA Art. 31(3)).

## 4. Readiness

**The file is not ready for an application.** Blocking items, in the order in which they hold up other work:
1. Manufacturer entity (issue #36).
2. Housing material and safety classification (issue #42, issue #40).
3. Over-voltage decision (issue #41).
4. Approval of the draft requirements (issue #39).
5. Product firmware with the EU radio settings and the test modes (issue #48, issue #64).
6. Product board and housing revision, frozen.
7. Test reports.
8. Manual, label, declaration.

## 5. Questions for the first contact with a body or laboratory
1. For which RED articles are you notified? Do you also cover Art. 3(3)(d) and (e)?
2. Which edition of EN IEC 62368-1 do you accept, and is your accreditation on it?
3. Do you accept a hardware limit of 1.72 A at 5 V as PS1? What do you ask for the circuit before the switch?
4. What do you ask of a housing made by 3D printing? Is a material certificate enough, or do you test the printed wall?
5. Which parts of the module report do you accept for EN 300 328 when the antenna surroundings change?
6. Do you accept the low-power exclusion for contact with a finger?
7. Do you see the product as multimedia equipment (EN 55032, EN 55035) or as lighting equipment?
8. In which language must the file be? (CRA Art. 31(4) and RED practice: a language that you accept.)
9. How do you handle firmware updates after the certificate?

Notified bodies are listed in the NANDO database of the Commission. It was not consulted.
