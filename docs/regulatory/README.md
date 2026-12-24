# Regulatory Compliance (EU market access / CE marking)

- **Status:** Draft
- **Disclaimer:** This is engineering process, **not legal advice**. Legal texts and harmonised-standard lists change;
  every statement here marked *(verify)* must be checked against the Official Journal / current official text, and a
  qualified compliance expert or test lab should confirm the final assessment before market placement.

Goal: the product is **designed for CE marking from day one** and the **technical documentation is built as a by-product of
the normal process**, not reconstructed at the end. The repository is the technical-file source of truth.

## 0. Where to find what
| Question | Document |
|----------|----------|
| Which laws apply, which route? | `applicability.md` |
| Which essential requirements, and what is missing? | `technical-file/04-standards-and-testing/essential-requirements-checklist.md` |
| Which standards, and are they cited? | `technical-file/04-standards-and-testing/standards-list.md` |
| What can hurt a person? | `technical-file/03-risk-and-safety/product-safety-risk-assessment.md` |
| What stops it, and does that survive a fault? | `technical-file/03-risk-and-safety/safety-safeguards.md` |
| Can it disturb others, or be disturbed? | `technical-file/04-standards-and-testing/emc-assessment.md`, `technical-file/04-standards-and-testing/radio-assessment.md` |
| Which personal data, and who sees it? | `technical-file/05-cybersecurity/personal-data.md` |
| Which material needs which proof? | `technical-file/07-supplier-declarations/material-assessment.md` |
| How much power, and is it a lamp? | `technical-file/04-standards-and-testing/energy-assessment.md` |
| What can an attacker do, and what protects each asset? | `technical-file/05-cybersecurity/cybersecurity-risk-assessment.md`, `technical-file/05-cybersecurity/security-mechanisms.md` |
| Is a notified body needed, and is the file ready? | `technical-file/01-general/notified-body-dossier.md` |
| What is still unknown? | `open-issues.md` |
| Log of design checks and findings | `compliance-matrix.md` |

**Easier way in:** the documentation site shows this file by product part, by question, by date and in legal order
(`docs/site/compliance/`, plan 33), and prints it as one A4 document. Both are generated from the files in this folder.

### Update the site and the print
Edit the controlled file here. Then run one command, as often as you like:

```sh
scripts/update_compliance.sh          # pages, links, checks, tests and the PDF in build/
scripts/update_compliance.sh --site   # the same, and the complete site in build/site/
```

| What changed | What to do besides the edit |
|--------------|-----------------------------|
| A text, a score, a status, a table value, a date of assessment | Nothing. Text, figures, counts and page numbers follow |
| A new hazard, threat (C-nn), checklist line or open point | Add its ID to a part in `navigation.yaml`. The command names each one that is missing |
| A new or renamed document in `technical-file/0n-*/` | Nothing for the page. Add it to `read` of a part if that part needs it |
| A new asset (A-nn), entry point (E-nn) or mechanism (M-nn) | Nothing. The command stops if an asset has no threat or no mechanism, or if a threat names one that does not exist |
| A line in another ID table (S, G, F, N, I, B, R, L, D, P) | Nothing. The command stops if a line fits nothing, for example a hazard without a safeguard or a part record without a material group |
| A new ID table | One line in `TABLES` of `scripts/docs_compliance_tables.py`, and a rule in `faults()` |
| A legal date | Correct `dates` in `navigation.yaml`. The command stops if its `proof` is no longer in the text |
| The first test has run, a manufacturer is known, a review is done | Correct `state` in `navigation.yaml`. The command stops until that is done |
| Housing or board | Nothing. The drawing reads `mech/analysis/housing_params.py` and the board file |
| A new part of the product | Add it to `parts` in `navigation.yaml`, and its place to `CALLS` in `scripts/docs_compliance_art.py` |

Generators: `scripts/docs_compliance_data.py` and `docs_compliance_tables.py` (read and check), `docs_compliance_art.py` (drawings), `docs_compliance.py`
(pages), `build_compliance_pdf.py` (print). The CI runs the same tests and prints the PDF with each site build.

## 1. Workflow
1. **Regulatory Applicability Assessment** (`applicability.md`) -- done *before* system requirements, revisited at every
   architecture change (adding radio, battery, mains, cloud, new market...). Output: list of applicable legislation,
   conformity route (usually Module A internal production control; notified body if required), candidate standards.
2. **Regulatory requirements** become normal requirements (`SYS-/SW-/HW-/MECH-`) with a `Regulatory:` field citing the
   legal basis and standard clause. They are verified like any other requirement.
3. **Compliance matrix** (`compliance-matrix.md`): legal requirement / standard clause -> requirement ID -> TC / evidence.
4. **Pre-compliance** testing during design (EMC near-field/scan, ESD, safety checks, security testing); final accredited
   tests on a frozen design.
5. **Technical file** (`technical-file/`) kept current; reviewed at every gate. Checklist: `technical-file/INDEX.md`.
6. **Release gate:** technical file complete, compliance matrix 100 % covered, EU Declaration of Conformity drafted and
   signed by the responsible person, CE mark and labelling verified on the first article.
7. **Post-market:** vulnerability handling, incident reporting, corrective actions, support period, record retention
   (keep technical documentation and DoC for **10 years** after placing on the market; CRA: 10 years or the support period, whichever is longer).

## 2. Legislation to assess (details in `applicability.md`)
CRA (Regulation (EU) 2024/2847), RED (2014/53/EU) incl. cybersecurity delegated act (EU) 2022/30, LVD (2014/35/EU),
EMCD (2014/30/EU), RoHS (2011/65/EU), REACH, WEEE (2012/19/EU), Batteries Regulation (EU) 2023/1542, GPSR (EU) 2023/988,
Ecodesign: standby (EU) 2023/826, light sources (EU) 2019/2020, power supplies (EU) 2025/2052; packaging (EU) 2025/40;
Data Act (EU) 2023/2854; product liability (EU) 2024/2853; market surveillance (EU) 2019/1020;
photobiological safety of LEDs (EN 62471), GDPR if personal data is processed.
Note: **RED and LVD/EMCD are mutually exclusive routes** -- radio equipment is assessed under the RED; the LVD safety objectives and the EMC requirements apply through RED Art. 3(1).

## 3. Design-time rules (summary; full rules in the domain standards)
- Decide **radio / no radio, power source (SELV USB vs mains vs battery), connectivity/cloud, markets** early -- they drive the legal route.
- Prefer **pre-certified radio modules** and **certified external power supplies**: reduces scope but does not remove integrator obligations
  (system-level EMC, antenna integration, RED cybersecurity, CRA).
- EMC, safety and security are architecture-level concerns: they appear in ADRs, risk register and test plan, not as late fixes.
