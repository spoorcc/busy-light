# Risk Register

- **Status:** Draft (entries are proposed by the author; the owner reviews and accepts risks)

Entries follow `docs/templates/risk.md`. Review at each gate and before every release. Scores are the author's judgement (1 = low, 5 = high); initial risk = severity x likelihood. Nothing is verified yet: `Verified by` lists the planned test cases, which are still stubs.

Source: goldfish review RV-001 and the "new risks" lists of ADR-0003 to ADR-0008.

### RISK-001 False green from stale or push-only data

- **Hazard / failure mode:** Ring shows success while the build is failing or the sender is dead
- **Cause:** Push-only source with no liveness; long poll interval; Jenkins pin broken after factory reset
- **Effect:** Team trusts a wrong green
- **Severity (1-5):** 4  **Likelihood (1-5):** 4  **Initial risk:** 16
- **Mitigated by:** SYS-010, SYS-033, SYS-006, SYS-041, ARCH-012
- **Residual risk (after mitigation):** Working default: SYS-033 is a Must. Residual risk stays until the heartbeat and max-age rules are tested.
- **Verified by:** TC-010, TC-033
- **Status:** Open

### RISK-002 Frozen ring during hang, reset or image swap

- **Hazard / failure mode:** LEDs hold the last frame (for example green) while the firmware is not running
- **Cause:** Single-wire LEDs keep the last frame; bootloader and swap have no LED driver
- **Effect:** Wrong status shown for seconds up to the swap time
- **Severity (1-5):** 3  **Likelihood (1-5):** 4  **Initial risk:** 12
- **Mitigated by:** SYS-011, SYS-018, SYS-029, ARCH-003, ARCH-014
- **Residual risk (after mitigation):** ADR-0004 item 5: accept and document by default; owner decides after the swap time is measured.
- **Verified by:** TC-011, TC-029
- **Plan 13 update (owner approval 2026-12-05, ADR-0030, `docs/journal/2026-12-05-owner-approval-plan-13.md`; text by the assistant, accepted by the owner with the plan; scores are not re-assessed here, the owner assesses):** the frozen ring stays: the ring holds its last frame during a hang, a watchdog reset, the bootloader and an image swap, and the hold-last-frame time is the swap time. Plan 13 adds no new cause. The owner accepted the frozen ring for hangs and resets (A-6); the image swap stays open.
- **Status:** Open

### RISK-003 Firmware fault exceeds the current budget

- **Hazard / failure mode:** LED current above the USB-C source limit or connector rating
- **Cause:** Limiter is firmware only; bug or corrupt frame
- **Effect:** Brown-out, hot ring, overloaded USB source
- **Severity (1-5):** 4  **Likelihood (1-5):** 2  **Initial risk:** 8
- **Mitigated by:** SYS-020, ARCH-014, ARCH-001, HW-020, HW-021, SW-011, ADR-0030
- **Residual risk (after mitigation):** Hardware backstop is open (ADR-0004 item 4) and is decided after spike 7.5. Owner decision 2026-11-04: a higher current is allowed when the source advertises it (up to [1500] mA, SYS-020), so a limiter fault now overloads a source that advertises more: the backstop question is more important and the limiter budget must follow the CC reading with the safe default of [500] mA.
- **Verified by:** TC-020, TC-111, TC-219
- **Plan 13 update (owner approval 2026-12-05, ADR-0030, `docs/journal/2026-12-05-owner-approval-plan-13.md`; text by the assistant, accepted by the owner with the plan; scores are not re-assessed here, the owner assesses):** the hardware backstop is removed (ADR-0030; the owner waived the trigger of ADR-0004 item 4 on 2026-12-05). On a source that advertises 500 mA the only hardware limit is the fixed limit of U7, at most [1.72] A, 3.44 times the advertised value (HW-020). The firmware cap (SW-011) is the only protection against a firmware fault, a misclassifying CC IC (RISK-042) or a compromised image (RISK-057). The residual risk is higher than before and is accepted by the owner under regulatory outcome (c): no EN 62368-1 or USB Type-C text read, the product is not called compliant, HIGH stays locked until TC-213.
- **Status:** Open

### RISK-004 Brown-out reset when Wi-Fi peak and LED peak coincide

- **Hazard / failure mode:** Random resets under load
- **Cause:** Shared 500 mA budget; transmit peaks (paper budget 7.5: with the ESP32-C3-MINI-1 TX peak of 350 mA at 3.3 V, about 454 mA are used on the 3.3 V rail in the worst case, leaving 46 mA (LDO) or 148 mA (buck at 85 %) of the 500 mA for the LEDs; see `spike-7-5-power-budget-paper.md`)
- **Effect:** Unit restarts, ring dark or frozen
- **Severity (1-5):** 3  **Likelihood (1-5):** 3  **Initial risk:** 9
- **Mitigated by:** SYS-020, SYS-027, ARCH-001, ARCH-014
- **Residual risk (after mitigation):** Needs the power budget and bench measurement (spike 7.5).
- **Verified by:** TC-020, TC-027
- **Status:** Open

### RISK-005 Thermal softening of the printed housing

- **Hazard / failure mode:** Housing deforms near the LEDs and module
- **Cause:** Heat from LEDs and radio in a closed 53 mm shell
- **Effect:** Cosmetic damage; possible LED or antenna shift
- **Severity (1-5):** 2  **Likelihood (1-5):** 3  **Initial risk:** 6
- **Mitigated by:** SYS-020, SYS-028, ARCH-005
- **Residual risk (after mitigation):** Gap G10; thermal check on a prototype.
- **Verified by:** TC-020
- **Status:** Open

### RISK-006 Release key lost or leaked

- **Hazard / failure mode:** Units cannot be updated, or an attacker signs images
- **Cause:** Single offline key; weak handling
- **Effect:** Fleet cannot be fixed, or a hostile image is accepted
- **Severity (1-5):** 5  **Likelihood (1-5):** 2  **Initial risk:** 10
- **Mitigated by:** SYS-029, ARCH-010
- **Residual risk (after mitigation):** Key-management document (G8) must exist before any unit leaves the owner. Owner decision 2026-11-03: accepted. The Espressif MCUboot port holds one key, so a lost or leaked release key means a recall of locked units. Two encrypted copies in separate places and a yearly test reduce the likelihood.
- **Verified by:** TC-029
- **Status:** Open

### RISK-007 Development key or test passphrase shipped in a release

- **Hazard / failure mode:** Release image accepted by a key everyone has
- **Cause:** Build script error
- **Effect:** Anyone can install an image
- **Severity (1-5):** 5  **Likelihood (1-5):** 2  **Initial risk:** 10
- **Mitigated by:** SYS-029, SYS-024, ARCH-010
- **Residual risk (after mitigation):** Release build fails on the development key ID; check is part of TC-029.
- **Verified by:** TC-029
- **Status:** Open

### RISK-008 Image does not fit two slots with margin

- **Hazard / failure mode:** Cannot build or update
- **Cause:** 4 MB flash, 1.0 to 1.5 MB image estimate (paper budget E2a: break-even about 1.31 MiB at the 75 % rule; size ladder E2b: a throw-away image with Wi-Fi, TLS server and client, JSON, DHCP, LED and settings is 792 KB signed, 43 % of the default slot, a lower bound without the web page, update and EAP code)
- **Effect:** Redesign: smaller image, larger flash or different update scheme
- **Severity (1-5):** 4  **Likelihood (1-5):** 4  **Initial risk:** 16
- **Mitigated by:** SYS-026, SYS-029, ARCH-010
- **Residual risk (after mitigation):** Spike 7.1 flash budget decides. A larger module changes the board outline.
- **Verified by:** TC-026
- **Status:** Open

### RISK-009 Zephyr feature missing or unstable on ESP32-C3

- **Hazard / failure mode:** AP+STA, MCUboot, TLS server or LED driver does not work on the pinned revision
- **Cause:** Immature upstream support
- **Effect:** Schedule slip or platform change
- **Severity (1-5):** 4  **Likelihood (1-5):** 3  **Initial risk:** 12
- **Mitigated by:** SYS-025, SYS-026, ARCH-002, ARCH-010, ARCH-015
- **Residual risk (after mitigation):** Spike 7.1 gate; effort cap of [2] weeks per missing feature; see RISK-023 for the secure-boot bootloader chain; local patches need a DEV record. Desk survey (E0, 2026-11-03, source read at v4.5.0): AP+STA exists in the driver (untested on the C3); an RMT LED driver is not needed (ADR-0004 uses SPI); captive-portal DNS is custom code; WPA2-Enterprise is mapped to the Espressif blob; a documented MCUboot failure with flash encryption on the C3 (issue 1866, fixed per the reporter by a `write-block-size` overlay); virtual eFuses exist in v4.5.0 (untested). See `docs/verification/reports/spike-7-1-e0-desk-survey.md`.
- **Verified by:** TC-037
- **Status:** Open

### RISK-010 RAM exhaustion with two TLS sessions

- **Hazard / failure mode:** Handshake fails or device resets under concurrent requests
- **Cause:** Small RAM, TLS buffers, JSON and web buffers (size ladder E2b: static RAM is 285 KB of 360 KB used in the throw-away image; the TLS server alone adds about 75 KB, mostly its 60 000 B mbedTLS heap; run-time heap use unknown)
- **Effect:** Web interface or push unavailable
- **Severity (1-5):** 3  **Likelihood (1-5):** 3  **Initial risk:** 9
- **Mitigated by:** SYS-026, SYS-027, SW-002, ARCH-016, ARCH-017
- **Residual risk (after mitigation):** Needs measured heap with two sessions (spike 7.1) and a limit on concurrent sessions.
- **Verified by:** TC-026
- **Status:** Open

### RISK-011 Antenna detuned by LED ring, housing or ground

- **Hazard / failure mode:** Range below SYS-038
- **Cause:** Module in the ring centre; keep-out violated
- **Effect:** Unit loses Wi-Fi in normal use
- **Severity (1-5):** 4  **Likelihood (1-5):** 3  **Initial risk:** 12
- **Mitigated by:** SYS-038, SYS-028, ARCH-002, ARCH-005
- **Residual risk (after mitigation):** ADR-0003: KiCad keep-out check first, spike 7.2 range test, B as pre-agreed fallback.
- **Verified by:** TC-038
- **Status:** Open

### RISK-012 Unit passphrase exposed through label or weak random source

- **Hazard / failure mode:** Attacker joins the access point or predicts the passphrase
- **Cause:** Label photo; poorly seeded generator at production; prototypes keep secrets in plain flash
- **Effect:** Wi-Fi password captured during provisioning
- **Severity (1-5):** 4  **Likelihood (1-5):** 2  **Initial risk:** 8
- **Mitigated by:** SYS-012, SYS-013, SYS-034, ARCH-015, ARCH-017
- **Residual risk (after mitigation):** ADR-0006: AP off in normal use, [10] min timeout, USB read with button held. Label is a shared secret. WPA3-SAE later.
- **Verified by:** TC-012, TC-013
- **Status:** Open

