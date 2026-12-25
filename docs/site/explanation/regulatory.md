# Regulatory and market access

The unit is designed to be sold in the EU one day, so the design carries the legal duties of that market from the start.
This page says which laws the project thinks apply, which evidence exists, and which does not. It is not a
compliance statement, and it is not legal advice.

**Status, 2026-12-25:** the applicability assessment is a draft with open questions. The compliance matrix has no row
with evidence, and the rows are open. The technical file index lists 19 items, and every item is open. No conformity
evidence exists yet.

## What the project is assumed to be

The applicability assessment (RAA-001, 2026-11-03) rests on these owner answers:

- The unit is a status light on a desk, for makers and professionals.

- It is powered by USB-C at 5 V, at most 500 mA. It has no mains part and no battery.

- It has Wi-Fi, a network interface and an over-the-air firmware update.

- It has an RGB LED ring.

- It is for the EU only, for now.

- The first ten units are prototypes for the owner and are not placed on the market.

- The support period is 5 years, or shorter where the rules allow.

These answers set which laws apply. The assessment is run again when the radio, the battery, the mains, the cloud or
app, the data handling, the market or a function changes.

## Which laws apply

![Applies, with evidence open: Cyber Resilience Act, Radio Equipment Directive, RoHS, REACH, WEEE. Not decided yet: General Product Safety Regulation, Ecodesign and power supplies. Not needed or covered, to verify: Low Voltage Directive, EMC Directive, GDPR. Not applicable: Batteries Regulation.](../../diagrams/generated/mermaid/user-regulatory-overview.svg)

*Figure: the first reading by group. Dotted and dashed borders mark groups that are not settled. No law is shown as met. Source: [user-regulatory-overview.mmd](repo:docs/diagrams/mermaid/user-regulatory-overview.mmd).*

The table gives the project's first reading. Items marked *verify* are not checked against the legal text yet.

| Law | Project reading | Project status |
|-----|-----------------|--------|
| Cyber Resilience Act (EU) 2024/2847 | Applies once units are placed on the market. Self-assessment, unless a class with a third party applies. | Open |
| Radio Equipment Directive 2014/53/EU | Applies to the Wi-Fi radio. A pre-certified module helps, but does not cover the product. | Open |
| Low Voltage Directive 2014/35/EU | Not applicable on the current inputs (5 V USB, no mains). | To verify |
| EMC Directive 2014/30/EU | Covered by the radio route on current inputs. | To verify |
| RoHS 2011/65/EU | Applies. | Open |
| REACH | Applies (information duty for substances of very high concern). | Open |
| WEEE 2012/19/EU | Applies (marking and registration in each country). | Open |
| Batteries Regulation 2023/1542 | Not applicable: no battery. | Not applicable |
| General Product Safety Regulation 2023/988 | Not yet decided. | Open |
| Ecodesign and power supplies | Not yet decided. | Open |
| GDPR | Probably no personal data, to be confirmed. | Open |

The applicability assessment names the harmonised standards that a route would use. The project does not claim that
any of them is met.

## What the evidence is

The compliance matrix maps each legal clause to a project requirement, a test and an evidence file. Its rows come from a
first draft of 2026-11-03, and none is verified. The cybersecurity rows point at requirements such as [SYS-013](../reference/requirements/system.md#sys-013-provisioning-security) and
[SYS-029](../reference/requirements/system.md#sys-029-firmware-update-over-the-network), and at the test cases TC-013 and TC-029. Each row is open, and the prototype flash protection ([RISK-013](../reference/risk-register.md#risk-013-private-key-or-token-readable-on-prototypes)) is
noted as open.

The technical file is the folder that a conformity assessment reads. Its index lists the sections:

- 01 general description and the applicability assessment;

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

- The conformity route for each law. The applicability assessment marks most of them *verify*.

- The supplier declarations for RoHS and REACH. None is on file. A
  [list of each part](repo:docs/regulatory/technical-file/07-supplier-declarations/parts-status.md) shows what public pages say. The parts are on
  [parts and cost](../reference/parts.md).

- The behaviour of the new input circuit. It limits an overvoltage by calculation, and no bench test has run.

- Emission and radio tests. No such test is recorded (see [radio and antenna](radio-and-antenna.md)).

- The end of the support period, and the update plan that goes with it.

Background: [applicability assessment](repo:docs/regulatory/applicability.md),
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
