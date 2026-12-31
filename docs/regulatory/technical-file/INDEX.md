# Technical File (Technical Documentation) -- Index and Completeness Checklist

- **Status:** Draft   **Product / model / revision:**   **Baseline tag:**

The technical file is assembled from controlled documents in this repository (link, don't duplicate). Retain for **10 years**
after placing on the market *(verify per act; CRA: longer if support period is longer)*. Record the baseline (git tag) per release.

| # | Content (typical across CRA Annex VII, RED/LVD/EMCD, RoHS) | Source in repo | Status |
|---|------------------------------------------------------------|----------------|--------|
| 01 | General description: product, intended use, variants, versions, photos, markets | `01-general/` (draft: `01-general/general-description.md`) | Open |
| 01 | Applicability assessment, conformity route, responsible economic operator | `../applicability.md` | Open |
| 02 | Design & manufacturing drawings, schematics, PCB layout, BOM, assembly drawings | `hw/fabrication/<rev>/`, `mech/exports/<rev>/` | Open |
| 02 | Architecture, interface and software design descriptions; ADRs | `docs/architecture/`, `docs/decisions/` | Open |
| 02 | Requirements and traceability (incl. regulatory requirements) | `docs/requirements/`, `../compliance-matrix.md` | Open |
| 03 | Risk assessment: safety/hazards (LVD/GPSR), EMC, **cybersecurity risk assessment (CRA)** | `docs/risk/` | Open |
| 03 | Photobiological (EN 62471), thermal, fire/flammability, mechanical safety analyses; flashing-light basis (guidance record only, plan 30) | `03-risk-and-safety/` (draft: `03-risk-and-safety/flow-flash-safety-basis.md`) | Open |
| 04 | List of standards/specifications applied (with versions, full/partial application) | `04-standards-and-testing/standards-list.md` (Draft: candidates only, none applied) | Open |
| 04 | Test reports: EMC, safety, radio, EMF, environmental; pre-compliance and accredited | `04-standards-and-testing/`, `docs/verification/reports/` | Open |
| 05 | **SBOM** (machine-readable, e.g. SPDX/CycloneDX) per release | `05-cybersecurity/sbom/` | Open |
| 05 | Vulnerability handling process + coordinated disclosure policy + contact; `security.txt` | `05-cybersecurity/` (draft: `05-cybersecurity/vulnerability-handling.md`) | Open |
| 05 | Security update mechanism & support period; secure-by-default configuration; update test evidence | `05-cybersecurity/` (key management: `05-cybersecurity/key-management.md`, Draft) | Open |
| 05 | Evidence of conformity with CRA Annex I essential requirements; reporting procedure to CSIRT/ENISA | `05-cybersecurity/` | Open |
| 06 | User instructions & safety information (Annex II CRA etc.), languages, installation, end-of-support date | `06-user-information-and-labelling/` | Open |
| 06 | Labelling: type/batch/serial, manufacturer name+postal address, CE mark, WEEE symbol, ratings; label drawing | `06-user-information-and-labelling/` | Open |
| 07 | Supplier declarations: RoHS/REACH (SVHC), material declarations, component datasheets, pre-certified module certificates & grants | `07-supplier-declarations/` (list of gaps: `07-supplier-declarations/parts-status.md`, no declaration on file) | Open |
| 08 | Production controls ensuring conformity (internal production control), traceability, production test, change control | `08-production-and-quality/`; board traceability: `08-production-and-quality/board-traceability.md` (HW-024, Draft pointer, 2026-12-08) | Open |
| 08 | Records of corrective actions, field issues, vulnerability reports | `08-production-and-quality/` | Open |
| 09 | EU Declaration of Conformity (per Decision 768/2008/EC annex III format), signed | `09-declaration-of-conformity/` | Open |

## Change notes
- **2026-12-31, encryption mechanisms (SW-038, ADR-0051).** Row 04: `../../verification/reports/tls-mechanisms-board.md`, runs on a
  development board and on a PC. The user can permit old encryption for one Jenkins server. Every row stays `Open`.
- **2026-12-31, detection of a stack overflow (SW-037, ADR-0050).** Row 04: `../../verification/reports/stack-guard-board.md`, runs on a
  development board. The closed Wi-Fi library has no marks behind its buffers. Every row stays `Open`.
- **2026-12-31, script for a Jenkins plugin (TC-398).** Row 04: `../../verification/reports/jenkins-plugin-script.md`, a run on a PC without a
  Lumnal. Row 06: the user guide, troubleshooting and the Jenkins guide have the steps, as drafts. The device does not change. Every row stays `Open`.
- **2026-12-26, Wi-Fi, setup and web interface (plan 39, ADR-0047 to ADR-0049).** Regulatory check: `../compliance-matrix.md`, section "Regulatory
  check of Wi-Fi, setup and the web interface of plan 39". Row 04: a test report of runs on a PC, `../../verification/reports/sw-wifi-and-web-tests.md`.
  Row 05: `05-cybersecurity/software-components.md` lists the components of one build by hand, and `key-management.md` has the new secrets. Row 06: first
  drafts of the setup, the user guide and troubleshooting. The image for the device has no Wi-Fi. Every row stays `Open`.
- **2026-12-26, poll of Jenkins in the PC simulation (plan 38, ADR-0046).** Regulatory check: `../compliance-matrix.md`, section "Regulatory
  check of the poll of plan 38". Row 02: the design is ADR-0046 and plan 38. Row 04: a test report of runs on a PC,
  `../../verification/reports/sw-poll-unit-and-simulation-tests.md`. Row 05: `05-cybersecurity/key-management.md` has the Jenkins login and
  the certificate; no list of components exists. Row 06: the Jenkins guide is a draft. The image for the device does not have the poll. Every row stays `Open`.
- **2026-12-25, push receiver in the PC simulation (plan 36, ADR-0044).** Regulatory check: `../compliance-matrix.md`, section "Regulatory
  check of the push receiver of plan 36". Row 02: the design is ADR-0044 and plan 36. Row 04: a test report of runs on a PC,
  `../../verification/reports/sw-push-unit-and-simulation-tests.md`. Row 05, SBOM: Mbed TLS and TF-PSA-Crypto are new components; no list
  exists. The image for the device does not have the receiver. Every row stays `Open`.
- **2026-12-25, housing with a new USB side and three accessories (plan 37, ADR-0045).** Regulatory check: `../compliance-matrix.md`,
  section "Regulatory check of the housing and the accessories of plan 37". Row 02: the design data is `mech/freecad/`; no export is stored.
  Row 03: the report `../../verification/reports/mech-usb-and-accessories.md` has a calculation of tipping and of the loads, not a test.
  Row 06: the draft guide is `../../site/how-to/mount-lumnal.md`. Every row stays `Open`.
- **2026-12-25, new board stored (plan 34, ADR-0043: load switch TPS25200, new routing).** Regulatory check: `../compliance-matrix.md`,
  section "Regulatory check of the stored board of plan 34". Three drafts are new: the general description (row 01), the standards list (row 04)
  and the parts status (row 07). They collect facts and gaps. They are not evidence of conformity, so every row stays `Open`.
  Row 02: the design data is `hw/kicad/board/`. No baseline tag exists, because the board is not ordered.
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
