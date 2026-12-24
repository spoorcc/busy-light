# Security mechanisms and selection of controls

- **Status:** Draft. Not reviewed. **No mechanism is built, except the current limiter, and no security test has run.**
- **Date:** 2026-12-24   **Written by:** the assistant   **Owner / approver:** Ben Spoor
- **Belongs to:** `cybersecurity-risk-assessment.md`. Assets (A-nn), entry points (E-nn) and threats (C-nn) are defined there.
- **Catalogue:** the control families of prEN 40000-1-4, a draft. **Its text was not read** (issue #68). The names come from slides of 2026-03-05 on the CEN-CENELEC site and from an article by the rapporteur about the draft of July 2026.

## 1. Mechanisms

"State" is the state of the design: **Approved** (each requirement is Approved), **Draft** (one or more is a draft), **Open** (a decision or a design is missing).

| ID | Mechanism | Protects | How it works | Requirements | Test | State |
|----|-----------|----------|--------------|--------------|------|-------|
| M-01 | Protected Wi-Fi links | A-01, A-04, A-05, A-08, A-17 | Set-up network with WPA2 and an 80-bit passphrase per unit. One client. It stops after [10] min. In the home network the unit joins only WPA2 or later | SYS-012, SYS-013, SYS-078 | TC-012, TC-013, TC-388 | Draft |
| M-02 | Sign-in to the web interface | A-05, A-07, A-08, A-11 | The user must set a password of [10] or more characters. It is stored as a salted hash. After [5] failures the unit waits [60] s | SYS-016, SYS-039 | TC-016, TC-039 | Draft |
| M-03 | Protection of the session | A-05, A-11 | A secret in each form stops a request from another page. All text from outside is encoded. A session ends after a time limit and after a password change | SW-018, SW-023 | TC-365, TC-389 | Approved |
| M-04 | Push token | A-03, A-13 | A push without the token is refused and does not change the ring. A reset makes a new token | SYS-004, SYS-041 | TC-004, TC-041 | Draft |
| M-05 | TLS server with an own key | A-03, A-05, A-06, A-13 | The unit makes a P-256 key at the first start. It shows the fingerprint, so that the user can compare or pin it. A company certificate is possible | SYS-034, SYS-035 | TC-034, TC-035 | Draft |
| M-06 | TLS client with a certificate check | A-02, A-07, A-13, A-14, A-16 | The unit checks each HTTPS server against the trust list. It accepts no certificate without valid time. Time is never earlier than the build date | SYS-030, SYS-031, SW-022 | TC-030, TC-031, TC-369 | Draft |
| M-07 | Credential tied to one host | A-02, A-18 | A credential goes only to the stored scheme, host and port. The unit follows no redirect and refuses local addresses. No credential goes over plain HTTP | SW-014, SYS-079 | TC-358, TC-392 | Approved |
| M-08 | Secure boot chain | A-08, A-09, A-12 | The chip starts only the signed bootloader. The bootloader starts only a signed image | SYS-043 | TC-043 | Draft |
| M-09 | Signed update with a way back | A-08, A-12, A-18 | The signature is checked before use. An image that does not confirm itself is replaced by the old one. A unit on the market refuses an image with a lower security counter. Automatic updates are a draft | SYS-029, SW-004, SYS-072, SYS-080 | TC-029, TC-104, TC-379, TC-393 | Open |
| M-10 | Encrypted flash and closed ports | A-01, A-02, A-04, A-06, A-09, A-14 | The flash key stays in the chip. The download and debug functions are locked. Recovery accepts only a signed image | SYS-043, SYS-046 | TC-043, TC-046 | Draft |
| M-11 | Storage that survives a power cut | A-04, A-06, A-07, A-11 | Each record has a checksum. A write leaves the old or the new record, never a mix | SYS-019, SW-017 | TC-019, TC-364 | Draft |
| M-12 | Input limits and fuzz tests | A-08, A-11, A-13, A-17 | Size, depth and format have limits before the data is used. Each parser has a fuzz test | SW-001, SW-003, SW-012, SW-013, SYS-005, SYS-040 | TC-101, TC-103, TC-352, TC-353, TC-005, TC-040 | Draft |
| M-13 | Load limits and restart | A-13, A-17 | At most [2] TLS sessions. Fixed budgets for time and memory. The watchdog restarts a hung unit in [10] s | SW-002, SW-010, SW-015, SW-020, SYS-027, SYS-062 | TC-102, TC-110, TC-361, TC-367, TC-027, TC-360 | Draft |
| M-14 | Gate for imported flows | A-02, A-11, A-18 | A flow is stored disabled. The unit shows each host and credential that it uses. The user must confirm. A flow cannot hold code | SYS-060, SW-012, SW-018 | TC-357, TC-352, TC-365 | Approved |
| M-15 | Limits that no flow, user or server can change | A-12, A-13, A-18 | One output function limits the current. The flash limit is checked on the final frame. The radio stays inside the EU limits. The power switch limits the current in hardware | SW-011, SYS-057, SYS-068, HW-020 | TC-111, TC-354, TC-375, TC-219 | Approved |
| M-16 | Honest indication | A-13 | Old data, a lost source and a fault have their own pattern. The start state is "unknown" | SYS-010, SYS-011, SYS-033, SYS-058, SW-019 | TC-010, TC-011, TC-033, TC-355, TC-366 | Draft |
| M-17 | Reset | A-01, A-02, A-03, A-05, A-14 | The reset removes all user data and makes a new key and token. Only the unit passphrase stays. The gesture is not decided | SYS-041, SYS-017 | TC-041, TC-017 | Open |
| M-18 | Security event log and notice | A-15 | The unit records sign-in, changes, updates and integrity errors, and shows them to the user. No secret is in the log | SYS-073, SW-016 | TC-380, TC-362 | Open |
| M-19 | Least data | A-14 | Teams needs one permission. An export has no credential, no identity and no Wi-Fi data. There is no telemetry | SYS-055, SYS-059 | TC-350, TC-356 | Draft |
| M-20 | Random numbers and keys | A-04, A-06, A-03 | Secrets are made in the unit, only after the generator is ready. Only algorithms of a fixed list are used | SYS-013, SYS-034, SYS-076 | TC-013, TC-034, TC-386 | Draft |
| M-21 | Care of the signing keys | A-10, A-08 | Offline keys, two copies in two places, a log of each signature, a yearly test | SYS-029, SYS-043 | TC-029, TC-043 | Draft |
| M-22 | List of components and handling of vulnerabilities | A-08, A-17, A-18 | A list for each release, a regular check for new vulnerabilities, a contact and a fixed time for a correction. A known exploitable vulnerability stops a release | SYS-044, SYS-045, SYS-077 | TC-044, TC-045, TC-387 | Draft |
| M-23 | Controlled build | A-08, A-10 | Pinned sources. The same source gives the same image. A release with the development key fails | SYS-024, SYS-029 | TC-024, TC-029 | Draft |
| M-24 | Information for the user | A-01, A-02, A-04, A-05, A-06, A-11, A-14 | Warnings at the place of the decision, and the points of section 8 of the risk assessment | SYS-070, SYS-007 | TC-377, TC-007 | Draft |
| M-25 | Limit for outgoing traffic | A-18 | A limit for all requests together, whatever the flows are. No open relay or reflector | SW-024, SYS-006 | TC-390, TC-006 | Draft |
| M-26 | Protection of the memory | A-08, A-13, A-17 | Stack protection, no execution of data, and compiler checks, as far as the chip allows | SW-025 | TC-391 | Approved |

This assessment added six requirements: SYS-076 (M-20), SYS-077 (M-22), SYS-078 (M-01), SW-023 (M-03), SW-024 (M-25) and SW-025 (M-26). The owner approved them on 2026-12-24 (`docs/journal/2026-12-24-cybersecurity-owner-decisions.md`). SYS-079 (M-07) and SYS-080 (M-09) carry two decisions of the same day and are also approved.

## 2. Protection of each secret, from creation to deletion

| Asset | Created | Stored | In transit | In use | Shown | Deleted |
|-------|---------|--------|------------|--------|-------|---------|
| A-01 Wi-Fi password | By the user | M-10 | Set-up network M-01 | Wi-Fi driver, closed binary | Never | M-17 |
| A-02 Source credentials | At the source | M-10 | M-06, M-07. Never over plain HTTP (SYS-079) | Memory of the poll task | Once, at input | M-17 |
| A-03 Push token | M-20 | M-10 | M-05 | Compare in constant time (to specify) | Once, to the user | M-17; new token |
| A-04 Unit passphrase | M-20 | M-10, separate area | Never over a network | Wi-Fi driver | Once over USB; label | **Not deleted: it stays for the next user** |
| A-05 Web password | By the user | Hash only, M-02 | M-05, or M-01 during set-up | Memory during sign-in | Never | M-17 |
| A-06 Device key | M-20 | M-10, separate area | Never | TLS library | Fingerprint only | M-17; new key |
| A-09 Chip keys | In the chip | eFuse | Never | Chip hardware | Never | Not possible |
| A-10 Signing keys | Offline by the owner | M-21 | Never | Offline signature | Never | Not decided |

**Prototypes:** M-08 and M-10 are off (ADR-0007, stage 1). A person with the board can read all secrets. For this reason no prototype may go to another person.

## 3. Interfaces and their protection

| Entry | Who may use it | How the user or device is checked | Transport | Default state | After too many attempts |
|-------|----------------|-----------------------------------|-----------|---------------|-------------------------|
| E-01 Set-up network | Holder of the label | M-01 | WPA2; HTTP inside | On without settings, else off | Not specified |
| E-02 Web interface | Holder of the web password | M-02, M-03 | M-05 | On; no function without a password | Wait of [60] s |
| E-03 Push input | Holder of the token | M-04 | M-05 | On; no effect without the token | Rate limit SYS-005 |
| E-04 Polls | The unit calls out | M-06 | TLS; plain HTTP only without a credential | Off until configured | Not applicable |
| E-05 Time | The unit calls out | None; M-06 sets a lower limit | Clear text | On | Not applicable |
| E-06 Names and addresses | All in the network | None by design | Clear text | On | M-12 |
| E-07 Update | Holder of the web password | M-02 and the signature M-09 | M-05 | On | Rate limit (ADR-0007) |
| E-08 Import | Holder of the web password | M-02, M-14 | M-05 | On; result disabled | SW-017 |
| E-09 USB | Person with the unit | M-10 | Cable | Locked on units for others | Not applicable |
| E-10 Board | Person who opens the case | M-10 | Contact | Encrypted on units for others | Not applicable |
| E-11 Button | Person at the unit | Long press with confirmation | -- | On | Not applicable |
| E-13 Radio driver | All in radio range | Wi-Fi protocol | Radio | On | M-13 |

E-12 and E-14 are not interfaces of the unit. M-21, M-22 and M-23 protect the project. M-03 protects the browser session.

## 4. Selection of controls

In prEN 40000-1-4 the risk assessment selects the controls. A control that is not selected needs a reason from the threats, not from a decision tree. The article counts 65 controls in 18 families. The table has all 65.

The identifiers follow the July 2026 draft where the article gives them. *(verify)* marks a name that was derived from the older slides.

"Selected" does not mean "met". It means that the control is needed, and the last column shows what is missing.

| Control | Subject | Decision | Mechanism or reason | Threat | Missing |
|---------|---------|----------|---------------------|--------|---------|
| ACM-2 | Access control on each interface | Selected | M-02, M-04, M-14 | C-02, C-07, C-26 | Table of rights per interface: section 3 is a start |
| AUM-2 | Suitable authentication | Selected | M-01, M-02, M-04 | C-02, C-15, C-26 | -- |
| AUM-3 | Validation of the authenticator | Selected | M-02, M-04 | C-02 | Compare in constant time |
| AUM-4 | Change of the authenticator | Selected | M-02, M-17 | C-02 | Change of the web password without a reset is not a requirement |
| AUM-5 | Password strength; no common default | Selected | M-02, M-20 | C-02 | Check against the EN 18031 restriction (issue #52) |
| AUM-6 | Protection against guessing | Selected | M-02, M-13 | C-02, C-26 | Limit for the push token |
| SUM-1 | The product can be updated | Selected | M-09 | C-08 | The bootloader cannot be updated over the network |
| SUM-2 | Integrity and authenticity of the update | Selected | M-08, M-09 | C-04 | Test of the counter in the bootloader (TC-393) |
| SUM-3 | Automatic update *(verify)* | Selected | M-09 | C-08 | issue #53 |
| SUM-4 | Automatic update is on by default *(verify)* | Selected | M-09 | C-08 | issue #53 |
| SUM-5 | The user can turn it off *(verify)* | Selected | M-09 | C-08 | issue #53 |
| SUM-6 | The user can postpone *(verify)* | Selected | M-09 | C-08 | issue #53 |
| SUM-7 | Notice of an update *(verify)* | Selected | M-09, M-18 | C-08 | issue #53 |
| SSM-2 | Integrity of stored data | Selected | M-11, M-08 | C-23, C-03 | Encryption alone does not prove integrity: examine it |
| SSM-3 | Confidentiality of stored data | Selected | M-10 | C-03 | Proof on the chip (TC-043) |
| SCM-2 | Integrity and authenticity in transit | Selected | M-01, M-05, M-06 | C-06, C-20 | -- |
| SCM-3 | Confidentiality in transit | Selected | M-01, M-05, M-06 | C-06, C-16 | -- |
| SCM-4 | Protection against replay | Selected | M-05, M-06 | C-06 | TLS gives it; early data must stay off |
| LGM-1 | Log of security events | Selected | M-18 | C-12 | issue #54 |
| LGM-2 | The log survives a restart | Selected | M-18 | C-12 | issue #54 |
| LGM-3 | Minimum number of events | Selected | M-18 | C-12 | The number is not set |
| LGM-4 | Time in the log | Selected | M-18 | C-12 | Rule for events before time is known |
| LGM-5 | The log can be turned off | Selected | M-18 | C-12 | issue #54 |
| LGM-6 | No secret or personal data in the log | Selected | M-18, M-19 | C-21 | Test that searches the log |
| DLM-1 | Secure deletion | Selected | M-17, M-10 | C-11 | Method and proof: erase, or a new flash key |
| UNM-1 | Notice to the user | Selected | M-18, M-24 | C-12 | issue #54 |
| UNM-2 | Suitable content of the notice | Selected | M-18, M-24 | C-12 | Texts |
| RLM-1 | Resilience | Selected | M-12, M-13 | C-05, C-13 | -- |
| RLM-2 | Recovery after an incident | Selected | M-09, M-13, M-16 | C-05, C-13 | -- |
| RLM-3 | Priority of network traffic | Not selected | One small server, one client task. SW-002 keeps the indication running without it | C-13 | -- |
| RLM-4 | Priority of resources | Selected | M-13 | C-13 | -- |
| RLM-5 | Management of resources | Selected | M-13 | C-05, C-13 | Measured memory use |
| RLM-6 | Backup | Not selected | No control system. Flows can be exported (SYS-059). Settings can be entered again | C-23 | -- |
| NMM-1 | Monitoring of the network | Not selected | An end device that forwards no traffic. It sees only its own traffic | C-12 | -- |
| TCM-1 | Control of traffic | Selected | M-07, M-25 | C-10 | Only for own traffic |
| CCK-1 | Suitable keys | Selected | M-20, M-21 | C-24 | List of algorithms (SYS-076) |
| CCK-2 | Creation of keys | Selected | M-20 | C-24 | Test of the generator with the radio off |
| CCK-3 | No common default key | Selected | M-20 | C-24 | -- |
| GEC-1 | No known exploitable vulnerability | Selected | M-22 | C-08 | SYS-077; issue #55 |
| GEC-2 | Few exposed services | Selected | M-01, M-10 | C-05 | List of ports per release |
| GEC-3 | Optional services can be turned off | Selected | M-04 | C-05 | The push input cannot be turned off today |
| GEC-4 | List of exposed interfaces | Selected | M-24 | C-05 | Section 3 is a start; the user needs a short list |
| GEC-5 | No unnecessary interface | Selected | M-10, M-15 | C-03, C-05 | Bluetooth off (SYS-068) |
| GEC-6 | Input checks | Selected | M-12 | C-05 | Fuzz tests |
| GEC-7 | List of sensors | Selected | M-24 | C-25 | Short: button and position sensor (SYS-047). No microphone, no camera |
| GEC-8 | Integrity of the product | Selected | M-08 | C-03, C-04 | Proof on the chip |
| GEC-9 | Secure default settings *(verify)* | Selected | M-01, M-02 | C-02, C-15 | List of default settings |
| GEC-10 | Secure configuration at start *(verify)* | Selected | M-08, M-11 | C-23 | Behaviour with a damaged setting |
| GEC-11 | Reset to the original state *(verify)* | Selected | M-17 | C-11, C-18 | ADR-0039 |
| GEC-12 | Protection against exploitation | Selected | M-26 | C-05, C-08 | SW-025 |
| GEC-13 | No unneeded component *(verify)* | Selected | M-22 | C-08 | Review of the Zephyr configuration |
| GEC-14 | Report of unauthorised access and corruption *(verify)* | Selected | M-18 | C-12 | issue #54 |
| CRY-1 | State of the art of the cryptography | Selected | M-20 | C-06, C-24 | Compare the list with the agreed EU catalogue (ECCG) |
| CRY-2 | Change of an algorithm during the lifetime | Selected | M-09, M-20 | C-08 | The key in the chip cannot be changed |
| DTM-1 | Only the data that the purpose needs | Selected | M-19 | C-21, C-25 | issue #61 |
| DTM-2 | Least data by default | Selected | M-19 | C-25 | issue #61 |
| DTM-3 | Choice for optional data | Selected | M-19 | C-25 | Teams is off until the user turns it on: write it down |
| MON-1 | Monitoring of security activity | Selected | M-18 | C-12 | issue #54 |
| MON-2 | Monitoring can be turned off | Selected | M-18 | C-12 | issue #54 |
| SPD-1 | Protection of data in use | Selected | M-26 | C-05, C-21 | Erase secrets from memory after use (SW-025) |
| LIM-1 | Limit for outgoing traffic *(verify)* | Selected | M-25 | C-10 | SW-024 |
| LIM-2 | No open reflector or relay | Selected | M-25 | C-10 | Check of the mDNS answers |
| LIM-3 | No false sender address *(verify)* | Selected | M-25 | C-10 | SW-024 |
| LIM-4 | Monitoring of misuse *(verify)* | Not selected | One unit has a fixed limit (SW-024). There is no service that collects data from units | C-10 | -- |
| LIM-5 | Quarantine mode *(verify)* | Not selected | The user can disconnect the unit. A unit controls nothing | C-10 | -- |

## 5. Link to EN 18031 for RED Art. 3(3)(d) and (e)

According to the article, 36 of the 65 controls come from EN 18031 and were changed. Thus this selection prepares EN 18031, but it does not replace it. EN 18031 has a decision tree for each mechanism, and each tree must be filled from the standard (issue #52).

| EN 18031 mechanism | Mechanism here | Point to examine |
|--------------------|----------------|------------------|
| ACM, AUM | M-01 to M-04 | **The password is mandatory and has no default.** Password recovery with the button (ADR-0039) must keep this rule |
| SUM | M-08, M-09 | Automatic update |
| SSM | M-10, M-11 | Off on prototypes |
| SCM | M-01, M-05, M-06, M-07 | A source on plain HTTP without a credential |
| RLM | M-12, M-13 | -- |
| NMM, TCM | -- | Expected "not applicable": no network equipment *(verify)* |
| CCK, CRY | M-20 | List of algorithms |
| GEC | M-10, M-12, M-22 | No vulnerability at release |
| LGM, DLM, UNM (part 2) | M-17, M-18 | issue #54 |

## 6. Order of work

1. Put the security counter in the first image (ADR-0041). While the installed image has no counter, the unit accepts each signed image.
2. Prove secure boot, encrypted flash, update and counter together on a board that can be lost (ADR-0007, stage 2). M-08, M-09 and M-10 carry nine threats, and none of them is proven.
3. Decide automatic updates (issue #53) and the log (issue #54).
4. Write the fuzz tests together with each parser (SW-003).
5. Ask a second person for an attack test before the first unit goes to another person.
