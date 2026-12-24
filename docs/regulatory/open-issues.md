# Register of open compliance points

- **Status:** Draft. One line for each point that is unknown on 2026-12-24.
- **Rule:** the GitHub issue holds the discussion; this register holds the index. When an issue closes, correct the documents first, then mark the line here with the date and the result.
- In the other documents "issue #n" means the issue in the project repository on GitHub, listed here.

## Before any supply to another person

| Issue | Point | Who | Needed before | State |
|-------|-------|-----|---------------|-------|
| #36 | Manufacturer: legal person and EU postal address are unknown | owner | before any supply | Open |
| #55 | Set up the security contact, vulnerability monitoring and CRA reporting | owner | before any supply | Open |
| #66 | Legal review: role, product liability and insurance | owner, lawyer | before any supply | Open |

## Owner decisions that hold up design

| Issue | Point | Who | Needed before | State |
|-------|-------|-----|---------------|-------|
| #37 | Intended users, sales channel, first member states and languages | owner | requirements | Open |
| #38 | Accept or change the risk acceptance criteria and the residual risks | owner | risk review | Open |
| #39 | Approve or change the 15 draft compliance requirements | owner | before implementation | Open |
| #70 | Safety: no fuse before the load switch, and a hot surface at the hardware limit | owner | product schematic | Open |
| #41 | Decide the protection against a lasting over-voltage on USB-C | owner | product schematic | Open |
| #42 | Choose the housing material and process for sold units, with a flammability class | owner | housing design | Open |
| #53 | Decide on automatic security updates | owner | requirements | Open |
| #54 | Decide on the security event log and the integrity report | owner | requirements | Open |
| #69 | Write the security points for the user (section 8 of the cybersecurity risk assessment) | assistant | before the first sale | Open |
| #61 | Personal data: inventory, GDPR role and Data Act | owner | security architecture | Open |
| #63 | USB Type-C: behaviour as a sink and overload of the source | owner | product schematic | Open |
| #67 | Reconcile pull request 15 with the new compliance documents | owner | now | Open |

## Standards to obtain, and questions for a laboratory

| Issue | Point | Who | Needed before | State |
|-------|-------|-----|---------------|-------|
| #40 | Safety: obtain EN IEC 62368-1, choose the edition, classify the circuits | owner, laboratory | architecture | Open |
| #52 | Cybersecurity: obtain EN 18031-1 and -2 and do the gap analysis | owner | security architecture | Open |
| #68 | Cybersecurity: obtain EN 40000-1-1 and -1-2 and check the risk assessment against the text | owner | security architecture | Open |
| #51 | Choose the conformity route and contact notified bodies and laboratories | owner | after the first quotations | Open |
| #50 | EMC: pre-compliance plan and test place | owner, laboratory | product board | Open |
| #47 | RF exposure at contact distance: choose and complete the method | owner, laboratory | product firmware | Open |
| #45 | Optical radiation of the LED ring (EN 62471) is not assessed | laboratory | product housing | Open |
| #46 | Flashing light: confirm the limit of SYS-057 against a read text | owner, expert | before the flow engine is released | Open |
| #57 | Standby regulation (EU) 2023/826: scope and measured power | owner, laboratory | requirements | Open |
| #58 | Lighting ecodesign: is the ring a light source under (EU) 2019/2020? | laboratory | product housing | Open |

## Measurements and technical work

| Issue | Point | Who | Needed before | State |
|-------|-------|-----|---------------|-------|
| #43 | Surface and part temperatures are not measured; the rated ambient is not fixed | laboratory or owner bench | before unlocking a cap | Open |
| #48 | Set and prove the EU radio limits in firmware (20 dBm EIRP, channels 1 to 13, Bluetooth off) | firmware | before any radio test | Open |
| #49 | Radio module: does the certificate cover ESP32-C3-MINI-1-H4X? | owner | before the laboratory contract | Open |
| #64 | Test modes in the firmware for radio, EMC and safety tests | firmware | before any laboratory test | Open |
| #44 | Small parts, sharp edges and the toy-like look | owner | housing design | Open |

## Before series production or the first sale

| Issue | Point | Who | Needed before | State |
|-------|-------|-----|---------------|-------|
| #59 | Collect RoHS and REACH declarations; check the exemptions that expire | owner | before order of sold units | Open |
| #60 | WEEE and packaging: registration, category and packaging design | owner | before the first sale | Open |
| #62 | Label: type name, serial number format, space and declaration address | owner | housing design | Open |
| #56 | Write the reason for the support period and how its end date is told | owner | release | Open |
| #65 | Production control, unit test limits and duties after sale | owner | before series production | Open |