### RISK-013 Private key or token readable on prototypes

- **Hazard / failure mode:** Someone with the board and a programmer reads flash
- **Cause:** No flash encryption or secure boot on prototypes
- **Effect:** Impersonation of the device; token theft
- **Severity (1-5):** 3  **Likelihood (1-5):** 2  **Initial risk:** 6
- **Mitigated by:** SYS-034, SYS-035, ARCH-017
- **Residual risk (after mitigation):** Prototypes are not for the field. Owner wants secure boot and flash encryption before any unit leaves the owner (2026-11-03); then this risk is closed for those units and replaced by the eFuse risk (RISK-022). Claim limited to network, web interface and access point. EN 18031 / CRA consequence is in the regulatory check.
- **Verified by:** TC-034
- **Status:** Accepted for prototypes

### RISK-014 Downgrade to an old signed image

- **Hazard / failure mode:** Known vulnerability reinstalled
- **Cause:** Release 1 does not block older signed images
- **Effect:** Attacker with the web login runs old firmware
- **Severity (1-5):** 3  **Likelihood (1-5):** 2  **Initial risk:** 6
- **Mitigated by:** SYS-029, SYS-016, ARCH-010, SYS-080
- **Residual risk (after mitigation):** Not assessed. A unit on the market must refuse an older image (owner, 2026-12-24, `docs/journal/2026-12-24-cybersecurity-owner-decisions.md` D2; ADR-0041).
- **Verified by:** TC-029, TC-393. Not yet run.
- **Status:** Accepted for units that are not sold (owner, 2026-11-03); Open for units on the market (owner, 2026-12-24)

### RISK-015 Poll over plain HTTP exposes the Jenkins token

- **Hazard / failure mode:** Token captured on the shared network
- **Cause:** User enters an http URL
- **Effect:** Jenkins account misuse
- **Severity (1-5):** 3  **Likelihood (1-5):** 3  **Initial risk:** 9
- **Mitigated by:** SYS-079, SYS-007, SYS-004
- **Residual risk (after mitigation):** Not assessed. The owner forbids a credential over plain HTTP (2026-12-24, `docs/journal/2026-12-24-cybersecurity-owner-decisions.md` D1). A source without a credential can still give a false state.
- **Verified by:** TC-392, TC-007. Not yet run.
- **Status:** Open for the token until TC-392 passes. The false state from a source without a credential is accepted (owner, 2026-12-24, `docs/journal/2026-12-24-cybersecurity-owner-decisions.md` D8)

### RISK-016 Pinned device key breaks after factory reset

- **Hazard / failure mode:** Jenkins push fails or ring shows stale
- **Cause:** Reset creates a new key (SYS-041)
- **Effect:** Silent loss of updates
- **Severity (1-5):** 3  **Likelihood (1-5):** 3  **Initial risk:** 9
- **Mitigated by:** SYS-041, SYS-033, ARCH-017, ARCH-018
- **Residual risk (after mitigation):** SYS-033 liveness shows stale; the manual must say that the pin changes.
- **Verified by:** TC-041
- **Status:** Open

### RISK-017 Settings or secrets corrupted by power cut

- **Hazard / failure mode:** Unit loses configuration or the unit passphrase
- **Cause:** Write interrupted
- **Effect:** Unit needs reprovisioning; lost passphrase needs USB recovery
- **Severity (1-5):** 3  **Likelihood (1-5):** 3  **Initial risk:** 9
- **Mitigated by:** SYS-019, SYS-027, SYS-029, ARCH-018
- **Residual risk (after mitigation):** Atomic record with checksum; real power-cut rig on hardware is mandatory evidence (RV-001 item 19).
- **Verified by:** TC-019
- **Status:** Open

### RISK-018 Hostile input crashes or hangs the device

- **Hazard / failure mode:** Malformed JSON, PEM or update stream
- **Cause:** Parsers on untrusted input
- **Effect:** Denial of service on a shared network
- **Severity (1-5):** 3  **Likelihood (1-5):** 3  **Initial risk:** 9
- **Mitigated by:** SYS-005, SYS-027, SW-003, ARCH-012, ARCH-013, ARCH-016
- **Residual risk (after mitigation):** Limits per ADR-0005; fuzz targets to be written as SW requirements.
- **Verified by:** TC-005
- **Status:** Open

### RISK-019 Wrong time accepted

- **Hazard / failure mode:** Certificate checks pass or fail wrongly
- **Cause:** No RTC; unauthenticated NTP
- **Effect:** Expired certificate accepted, or valid one refused
- **Severity (1-5):** 3  **Likelihood (1-5):** 3  **Initial risk:** 9
- **Mitigated by:** SYS-031, ARCH-015
- **Residual risk (after mitigation):** Lower bound at the build date; scope is outgoing connections only.
- **Verified by:** TC-031. Not yet run.
- **Status:** Residual risk accepted (owner, 2026-12-24, `docs/journal/2026-12-24-cybersecurity-owner-decisions.md` D8). It holds only after TC-031 passes

### RISK-020 Closed-source Wi-Fi blob licence or supply change

- **Hazard / failure mode:** Cannot build or redistribute
- **Cause:** Espressif binary blobs in the stack
- **Effect:** Open-source release or build blocked
- **Severity (1-5):** 3  **Likelihood (1-5):** 2  **Initial risk:** 6
- **Mitigated by:** SYS-024, SYS-026, ARCH-002
- **Residual risk (after mitigation):** Check licence and pin hashes; SBOM requirement carried from RV-001 item 23.
- **Verified by:** TC-024
- **Status:** Open

### RISK-021 Photobiological or glare limit exceeded at full white

- **Hazard / failure mode:** Ring too bright at close range
- **Cause:** 16 LEDs at full white
- **Effect:** User discomfort; possible EN 62471 issue
- **Severity (1-5):** 2  **Likelihood (1-5):** 2  **Initial risk:** 4
- **Mitigated by:** SYS-001, SYS-020, ARCH-014
- **Residual risk (after mitigation):** Gap G11; the limiter lowers the maximum; assessment needed before field units.
- **Verified by:** TC-001
- **Status:** Open

### RISK-022 Irreversible eFuse step bricks a unit

- **Hazard / failure mode:** Secure boot or flash encryption is enabled wrongly and the unit cannot be programmed or updated again
- **Cause:** One-time eFuse programming; wrong key, wrong bootloader or an interrupted step; MCUboot with the chip's secure boot is unproven
- **Effect:** Lost unit; for a batch, a lost batch or units that cannot be fixed in the field
- **Severity (1-5):** 4  **Likelihood (1-5):** 3  **Initial risk:** 12
- **Mitigated by:** SYS-029, ARCH-010
- **Residual risk (after mitigation):** Possible rehearsal with virtual eFuses (Zephyr `ESP32_EFUSE_VIRTUAL`, untested); module revision at least v0.3; procedure proven on sacrificial boards first; first 10 prototypes without eFuse steps; production step scripted and checked. The staged plan is in ADR-0007; the owner decides after spike 7.1.
- **Verified by:** TC-029
- **Status:** Open

### RISK-023 Secure boot needs a second bootloader build chain

- **Hazard / failure mode:** The chip's secure boot v2 and flash encryption cannot be enabled in the bootloader that Zephyr sysbuild builds
- **Cause:** Zephyr v4.5.0 MCUboot (`boot/zephyr`) has no such options; they exist only in the standalone Espressif port, which needs an ESP-IDF 6.0.x HAL (spike 7.1 E11a)
- **Effect:** A second, pinned build chain and a second toolchain in the product; the flash map of the bootloader and of the Zephyr application must match; more to audit (SBOM, SYS-044) and to keep secure (CRA)
- **Severity (1-5):** 3  **Likelihood (1-5):** 4  **Initial risk:** 12
- **Mitigated by:** SYS-043, SYS-044, ARCH-010
- **Residual risk (after mitigation):** Owner decision pending: accept a pinned ESP-IDF bootloader build, or reconsider secure boot for release 1. Stage 1 prototypes are not affected.
- **Verified by:** TC-043
- **Status:** Open

### RISK-024 Source advertises more current than it delivers

- **Hazard / failure mode:** The source advertises 1.5 A but supplies less (weak charger, long or thin cable, cable drop)
- **Cause:** Allowed current follows the CC advertisement (SYS-020, ADR-0009)
- **Effect:** Brown-out reset of the device, or the source shuts down
- **Severity (1-5):** 3  **Likelihood (1-5):** 3  **Initial risk:** 9
- **Mitigated by:** SYS-020, HW-003, HW-004, ARCH-001
- **Residual risk (after mitigation):** Margin of [10] % on the advertised value; a brown-out detector that drops the limit to [500] mA after a reset (to specify)
- **Verified by:** TC-203
- **Status:** Open

### RISK-025 CC voltage read wrongly

- **Hazard / failure mode:** The advertised current is read wrongly and the device draws up to 1350 mA from a source that advertises 500 mA
- **Cause:** ADC error, Wi-Fi noise, tolerance of Rd or Rp (ADR-0009)
- **Effect:** Overloaded source or cable
- **Severity (1-5):** 4  **Likelihood (1-5):** 2  **Initial risk:** 8
- **Mitigated by:** SYS-020, HW-003, ARCH-001, ARCH-014, SW-011, ADR-0030
- **Residual risk (after mitigation):** Single threshold inside the gap between the bands, repeated reads, fallback to [500] mA; a hardware current limit is wanted by the owner (HW-010, ADR-0004 item 4): it starts at [500] mA and is raised by the firmware after the CC read. It covers a stopped firmware and a short circuit, **not** a firmware that misreads CC and raises the limit itself (RV-006 S1); an independent path from firmware faults is decided in ADR-0016; it does not cover a fault of the detection IC itself (RISK-042)
- **Verified by:** TC-203, TC-020
- **Plan 13 update (owner approval 2026-12-05, ADR-0030, `docs/journal/2026-12-05-owner-approval-plan-13.md`; text by the assistant, accepted by the owner with the plan; scores are not re-assessed here, the owner assesses):** the hardware limit that started at [500] mA and was raised after the CC read (HW-010) is gone. A wrong CC read now has no bound below the fixed limit of U7 (HW-020). The firmware keeps the repeated reads, the DEFAULT cap on any change or error and the lock (SW-005, SW-007, SW-008).
- **Status:** Open

### RISK-026 CC pin over-voltage damages the processor input

