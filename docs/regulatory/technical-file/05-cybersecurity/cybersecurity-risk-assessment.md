# Cybersecurity risk assessment and requirement mapping

- **Status:** Draft. Not reviewed. Design state only: **no product firmware exists, no security test has run.**
- **Date:** 2026-12-24   **Written by:** the assistant   **Owner / approver:** Ben Spoor
- **Method:** the steps of EN 40000-1-2:2026, clause 6. **The published text was not read** (issue #68). Section 1 states what was read.
- **Legal basis:** CRA (EU) 2024/2847 Art. 13(2) to (4), Annex I, Annex VII point 3 (read); RED Art. 3(3)(d), (e) with Delegated Regulation (EU) 2022/30 (read).
- **Companion:** `security-mechanisms.md` describes each mechanism (M-nn) and selects the security controls.

## 1. Basis and method

### 1.1 The standard

| Question | Answer | Source |
|----------|--------|--------|
| Which part covers the risk assessment? | EN 40000-1-2:2026, "Principles, product risk management, and lifecycle activities". It supports CRA Annex I Part I (1) | CEN-CENELEC slides of 2026-03-05; catalogue entry at iTeh |
| Is it published? | Ratified on 2026-11-02, available since 2026-11-18 | CVD Portal; catalogue entry |
| Does it give a presumption of conformity? | **No.** It is not cited in the Official Journal. According to CVD Portal, the CEN record says "no citation expected". The draft also says that it alone does not give the presumption | CVD Portal; iTeh summary of Annex C. The CEN record itself was not seen |
| Why use it then? | It is the recognised method for the assessment that CRA Art. 13(2) asks for. An assessor knows its steps and outputs | Judgement |
| Which part holds the security controls? | prEN 40000-1-4, a draft, planned for 2027-10-30. Its control families are used as a checklist | CEN-CENELEC slides; article by the rapporteur (Vulnir) |
| Which part covers vulnerability handling? | FprEN 40000-1-3. `vulnerability-handling.md` follows CRA Annex I Part II until it is published | CVD Portal |
| What about radio equipment? | EN 18031-1 and -2 stay the cited standards for RED Art. 3(3)(d) and (e) (issue #52) | `../04-standards-and-testing/standards-list.md` |

**What was read:** the free preview of the 2025 draft (clauses 1 to 6.2.2 and the list of contents), the slides and the two web sources. The requirements and assessment criteria of clauses 6.2.3 to 7.11 were **not** read. Thus this file follows the steps, and **it does not claim conformity with the standard.**

Alternatives that were considered: ETSI EN 303 645 has no risk method. IEC 62443-4-1 is made for industrial products. ISO/IEC 27005 covers an organisation, not a product.

### 1.2 Where each output is

| Step of EN 40000-1-2 | Output | Here |
|----------------------|--------|------|
| 6.2 Product context | Purpose, functions, environment, architecture, users | Section 2 |
| 6.3 Acceptance criteria and method | Scales, classes, limits | Section 3 |
| 6.4 Assets and security objectives | Asset list | Section 4 |
| 6.4 Threats | Entry points, attackers, threat list | Sections 5 and 6 |
| 6.4 Estimation and evaluation | Score and class of each threat | Section 6 |
| 6.5 Treatment | Decision, mechanisms and target | Sections 6 and 7, `security-mechanisms.md` |
| 6.6 Communication | What the user must know | Section 8 |
| 6.7 Monitoring and review | Triggers and interval | Section 9 |
| 7 Lifecycle activities | State of each activity | Section 11 |

## 2. Product context

### 2.1 Purpose and foreseeable use

**Intended purpose.** Lumnal shows a state on a ring of coloured lights. It gets the state over Wi-Fi from the user's own server or service. It controls nothing, and it is not a safety-rated alarm (SYS-049).

**Foreseeable use, and misuse, that changes the risk:**

- The unit stays in use for years without attention. The support period is 5 years (SYS-045, issue #56).
- It stands in a hall or an open office, where visitors can see it and touch it.
- The user selects plain HTTP for a source (SYS-007).
- The user imports a flow file from an unknown person.
- The user sells or gives away the unit without a reset.
- The label with the set-up passphrase is in a photograph.
- The user uses the same web password as for other services.

### 2.2 Functions

| Function | Needed for the purpose | Essential in the sense of CRA Annex I (2)(h) |
|----------|------------------------|----------------------------------------------|
| Show the state, and show honestly that the state is old or unknown | Yes | **Yes** |
| Get the state: poll, push, Teams | Yes | Yes |
| Set-up network and web interface | Yes | No |
| Flow engine, import and export of flows | Yes | No |
| Signed update | Yes | No, but it is needed to stay secure |
| Limits for current, flashing light and radio | Yes | **Yes, also after an attack** |

### 2.3 Operating environment

| Place | What is assumed | What is not assumed |
|-------|-----------------|---------------------|
| Home or office network | WPA2 or later at the access point; a router between the network and the Internet | That each device in the network is honest. **An infected device is expected** |
| Internet | The source is reached over HTTPS | That names, time and addresses from the network are true |
| Room | Indoor; people can touch the unit for a short time | That nobody opens the case |
| Second owner | The unit changes hands | That the first owner did a reset |

### 2.4 Architecture

| Part | Content | Reference |
|------|---------|-----------|
| Processor and radio | One ESP32-C3 module with 4 MB flash; Wi-Fi driver with a closed binary | ADR-0002, ARCH-002 |
| Start and update | Chip ROM, MCUboot, two image slots | ADR-0007, ARCH-010 |
| Storage | Image slots; settings; separate area for the unit passphrase, certificates and the device key | ADR-0007, ARCH-018 |
| Network services | HTTPS server for the web interface and the push input; plain HTTP only inside the set-up network | ADR-0008, ARCH-016 |
| Outgoing | HTTPS polls, Microsoft Graph, network time | ARCH-012, ARCH-015 |
| Flow engine | Runs flows from a closed set of node types; it cannot run code | ADR-0040, ARCH-020 |

**Remote data processing: none.** There is no Lumnal cloud service (SYS-055). Jenkins, Microsoft Graph and the time server are services of others that the user selects. An update server would change this answer (SYS-072, issue #53).

### 2.5 Users

| User | Knowledge | What follows |
|------|-----------|--------------|
| Person at home or in an office | None about security | Secure without a choice; clear text; no colour-only signal |
| Developer or administrator | Can pin a key, can use a company certificate | SYS-035 and the fingerprint are for this user |
| Builder from the open files | Can open the unit and flash it | Own keys, own responsibility |

A user with a visual or motor impairment must also be able to sign in, reset and update. This is not analysed yet (issue #37).

## 3. Acceptance criteria and method

**Score = impact x likelihood**, each from 1 to 5. The scale is that of `docs/risk/risk-register.md`, so that a security risk and a safety risk can be compared.

| Score | Impact on the user, on others or on the network | Likelihood during the support period |
|-------|--------------------------------------------------|--------------------------------------|
| 1 | No loss | Several independent barriers must fail, or physical access and special tools |
| 2 | One unit does not work for a short time | Special knowledge and a rare opportunity |
| 3 | Wrong indication, loss of settings, small loss of privacy | Known method, but the attacker must be near or signed in |
| 4 | Loss of a credential; full control of one unit; other systems are attacked | Known method from the same network, or a tool exists |
| 5 | Control of many units; injury or fire | Automatic attack, or already seen on similar products |

The first score is for the design **as it is written today**. A mechanism that exists only on paper does not lower it. The target is the score after the mechanisms are built and their tests pass.

**Criteria, accepted by the owner on 2026-12-24** (`docs/journal/2026-12-24-cybersecurity-owner-decisions.md`, D5). The scores themselves are estimates of the assistant:

- Low (1 to 4): acceptable.
- Medium (5 to 9): acceptable only if it is reduced as far as practicable and the owner accepts it with a written reason.
- High (10 to 25): not acceptable for a unit on the market.
- Impact 5 always needs a technical mechanism. Information to the user is not sufficient.
- A legal requirement of CRA Annex I is never traded against a low score.

**How threats were found:** each entry point was examined with STRIDE (spoofing, tampering, repudiation, information disclosure, denial of service, elevation of privilege). The threats of the CRA letters, the risk register and the ADRs were then added. One person did this. No attack test and no review by a second person was done.

## 4. Assets and security objectives

"C" is confidentiality, "I" is integrity with authenticity, "A" is availability. The kind follows the three groups of EN 18031 *(verify)*: security, network and privacy asset. "Function" is added for CRA (2)(h).

| ID | Asset | Kind | Objective | Where it is | If it is lost |
|----|-------|------|-----------|-------------|---------------|
| A-01 | Wi-Fi name and password of the user's network | Security | C | Settings; on the air in set-up | An attacker joins the user's network |
| A-02 | Source credentials: Jenkins user and API token, Teams account token | Security, privacy | C, I | Credential slots; in transit to the source | Access to the user's build server or account |
| A-03 | Push token | Security | C, I | Settings; at the sender | Another person sets the light |
| A-04 | Unit passphrase of the set-up network | Security | C, A | Separate flash area; label | A neighbour can join the set-up |
| A-05 | Web password (as a hash) and the open session | Security | C, I | Settings; browser of the user | Full control of the settings |
| A-06 | TLS key and certificate of the unit, own or from the user | Security | C, I | Separate flash area | Another device pretends to be the unit |
| A-07 | Trust list: CA certificates and approved hosts | Security | I | Settings | The unit trusts a hostile server |
| A-08 | Firmware: bootloader, image, version state | Security | I, A | Flash | Full control of the unit, for as long as it lives |
| A-09 | Chip keys and locks: flash key, digest of the secure-boot key, closed ports | Security | C, I | eFuse in the chip | All stored secrets can be read |
| A-10 | Release key and secure-boot key | Security | C, A | **Outside the product**, offline at the owner | Control of all units, or no more updates |
| A-11 | Settings and flows | Function | I, A | Settings area | Wrong or no indication |
| A-12 | Limits for current, flashing and radio | Function | I | Firmware | Heat, flashing light or radio disturbance |
| A-13 | The indication | Function | I, A | LED ring | A person trusts a wrong state |
| A-14 | Personal data: user name, Teams presence, flow author | Privacy | C | Settings; memory; the ring itself | Others learn about a person |
| A-15 | Security event log | Security | I, A, C | Flash (design open) | An attack stays unknown |
| A-16 | Time | Security | I | Memory, from the network | Old certificates are accepted |
| A-17 | Network connection and services of the unit | Network | A | Radio, web server | No new state arrives |
| A-18 | The user's network and other systems | Network | Not harmed | Outside the product | The unit takes part in an attack |

Not an asset: the source code and the hardware design. They are published (ADR-0013). Security does not depend on their secrecy.

## 5. Entry points and attackers

"Reach" is the place where an attacker must be. The order goes from far to near.

| ID | Entry point | Reach | Open when | Assets behind it |
|----|-------------|-------|-----------|------------------|
| E-01 | Set-up network and its page | Radio range | No settings stored, or after a long press; stops after [10] min (SYS-012) | A-01, A-04, A-05, A-06 |
| E-02 | Web interface over TLS | Home network | Always | A-05, A-07, A-08, A-11 |
| E-03 | Push input over TLS | Home network | Always | A-03, A-13 |
| E-04 | Polls to a source, sign-in to Teams | Internet | When configured | A-02, A-07, A-14 |
| E-05 | Network time | Internet | Always | A-16 |
| E-06 | Name and address services: mDNS, DNS, DHCP | Home network | Always | A-17 |
| E-07 | Update file | Home network | Signed-in user | A-08, A-12 |
| E-08 | Imported flow, certificate or setting | Internet | Signed-in user is misled | A-02, A-11, A-18 |
| E-09 | USB: serial, download and debug | In the hand | Always on prototypes; locked on units for others (SYS-043) | A-04, A-08, A-09 |
| E-10 | Test points and flash on the board | Inside the case | Case open | A-01, A-02, A-06, A-09 |
| E-11 | Button | In the hand | Always | A-11, A-17 |
| E-12 | Build tools, dependencies and release | At the project | Always | A-08, A-10 |
| E-13 | Wi-Fi radio and its closed driver | Radio range | Always | A-08, A-17 |
| E-14 | Browser of the signed-in user | Internet | During a session | A-05, A-11 |

**Attackers that are considered:** a hostile web site or server, an infected device in the same network, a neighbour, a visitor, a thief or second owner, a criminal who looks for many equal devices, and a person who attacks the project itself. **Not considered:** a laboratory that opens the chip, or an attacker with the resources of a state. The gain from one unit is too small.

**Trust boundaries:** Internet to home network; home network to unit; radio to unit; browser to unit; case to chip; project to release.

## 6. Threats, risk and treatment

The decision is one of the four treatments: avoid, reduce, transfer, accept. Decisions of the owner with the date 2026-12-24 are in `docs/journal/2026-12-24-cybersecurity-owner-decisions.md`. The numbers C-01 to C-15 are those of the first version of this file. A dash in the last column means that the threat is only in this file.

| ID | Threat | STRIDE | Assets | Entry | Today | Treatment | Mechanisms | Target | Register |
|----|--------|--------|--------|-------|-------|-----------|------------|--------|----------|
| C-01 | The release key is lost or leaked, or a development key is in a release | S, T | A-08, A-10 | E-12 | 5 x 2 = **10 High** | Reduce. The owner accepts that a loss means a recall (2026-11-03) | M-21, M-23 | 5 x 1 = 5 | RISK-006, RISK-007 |
| C-02 | The web password is guessed, or is the same for many units | S, E | A-05, A-11 | E-02 | 4 x 2 = 8 Medium | Reduce | M-02, M-24 | 4 x 1 = 4 | -- |
| C-03 | A person reads or changes the flash through the board, USB or debug port | T, I, E | A-01, A-02, A-06, A-08, A-09 | E-10, E-09 | 4 x 3 = **12 High** | Reduce | M-08, M-10 | 4 x 1 = 4 | RISK-013, RISK-022 |
| C-04 | A hostile, damaged or old image is installed | T, E | A-08, A-12 | E-07 | 5 x 2 = **10 High** | Reduce. A unit on the market refuses an old signed image (owner, 2026-12-24) | M-02, M-08, M-09 | 5 x 1 = 5 | RISK-014, RISK-057 |
| C-05 | Malformed or excessive input crashes the unit or runs code | T, D, E | A-08, A-13, A-17 | E-02, E-01, E-03, E-04, E-06, E-08 | 4 x 3 = **12 High** | Reduce | M-12, M-13, M-26 | 4 x 1 = 4 | RISK-018, RISK-010 |
| C-06 | A person in the network path reads or changes traffic | S, T, I | A-02, A-03, A-05, A-13, A-14 | E-04, E-02, E-03 | 4 x 3 = **12 High** | Reduce | M-05, M-06 | 4 x 1 = 4 | -- |
| C-07 | An imported flow sends a credential to a stranger or examines the network | I, E | A-02, A-18 | E-08 | 4 x 3 = **12 High** | Reduce | M-07, M-14 | 4 x 1 = 4 | RISK-063 |
| C-08 | A known vulnerability in Zephyr, Mbed TLS or MCUboot is used | E | A-08, A-17, A-18 | E-02, E-04, E-13 | 4 x 4 = **16 High** | Reduce | M-22, M-09, M-26 | 4 x 2 = 8 | RISK-077 |
| C-09 | A build tool or a dependency is hostile | T | A-08, A-10 | E-12 | 4 x 2 = 8 Medium | Reduce | M-23, M-21, M-22 | 4 x 1 = 4 | RISK-033 |
| C-10 | The unit is used against others: scan, flood, relay | D | A-18 | E-08, E-04 | 4 x 2 = 8 Medium | Reduce | M-25, M-07, M-09 | 4 x 1 = 4 | RISK-078 |
| C-11 | Data stays on a unit that is sold or thrown away | I | A-01, A-02, A-14 | E-09, E-10, E-11 | 3 x 3 = 9 Medium | Reduce | M-17, M-10, M-24 | 3 x 1 = 3 | RISK-079 |
| C-12 | Nobody notices an attack | R | A-15 | E-02, E-07 | 3 x 4 = **12 High** | Reduce | M-18 | 3 x 2 = 6 | RISK-080 |
| C-13 | A flood of traffic or a radio jammer stops new states | D | A-13, A-17 | E-13, E-02, E-03, E-06 | 2 x 4 = 8 Medium | Reduce the effect. Jamming: accept | M-13, M-16 | 2 x 3 = 6 | RISK-018, RISK-001 |
| C-14 | An attack has a physical effect: heat, flashing light, radio power | T, E | A-12 | E-07, E-08 | 5 x 2 = **10 High** | Reduce, with a limit in hardware | M-15, M-08, M-09 | 5 x 1 = 5 | RISK-057, RISK-062 |
| C-15 | A neighbour joins the set-up network, or decrypts a recorded set-up with the label | S, I | A-01, A-04 | E-01 | 4 x 2 = 8 Medium | Reduce | M-01, M-20, M-24 | 4 x 1 = 4 | RISK-012 |
| C-16 | A source without TLS exposes the Jenkins token | I, T | A-02, A-13 | E-04 | 3 x 3 = 9 Medium | Avoid for credentials: none goes over plain HTTP (owner, 2026-12-24). A false state from a source without a credential: reduce | M-07, M-24 | 3 x 2 = 6 | RISK-015 |
| C-17 | False time makes an expired certificate valid | S, T | A-16, A-02 | E-05 | 3 x 3 = 9 Medium | Reduce | M-06 | 3 x 2 = 6 | RISK-019 |
| C-18 | A visitor resets the unit and takes it over | S, D | A-11, A-17 | E-11 | 3 x 3 = 9 Medium | Accept (owner, 2026-12-24): the reset removes the secrets of the user | M-17, M-24 | 3 x 2 = 6 | RISK-081 |
| C-19 | A hostile web page uses the open session of the user, or puts code in a page of the unit | T, E | A-05, A-11 | E-14 | 4 x 2 = 8 Medium | Reduce | M-03 | 4 x 1 = 4 | RISK-082 |
| C-20 | Another device pretends to be the unit and collects the web password | S | A-05, A-06 | E-06, E-02 | 4 x 2 = 8 Medium | Reduce; the first contact stays trust on first use | M-05, M-24 | 4 x 1 = 4 | RISK-082 |
| C-21 | A secret leaks through a log, an export or an error text | I | A-02, A-03, A-05, A-14 | E-02, E-09 | 3 x 2 = 6 Medium | Reduce | M-18, M-19, M-07 | 3 x 1 = 3 | RISK-063 |
| C-22 | A flaw in the closed Wi-Fi driver is attacked by radio | E, D | A-08, A-17 | E-13 | 4 x 2 = 8 Medium | Reduce; the rest: accept, because no open driver exists *(verify)* | M-22, M-09, M-01 | 4 x 2 = 8 | RISK-020, RISK-077 |
| C-23 | A power cut or a flash error damages settings or secrets | T, D | A-04, A-06, A-07, A-11 | E-09 | 3 x 3 = 9 Medium | Reduce | M-11 | 3 x 1 = 3 | RISK-017 |
| C-24 | A weak random number makes a passphrase or key predictable | S, I | A-04, A-06 | E-01, E-12 | 4 x 2 = 8 Medium | Reduce | M-20 | 4 x 1 = 4 | RISK-012 |
| C-25 | A visitor sees on the ring if a person is busy or away | I | A-14 | E-11 | 2 x 3 = 6 Medium | Accept (owner, 2026-12-24): it is the purpose of the product | M-19, M-24 | 2 x 3 = 6 | -- |
| C-26 | A person in the network sends a false state, with a guessed or stolen push token | S, T | A-03, A-13 | E-03 | 3 x 3 = 9 Medium | Reduce | M-04, M-05, M-13, M-20 | 3 x 1 = 3 | -- |

**Result today:** no risk is shown as reduced, because no mechanism is built and tested. The highest score is C-08.

## 7. Residual risk

This is the state that is expected after all tests pass. It is **not** a result.

| Residual | Why it cannot go lower | Decision |
|----------|------------------------|----------|
| C-08 and C-22, known and unknown flaws in the software of others | New flaws are found each month. Only a fast update helps | Owner, with issue #53 and issue #55 |
| C-01, one key for all units | The chip port holds one key. A leak means a recall | Accepted by the owner (2026-11-03) |
| C-04 and C-14, impact 5 | The limit in hardware must pass the safety tests of hazard H-15 | Owner, after TC-372 and TC-373 |
| C-12, short memory of the log | The flash is small | Owner, issue #54 |
| C-13, radio jamming | Each Wi-Fi product has it. The stale indication shows it | Accepted by the owner (2026-12-24), after TC-010 and TC-102 pass |
| C-17, false time inside the validity of a stolen certificate | There is no clock with a battery | Accepted by the owner (2026-12-24), after TC-031 passes |
| C-16, a false state from a source on plain HTTP without a credential | Without TLS another device can change the answer | Accepted by the owner (2026-12-24), after TC-392 passes |
| C-18 and C-25 | They follow from a button without a password and from the purpose | Accepted by the owner (2026-12-24). For C-18, TC-041 must first prove that the reset removes the secrets |

## 8. What the user must know

These points go into the information for the user (CRA Annex II, SYS-070). The words follow `docs/standards/writing.md`. The list is not written yet (issue #69).

| Point | Threat |
|-------|--------|
| Compare the fingerprint in the browser with the one from the set-up page | C-20 |
| Keep the label out of photographs. Remove a copy that you do not need | C-15 |
| Reset the unit before you give it away or throw it away | C-11 |
| A person who can touch the unit can reset it | C-18 |
| Use HTTPS for your source. Lumnal sends no password or token over plain HTTP, and others can change the state | C-16 |
| Import a flow only from a person that you trust. Read the summary first | C-07 |
| Install security updates. The support ends on a stated date | C-08 |
| Other people can see the ring, and thus your presence | C-25 |
| Where to report a security problem | C-08 |

## 9. Monitoring and review

Review this file at each release, and **at least one time each year** during the support period (owner, 2026-12-24, `docs/journal/2026-12-24-cybersecurity-owner-decisions.md` D9). Review it immediately when one of these events occurs:

1. A vulnerability in a component of the list, or a report from outside.
2. An exploited vulnerability or a severe incident. The 24-hour report comes first (`vulnerability-handling.md` section 3a).
3. A new interface, source, radio function or service. An update server is an example.
4. A change of the intended use, the users or the market.
5. A failed security test, or a mechanism that is changed or removed.
6. A new edition of EN 40000-1-2, EN 40000-1-4 or EN 18031, or a citation in the Official Journal.

Record the date, the trigger, the changed lines and the person. Keep each version for at least 10 years or for the support period, whichever is longer (CRA Art. 13(13)).

## 10. CRA Annex I

### 10.1 Part I: properties of the product

All letters apply. CRA Art. 13(4) asks for a written reason if that changes.

| Letter | Requirement (short) | Mechanisms | Requirement ID | Verification | Gap |
|--------|---------------------|------------|----------------|--------------|-----|
| (1) | Security level that fits the risks | all | this document | review | No independent review |
| (2)(a) | No known exploitable vulnerability at release | M-22 | SYS-044, SYS-045, SYS-077 | TC-044, TC-387 | issue #55 |
| (2)(b) | Secure by default; reset to the original state | M-01, M-02, M-17, M-20 | SYS-013, SYS-016, SYS-039, SYS-041 | TC-013, TC-016, TC-041 | Reset with the button is not Accepted (ADR-0039) |
| (2)(c) | Security updates; **automatic by default**, with opt-out, notice and postpone | M-09 | SYS-029, SYS-072 (Draft) | TC-029, TC-379 | issue #53 |
| (2)(d) | Protection against unauthorised access, and **report of it** | M-01, M-02, M-03, M-04, M-18 | SYS-004, SYS-016, SYS-039, SW-023, SYS-073 (Draft) | TC-004, TC-016, TC-389, TC-380 | issue #54 |
| (2)(e) | Confidentiality of stored and sent data | M-05, M-06, M-07, M-10 | SYS-034, SYS-035, SYS-043, SYS-076, SYS-079 | TC-034, TC-043, TC-386, TC-392 | -- |
| (2)(f) | Integrity of data, commands, programs, and **report of corruption** | M-08, M-09, M-11, M-18 | SYS-019, SYS-029, SYS-043, SW-017, SYS-073 (Draft), SYS-080 | TC-019, TC-029, TC-380, TC-393 | issue #54 |
| (2)(g) | Only necessary data | M-19 | SYS-059, SYS-055 (one permission only) | TC-356, TC-350 | Data inventory missing (issue #61) |
| (2)(h) | Availability of essential functions, also after an incident | M-11, M-13, M-16 | SYS-027, SW-002, SYS-005 | TC-027, TC-102 | -- |
| (2)(i) | Low negative effect on other devices and networks | M-07, M-15, M-25 | SW-014, SW-020, SW-024 | TC-358, TC-390 | -- |
| (2)(j) | Small attack surface | M-01, M-10, M-12, M-14 | SYS-012, SYS-043, SYS-068 (BLE off) | TC-012, TC-043, TC-375 | Interface list per release |
| (2)(k) | Limited effect of an incident | M-08, M-15, M-26 | SYS-043, HW-020, SYS-029, SW-025 | TC-043, TC-219, TC-391 | -- |
| (2)(l) | Record and monitor security activity, with opt-out | M-18 | SYS-073 (Draft), SW-016 | TC-380 | issue #54 |
| (2)(m) | User can remove all data securely; safe transfer | M-17 | SYS-041 | TC-041 | Erase method and proof |

### 10.2 Part II: handling of vulnerabilities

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

## 11. Lifecycle activities

The titles are from the contents list of the 2025 draft, clause 7. The state is an estimate, because the assessment criteria were not read (issue #68).

| Clause | Activity | What exists | Missing |
|--------|----------|-------------|---------|
| 7.2 | Planning | Process in `docs/process/README.md`; plans | A security plan with dates and persons |
| 7.3 | Security requirements | SYS and SW requirements, traced to tests | Approval of the drafts (issue #39) |
| 7.4 | Architecture and design | ADR-0006, ADR-0007, ADR-0008, ADR-0040, ADR-0041; `security-mechanisms.md` | Review by a second person |
| 7.5 | Secure implementation | Coding rules (ADR-0001); pinned Zephyr | Product firmware |
| 7.6 | Verification and validation | Test cases | **No test has run.** Attack test by a third party |
| 7.7 | Production and distribution | `key-management.md` section 5 | Proof on sacrificial boards; place for downloads |
| 7.8 | Handling of security problems | `vulnerability-handling.md` | Contact, deputy, dry run (issue #55) |
| 7.9 | Monitoring of the product | Section 9 | Sources and tool (issue #55) |
| 7.10 | Secure end of use | SYS-041 | Text for the user |
| 7.11 | Components of others | Section 12 | All records |

## 12. Third-party components (CRA Art. 13(5))

| Component | Due diligence to record | State |
|-----------|-------------------------|-------|
| Zephyr v4.5.0 and its modules | Support status, advisories, configuration | Open |
| Espressif Wi-Fi binary | No source; advisories, hash, support time of the vendor | Open |
| MCUboot, Mbed TLS | Version, advisories | Open |
| ESP32-C3 ROM and chip revision | Errata, secure-boot advisories | Open |
| Browser library or fonts in the web interface | None planned; confirm | Open |

All are tracked in issue #55.
