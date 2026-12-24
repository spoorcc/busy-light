# Conformity test plan

- **Status:** Draft. **No test has run. No laboratory has been asked** (issue #51).
- **Date:** 2026-12-24   **Written by:** the assistant   **Owner / approver:** Ben Spoor
- **Origin:** based on the draft of 2026-11-10 in pull request 15.

The general verification plan is `docs/verification/test-plan.md`. This plan covers the regulatory part.

## 1. Equipment under test

| Item | Definition |
|------|------------|
| Product | Released hardware revision, final housing material, release firmware. The prototype board is not a valid sample for final tests |
| Supply | Named USB-C charger and cable, each with its own conformity documents; a second set-up with a computer port |
| Worst case | Highest cap that is unlocked in the release (SW-011). **A later unlock of the top cap makes the EMC, safety and thermal tests invalid** |
| Accessories | Each accessory that is sold |
| Samples | To agree. Working figure: 3 for fault tests, 2 for EMC and radio, 1 for cybersecurity, 1 reserve |

Test modes in the firmware (SYS-074, Draft; issue #64):

| Mode | Function | Used for |
|------|----------|----------|
| A | Normal use, Wi-Fi traffic, moving pattern | EMC, immunity, cybersecurity |
| B | All LEDs at the cap in force, highest Wi-Fi traffic | Emission, thermal, optical |
| C | Fixed channel and modulation, continuous transmission | EN 300 328, exposure |
| D | Receive only, light on | Unwanted emission in receive mode |
| E | Ring off, network connected | Networked standby |
| F | Cap removed: load up to the load switch limit | Fault tests of SYS-065 and SYS-066 |

Mode F and mode C must not be reachable in a release image.

## 2. Ports

| Port | Expected phenomena | Expected not to apply |
|------|--------------------|-----------------------|
| Enclosure | Radiated emission, radiated field, electrostatic discharge | -- |
| DC power (USB-C, cable at most 3 m) | Conducted emission at the mains side of the named charger, if the laboratory agrees | Fast transients and conducted field: EN 301 489-1 asks for them only when the cable may be longer than 3 m (read). The manual states the limit |
| Signal (USB data; programming only) | Electrostatic discharge | Same reason |
| Antenna | Integral, no connector: radiated methods | Conducted methods, except on a prepared sample |

## 3. Tests and assessments

| # | Subject | Standard | By | Test case | Pass criterion |
|---|---------|----------|----|-----------|----------------|
| T1 | Energy classes; the single faults of `../03-risk-and-safety/safety-safeguards.md` section 5 | EN IEC 62368-1 | Own work, then laboratory | TC-372, TC-394 | Classes as declared; no flame, no molten metal |
| T2 | Temperatures of parts and surfaces | EN IEC 62368-1 | Own work, then laboratory | TC-213, TC-373 | Below part ratings and touch limits |
| T3 | Flammability of housing and board | EN IEC 60695-11-10 or material certificate | Supplier or laboratory | TC-383 | Class that T1 asks for, at the used wall thickness and process |
| T4 | Mechanical: drop, pull, edges, small parts, mounting | EN IEC 62368-1; EN 71-1 cylinder as method | Own work | TC-384, TC-307, TC-308 | No small part comes loose |
| T5 | Optical radiation, flux, chromaticity | EN 62471; (EU) 2019/2020 | Laboratory | TC-385 | Exempt group; flux value known |
| T6 | Flash rate | Working basis of SYS-057 | Own work | TC-354 | At most [3] flashes in one second |
| T7 | RF exposure | EN 50663 or EN IEC 62311 | Own calculation, reviewed by the laboratory | TC-374 | Within the public limits at contact |
| T8 | Emission | EN 55032 class B, EN 301 489-17, and EN 300 328 clauses 4.3.2.9 and 4.3.2.10 for the housing | Pre-scan, then accredited laboratory | TC-371 | Below both limits, light on, in transmit and receive mode; [6] dB margin in the pre-scan |
| T9 | Immunity | EN 55035, EN 301 489-17 | Accredited laboratory | TC-371 | Criteria of `emc-assessment.md` section 1 |
| T10 | Radio | EN 300 328 V2.2.2 | Module report plus accredited laboratory | TC-375 | At most 20 dBm EIRP; all applicable clauses |
| T11 | Cybersecurity, RED | EN 18031-1, EN 18031-2 | Own work; laboratory optional | per clause | Each decision tree ends in "pass" or "not applicable" with a reason |
| T12 | Cybersecurity, CRA | CRA Annex I | Own work | per letter | Each letter has evidence or a reason |
| T13 | Substances | EN IEC 63000 | Own work | TC-382 | A valid declaration for each part and material |
| T14 | Standby and networked standby | EN 50643 | Own work, then laboratory | TC-378 | At most 2.00 W with the network connected and with the network lost |
| T15 | Marking and user information | RED Art. 10, 20 and others | Own work | TC-376, TC-377 | Each item of the list is present |

## 4. Sequence

1. **Now, on paper:** choose the safety edition; classify circuits; choose the housing material; decide the over-voltage protection; ask two laboratories for a quotation and an opinion on sections 1 and 2.
2. **Prototype board, for learning only:** thermal run at each cap; ESD trial; near-field scan; standby power; light output.
3. **First product revision:** T1 to T7, T14 as own work; T8 pre-scan.
4. **Frozen design:** accredited T1, T2, T5, T8, T9, T10; then T11 to T15.
5. **After a change:** a change impact record names the tests to repeat (board, housing, radio library, cap table, accessory).

## 5. Reports

Each report names the hardware revision, firmware version, sample serial numbers, supply and cable, standard editions, laboratory and accreditation, date and result. Own reports go to `docs/verification/reports/`; laboratory reports to this folder. Own results are "pre-compliance" and are never the only evidence for Art. 3(2).