- **Hazard / failure mode:** The CC pin sees a voltage above the processor pin rating (VCONN supply or a fault) and damages the ADC pin
- **Cause:** CC lines connect directly to processor inputs without a divider (ADR-0009, option A)
- **Effect:** Unit does not start or cannot read the advertised current
- **Severity (1-5):** 3  **Likelihood (1-5):** 2  **Initial risk:** 6
- **Mitigated by:** SYS-020, HW-003
- **Residual risk (after mitigation):** Pin voltage rating still *not found* in the sources read; with ADR-0016 the CC pins belong to a detection IC (the ADC pin no longer touches CC); TUSB321 datasheet: CC pins 6 V absolute maximum, 7 kV HBM (`docs/verification/reports/cc-ic-datasheet-evidence.md`); a fault above 6 V on CC and a clamp are still to decide
- **Verified by:** TC-203
- **Status:** Open

### RISK-027 Hardware current limit band is wider than the margin

- **Hazard / failure mode:** The limit band is up to +25 % at 500 mA and up to about +5 % over the advertised 1500 mA at the top step, so the limit does not protect a source at its exact rating, or trips below the firmware value
- **Cause:** Tolerance of the current-limit switch and of the set resistor (ADR-0010, finding 2)
- **Effect:** Overloaded source, or a false trip on a legitimate draw
- **Severity (1-5):** 3  **Likelihood (1-5):** 3  **Initial risk:** 9
- **Mitigated by:** HW-010, SYS-020, ADR-0010, HW-020, ADR-0030
- **Residual risk (after mitigation):** Band chosen by owner instruction 2026-11-04 (ADR-0010 open points 1 and 2): 506 to 623 mA at the first step with a 500 mA firmware budget; 1366 to 1577 mA at the top step with a 1350 mA firmware value. The limit can be up to about 5 % over a 1.5 A source rating in a fault; not assessed further. Owner confirmation, bench values (TC-210) and the thermal analysis are open
- **Verified by:** TC-203, TC-020, TC-219
- **Plan 13 update (owner approval 2026-12-05, ADR-0030, `docs/journal/2026-12-05-owner-approval-plan-13.md`; text by the assistant, accepted by the owner with the plan; scores are not re-assessed here, the owner assesses):** the three-step limit band of HW-010 no longer exists. One fixed limit stays (HW-020, 16.2 kohm 0.1 % at most 50 ppm/K, bracket [1.45] to [1.72] A). The limit is far above a 500 mA source by design (owner decision, ADR-0030), so the risk of a limit band wider than the margin is replaced by RISK-003 and RISK-058. U7 at 1.72 A is above its recommended row (compliance-matrix F17); the owner accepts the paper figures until TC-219. The risk stays Open until S1 and TC-219.
- **Status:** Open

### RISK-028 Peak above the limit collapses the 5 V rail

- **Hazard / failure mode:** A peak above the constant-current limit lets the 5 V rail fall, the buck draws more current as a constant-power load, and the unit resets
- **Cause:** Constant-current limiting without foldback; Wi-Fi and LED peaks coincide (ADR-0010, E5)
- **Effect:** Brown-out reset in the field; related to RISK-004
- **Severity (1-5):** 3  **Likelihood (1-5):** 3  **Initial risk:** 9
- **Mitigated by:** HW-004, HW-010, ADR-0010 (firmware budget below the minimum hardware limit, bulk capacitance)
- **Residual risk (after mitigation):** Not assessed; no simulation or bench evidence yet (behavioural model in `hw/sim/` proposed)
- **Verified by:** TC-020, TC-203
- **Status:** Open

### RISK-029 Higher current step stays on after a firmware fault

- **Hazard / failure mode:** The limit select output is driven high while the firmware hangs, or the select MOSFET shorts, so the higher step stays on
- **Cause:** Single fault in the select path (ADR-0010)
- **Effect:** The hardware backstop allows the higher limit; this single fault is not covered
- **Severity (1-5):** 3  **Likelihood (1-5):** 2  **Initial risk:** 6
- **Mitigated by:** HW-010, ADR-0010 (gate pull-downs, R1-only start state)
- **Residual risk (after mitigation):** Not assessed; owner to accept or add a watchdog-driven drop to the lower step
- **Verified by:** TC-020
- **Plan 13 update (owner approval 2026-12-05, ADR-0030, `docs/journal/2026-12-05-owner-approval-plan-13.md`; text by the assistant, accepted by the owner with the plan; scores are not re-assessed here, the owner assesses):** closed by removal, not by a control. The select outputs, the select MOSFETs and the select AND cells go with plan 13 (HW-010 Superseded by HW-020 and HW-021), so a higher step cannot stay on. The stored schematic still has the select path until S4 stores the change. The remaining hazard (the cap stays high after a firmware fault) moves to RISK-003 and RISK-057.
- **Status:** Closed by removal (plan 13, owner approval 2026-12-05; effective when S4 stores the schematic without the select path)

### RISK-030 Chosen current-limit switch unavailable or not recommended for new designs

- **Hazard / failure mode:** The switch is an extended part, goes out of stock or is marked not recommended for new designs (as found for TPS2553-1 and AP22802)
- **Cause:** Single-source part in a 5-year support period (SYS-021 cost)
- **Effect:** Re-layout and re-verification for another part
- **Severity (1-5):** 3  **Likelihood (1-5):** 3  **Initial risk:** 9
- **Mitigated by:** HW-010, SYS-021, ADR-0010
- **Residual risk (after mitigation):** Not assessed; second source with the same footprint to be named in the BOM
- **Verified by:** Design review of the BOM at G2 of ADR-0012
- **Status:** Open

### RISK-031 USB-C receptacle does not fit inside the LED ring

- **Hazard / failure mode:** The receptacle (8.94 mm wide, reaching in to about R 16) collides with the LED ring (R 20, pitch 7.85 mm, LED bodies about 2 mm)
- **Cause:** 16 LEDs on a ring of 40 mm and a board of 46 mm (HW-001), receptacle on the same side at the board edge (HW-003, SYS-022); found by the FreeCAD spike model (`mech-spike-model.md`, check UsbC-Leds, 2.6 mm3 overlap)
- **Effect:** Board cannot be laid out as specified; no azimuth works on this ring
- **Severity (1-5):** 3  **Likelihood (1-5):** 5  **Initial risk:** 15
- **Mitigated by:** HW-001, HW-003, SYS-022, ARCH-003
- **Residual risk (after mitigation):** Modelled on the spike branch `spike/mech-concept` (placeholders): V1 board tab plus wall bulge passes all checks, largest outer dimension 57.43 mm; V2 bottom-side receptacle passes with a floor pocket or taller posts but breaks the one-side assembly of SYS-022; a larger ring is not possible within 58 mm. Owner decision needed.
- **Verified by:** TC-201, TC-209
- **Status:** Open

### RISK-032 Generated layout fails RF or EMC review

- **Hazard / failure mode:** The scripted placement and routing of the antenna, USB-C and ESD area is worse than a hand layout and the failure is found late
- **Cause:** ADR-0012 option B (generated hardware); keep-out of ADR-0011 already below the vendor figure
- **Effect:** Board respin; RED radio and EMC evidence delayed
- **Severity (1-5):** 4  **Likelihood (1-5):** 3  **Initial risk:** 12
- **Mitigated by:** ADR-0012 items 3, 5, 6 (DRC-enforced keep-out, review set, pre-compliance scan, fallback to GUI routing)
- **Residual risk (after mitigation):** Not assessed; no RF evidence exists (spike used a stand-in)
- **Verified by:** Gate G2 of ADR-0012; TC-nnn to be written
- **Status:** Open

### RISK-033 Generator or build tool compromised, changed or abandoned

- **Hazard / failure mode:** A dependency (kiutils, KiCad, Freerouting jar, Java runtime) changes a net or part in the generated hardware, or is abandoned during the 5-year support period
- **Cause:** Hardware authored by code; community tools; unsigned jar; floating tags
- **Effect:** Wrong or non-reproducible board that still passes ERC
- **Severity (1-5):** 4  **Likelihood (1-5):** 2  **Initial risk:** 8
- **Mitigated by:** ADR-0012 items 4, 11, 12 (digest and hash pins, tool-qualification table, SBOM, regeneration gate, tool change procedure)
- **Residual risk (after mitigation):** Not assessed; pins are not yet in place
- **Verified by:** Gate G1 of ADR-0012
- **Status:** Open

### RISK-034 Generated files and generator drift apart

- **Hazard / failure mode:** A reviewer or the owner saves a generated file in the KiCad GUI (KiCad 10 rewrites the format), or a manual edit passes the check
- **Cause:** Committed generated files; the semantic dump covered parts, nets and positions only
- **Effect:** Released board differs from the reviewed source
- **Severity (1-5):** 3  **Likelihood (1-5):** 3  **Initial risk:** 9
- **Mitigated by:** ADR-0012 items 1 and 11 (marker, full-scope dump, CI regeneration gate, negative tests)
- **Residual risk (after mitigation):** Not assessed; the gate is not implemented
- **Verified by:** Gate G1 of ADR-0012
- **Status:** Open

### RISK-035 Licence-incompatible dependency in the build

- **Hazard / failure mode:** A dependency or blob (Wi-Fi binaries, Mbed TLS licence choice, KiCad or vendor libraries) has terms that conflict with Apache-2.0 for code or CC BY-NC-SA 4.0 for the rest
- **Cause:** Mixed licences (ADR-0013); vendor material may land in the repository under the catch-all CC licence
- **Effect:** Distribution not allowed, or a licence violation in a published image or file
- **Severity (1-5):** 3  **Likelihood (1-5):** 3  **Initial risk:** 9
- **Mitigated by:** ADR-0013 item 6, SYS-044
- **Residual risk (after mitigation):** Not assessed; compatibility table and NOTICE file do not exist yet (RV-005)
- **Verified by:** `reuse lint` in CI; compatibility table (to be written)
- **Status:** Open

### RISK-036 Meaning of "non-commercial" leads to a dispute

- **Hazard / failure mode:** Hobbyists, charities, schools and companies disagree with the owner on what CC BY-NC-SA 4.0 allows
- **Cause:** The licence text defines non-commercial vaguely; LICENSE.md gives no examples
- **Effect:** Dispute, bad reputation or a licence that cannot be enforced
- **Severity (1-5):** 3  **Likelihood (1-5):** 3  **Initial risk:** 9
- **Mitigated by:** ADR-0013, LICENSE.md
- **Residual risk (after mitigation):** Not assessed; FAQ with examples and a lawyer check are open (RV-005)
- **Verified by:** Legal review (no test case)
- **Status:** Open

### RISK-037 Contributor terms are not enforceable

- **Hazard / failure mode:** Contributions arrive without a valid grant, so the owner cannot license them commercially or defend the licence
- **Cause:** Draft terms in CONTRIBUTING.md; a sign-off certifies origin but is not a licence grant
- **Effect:** Split ownership of the design; the commercial route is blocked
- **Severity (1-5):** 3  **Likelihood (1-5):** 2  **Initial risk:** 6
- **Mitigated by:** CONTRIBUTING.md notice (no outside contributions until the legal check), ADR-0013
- **Residual risk (after mitigation):** Not assessed
- **Verified by:** Legal review (no test case)
- **Status:** Open

