# Security

The unit is on the local network, and it accepts a web login and firmware updates from that network. This page
explains how it is kept safe in four places: the first setup, the network traffic, the firmware it runs, and the
updates. It states which decisions exist and which parts are not built or tested.

The assumption behind all of it is that the local network may be shared with users the owner does not trust (A3 of the
system requirements). The unit does not use a cloud service.

## First setup

Setup is by a short-lived access point (ADR-0006, accepted 2026-11-07; [SYS-012](../reference/requirements/system.md#sys-012-provisioning-access-point), [SYS-013](../reference/requirements/system.md#sys-013-provisioning-security)):

- The access point starts only when the unit has no credentials, or when the user holds the button for a long press ([SYS-012](../reference/requirements/system.md#sys-012-provisioning-access-point)).

- It stops after 10 minutes (working value) without a completed setup. Then it waits for a new long press, so an
  unset unit does not stay open.

- It accepts one client at a time.

- The Wi-Fi passphrase is 16 characters from a set of 32 that leaves out look-alike characters, which gives 80 bits. The
  unit creates it from its hardware random generator, after the radio has started, so the generator has entropy.

- The page never shows stored credentials or keys.

- The passphrase is printed on a label on the back of the unit ([MECH-006](../reference/requirements/mechanics.md#mech-006-label-area)). The web login password is chosen by the user
  ([SYS-039](../reference/requirements/system.md#sys-039-web-password-rules)).

The access point's driver allows five clients. The firmware enforces one, or a deviation record is needed.

## Network traffic

Traffic follows two rules (ADR-0008, accepted 2026-11-07, option C):

- Plain HTTP is used only inside the setup access point ([SYS-034](../reference/requirements/system.md#sys-034-lan-transport-protection)).

- On the local network, the unit uses TLS with a key that it creates itself (an EC P-256 key). A client checks the
  certificate by its fingerprint, so trust does not depend on dates.

The certificate is valid from 2000-01-01 to 2049-12-31. The unit has no clock when it creates the certificate, so the
dates are fixed. The rule that refuses a connection without a valid time applies to outgoing connections, not to the
unit's own certificate. The requirements are [SYS-034](../reference/requirements/system.md#sys-034-lan-transport-protection) (LAN transport protection) and [SYS-035](../reference/requirements/system.md#sys-035-user-supplied-device-certificate) (device certificate, so
that a company certificate can be used later).

## The firmware

The bootloader is MCUboot. Every image is signed with ECDSA P-256 and SHA-256 from the first build ([SYS-043](../reference/requirements/system.md#sys-043-secure-boot-and-flash-encryption)) (ADR-0007, accepted
2026-11-07, option C in stages):

1. **Stage 1.** Build the signed update path first.

2. **Stage 2.** Prove the chip's fuse procedure on sacrificial boards. The fuses are one-time steps.

3. **Stage 3.** Enable secure boot and flash encryption before any unit leaves the owner.

The fallback is option E, if MCUboot cannot be made to work with the chip's secure boot. A flash budget question is
still open: two image slots with a 25 % margin may not fit in 4 MB. The options are a smaller image, an 8 MB module, or
a differential update. The ADR does not choose among them.

## Updates

[SYS-029](../reference/requirements/system.md#sys-029-firmware-update-over-the-network) requires the firmware update over the network. A bad or unsigned image must not run, and a power loss during an
update must not brick the unit ([SYS-029](../reference/requirements/system.md#sys-029-firmware-update-over-the-network), [SYS-027](../reference/requirements/system.md#sys-027-fault-recovery)). The update image is signed like the boot image (ADR-0007).

[SYS-016](../reference/requirements/system.md#sys-016-interface-access-control) covers access control to the interfaces.

## What is not built or tested

- The software test cases for these requirements are stubs. Of the 12 software test case blocks, 4 have no procedure
  yet (`TBD`), and no security test is recorded as run (see [verification](repo:docs/contributing/verification.md)).

- The prototype flash is not protected. This is recorded as [RISK-013](../reference/risk-register.md#risk-013-private-key-or-token-readable-on-prototypes) and in the compliance matrix.

- No record of stage 2 (fuse procedure on sacrificial boards) or stage 3 (secure boot and flash encryption) is in the
  repository. Spike 7.1 looked at virtual eFuses, which simulate the fuse steps in RAM and are not a real fuse step.

- The cybersecurity rows of the compliance matrix are open. The technical file's cybersecurity section, including the
  SBOM and the vulnerability process, is open too (see [regulatory](regulatory.md)).

Background: [ADR-0006](repo:docs/decisions/ADR-0006-provisioning-and-unit-password.md),
[ADR-0007](repo:docs/decisions/ADR-0007-update-and-boot-security.md),
[ADR-0008](repo:docs/decisions/ADR-0008-transport-protection.md),
[system requirements](repo:docs/requirements/system.md) and the
[compliance matrix](repo:docs/regulatory/compliance-matrix.md).

<!-- requirements:start -->

Vendor-document values are listed, with their source pages and status, in the [evidence register](../reference/evidence-register.md).

## Requirements

The requirements this page covers. Their text is on the [requirement pages](../reference/requirements/index.md).

- [MECH-006](../reference/requirements/mechanics.md#mech-006-label-area) Label area
- [NEED-017](../reference/requirements/needs.md#need-017-update-the-firmware-over-the-air) Update the firmware over the air
- [NEED-019](../reference/requirements/needs.md#need-019-unique-password-per-unit) Unique password per unit
- [SYS-012](../reference/requirements/system.md#sys-012-provisioning-access-point) Provisioning access point
- [SYS-013](../reference/requirements/system.md#sys-013-provisioning-security) Provisioning security
- [SYS-016](../reference/requirements/system.md#sys-016-interface-access-control) Interface access control
- [SYS-027](../reference/requirements/system.md#sys-027-fault-recovery) Fault recovery
- [SYS-029](../reference/requirements/system.md#sys-029-firmware-update-over-the-network) Firmware update over the network
- [SYS-034](../reference/requirements/system.md#sys-034-lan-transport-protection) LAN transport protection
- [SYS-035](../reference/requirements/system.md#sys-035-user-supplied-device-certificate) User-supplied device certificate
- [SYS-039](../reference/requirements/system.md#sys-039-web-password-rules) Web password rules
- [SYS-043](../reference/requirements/system.md#sys-043-secure-boot-and-flash-encryption) Secure boot and flash encryption

<!-- requirements:end -->
