# Regulatory and market access

The unit is designed to be sold in the EU one day, so the design carries the legal duties of that market from the start.
This page says which laws the project thinks apply, which evidence exists, and which does not. It is not a
compliance statement, and it is not legal advice.

**Status, 2026-12-24:** drafts exist for most parts of the technical file. No test has run, no person outside the project
has reviewed the drafts, and no conformity evidence exists. Each unknown has an issue in the
[register of open points](repo:docs/regulatory/open-issues.md).

The [compliance file](../compliance/index.md) shows all of it by product part, by question, by date and in legal order.

## What the project is assumed to be

The applicability assessment (RAA-001, 2026-12-24) rests on these owner answers:

- The unit is a status light on a desk, for makers and professionals.

- It is powered by USB-C at 5 V: 500 mA by default, and more only when the source offers it. It has no mains part and no
  battery. No power supply is in the box.

- It has Wi-Fi, a network interface and an over-the-air firmware update.

- It has an RGB LED ring.

- It is for the EU only, for now.

- The first ten units are prototypes for the owner and are not placed on the market.

- The support period is 5 years after the last unit.

These answers set which laws apply. The assessment is run again when the radio, the battery, the mains, the cloud or
app, the data handling, the market or a function changes.

## Which laws apply

![Applies, with evidence open: radio law with cybersecurity, Cyber Resilience Act, RoHS, REACH, WEEE, packaging, a part of product safety, product liability. Scope not settled: standby and light source ecodesign, Data Act, GDPR. Not applicable: Low Voltage and EMC Directives, batteries, power supplies.](../../diagrams/generated/mermaid/user-regulatory-overview.svg)

*Figure: the reading by group. A dashed border marks the group that is not settled. No law is shown as met. Source: [user-regulatory-overview.mmd](repo:docs/diagrams/mermaid/user-regulatory-overview.mmd).*

The table gives the project's reading. Most of the legal texts were read in the Official Journal. The standards were not
read, because they are paid documents.

| Law | Project reading | Project status |
|-----|-----------------|--------|
| Radio Equipment Directive 2014/53/EU | Applies to the Wi-Fi radio. It also covers safety and electromagnetic compatibility. | Open |
| Radio cybersecurity rules (EU) 2022/30 | Apply to units sold before 11 December 2027. | Open |
| Cyber Resilience Act (EU) 2024/2847 | Applies in full from 11 December 2027. The duty to report exploited vulnerabilities applies since 11 September 2026. | Open |
| RoHS 2011/65/EU and REACH | Apply. A declaration is needed for each part. | Open |
| WEEE 2012/19/EU and packaging (EU) 2025/40 | Apply (marking, and registration in each country). | Open |
| General Product Safety Regulation (EU) 2023/988 | Applies in part. The radio law covers the main safety duties. | Open |
| Product liability (EU) 2024/2853 | Applies to units sold after 9 December 2026. | Open |
| Standby power (EU) 2023/826 | Scope not settled. The design aims at the limits. | Open |
| Light sources (EU) 2019/2020 | Scope not settled. The light output must be measured. | Open |
| Data Act and GDPR | Scope not settled. The device keeps a user name and tokens. | Open |
| Low Voltage and EMC Directives | Not applicable to radio equipment. Their aims apply through the radio law. | Not applicable |
| Batteries Regulation (EU) 2023/1542 | Not applicable: no battery. | Not applicable |

## Is an independent body needed?

A notified body is an organisation that a member state names to examine products. The project reads the law as follows.
No notified body is mandatory when three listed standards are applied in full: one for the radio and two for
cybersecurity. For safety, no listed standard exists under the radio law. The draft file recommends a voluntary
examination for safety, compatibility and radio. The owner has not decided.

## What the evidence is

The compliance matrix maps each legal clause to a project requirement, a test and an evidence file. Its rows are
not verified. A newer checklist gives one line for each essential requirement. The cybersecurity rows point at requirements such as [SYS-013](../reference/requirements/system.md#sys-013-provisioning-security) and
[SYS-029](../reference/requirements/system.md#sys-029-firmware-update-over-the-network), and at the test cases TC-013 and TC-029. Each row is open, and the prototype flash protection ([RISK-013](../reference/risk-register.md#risk-013-private-key-or-token-readable-on-prototypes)) is
noted as open.

The technical file is the folder that a conformity assessment reads. Its index lists the sections:

- 01 general description, the applicability assessment and the conformity route;

- 02 design drawings, the bill of materials, the architecture and the requirements;

- 03 risk and safety analyses, including the cybersecurity risk assessment;

- 04 standards and test reports;

- 05 cybersecurity, including the SBOM and the vulnerability process;

- 06 user information and labelling;

- 07 supplier declarations;

- 08 production and quality;

- 09 the declaration of conformity.

Each section is open. Some content already exists in the repository and is linked from the index, for example the
requirements, the decisions and the fabrication output. None of it is yet the evidence that the law asks for.

## What is planned

- A release is a signed git tag, and the technical file records the baseline tag of each release.

- The order package carries hashes of every file, so a shipped build can be traced (see
  [fabrication output](repo:docs/contributing/fabrication-output.md)).

- Each change is checked against these laws with the project's regulatory check. The check keeps the matrix and the
  technical file current as evidence is made.

## What is not known

- The manufacturer, with a legal name and an address in the EU.

- The housing material of sold units and its fire rating.

- The surface temperature at the higher light levels. A hand calculation says that it can be too high.

- The supplier declarations for RoHS and REACH. They belong in the technical file, section 07, and are open. Part
  choices are in [sourcing](repo:docs/contributing/sourcing.md).

- Emission and radio tests. No such test is recorded (see [radio and antenna](radio-and-antenna.md)).

- The end date of the support period for each unit, and the choice for automatic updates.

Background: [applicability assessment](repo:docs/regulatory/applicability.md),
[risk assessment](repo:docs/regulatory/technical-file/03-risk-and-safety/product-safety-risk-assessment.md),
[essential requirements checklist](repo:docs/regulatory/technical-file/04-standards-and-testing/essential-requirements-checklist.md),
[compliance matrix](repo:docs/regulatory/compliance-matrix.md) and the
[technical file index](repo:docs/regulatory/technical-file/INDEX.md).

<!-- requirements:start -->

## Requirements

The requirements this page covers. Their text is on the [requirement pages](../reference/requirements/index.md).

- [NEED-011](../reference/requirements/needs.md#need-011-professionally-engineered-testable-and-auditable) Professionally engineered, testable and auditable
- [NEED-012](../reference/requirements/needs.md#need-012-licensing-and-publication) Licensing and publication
- [SYS-013](../reference/requirements/system.md#sys-013-provisioning-security) Provisioning security
- [SYS-029](../reference/requirements/system.md#sys-029-firmware-update-over-the-network) Firmware update over the network
- [SYS-044](../reference/requirements/system.md#sys-044-software-bill-of-materials) Software bill of materials
- [SYS-045](../reference/requirements/system.md#sys-045-vulnerability-handling-and-support-period) Vulnerability handling and support period
- [SYS-049](../reference/requirements/system.md#sys-049-not-a-safety-alarm) Not a safety alarm

<!-- requirements:end -->