### RISK-038 CRA role differs from the open-source steward assumption

- **Hazard / failure mode:** The project is treated as a manufacturer of a product with digital elements, not as an open-source steward
- **Cause:** Hardware and documents are source-available (not open source) and the owner may sell commercial licences (ADR-0013)
- **Effect:** Full manufacturer duties (vulnerability handling, SBOM, reporting) apply to published firmware
- **Severity (1-5):** 3  **Likelihood (1-5):** 4  **Initial risk:** 12
- **Mitigated by:** ADR-0013, SYS-044, SYS-045
- **Residual risk (after mitigation):** Plan for the manufacturer role; legal check open (applicability.md question 4)
- **Verified by:** Regulatory check (no test case)
- **Status:** Open

### RISK-039 Bayonet lug creeps, breaks or releases

- **Hazard / failure mode:** The printed lugs or the detent creep in a warm unit, break, or release when the unit is turned by hand; the unit falls
- **Cause:** FDM lugs in PETG or ASA at 50 to 60 deg C; hanging and leverage loads; a 30 degree turn unlocks (ADR-0014)
- **Effect:** Unit falls off a wall or stand while on USB power
- **Severity (1-5):** 3  **Likelihood (1-5):** 3  **Initial risk:** 9
- **Mitigated by:** MECH-007, MECH-008, ADR-0014
- **Residual risk (after mitigation):** Not assessed; load case, unlock torque and geometry are open (RV-007)
- **Verified by:** TC-307, TC-308
- **Status:** Open

### RISK-040 Accessory covers the label or puts metal near the antenna

- **Hazard / failure mode:** A locked accessory hides the label with the passphrase, or has a metal part near the antenna
- **Cause:** Label and accessories share the back; accessories are made by users
- **Effect:** Passphrase unreadable while mounted; range loss or detuning (RISK-011)
- **Severity (1-5):** 3  **Likelihood (1-5):** 3  **Initial risk:** 9
- **Mitigated by:** MECH-006, MECH-007, MECH-003
- **Residual risk (after mitigation):** Not assessed; range test with accessories attached is not planned yet (RV-007)
- **Verified by:** TC-306, TC-303
- **Status:** Open

### RISK-041 Orientation is reported wrongly

- **Hazard / failure mode:** The level gauge starts at the wrong place: flat unit, stand tilt near the 30 degree limit, ring facing down, sensor failed or knocked
- **Cause:** An accelerometer gives no in-plane direction when flat (SYS-047)
- **Effect:** A level is read wrongly (display only; status colours are not affected)
- **Severity (1-5):** 2  **Likelihood (1-5):** 3  **Initial risk:** 6
- **Mitigated by:** SYS-047, HW-011
- **Residual risk (after mitigation):** Not assessed; filtering, hysteresis and face-down behaviour are open (RV-007)
- **Verified by:** TC-047, TC-211
- **Status:** Open

### RISK-042 CC detection IC misclassifies a charger with no firmware second opinion

- **Hazard / failure mode:** The IC reports 1.5 A for a source that advertises the default current (or latches or fails with its output low), so the gate and the firmware both read "high" and the high step switches on
- **Cause:** The IC thresholds fill the 90 mV gap between the bands (0.61 to 0.70 V); a fault in the IC or its output; the Type-C specification was not read (ADR-0016)
- **Effect:** Overloaded source or cable; the hardware gate no longer protects (it is independent of firmware faults only)
- **Severity (1-5):** 4  **Likelihood (1-5):** 2  **Initial risk:** 8
- **Mitigated by:** HW-003, HW-010, ADR-0016, HW-021, SW-011, ADR-0030
- **Residual risk (after mitigation):** Not assessed; band-edge and fault-injection tests are open; a diverse second opinion (ADC or comparator) is not part of ADR-0016; a start-up hold-off of at least [200] ms on the gate is required (HW-010) because the IC output level before its first debounce is not stated
- **Verified by:** TC-203, TC-210, TC-219
- **Plan 13 update (owner approval 2026-12-05, ADR-0030, `docs/journal/2026-12-05-owner-approval-plan-13.md`; text by the assistant, accepted by the owner with the plan; scores are not re-assessed here, the owner assesses):** the CC IC is now the only sensor and no AND gate or select cross-checks it. A misread on a 500 mA source gives the HIGH_LOCKED budget, with no independent bound below the fixed limit of U7 (HW-020). The brown-out lock does not see a source that shuts off cleanly. The fault-injection rows of TC-210 are replaced by TC-219 (the rows that stay are listed there).
- **Status:** Open

### RISK-043 CC detection IC temperature range, package or availability

- **Hazard / failure mode:** The IC is specified for 0 to 70 C recommended (datasheet) in a closed housing with a hot LED ring; its X2QFN 1.6 mm package may not suit the shop; it goes out of stock or has one source
- **Cause:** Single candidate part (ADR-0016); conflicting range of the vendor and a distributor listing
- **Effect:** Misreads at temperature, assembly yield loss, or a re-layout for another part
- **Severity (1-5):** 3  **Likelihood (1-5):** 3  **Initial risk:** 9
- **Mitigated by:** HW-003, ADR-0016 item 3 (checks before a part is fixed), SYS-021, HW-013, HW-021
- **Residual risk (after mitigation):** TUSB321 chosen by the owner 2026-11-04; datasheet confirms 0 to 70 C, the prototype must record the IC ambient (HW-003) with PTN5150A as fallback; the older PTN5150 states -40 to +85 C and is a candidate second source (PTN5150A not read; `docs/verification/reports/cc-ic-datasheet-evidence.md`)
- **Verified by:** Design review of the BOM at G2 of ADR-0012; TC-203, TC-219
- **Plan 13 update (owner approval 2026-12-05, ADR-0030, `docs/journal/2026-12-05-owner-approval-plan-13.md`; text by the assistant, accepted by the owner with the plan; scores are not re-assessed here, the owner assesses):** the IC is now the only sensor, so its 0 to 70 degC range matters more. HW-013 keeps the IC ambient at most [70] degC, and TC-219 has a cold-start row. The part, package and stock questions are unchanged.
- **Status:** Open

### RISK-044 Hold-off supervisor of the current-limit gate fails or is mis-set

- **Hazard / failure mode:** The start-up hold-off of the gate (HW-010) is lost or too short: the supervisor output is stuck high or shorted, its delay capacitor is shorted, open, mis-valued (X7R loses capacitance under DC bias) or leaks, or a dip of VBUS does not discharge the capacitor and so does not restart the full delay
- **Cause:** One extra part in the gate path (ADR-0016 spike, version 3); the delay is set by a capacitor (TPS3840: tD = 618937 x C + 50 us, datasheet constants); the datasheets do not state the discharge time of the delay capacitor or its leakage
- **Effect:** An IC output glitch before its first debounce (RISK-042) can switch on the high current step for a source that advertises the default current
- **Severity (1-5):** 4  **Likelihood (1-5):** 2  **Initial risk:** 8
- **Mitigated by:** HW-010 (hold-off at least [200] ms, at most [600] ms), SW-005 (firmware waits for equal reads), `docs/verification/reports/datasheet-evidence-supervisor.md` on branch `spike/hw-gate` (candidate part TPS3840DL40; C0G or film capacitor at 5 % or better is needed for a 200 to 600 ms window), HW-021
- **Residual risk (after mitigation):** Not assessed. Part not chosen (owner decision). Dip restart is not guaranteed by the datasheets and needs a bench or simulation check; a stuck-high output is a single fault that removes the hold-off, not covered by the gate itself; with the CC IC output pulled up to VBUS_IC, a supervisor stuck high is the only barrier left when VBUS is gone and 3V3 is still up (goldfish v3a H1); a dip to 4.1 to 4.4 V (between the supervisor threshold and the 4.5 V of the CC IC) gives no restart; faults of C1, R6 and the inverter are silent; the firmware cannot see the gate state (SW-009, Draft). Update 2026-11-22 (RV-016 row 8): after ADR-0023 the inverter and R6 are gone (R8 10 kohm to 3V3 pulls the node up); a supervisor that is missing or not soldered now leaves the gate open (RISK-047) Update 2026-11-29 (plan 08 S6a): the stored board carries the TPS3808G01DBVR (U5, ADR-0025) with R6, R26, R27, C33 and C34 inside their placement rules (22 of 22 rules measured and met, `docs/verification/reports/p1-board.md`); this is layout evidence only, the hold-off window, the dip restart and the stuck-high output are not measured (TC-210 not run).
- **Verified by:** TC-210 (dip and repeated plug-in), TC-203, TC-219
- **Plan 13 update (owner approval 2026-12-05, ADR-0030, `docs/journal/2026-12-05-owner-approval-plan-13.md`; text by the assistant, accepted by the owner with the plan; scores are not re-assessed here, the owner assesses):** the supervisor U5 stays as the supply-valid qualifier of GATE_OK_RB (HW-021); it no longer holds off a hardware select. The hazard now is a stuck or mis-set U5 that lets the firmware count reads or raise the cap early. The firmware waits for equal counted reads (SW-005) and GATE_OK_RB must be high (SW-009). TC-219 rows cover the fault cases that stay.
- **Status:** Open

### RISK-045 ILIM select switch signal pin above its supply rating while 3V3 is off

- **Hazard / failure mode:** At every power-up the ILIM node of the TPS2553 (about 1 V, assumed) is above the absolute maximum signal voltage of the select switch (VDD + 0.5 V) while 3V3 is below about 0.5 V; the datasheet states no leakage, clamp current or switch state for that case
- **Cause:** The TPS2553 is enabled from VBUS_IC and 3V3 is derived from its output, so 3V3 always rises after the ILIM node; the TMUX1101 (owner decision 2026-11-05) states no behaviour for a signal above VDD + 0.5 V
- **Effect:** A current into or out of the switch pin changes the ILIM current for a short time and so the current limit at power-up (up to about 7 uA of the 21 uA of step 1, first-order, assumed clamp); possible slow damage of the switch; with the fallback TS5A3166 a powered-off leakage of 1 to 5 uA breaks the step margins
- **Severity (1-5):** 3  **Likelihood (1-5):** 3  **Initial risk:** 9
- **Mitigated by:** the switch supply from VBUS_IC (owner decision 2026-11-07, `analysis-tmux1101-supply-from-vbus.md`, Proposed; removes the exceedance by the supply ordering, not yet shown on a bench), HW-010 (proposed amendment items (a) and (e)), DEV-001 (Proposed), the lowest step at power-up (switch off by the 100 kohm pull-down, SW-005), fallback part TS5A3166, ADR-0010, ADR-0016
- **Residual risk (after mitigation):** Not assessed. ILIM pin voltage, the 3V3 ramp (regulator not chosen) and the TMUX1101 behaviour are unknown; no bench record exists. The scores are the author's judgement
- **Verified by:** TC-210
- **Plan 13 update (owner approval 2026-12-05, ADR-0030, `docs/journal/2026-12-05-owner-approval-plan-13.md`; text by the assistant, accepted by the owner with the plan; scores are not re-assessed here, the owner assesses):** the TMUX1101 select switches U14 and U15 go with plan 13, so the hazard object goes. The risk stays Open until S4 stores the schematic without them; the owner or the author then closes it by removal.
- **Status:** Open

