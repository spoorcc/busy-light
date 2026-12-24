# Labelling and user information: list of contents

- **Status:** Draft. **No label drawing and no manual exist.** This is a content list, not user text.
- **Date:** 2026-12-24   **Requirements:** SYS-069, SYS-070 (Draft)   **Verification:** TC-376, TC-377
- **Origin:** based on the draft of 2026-11-10 in pull request 15; articles checked against the legal texts, except where *(verify)* stands.

## 1. On the unit

The label area is [20] x [20] mm on the back, or a circle of [21] mm (MECH-006). It already holds the unit identifier, the passphrase and a QR code. **All items below may not fit** (issue #62).

| # | Item | Legal basis | If it does not fit |
|---|------|-------------|--------------------|
| U1 | CE marking, visible, legible, indelible; 5 mm or higher unless the size of the unit does not allow it | RED Art. 19, 20; RoHS Art. 15; CRA Art. 30 | Packaging and documents, only if the nature of the unit does not allow it |
| U2 | Type and batch or serial number | RED Art. 10(6); CRA Art. 13(15) | Packaging or document |
| U3 | Manufacturer name, trade name or mark, and one postal address; e-mail or web address (CRA) | RED Art. 10(7); CRA Art. 13(16) | Packaging or document |
| U4 | Crossed-out wheeled bin, EN 50419 | WEEE Art. 14(4) | Packaging, instructions and warranty, in exceptional cases for size or function |
| U5 | Rating: 5 V DC symbol, [1.5] A | EN IEC 62368-1 *(verify)* | -- |
| U6 | Unit identifier, passphrase, QR code | Product design (ADR-0006, SYS-013) | Must stay on the unit |
| U7 | Notified body number | RED Art. 20 | **Only for Module H.** Not for Module B + C |
| U8 | "Prototype, not for sale or field use" | Project rule | Prototypes only, and **no CE marking on them** |

## 2. On the packaging

| # | Item | Legal basis |
|---|------|-------------|
| P1 | CE marking | RED Art. 20(1) |
| P2 | U2, U3, U4 if they are not on the unit | as above |
| P3 | Country restrictions pictogram, if a restriction exists | RED Art. 10(10). None is expected for 2.4 GHz Wi-Fi *(verify at release)* |
| P4 | Packaging identification and the name and address of its manufacturer | PPWR Art. 15 |
| P5 | Harmonised material label | PPWR Art. 12, from 12 Aug 2028 or later |
| P6 | End of the support period, month and year, at the time of purchase | CRA Art. 13(19) |
| P7 | "No charger and no cable included" | Fair information; keeps (EU) 2025/2052 out |

## 3. In the manual

Language: easily understood by users, as each member state decides (issue #37).

| # | Content | Legal basis or risk |
|---|---------|---------------------|
| M1 | Intended purpose, intended environment, main functions, security properties | RED Art. 10(8); CRA Annex II (4) |
| M2 | Manufacturer name, address, e-mail or web address | CRA Annex II (1) |
| M3 | Contact for vulnerability reports and the disclosure policy | CRA Annex II (2) |
| M4 | Product name, type, unique identification | CRA Annex II (3) |
| M5 | Frequency band and highest radio power in that band | RED Art. 10(8)(a), (b) |
| M6 | Simplified EU declaration of conformity with the exact internet address, or the full text | RED Art. 10(9), Annex VII; CRA Annex II (6) |
| M7 | Circumstances that can cause a cybersecurity risk (open network, plain HTTP, unknown flow files, lost label) | CRA Annex II (5) |
| M8 | Type of security support and end date | CRA Annex II (7) |
| M9 | Secure first use; effect of changes on security; how to install updates; how to turn off automatic updates; secure removal of data; information for integrators | CRA Annex II (8) |
| M10 | Where the SBOM is, if it is given to users | CRA Annex II (9) |
| M11 | Supply: 5 V USB-C source that conforms to EN IEC 62368-1, limited power; rated input | H-02, H-03 |
| M12 | Do not cover; highest ambient temperature; indoor and dry use; how to clean | H-02, H-04, H-05, H-12 |
| M13 | Not a toy; keep away from small children; small parts | H-10 |
| M14 | Flashing light warning; how to reduce brightness | H-06, H-07, SYS-063 |
| M15 | "Lumnal is an indicator. It is not a safety-rated alarm." | H-13, SYS-049 |
| M16 | Mounting: permitted accessories, orientation, highest place | H-09 |
| M17 | Do not open, modify or print a housing from another material | H-02, H-14 |
| M18 | Distance to the body, only if the assessment asks for it | H-08 |
| M19 | Separate collection, take-back, effect of substances, delete personal data first, meaning of the bin symbol | WEEE Art. 14(2) |
| M20 | Substances of the Candidate List above 0.1 %, if any | REACH Art. 33 *(verify)* |
| M21 | Power in standby and networked standby; time to reach them; how to change the time, with a warning about the energy, if in scope | (EU) 2023/826 Annex III |
| M22 | Which data the device stores and who can see it | Data Act Art. 3(2), data protection by design (issue #61) |
| M23 | The USB-C cable: at most 3 m long; the type of charger | EN 301 489-1 clauses 9.4 and 9.5; EN IEC 62368-1 *(verify)* |
| M24 | The ring turns off by itself, except one weak LED: look at its colour, because a dark ring does not mean that nothing is wrong; the button turns it fully dark, and then a new failure does not light it; how to set the flash rate and "no flashing" | SYS-082, SYS-083; hazards H-07 and H-13 |

## 4. In the online offer (distance sale)

Name, postal and electronic address of the manufacturer; picture, type and identifier; warnings and safety information in the language of the market (GPSR Art. 19, which stays applicable). End of support (CRA). WEEE and packaging register numbers where national law asks for them *(verify)*.

## 5. Who writes it
The user text follows `docs/standards/writing.md` and the skill `write-user-docs`. Values that are not verified are not written in a manual.
