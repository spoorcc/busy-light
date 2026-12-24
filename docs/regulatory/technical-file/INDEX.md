# Technical File (Technical Documentation) -- Index and Completeness Checklist

- **Status:** Draft   **Product / model / revision:** Lumnal, type not defined   **Baseline tag:** none
- **Last content pass:** 2026-12-24 (drafts for sections 01, 03 to 09; no test evidence exists). Unknowns: `../open-issues.md`.

The technical file is assembled from controlled documents in this repository (link, don't duplicate). Retain for **10 years**
after placing on the market (RED Art. 10(4), RoHS Art. 7(d)); CRA Art. 13(13): 10 years or the support period, whichever is longer. Record the baseline (git tag) per release.

| # | Content (typical across CRA Annex VII, RED/LVD/EMCD, RoHS) | Source in repo | Status |
|---|------------------------------------------------------------|----------------|--------|
| 01 | General description: product, intended use, variants, versions, photos, markets | `01-general/product-description.md` (Draft) | Open: photos, type, manufacturer missing |
| 01 | Applicability assessment, conformity route, responsible economic operator | `../applicability.md`, `01-general/notified-body-dossier.md` (Draft) | Open: manufacturer unknown |
| 02 | Design & manufacturing drawings, schematics, PCB layout, BOM, assembly drawings | `hw/fabrication/<rev>/`, `mech/exports/<rev>/` | Open |
| 02 | Architecture, interface and software design descriptions; ADRs | `docs/architecture/`, `docs/decisions/` | Open |
| 02 | Requirements and traceability (incl. regulatory requirements) | `docs/requirements/`, `../compliance-matrix.md` | Open |
| 03 | Risk assessment: safety/hazards (RED, LVD objectives, GPSR aspects), **cybersecurity risk assessment (CRA, RED Art. 3(3))** | `03-risk-and-safety/product-safety-risk-assessment.md`, `05-cybersecurity/cybersecurity-risk-assessment.md` and `05-cybersecurity/security-mechanisms.md` (Draft, steps of EN 40000-1-2), `docs/risk/` | Open: not reviewed |
| 03 | Photobiological (EN 62471), thermal, fire/flammability, mechanical safety analyses; flashing-light basis (guidance record only, plan 30) | `03-risk-and-safety/` (draft: `03-risk-and-safety/flow-flash-safety-basis.md`) | Open |
| 03 | Energy sources, safeguards, single faults | `03-risk-and-safety/safety-safeguards.md` (Draft) | Open: no fault test |
| 04 | List of standards/specifications applied (with versions, full/partial application) | `04-standards-and-testing/standards-list.md` (Draft; citation status checked 2026-12-24) | Open |
| 04 | Applicable essential requirements with the evidence for each | `04-standards-and-testing/essential-requirements-checklist.md` (Draft) | Open |
| 04 | Test reports: EMC, safety, radio, EMF, environmental; pre-compliance and accredited | plan: `04-standards-and-testing/conformity-test-plan.md` (Draft); reports: `docs/verification/reports/` | Open: no test has run |
| 04 | Assessments of radio spectrum, EMC and energy use | `04-standards-and-testing/radio-assessment.md`, `04-standards-and-testing/emc-assessment.md`, `04-standards-and-testing/energy-assessment.md` (Draft) | Open: nothing measured |
| 05 | **SBOM** (machine-readable, e.g. SPDX/CycloneDX) per release | `05-cybersecurity/sbom/` | Open |
| 05 | Vulnerability handling process + coordinated disclosure policy + contact; `security.txt` | `05-cybersecurity/` (draft: `05-cybersecurity/vulnerability-handling.md`) | Open |
| 05 | Security update mechanism & support period; secure-by-default configuration; update test evidence | `05-cybersecurity/` (key management: `05-cybersecurity/key-management.md`, Draft) | Open |
| 05 | Evidence of conformity with CRA Annex I essential requirements; reporting procedure to CSIRT/ENISA | `05-cybersecurity/cybersecurity-risk-assessment.md` section 10, `05-cybersecurity/vulnerability-handling.md` section 3a (Draft) | Open |
| 05 | Personal data inventory (RED Art. 3(3)(e)) | `05-cybersecurity/personal-data.md` (Draft) | Open: issue #61 |
| 06 | User instructions & safety information (Annex II CRA etc.), languages, installation, end-of-support date | contents: `06-user-information-and-labelling/labelling-and-user-information.md` (Draft); text: `docs/user/` | Open: manual is a placeholder |
| 06 | Labelling: type/batch/serial, manufacturer name+postal address, CE mark, WEEE symbol, ratings; label drawing | same list, sections 1 and 2 | Open: no label drawing |
| 07 | Supplier declarations: RoHS/REACH (SVHC), material declarations, component datasheets, pre-certified module certificates & grants | plan: `07-supplier-declarations/substances-and-waste.md`, `07-supplier-declarations/material-assessment.md` (Draft) | Open: no declaration collected |
| 08 | Production controls ensuring conformity (internal production control), traceability, production test, change control | `08-production-and-quality/production-control.md` (Draft outline); board traceability: `08-production-and-quality/board-traceability.md` (HW-024, Draft pointer, 2026-12-08) | Open |
| 08 | Records of corrective actions, field issues, vulnerability reports | `08-production-and-quality/production-control.md` section 3 | Open |
| 09 | EU Declaration of Conformity (per Decision 768/2008/EC annex III format), signed | `09-declaration-of-conformity/DoC-template.md` (template) | Open |

## Change notes
- **2026-12-24, first content pass on the EU product compliance file (Draft, not reviewed).** New drafts in sections 01, 03, 04, 05, 06, 07 and 08; the applicability assessment redone against the legal texts. **No row becomes `Complete`:** no test, declaration, label or review exists. Checklist by legal act: `04-standards-and-testing/essential-requirements-checklist.md`.
- **2026-12-19, plan 30 (flow-based programming; Draft, not approved).** Regulatory check: `../compliance-matrix.md`, section "Regulatory check of plan 30". One guidance record was written (`03-risk-and-safety/flow-flash-safety-basis.md`); it is not evidence of conformity. Every row stays `Open`.
- **2026-11-18, P1 board changes (HW-017 link R22, HW-010 trim T1, one-sided JLCPCB Economic PCBA, HASL lead-free).**
  Regulatory check: `../compliance-matrix.md`, section "Regulatory check of the P1 board changes (2026-11-18)". No
  technical-file evidence was produced: nothing is built or measured, so every row above stays `Open`. Gaps for the product:
  row 02, the P1 order files come from a tagged CI release, not a committed `hw/fabrication/<rev>/` (owner answer 17), so
  the tag and manifest hashes must be recorded as the design baseline; row 07, no RoHS or REACH declaration exists for the
  parts, the bare PCB (HASL lead-free) or the solder; row 04, no EMC, ESD, safety or thermal test record exists for the input path.
- **2026-12-05, plan 13 approved by the owner** (`docs/journal/2026-12-05-owner-approval-plan-13.md`; regulatory outcome (c); F10 closed as a decision item, no compliance statement follows; the compliance-matrix rows carry dated lines). No technical-file evidence was produced by the approval; every row stays `Open`.
- **2026-12-04, plan 13 (no hardware current gate; at that date Draft, not approved).** Regulatory check: `../compliance-matrix.md`, section
  "Regulatory check of plan 13 Draft 3: no hardware current gate (2026-12-04)". No technical-file evidence was produced: the check
  is a guidance record with open questions (R1 and R2 are outcome (c): EN 62368-1 and the USB Type-C text were not read), so every
  row above stays `Open`. Row 03 (safety analyses) gets the U7 and connector figures only after TC-219 and the plan 14 width table.

## Completeness gate
Before CE marking: every row `Complete`, each evidence file has a version/date/revision-under-test, and the traceability
check and compliance matrix show no gaps. Changes after release: assess whether re-testing/re-declaration is required (change impact record).