### RISK-046 Hot-plug surge above the absolute maximum of parts on VBUS_IC and +5V on the prototype

- **Hazard / failure mode:** The surge at a live plug-in exceeds 6 V at the TUSB321 and TMUX1101 supply pins and the TLV75733P input, 7 V at the TPS2553, or 5.3 V at the LED placeholder
- **Cause:** A plain 5 V TVS clamps at 10 to 14 V at 1 A to 12 A; ringing of the cable inductance against the ceramics may overshoot the supply; the real surge is not known (ADR-0021, `analysis-vbus-5v-part-ratings.md`)
- **Effect:** Damage or early failure of a part on the prototype; on a product, field failures and a safety and CRA/LVD question
- **Severity (1-5):** 3  **Likelihood (1-5):** 4  **Initial risk:** 12
- **Mitigated by:** TVS1 PESD5V0S1BA, series resistor and 5.1 V zener at the TUSB321 and TMUX1101 supply pins (HW-010 amendment), the damping footprint HW-017, lab supply and short cable for the first plug-ins, measurement in TC-217
- **Residual risk (after mitigation):** Not assessed. TPS2553, regulator and LEDs have no local protection; no measurement exists. The scores are the author's judgement
- **Verified by:** TC-217
- **Plan 13 update (owner approval 2026-12-05, ADR-0030, `docs/journal/2026-12-05-owner-approval-plan-13.md`; text by the assistant, accepted by the owner with the plan; scores are not re-assessed here, the owner assesses):** the surge protection of U1 and the supply pins that stay is unchanged. The series resistor and 5.1 V zener at the TMUX1101 supply pins (DZ14, DZ15) go with the parts. The TPS2553, the regulator and the LEDs still have no local protection; TC-217 stays open.
- **Status:** Open

### RISK-047 Gate fails open when the hold-off supervisor U5 is missing or not soldered (P1)

- **Hazard / failure mode:** The HW-010 hold-off is lost without a visible symptom: U5 is not fitted (no LCSC or JLCPCB listing), its RESET joint is open, or a push-pull variant replaces it
- **Cause:** ADR-0023 wires the TPS3840 RESET and the TPS2553 FAULT on one node with one pull-up (R8, 10 kohm to 3V3); without U5 the pull-up holds the node "OK"
- **Effect:** A source that advertises the default current can be loaded above its limit at plug-in (RISK-042, RISK-044)
- **Severity (1-5):** 4  **Likelihood (1-5):** 3  **Initial risk:** 12
- **Mitigated by:** HW-010 (hold-off), `scripts/fab_check.py` MUST_PLACE (an order package without U5 fails unless the owner waives it, 2026-11-22), RV-016 row 1, RV-017 rows 2 and 15 (open-drain output required), HW-021
- **Residual risk (after mitigation):** Not assessed. A hand-fitted U5 or an open joint is not checked by any test; a firmware plausibility check (GATE_OK_RB high much earlier than the hold-off) is proposed, not written
- **Verified by:** TC-210 (to extend), bring-up inspection O7 (to rewrite), TC-219
- **Plan 13 update (owner approval 2026-12-05, ADR-0030, `docs/journal/2026-12-05-owner-approval-plan-13.md`; text by the assistant, accepted by the owner with the plan; scores are not re-assessed here, the owner assesses):** U5 stays (HW-021). A missing or open U5 now lets the firmware see GATE_OK_RB high too early; no hardware step follows. TC-219 row 19 records it as not covered. The firmware plausibility check stays proposed, not written.
- **Status:** Open

### RISK-048 Firmware holds the current-limit gate open through GPIO6 (P1)

- **Hazard / failure mode:** GPIO6 configured as an output and driven high overrides the open-drain RESET and FAULT on GATE_OK_RB, so neither the hold-off nor a limiter fault closes the gate; both outputs are overstressed
- **Cause:** ADR-0023 put GPIO6 directly on the gate node (no series resistor); no requirement keeps GPIO6 (or GPIO0 on CC_OK_1A5) an input
- **Effect:** The hardware independence of the gate from the firmware (ADR-0016) is lost for a pin-control bug or a stray register write
- **Severity (1-5):** 4  **Likelihood (1-5):** 2  **Initial risk:** 8
- **Mitigated by:** ADR-0024 (Proposed; schematic drawn, board not yet re-placed): GPIO6 behind the AND gate U10, GPIO0 behind R23 (10 kohm), both off the gate input nets (`tests/test_gate_logic_full.py`); SW-009 proposal: GPIO0 and GPIO6 inputs only, register test
- **Residual risk (after mitigation):** Not assessed
- **Verified by:** TC-210 rows "GPIO6 and GPIO0 driven high" (to add)
- **Plan 13 update (owner approval 2026-12-05, ADR-0030, `docs/journal/2026-12-05-owner-approval-plan-13.md`; text by the assistant, accepted by the owner with the plan; scores are not re-assessed here, the owner assesses):** with no hardware select, GPIO6 as an output no longer overrides a hardware gate, but it would still hide the supply-valid state and the limiter fault. SW-009 keeps GPIO0 and GPIO6 as inputs only (register test, criterion 5).
- **Status:** Open
- **ADR-0036 note (2026-12-16, text by the assistant, not reviewed; scores not re-assessed):** U10 is gone. A GPIO6 or GPIO10
  driven high now drives against the open-drain output of U5 or U7 itself. The mitigation is the SW-009 rule that both are inputs,
  with the unit test of the pin setup.

### RISK-049 Gate node reads "OK" with VBUS gone and 3V3 up (P1)

- **Hazard / failure mode:** With VBUS_IC below the TPS3840 VPOR and 3V3 still up, RESET is undefined and FAULT unpowered; R8 to 3V3 pulls GATE_OK_RB high while CC_OK_1A5 reads high, so the SW-009 rule "CC_OK valid only while GATE_OK_RB is high" does not hold
- **Cause:** ADR-0023 moved the pull-up from VBUS_IC (150 kohm) to 3V3 (10 kohm) against the rule derived in `datasheet-evidence-supervisor.md` (at least 134 kohm to VBUS for a valid low near VPOR)
- **Effect:** The firmware may select a higher step while the source is unknown (warm re-plug, bench feed on TP1, a slowly discharging source)
- **Severity (1-5):** 3  **Likelihood (1-5):** 3  **Initial risk:** 9
- **Mitigated by:** ADR-0024 (Proposed; schematic drawn, board not yet re-placed): R6 150 kohm pull-up on VBUS_IC again, so HOLD_OK is low with VBUS gone (`test_gate_logic_full.py`, `sim/gate_rework_levels.py`: 2.04 V high level at 4.3 V); SW-009 rule on CC_OK, HW-021, ADR-0030
- **Residual risk (after mitigation):** Not assessed. The TPS2553 UVLO minimum is not in the evidence
- **Verified by:** TC-210 row "+5V on TP1 only, VBUS_IC below 1 V" (to add)
- **Plan 13 update (owner approval 2026-12-05, ADR-0030, `docs/journal/2026-12-05-owner-approval-plan-13.md`; text by the assistant, accepted by the owner with the plan; scores are not re-assessed here, the owner assesses):** stays: with VBUS gone and 3V3 up, GATE_OK_RB can read high through R6 and the pull-ups of U10; the rule "CC_OK valid only while GATE_OK_RB is high" stays in SW-009. An unpowered IC reads "1.5 A or more"; U5 and U10 are the only cover (ADR-0030).
- **Status:** Open
- **ADR-0036 note (2026-12-16, text by the assistant, not reviewed; scores not re-assessed):** HOLD_OK is pulled up to VDD_U1
  through R6 (100 kohm) with R29 (180 kohm) to ground, and reaches GPIO6 without a gate. It stays low when VDD_U1 is absent.
  The divider levels have no worst-case analysis yet.

### RISK-050 Reset loop under a persistent overload after ADR-0023

- **Hazard / failure mode:** A limiter fault closes the gate (step 1) under full load; +5V collapses and the MCU browns out; the reset is not counted because the gate flag is set (`gate.c`), so the firmware raises the step again after the start-up and the overload repeats; with the overload still present the gate latches at step 1 with +5V collapsed, the LED driver may be below its 4.5 V minimum and the TPS2553 cycles in thermal shutdown
- **Cause:** ADR-0023 decision 2 (FAULT closes the gate) together with the SW-007 counting rule; no analysis of the trip sequence
- **Effect:** SYS-020 (Approved) "At a constant advertised value and a constant load the device does not reset" not met; repeated thermal stress of the TPS2553
- **Severity (1-5):** 3  **Likelihood (1-5):** 3  **Initial risk:** 9
- **Mitigated by:** ADR-0024 (Proposed): a limiter fault no longer closes the gate (FAULT_N goes to U10 only), so no hardware fall to step 1 and no reset loop from it; the TPS2553 trip behaviour at a persistent overload is still not simulated (TC-107, TC-210 case), SW-007, SW-011, HW-020
- **Residual risk (after mitigation):** Not assessed
- **Verified by:** TC-107 and TC-210 case "persistent overload at step 2" (to add), TC-107, TC-219
- **Plan 13 update (owner approval 2026-12-05, ADR-0030, `docs/journal/2026-12-05-owner-approval-plan-13.md`; text by the assistant, accepted by the owner with the plan; scores are not re-assessed here, the owner assesses):** the reset loop is now a firmware loop: a limiter fault no longer closes a hardware gate. The lock of SW-007 counts brown-out resets, watchdog resets and a fall of GATE_OK_RB above DEFAULT. It does not catch a power-on reset (a source that shuts off cleanly clears the store), a panic, a software reset or a retention error. HW-020 criterion 5 runs the short on the LED supply for [1] h.
- **Status:** Open

### RISK-051 Solder defects at the 0.4 mm-pitch TUSB321 (U1) with HASL finish (P1)

