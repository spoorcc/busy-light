# Production control and duties after sale

- **Status:** Draft outline. **No production exists** (issue #65).
- **Date:** 2026-12-24   **Legal basis:** RED Art. 10(5), Annex II (Module A) or Annex III (Module C); CRA Art. 13(14), Annex VIII; RoHS Art. 7(e)

## 1. How each unit stays equal to the assessed design

| Control | What it protects | Source or gap |
|---------|------------------|---------------|
| Frozen design baseline: git tag, order package with hashes | Board, parts, firmware | HW-024, `board-traceability.md` |
| Approved part list; no silent substitution by the assembly shop | EMC, safety, substances | HW-026 to HW-028; instruction to the shop missing |
| Incoming check: board marking, part samples, declarations | Board, substances | missing |
| Production test for **each** unit: input current at the cap, load switch limit, LEDs, button, radio link | Safety, function | SYS-023; limits missing |
| Radio settings in the release: region, power, Bluetooth off, no test mode | RED Art. 3(2) | SYS-068, SYS-074 (Draft) |
| Security state per unit: secure boot, encryption, debug closed, unique passphrase | RED Art. 3(3), CRA | SYS-043; `../05-cybersecurity/key-management.md` |
| Serial number, label, link to board revision, firmware and date | Traceability, recall | format missing (issue #62) |
| Housing: material lot, print settings, wall thickness | Fire safety | issue #42 |
| Sample test at an interval | Drift | interval missing |
| Final inspection and release by a named person | All | person missing |

## 2. Change control

Each change gets an impact record before release: what changes; which essential requirements it touches; which tests are repeated; whether the certificate holder must be told; whether a new declaration is needed; whether it is a substantial modification under the CRA. Triggers: board, part with a safety or radio function, housing material, cap table, radio library, region setting, bootloader, accessory, standard edition.

## 3. After sale

| Duty | Basis | State |
|------|-------|-------|
| Register of complaints, non-conforming units and recalls; keep distributors informed | RED Art. 10(5) | missing |
| Corrective action, withdrawal, recall; tell the authorities if there is a risk | RED Art. 10(11) | missing |
| Accident report without undue delay through the Safety Business Gateway | GPSR Art. 20 | missing |
| Recall notice and remedy for the consumer | GPSR Art. 35 to 37 *(verify)* | missing |
| Exploited vulnerability, severe incident | CRA Art. 14 | `../05-cybersecurity/vulnerability-handling.md` section 3a |
| Support and updates to the end of the support period | CRA Art. 13(8), (9) | issue #56 |
| Answer to authorities; file in a language that they understand | (EU) 2019/1020 Art. 4 | issue #36 |

A unit that leaves the owner must be traceable to a buyer or a channel, or a recall cannot work. Keep only the data that this needs.
