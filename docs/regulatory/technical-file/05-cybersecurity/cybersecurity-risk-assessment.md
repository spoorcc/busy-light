# Cybersecurity risk assessment and requirement mapping

- **Status:** Draft. Not reviewed. Design state only: **no product firmware exists, no security test has run.**
- **Date:** 2026-12-24   **Written by:** the assistant   **Owner / approver:** Ben Spoor
- **Legal basis:** CRA (EU) 2024/2847 Art. 13(2) to (4), Annex I, Annex VII point 3 (read); RED Art. 3(3)(d), (e) with Delegated Regulation (EU) 2022/30 (read). EN 18031 texts **not read** (issue #52).
- **Update:** at each release, during the whole support period, and after each reported vulnerability.

## 1. Product, purpose and environment
Lumnal is a status light with Wi-Fi. It shows data; it controls nothing. It is used in a home or office network that can hold hostile or infected devices. It is visible and can be touched by visitors. It can stay in use for years without attention. There is no Lumnal cloud service. Foreseeable misuse: the access point is left open for a long time; plain-HTTP sources; the unit is sold second-hand without a reset; a flow file from an unknown person is imported.

Expected time in use: at least the support period of 5 years (issue #56).

## 2. Assets

| ID | Asset | Need |
|----|-------|------|
| A1 | Wi-Fi credentials of the user | Confidentiality |
| A2 | Source credentials: Jenkins user and token, Teams account token, push token | Confidentiality, integrity |
| A3 | Personal data: Jenkins user name, Teams presence, flow author | Confidentiality, minimum |
| A4 | Firmware and boot chain | Integrity, authenticity |
| A5 | Release key and secure-boot key (outside the product) | Confidentiality, availability |
| A6 | Unit passphrase, web password hash, device TLS key | Confidentiality |
| A7 | Current cap, flash limit, radio settings (safety and spectrum functions) | Integrity |
| A8 | The indication | Integrity, availability |
| A9 | The user's network and third parties | Not harmed by the device |

## 3. Entry points and trust boundaries
E1 access point; E2 web interface (TLS); E3 push input (TLS); E4 outgoing polls and OAuth; E5 network time; E6 mDNS and DHCP; E7 firmware image; E8 imported flow, certificates; E9 USB (serial, debug); E10 board test points and flash chip; E11 button; E12 build chain and dependencies.

Boundaries: radio to device; LAN to device; device to source; user's browser to device; case to chip; developer to release.

## 4. Threats and risks

Scores use the risk register scale. Entries that point to a register ID take the score from there. New scores are estimates by the assistant (issue #38).

| ID | Threat | Assets | Entry | S x L | Controls (requirement) | Register | Gap |
|----|--------|--------|-------|-------|------------------------|----------|-----|
| C-01 | Release key lost, leaked, or development key in a release | A4, A5 | E12 | 5 x 2 | Key management; SYS-029, SYS-043 | RISK-006, RISK-007 | Owner approval of the key document |
| C-02 | Guessed, shared or default password | A1, A2, A6 | E1, E2 | 4 x 2 | SYS-013, SYS-016, SYS-039 | RISK-012 | -- |
| C-03 | Flash read or changed with physical access; open debug port | A1, A2, A4, A6 | E9, E10 | 4 x 3 | SYS-043, SYS-046 | RISK-013, RISK-022 | SYS-043 is Draft; not proven on a chip |
| C-04 | Hostile, old or wrong image installed | A4, A7 | E7 | 5 x 2 | SYS-029, SW-004 | RISK-014, RISK-057 | Rollback to an old signed image is possible |
| C-05 | Malformed or excessive input crashes the device or runs code | A4, A8, A9 | E1 to E8 | 4 x 3 | SW-001, SW-002, SW-003, SW-013, SYS-005, SYS-027 | RISK-018, RISK-010 | Fuzz tests not written |
| C-06 | Interception or change of traffic; false time | A1, A2, A3, A8 | E3, E4, E5 | 4 x 3 | SYS-030, SYS-031, SYS-034, SW-022 | RISK-015, RISK-019 | Plain HTTP for Jenkins is allowed with a warning (SYS-007) |
| C-07 | Imported flow steals a credential or probes the LAN | A2, A9 | E8, E4 | 4 x 3 | SW-014, SYS-060, SW-018 | RISK-063 | -- |
| C-08 | Known vulnerability in Zephyr, Mbed TLS or the Wi-Fi binary | all | E12 | 4 x 4 | SYS-044, SYS-045, SYS-072 | RISK-077, RISK-020 | No monitoring; update is manual only |
| C-09 | Compromised build tool or dependency | A4, A5 | E12 | 4 x 2 | Pinned revisions; reproducible build (SYS-024) | RISK-033 | No signed provenance |
| C-10 | Device used against others (scan, flood, relay) | A9 | E4, E8 | 4 x 2 | SW-014, rate limits SYS-006, SW-020; signed image | RISK-063 | No limit on total outgoing traffic is stated |
| C-11 | Data stays on a unit that is sold or thrown away | A1, A2, A3 | E9, E11 | 3 x 3 | SYS-041 | -- | Reset is not described for the user yet |
| C-12 | An attack is not noticed | all | all | 3 x 4 | SYS-073 (Draft), SW-016 | -- | Logging was not a requirement (issue #54) |
| C-13 | Network flood stops the indication | A8 | E1 to E6 | 2 x 4 | SW-002, SYS-010, SYS-033 | RISK-018 | Stale indication is the fallback |
| C-14 | Security event with a physical effect: heat, flashing light, radio power | A7 | E7, E8 | 5 x 2 | HW-020, SYS-057, SYS-065, SYS-068 | RISK-057, RISK-062 | See the safety assessment H-15 |
| C-15 | Set-up access point captured by a neighbour | A1, A6 | E1 | 4 x 2 | SYS-013 (unique passphrase) | RISK-012 | No time limit for the access point is stated |

**Result:** the highest classes are C-03, C-05, C-06, C-07, C-08 and C-12. No risk is shown as reduced.

## 5. RED Art. 3(3)(d) and (e): preparation for EN 18031-1 and -2
Mechanism names are from general knowledge *(verify)*. The full analysis needs the standards (issue #52).

| Mechanism | Lumnal | Requirement | State |
|-----------|--------|-------------|-------|
| Access control (ACM) | Web session, push token, access point | SYS-004, SYS-016, SW-018 | Draft |
| Authentication (AUM), password rule | **Password mandatory, set by the user, no default.** This keeps the restriction of the citation | SYS-013, SYS-016, SYS-039 | Check the password recovery flow of ADR-0039 against the rule |
| Secure update (SUM) | Signed image, rollback on failure | SYS-029, SW-004, SYS-072 | Automatic update open |
| Secure storage (SSM) | Flash encryption | SYS-043, SYS-039 | Draft |
| Secure communication (SCM) | TLS in and out | SYS-034, SYS-030, SYS-031 | Plain HTTP option: justify or remove |
| Resilience (RLM) | Session and rate limits, watchdog | SW-002, SYS-005, SYS-027 | Draft |
| Network monitoring (NMM), traffic control (TCM) | Expected N/A: not network equipment | -- | *(verify)* |
| Confidential keys (CCK) and cryptography (CRY) | Unique keys per unit; ECDSA P-256, TLS 1.2 or later | SYS-013, SYS-034; key management | List of algorithms missing |
| General capabilities (GEC): no known vulnerabilities, few interfaces, input checks | SBOM check, closed debug port, fuzz tests | SYS-044, SYS-043, SW-003 | No release check defined |
| Logging (LGM), deletion (DLM), user notification (UNM): part 2 | Security log, factory reset, notices | SYS-073, SYS-041, SYS-070 | issue #54 |

## 6. CRA Annex I

### Part I: properties of the product

| Letter | Requirement (short) | Applies | Requirement ID | Verification | Gap |
|--------|---------------------|---------|----------------|--------------|-----|
| (1) | Security level that fits the risks | Yes | this document | review | No independent review |
| (2)(a) | No known exploitable vulnerability at release | Yes | SYS-044, SYS-045 | TC-044 | No release gate for it (issue #55) |
| (2)(b) | Secure by default; reset to the original state | Yes | SYS-013, SYS-016, SYS-039, SYS-041 | TC-013, TC-016, TC-041 | -- |
| (2)(c) | Security updates; **automatic by default**, with opt-out, notice and postpone | Yes | SYS-029, SYS-072 (Draft) | TC-029, TC-379 | issue #53 |
| (2)(d) | Protection against unauthorised access, and **report of it** | Yes | SYS-004, SYS-016, SYS-039, SYS-073 (Draft) | TC-004, TC-016, TC-380 | issue #54 |
| (2)(e) | Confidentiality of stored and sent data | Yes | SYS-034, SYS-035, SYS-043 | TC-034, TC-043 | Plain HTTP to a source |
| (2)(f) | Integrity of data, commands, programs, and **report of corruption** | Yes | SYS-019, SYS-029, SYS-043, SW-017, SYS-073 (Draft) | TC-019, TC-029, TC-380 | issue #54 |
| (2)(g) | Only necessary data | Yes | SYS-059, SYS-055 (one permission only) | TC-356, TC-350 | Data inventory missing (issue #61) |
| (2)(h) | Availability of essential functions, also after an incident | Yes | SYS-027, SW-002, SYS-005 | TC-027, TC-102 | -- |
| (2)(i) | Low negative effect on other devices and networks | Yes | SW-014, SW-020 | TC-358 | Total outgoing rate |
| (2)(j) | Small attack surface | Yes | SYS-043, SYS-012, SYS-068 (BLE off) | TC-043, TC-375 | Interface list per release; access point time limit |
| (2)(k) | Limited effect of an incident | Yes | SYS-043, HW-020, SYS-029 | TC-043, TC-219 | -- |
| (2)(l) | Record and monitor security activity, with opt-out | Yes | SYS-073 (Draft), SW-016 | TC-380 | issue #54 |
| (2)(m) | User can remove all data securely; safe transfer | Yes | SYS-041 | TC-041 | Erase method and proof |

### Part II: handling of vulnerabilities

| Point | Requirement (short) | Carried by | Gap |
|-------|---------------------|------------|-----|
| (1) | Identify components; SBOM, top-level dependencies at least | SYS-044 | Tool chosen, no release |
| (2) | Fix without delay; security updates apart from functions where feasible | SYS-045, `vulnerability-handling.md` | One image holds both: record why |
| (3) | Regular and effective tests and reviews | SW-003, SW-013 | No plan or interval |
| (4) | Publish fixed vulnerabilities | `vulnerability-handling.md` | Place not chosen |
| (5) | Coordinated disclosure policy | `SECURITY.md`, `vulnerability-handling.md` | Placeholders |
| (6) | Contact address | SYS-045 | issue #55 |
| (7) | Secure distribution of updates | SYS-029, SYS-072 | Download place not chosen |
| (8) | Free of charge, without delay, with advisories | SYS-045 | -- |

Letters judged "not applicable": none. Art. 13(4) asks for a written reason if that changes.

## 7. Third-party components (CRA Art. 13(5))

| Component | Due diligence to record | State |
|-----------|-------------------------|-------|
| Zephyr v4.5.0 and its modules | Support status, advisories, configuration | Open |
| Espressif Wi-Fi binary | No source; advisories, hash, support time of the vendor | Open |
| MCUboot, Mbed TLS | Version, advisories | Open |
| ESP32-C3 ROM and chip revision | Errata, secure-boot advisories | Open |
| Browser library or fonts in the web interface | None planned; confirm | Open |

All are tracked in issue #55.