- **Hazard / failure mode:** Bridges or opens at the X2QFN-12 of U1 on a HASL lead-free board; with the CC IC wrong the gate input CC_OK is wrong or floating
- **Cause:** Owner answer 10 (HASL lead-free); uneven HASL surface on fine pitch; one top fiducial, none near U1
- **Effect:** A board that does not detect the source current, or a CC_OK stuck high (gate independence lost, RV-017 row 13)
- **Severity (1-5):** 3  **Likelihood (1-5):** 3  **Initial risk:** 9
- **Mitigated by:** ENIG as the order-time fallback (plan 08 R2); visual and X-ray inspection at bring-up (to add to O7, TC-208), HW-021, SW-011
- **Residual risk (after mitigation):** Not assessed
- **Verified by:** TC-208, bring-up O7
- **Plan 13 update (owner approval 2026-12-05, ADR-0030, `docs/journal/2026-12-05-owner-approval-plan-13.md`; text by the assistant, accepted by the owner with the plan; scores are not re-assessed here, the owner assesses):** the CC IC stays the only sensor. A solder defect at U1 that sticks CC_OK_1A5 high gives the HIGH_LOCKED budget on a 500 mA source with no independent bound (RISK-003). GPIO6 and U1 keep their handle.
- **Status:** Open

### RISK-052 Damping link R22 above the HW-017 resistance or not placed (P1)

- **Hazard / failure mode:** The 0 ohm link R22 in the only path from VBUS to VBUS_IC has more resistance than HW-017's [10] mohm (the candidate: up to 20 mohm), or JLCPCB does not place it (no LCSC number)
- **Cause:** No 1206 jumper with a recorded part meets [10] mohm; the drop J1 to U7 is 68.0 mV in copper plus up to 30 mV in the jumper at 1.5 A, and no tool checks the sum (RV-016 row 14)
- **Effect:** A lower VBUS_IC at step 3 (towards the TPS3840 threshold and the TUSB321 4.5 V minimum); without R22 the board has no power
- **Severity (1-5):** 2  **Likelihood (1-5):** 3  **Initial risk:** 6
- **Mitigated by:** HW-017 (resistance criterion and the 100 mV J1 to U7 budget, owner 2026-11-22), part chosen 2026-11-22 (TA-I Tech RLM12FTCMR005 5 mohm, LCSC C316225, 125,869 at JLCPCB; worst case 5.14 mohm; `hw/evidence/parts/rlm12.yaml`; the owner confirms), `fab_check.py` MUST_PLACE (R22)
- **Residual risk (after mitigation):** Not assessed
- **Verified by:** TC-217, power check
- **Status:** Open

### RISK-053 Parts not available or not recommended at order time (P1)

- **Hazard / failure mode:** A BOM line cannot be placed: 21 of 32 part types are extended or of unknown JLCPCB class (reviewer count, RV-016 row 35); TUSB321 and C19702 are marked "not recommended for new designs" by LCSC; the 887 k, 10 uF 25 V and J1 listings showed 0 stock; U5 and R22 have no LCSC number
- **Cause:** Parts chosen from datasheets and library mirrors, stock not read at order time (jlcpcb.com not reachable from the work container)
- **Effect:** A higher price than the EUR 100 budget, a hand-fit, or a part swap that needs a re-route (and an ADR for gate parts)
- **Severity (1-5):** 2  **Likelihood (1-5):** 4  **Initial risk:** 8
- **Mitigated by:** order step O2 (the owner checks every BOM line, TC-208), `scripts/fab_missing_lcsc.txt`, `fab_check.py` (HW-008). 2026-11-22 (jlcpcb.com and lcsc.com readable from the work container): the FH ILIM resistors C667109 and C667119 had 0 stock (the BOM now names the Yageo RT parts of the approved HW-010 table, C326725 and C705784, `analysis-ilim-drift.md`); R22 has a part (C316225); U5 has no listing, replacement proposed in ADR-0025
- **Residual risk (after mitigation):** Not assessed
- **Update 2026-11-29 (plan 10):** the risk happened: the live read found the LED C965555 stop_product with 0 stock, R21 and SW1 with 0 stock and U5 with stock 1 of 2; three were replaced on the owner's answers (sourcing only), U5 waits for the order-day check; 26 of 37 types are extended; `scripts/sourcing_check.py` is the repeatable check (`docs/verification/reports/sourcing-check-2026-11-29.md`)
- **Verified by:** TC-208 step 6, order step O2
- **Status:** Open

### RISK-054 Light edges of the split ring are not sharp (ADR-0027)

- **Hazard / failure mode:** The four arc ends of the split ring look soft, faded or leaky: light through the printed walls, a dim end (50 % at an absorbing wall), light at the seam between insert and cap, or light guided sideways under a translucent plate
- **Cause:** FDM walls of [1.2] mm are not opaque (optical density not measured), a printed white face reflects less than the ideal mirror of the model, the seam tolerance is 0.30 mm, the printer and filaments are not known
- **Effect:** The look is not Apple grade (plan 09 D8) and the owner's request of 2026-11-28 is not met
- **Severity (1-5):** 2  **Likelihood (1-5):** 3  **Initial risk:** 6
- **Mitigated by:** MECH-015 and TC-317 (coupons before the lid), the white wall faces and the per-LED gain table of ADR-0027, fallbacks C and D on the same board
- **Residual risk (after mitigation):** Not assessed
- **Verified by:** TC-317
- **Status:** Open

### RISK-055 Single latent faults of the current-limit gate raise the step-1 limit (RV-021)

- **Hazard / failure mode:** With a default-current source the input limit is higher than the advertised current: a short of C24, C25, DZ14 or DZ15 holds a TMUX1101 supply at 0 V and its ILIM leakage adds about 7 uA (step 1 about 740 to 820 mA with one fault, about 1.0 to 1.19 A with both); an open R1 leaves the CC state undefined; a CT dip that only partly discharges the hold-off capacitor; a supervisor release below the TUSB321 minimum supply
- **Cause:** The gate has no readback of the real limit; the datasheets give no behaviour for these states; the analyses assume an ILIM voltage of 1 V
- **Effect:** A default-current source (500 mA) or a weak charger can be loaded beyond its rating; no unit can show it in the field
- **Severity (1-5):** 4  **Likelihood (1-5):** 2  **Initial risk:** 8 (assistant estimate; the owner assesses)
- **Owner decision 2026-11-29 (answer 3):** document and measure; no design-out in the revision (`docs/journal/2026-11-29-owner-decisions-order-readiness.md`)
- **Mitigated by:** HW-010 and its fault table (to extend, RV-021 G1, G2, G8, G9), the draft bring-up steps `docs/verification/p1-bring-up-procedure.md` section 4 (fault injection, dip and supply-band measurement, per-unit current check), a redundant R1 pull-up if the owner decides the board revision
- **Residual risk (after mitigation):** Not assessed
- **Verified by:** TC-210
- **Plan 13 update (owner approval 2026-12-05, ADR-0030, `docs/journal/2026-12-05-owner-approval-plan-13.md`; text by the assistant, accepted by the owner with the plan; scores are not re-assessed here, the owner assesses):** the change C1 (R28, the redundant pull-up of R1) stays: with the gate gone R1 is the single point of failure of the only level signal. The latent faults of C24, C25, DZ14, DZ15 and the TMUX1101 leakage go with the parts. The CT dip and the supervisor-release items stay with U5 (HW-021).
- **Status:** Open

### RISK-056 The 5 V rail exceeds the LED maximum rating or the LED sees the wrong reflow profile (RV-021)

- **Hazard / failure mode:** The WS2812B-2020-V6 has a 5.3 V maximum supply rating, a 245 degC reflow peak and moisture level 5a; the +5V net has no clamp and a USB-C source may give 5.5 V; the Economic PCBA line uses 255 +-5 degC; the LED has no live second source (the previous part is discontinued)
- **Cause:** Part choice by stock after the first part was discontinued (2026-11-29); ADR-0021 chose to measure the hot-plug surge before adding protection
- **Effect:** Dead or weak LEDs on the prototype, or a lifetime loss that shows late
- **Severity (1-5):** 2  **Likelihood (1-5):** 3  **Initial risk:** 6 (assistant estimate; the owner assesses)
- **Owner decisions 2026-11-29 (answers 2 and 5):** the 5.3 V rating and the 255 degC reflow risk are accepted for the prototype; no clamp, no series part
- **Mitigated by:** the owner's acceptance of the reflow risk in writing before the order (procedure O7), the bench surge measurement (ADR-0021), HW-014 (5.5 V test), the bake rule for moisture level 5a at the assembler
- **Residual risk (after mitigation):** Not assessed
- **Verified by:** TC-214
- **Status:** Open

### RISK-057 The firmware image is the only current limiter (update path, compromise)

- **Hazard / failure mode:** A faulty, malicious or rolled-back firmware image sets a cap above the budget or removes the limiter, so the device draws up to the fixed limit of U7 (at most [1.72] A) from a source that advertises 500 mA
- **Cause:** ADR-0030 removes the hardware current gate; the cap is a firmware function (SW-011); the update path (SYS-029) and secure boot (SYS-043) decide who can replace the image
- **Effect:** Overloaded source, cable or connector; hot ring; brown-out loop
- **Severity (1-5):** 4  **Likelihood (1-5):** 2  **Initial risk:** 8 (assistant estimate; the owner assesses)
- **Mitigated by:** SW-011, SW-007, SW-009, HW-020, SYS-029, SYS-043, ADR-0030
- **Residual risk (after mitigation):** Not assessed. No independent bound exists below the U7 limit. The owner accepted this on 2026-12-05 with the conditions of ADR-0030. The signing and rollback rules are those of SYS-029 and SYS-043 (not yet verified)
- **Verified by:** TC-111, TC-219
- **Status:** Open

### RISK-058 Limiter model error with no independent bound (per-channel current, dark current, margin)

- **Hazard / failure mode:** The firmware estimates the LED current of a frame from a model; the model is lower than the real current (channel maximum above the assumed 12 mA, dark current of a lit ring, supply tolerance, temperature), so a frame that "fits" draws more than the budget
- **Cause:** The model values are unverified (S1 working values, no bench measurement); no hardware measures the current; a sixteen-bit or sum error in the limiter is caught only by the tests of SW-011
- **Effect:** A source that advertises 500 mA is loaded above its limit; over-temperature in the closed housing
- **Severity (1-5):** 3  **Likelihood (1-5):** 3  **Initial risk:** 9 (assistant estimate; the owner assesses)
- **Mitigated by:** SW-011, SYS-020, HW-020, HW-021, ADR-0030
- **Residual risk (after mitigation):** Not assessed. The margin of [10] % and the budget table of S1 need the bench values (TC-219) and the owner's approval of the budget file; until then the values stay in square brackets
- **Verified by:** TC-111, TC-219, TC-213
- **Status:** Open

### RISK-059 Dim default level, and colour or level distortion at low scale

- **Hazard / failure mode:** On a source that advertises the default current the budget is low, so a bright frame is scaled down; the ring is too dim to read at 2 m, or the scale changes the colour or the fill level that the user sees
- **Cause:** One cap for all frames (SW-011); eight-bit channel values scaled by one factor; owner answer Q11 of 2026-12-04 (option B for SYS-032)
- **Effect:** The user misreads a status colour or a fill level; a pulse peak is flat at the top
- **Severity (1-5):** 2  **Likelihood (1-5):** 4  **Initial risk:** 8 (assistant estimate; the owner assesses)
- **Mitigated by:** SW-011, SYS-001, SYS-032, SYS-002, SYS-018
- **Residual risk (after mitigation):** Not assessed. The luminous intensity per power level is open until S1 and the spike 7.5 measurement; the colour test at 2 m uses the status frames at each power level (TC-001, TC-002, TC-018)
- **Verified by:** TC-001, TC-032, TC-111
- **Status:** Open

### RISK-060 Indicator mistaken for a safety alarm

- **Hazard / failure mode:** A user or an organisation relies on the light to signal an incident or an intervention and a missed or false signal has a safety consequence
- **Cause:** Product text names incident and intervention use (plan 25); the light depends on Wi-Fi, a source and a bridge and can show a stale or wrong state (RISK-001, RISK-002); no safety function is designed or verified
- **Effect:** An incident is not noticed, or a false all-clear is believed; the project is blamed for a claim it never made
- **Severity (1-5):** 4  **Likelihood (1-5):** 2  **Initial risk:** 8 (assistant estimate; the owner assesses)
- **Mitigated by:** SYS-049, SYS-033, SYS-010
- **Residual risk (after mitigation):** Not assessed. The use is a future direction and is not built. Lumnal is an indicator: it is not a safety-rated alarm. Any real incident or intervention use needs its own hazard analysis, NEED and ADR before work starts. Marketing text outside the repository is not controlled by this entry.
- **Verified by:** TC-326
- **Status:** Open


### RISK-061 Single-source or withdrawn part stops a prototype build

- **Hazard / failure mode:** A part of the bill of materials has one source, or its lifecycle changes (NRND or EOL), or it is out of stock at the shops used, so a build or an order cannot be completed
- **Cause:** the processor module has one vendor (Espressif; the N4 part was NRND on 2026-12-12, the N4X had 0 stock at JLCPCB and LCSC on 2026-12-16 and 2026-12-18, so the H4X was chosen on 2026-12-18, D102); U5, U7, U8, U11 and U2 had 0 stock at one or more shops (2026-12-12 and 2026-12-16 reports); second sources are not checked for every line; the design standard asks for an alternates field, which the records lack (DEV-013)
- **Effect:** a delay of a prototype order or a redesign of a part; a cost increase; no effect on safety or on any claim of the product
- **Severity (1-5):** 2  **Likelihood (1-5):** 3  **Initial risk:** 6 (assistant estimate; the owner assesses)
- **Mitigated by:** plan 26 (lifecycle and source fields, check of records, HW-028 for NRND and EOL parts); the second-source reports 2026-12-16 and 2026-12-18; ADR-0037 (record format)
- **Residual risk (after mitigation):** Not assessed. The records make the state visible; they do not add a second source.
- **Verified by:** TC-332 (decision for NRND and EOL parts); TC-333 (dated sources). Not yet run (plan 26 S3).
- **Status:** Accepted (owner, Ben Spoor, 2026-12-18, chat answer "Yes approve" to the S0b list (ADR-0037, HW-026 to HW-029, DEV-013, RISK-061); recorded by the assistant, `docs/journal/2026-12-18-plan-26-s0b-approval.md`)

### RISK-062 Flashing light from a user-built flow

- **Hazard / failure mode:** A person with photosensitive epilepsy is exposed to a flashing ring and has a seizure
- **Cause:** A flow, a shared flow or an event storm flips the ring fast; rotation, gradient scroll, zone overlap or event-driven toggling flashes without a blink node
- **Severity (1-5):** 5  **Likelihood (1-5):** 2  **Initial risk:** 10 (assistant estimate, plan 30; the owner assesses)
- **Mitigated by:** SYS-057 (flash stage on the composed final frame); SW-020 (event rate limits); SYS-063 (warning in the manual); the open analysis of `flow-flash-safety-basis.md`
- **Residual risk (after mitigation):** Not assessed.
- **Verified by:** TC-354, TC-363. Not yet run.
- **Status:** Draft (proposed by the assistant on 2026-12-19; the owner has not accepted it)

### RISK-063 Imported flow exfiltrates a credential or probes the network

- **Hazard / failure mode:** A shared flow sends a token to an attacker's host, or makes the device scan the local network
- **Cause:** Credential bound to a host the flow can change; poll URL on any host; redirect or DNS rebinding; confusing user info in a URL
- **Severity (1-5):** 4  **Likelihood (1-5):** 3  **Initial risk:** 12 (assistant estimate, plan 30; the owner assesses)
- **Mitigated by:** SW-014 (slot bound to scheme, host and port; default-deny host list; refused addresses; no redirect with credential); SYS-060 (import disabled, summary); SW-018 (login and CSRF)
- **Residual risk (after mitigation):** Not assessed.
- **Verified by:** TC-358, TC-357, TC-365. Not yet run.
- **Status:** Draft (proposed by the assistant on 2026-12-19; the owner has not accepted it)

### RISK-064 A flow hides a stale or failed source

- **Hazard / failure mode:** The ring shows a calm or green state while the source is dead
- **Cause:** A user flow omits error handling or covers the indication with a high-priority effect
- **Severity (1-5):** 4  **Likelihood (1-5):** 3  **Initial risk:** 12 (assistant estimate, plan 30; the owner assesses)
- **Mitigated by:** SYS-058 (engine-enforced error and stale indication above flows, owner decision Q-H); SYS-062 (fault indication at the first fault)
- **Residual risk (after mitigation):** Not assessed.
- **Verified by:** TC-355, TC-360. Not yet run.
- **Status:** Draft (proposed by the assistant on 2026-12-19; the owner has not accepted it)

### RISK-065 Flow engine exhausts memory or time

- **Hazard / failure mode:** The device resets, stops feeding the watchdog or drops the LED frame rate
- **Cause:** Large or hostile flows, event storms, a slow poll, a bug in a node
- **Severity (1-5):** 3  **Likelihood (1-5):** 3  **Initial risk:** 9 (assistant estimate, plan 30; the owner assesses)
- **Mitigated by:** SW-012 (limits); SW-015 (time and RAM budgets, no heap); SW-020 (queue); SW-013 (fuzz); SYS-062 (disable only the faulty flow)
- **Residual risk (after mitigation):** Not assessed.
- **Verified by:** TC-352, TC-353, TC-361, TC-367. Not yet run.
- **Status:** Draft (proposed by the assistant on 2026-12-19; the owner has not accepted it)

### RISK-066 Flow format becomes a compatibility burden

- **Hazard / failure mode:** Shared flows stop working after an update, or an older image mishandles newer flows
- **Cause:** Format changes without migration; stored flows meet a rollback
- **Severity (1-5):** 2  **Likelihood (1-5):** 3  **Initial risk:** 6 (assistant estimate, plan 30; the owner assesses)
- **Mitigated by:** SW-017 (schema number, migration, newer schema disabled after rollback); the annex as the interface; ADR-0040
- **Residual risk (after mitigation):** Not assessed.
- **Verified by:** TC-364. Not yet run.
- **Status:** Draft (proposed by the assistant on 2026-12-19; the owner has not accepted it)

### RISK-068 Fire in the board or housing

- **Hazard / failure mode:** A part ignites and the housing burns (H-02)
- **Cause:** Short circuit before the load switch, where there is no fuse; load switch fails short; firmware holds the highest load; printed housing without a flammability rating; covered unit
- **Effect:** Fire beyond the product
- **Severity (1-5):** 5  **Likelihood (1-5):** 2  **Initial risk:** 10 (assistant estimate, 2026-12-24; the owner assesses)
- **Mitigated by:** SYS-065, MECH-016, HW-020, SW-011, SW-010
- **Residual risk (after mitigation):** Not assessed. The housing material and the safety classification are open
- **Verified by:** TC-372, TC-383. Not yet run.
- **Status:** Draft (proposed by the assistant on 2026-12-24; the owner has not accepted it)

### RISK-069 Burn from a hot surface

- **Hazard / failure mode:** Housing, button or plug above the touch limit (H-04)
- **Cause:** Interim or top cap in a closed housing; hand calculation 61 to 97 degC at 35 degC ambient
- **Effect:** Skin burn
- **Severity (1-5):** 2  **Likelihood (1-5):** 4  **Initial risk:** 8 (assistant estimate, 2026-12-24; the owner assesses)
- **Mitigated by:** SYS-066, HW-013, SW-011
- **Residual risk (after mitigation):** Not assessed. The caps above the default may not be usable
- **Verified by:** TC-373, TC-213. Not yet run.
- **Status:** Draft (proposed by the assistant on 2026-12-24; the owner has not accepted it)

### RISK-070 Child chokes on a loose part

- **Hazard / failure mode:** A small child puts a part in the mouth (H-10)
- **Cause:** Button disc, lid, feet or accessory comes loose; the product looks like a ball or a toy
- **Effect:** Suffocation
- **Severity (1-5):** 5  **Likelihood (1-5):** 2  **Initial risk:** 10 (assistant estimate, 2026-12-24; the owner assesses)
- **Mitigated by:** MECH-017, SYS-070
- **Residual risk (after mitigation):** Not assessed
- **Verified by:** TC-384. Not yet run.
- **Status:** Draft (proposed by the assistant on 2026-12-24; the owner has not accepted it)

### RISK-071 Radio exposure above the public limits

- **Hazard / failure mode:** A hand on the housing while Wi-Fi transmits (H-08)
- **Cause:** Full module power or long transmit duty; no assessment at contact distance
- **Effect:** Exposure above the recommendation
- **Severity (1-5):** 2  **Likelihood (1-5):** 2  **Initial risk:** 4 (assistant estimate, 2026-12-24; the owner assesses)
- **Mitigated by:** SYS-067, SYS-068
- **Residual risk (after mitigation):** Not assessed. The low-power exclusion looks reachable
- **Verified by:** TC-374. Not yet run.
- **Status:** Draft (proposed by the assistant on 2026-12-24; the owner has not accepted it)

### RISK-072 Liquid gets into the unit

- **Hazard / failure mode:** A spill or wet cleaning (H-12)
- **Cause:** No enclosure rating; openings at the button and connector
- **Effect:** Heating, corrosion, wrong indication
- **Severity (1-5):** 3  **Likelihood (1-5):** 3  **Initial risk:** 9 (assistant estimate, 2026-12-24; the owner assesses)
- **Mitigated by:** SYS-065, SYS-070
- **Residual risk (after mitigation):** Not assessed
- **Verified by:** TC-372, TC-377. Not yet run.
- **Status:** Draft (proposed by the assistant on 2026-12-24; the owner has not accepted it)

### RISK-073 Source applies a lasting over-voltage

- **Hazard / failure mode:** 9 V to 20 V on the input (H-03)
- **Cause:** Faulty Power Delivery source, cable or hub
- **Effect:** Parts fail and heat; can start RISK-068
- **Severity (1-5):** 4  **Likelihood (1-5):** 2  **Initial risk:** 8 (assistant estimate, 2026-12-24; the owner assesses)
- **Mitigated by:** HW-032, SYS-065
- **Residual risk (after mitigation):** Not assessed. ADR-0042 (Accepted) sets the measure; it is not yet in the board
- **Verified by:** TC-401, TC-372. Not yet run.
- **Status:** Draft (proposed by the assistant on 2026-12-24; the owner has not accepted it)

### RISK-074 Radio transmits outside the EU limits

- **Hazard / failure mode:** More than 20 dBm EIRP, or a channel that is not permitted
- **Cause:** Full module power (20.5 dBm) with 3.96 dBi gain; wrong region; the radio library follows the country information of the access point by default; a changed default in a radio library
- **Effect:** Not conforming to RED Art. 3(2); harmful interference; withdrawal
- **Severity (1-5):** 4  **Likelihood (1-5):** 4  **Initial risk:** 16 (assistant estimate, 2026-12-24; the owner assesses)
- **Mitigated by:** SYS-068
- **Residual risk (after mitigation):** Not assessed. No firmware sets the limits today
- **Verified by:** TC-375. Not yet run.
- **Status:** Draft (proposed by the assistant on 2026-12-24; the owner has not accepted it)

### RISK-075 EMC test fails or a disturbance changes the state

- **Hazard / failure mode:** Emission above class B, or a discharge that resets the unit or raises the cap
- **Cause:** LED data line, LED current steps, cable; no pre-scan; housing seams near the board
- **Effect:** Redesign; false indication; no conformity
- **Severity (1-5):** 4  **Likelihood (1-5):** 3  **Initial risk:** 12 (assistant estimate, 2026-12-24; the owner assesses)
- **Mitigated by:** SYS-064, HW-003, HW-018, HW-025
- **Residual risk (after mitigation):** Not assessed
- **Verified by:** TC-371. Not yet run.
- **Status:** Draft (proposed by the assistant on 2026-12-24; the owner has not accepted it)

### RISK-076 Restricted substance or expired exemption in a part

- **Hazard / failure mode:** A material is above a RoHS limit, or an exemption ends during sale
- **Cause:** No declaration collected; lead exemptions end between December 2026 and December 2027
- **Effect:** Units cannot be sold; recall
- **Severity (1-5):** 4  **Likelihood (1-5):** 3  **Initial risk:** 12 (assistant estimate, 2026-12-24; the owner assesses)
- **Mitigated by:** HW-030
- **Residual risk (after mitigation):** Not assessed
- **Verified by:** TC-382. Not yet run.
- **Status:** Draft (proposed by the assistant on 2026-12-24; the owner has not accepted it)

### RISK-077 Exploited vulnerability is not seen or not reported in time

- **Hazard / failure mode:** A vulnerability in Zephyr, Mbed TLS or the radio binary is used against users, and the 24-hour report is missed
- **Cause:** No contact address, no monitoring, no deputy, manual update only
- **Effect:** Harm to users; breach of CRA Art. 14
- **Severity (1-5):** 4  **Likelihood (1-5):** 4  **Initial risk:** 16 (assistant estimate, 2026-12-24; the owner assesses)
- **Mitigated by:** SYS-045, SYS-044, SYS-072, SYS-073
- **Residual risk (after mitigation):** Not assessed. No unit may be supplied before the procedure works
- **Verified by:** TC-045, TC-379, TC-380. Not yet run.
- **Status:** Draft (proposed by the assistant on 2026-12-24; the owner has not accepted it)

### RISK-078 Unit takes part in an attack on others

- **Hazard / failure mode:** The unit scans, floods or relays traffic to other systems
- **Cause:** Many units with the same flow, a hostile image, or no limit for the total outgoing traffic
- **Effect:** Harm to other networks; units are blocked; breach of RED Art. 3(3)(d) and CRA Annex I (2)(i)
- **Severity (1-5):** 4  **Likelihood (1-5):** 2  **Initial risk:** 8 (assistant estimate, 2026-12-24; the owner assesses)
- **Mitigated by:** SW-014, SW-024, SYS-029
- **Residual risk (after mitigation):** Not assessed
- **Verified by:** TC-358, TC-390, TC-029. Not yet run.
- **Status:** Draft (proposed by the assistant on 2026-12-24; the owner has not accepted it)

### RISK-079 User data stays on a unit that changes hands

- **Hazard / failure mode:** The next owner reads the Wi-Fi password, the source credentials or personal data
- **Cause:** No reset before sale or disposal; the erase method does not remove the data from the flash
- **Effect:** The first owner's network or build server is open to a stranger
- **Severity (1-5):** 3  **Likelihood (1-5):** 3  **Initial risk:** 9 (assistant estimate, 2026-12-24; the owner assesses)
- **Mitigated by:** SYS-041, SYS-043, SYS-070
- **Residual risk (after mitigation):** Not assessed
- **Verified by:** TC-041, TC-043, TC-377. Not yet run.
- **Status:** Draft (proposed by the assistant on 2026-12-24; the owner has not accepted it)

### RISK-080 Attack is not noticed

- **Hazard / failure mode:** A sign-in by a stranger, a refused image or a changed credential leaves no trace
- **Cause:** No security event log is approved; short memory; no time at the start
- **Effect:** The user does not react; the 24-hour report of CRA Art. 14 has no facts
- **Severity (1-5):** 3  **Likelihood (1-5):** 4  **Initial risk:** 12 (assistant estimate, 2026-12-24; the owner assesses)
- **Mitigated by:** SYS-073, SW-016
- **Residual risk (after mitigation):** Not assessed
- **Verified by:** TC-380, TC-362. Not yet run.
- **Status:** Draft (proposed by the assistant on 2026-12-24; the owner has not accepted it)

### RISK-081 Person at the unit resets it and takes it over

- **Hazard / failure mode:** A visitor holds the button, sets a new password and shows a false state
- **Cause:** The reset needs only physical access (ADR-0039, proposed)
- **Effect:** The owner loses the unit and sees a wrong state. The secrets of the owner are removed by the reset
- **Severity (1-5):** 3  **Likelihood (1-5):** 3  **Initial risk:** 9 (assistant estimate, 2026-12-24; the owner assesses)
- **Mitigated by:** SYS-041, SYS-070
- **Residual risk (after mitigation):** Not assessed
- **Verified by:** TC-041, TC-377. Not yet run.
- **Status:** Accepted (owner, Ben Spoor, 2026-12-24, `docs/journal/2026-12-24-cybersecurity-owner-decisions.md` D3). The reason is that the reset removes the secrets of the owner. It holds only after TC-041 passes

### RISK-082 Web session or first contact is misused

- **Hazard / failure mode:** A hostile web page changes settings through the open session, or another device collects the web password
- **Cause:** No request protection outside the flow pages; trust on first use; the user accepts each browser warning
- **Effect:** Full control of the settings by a stranger
- **Severity (1-5):** 4  **Likelihood (1-5):** 2  **Initial risk:** 8 (assistant estimate, 2026-12-24; the owner assesses)
- **Mitigated by:** SW-018, SW-023, SYS-034, SYS-070
- **Residual risk (after mitigation):** Not assessed
- **Verified by:** TC-365, TC-389, TC-034. Not yet run.
- **Status:** Draft (proposed by the assistant on 2026-12-24; the owner has not accepted it)

### RISK-083 Short circuit before the load switch

- **Hazard / failure mode:** A part between the connector and the load switch shorts and takes the full current of the source
- **Cause:** No fuse; the load switch protects only what stands behind it
- **Effect:** Hot track or part, smoke, in the worst case fire
- **Severity (1-5):** 5  **Likelihood (1-5):** 2  **Initial risk:** 10 (assistant estimate, 2026-12-24; the owner assesses)
- **Mitigated by:** HW-031, HW-003, MECH-016, SYS-065
- **Residual risk (after mitigation):** Not assessed. ADR-0042 (Accepted, not yet in the board) makes the short less probable; TC-394 decides
- **Verified by:** TC-394, TC-372. Not yet run.
- **Status:** Draft (proposed by the assistant on 2026-12-24; the owner has not accepted it)

### RISK-084 Wrong colour stays after a disturbance

- **Hazard / failure mode:** An LED or the whole ring shows a wrong state for hours
- **Cause:** The LEDs keep the last data and do not answer; a frame is sent only when something changes
- **Effect:** A person acts on a false state; the immunity test fails
- **Severity (1-5):** 3  **Likelihood (1-5):** 3  **Initial risk:** 9 (assistant estimate, 2026-12-24; the owner assesses)
- **Mitigated by:** SW-027, SW-010, SYS-064
- **Residual risk (after mitigation):** Not assessed
- **Verified by:** TC-396, TC-371. Not yet run.
- **Status:** Draft (proposed by the assistant on 2026-12-24; the owner has not accepted it)

### RISK-085 Dark ring is read as "nothing is wrong"

- **Hazard / failure mode:** The ring turned off by its timer while the state is still a failure
- **Cause:** The timer is on by default (SYS-082); a state can stay the same for hours; the weak LED that stays on is not seen, or its colour is not recognised; a person switched the ring off with the button, and another person does not know this (owner decision D20)
- **Effect:** A person who arrives later does not see the failure
- **Severity (1-5):** 3  **Likelihood (1-5):** 4  **Initial risk:** 12 (assistant estimate, 2026-12-24; the owner assesses)
- **Mitigated by:** SYS-082, SYS-017, SYS-049, SYS-070
- **Residual risk (after mitigation):** Not assessed
- **Verified by:** TC-398, TC-377. Not yet run.
- **Status:** Draft (proposed by the assistant on 2026-12-24; the owner has not accepted it)

### RISK-086 Input protection switches off in normal use

- **Hazard / failure mode:** The load switch turns the unit off, or keeps it off, with a correct source
- **Cause:** The ring at plug-in passes the cut-off voltage; the cut-off drifts below 5.5 V; a short current peak trips the breaker, which stays off until the user pulls the plug (ADR-0042)
- **Effect:** The unit is dark and shows no status; the user thinks that it is defective
- **Severity (1-5):** 2  **Likelihood (1-5):** 3  **Initial risk:** 6 (assistant estimate, 2026-12-24; the owner assesses)
- **Mitigated by:** HW-032, HW-020
- **Residual risk (after mitigation):** Not assessed. The simulation shows a start at 5.25 V and 5.5 V; nothing was measured
- **Verified by:** TC-401, TC-219. Not yet run.
- **Status:** Draft (proposed by the assistant on 2026-12-24; the owner has not accepted it)
