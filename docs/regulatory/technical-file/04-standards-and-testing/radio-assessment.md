# Radio spectrum assessment

- **Status:** Draft. Not reviewed. **No radio test has run, and no firmware sets the limits today.**
- **Date:** 2026-12-24   **Written by:** the assistant   **Owner / approver:** Ben Spoor
- **Legal basis:** RED Art. 3(2), Art. 10(2) and Art. 17(4) (read).
- **Standard:** ETSI EN 300 328 V2.2.2 (2019-07), **read** on 2026-12-24 from the site of ETSI. It is cited in the Official Journal. All clause numbers below are from that text.

## 1. What must be protected

| Protected | Against what |
|-----------|--------------|
| Other users of the 2.4 GHz band, for example Wi-Fi and Bluetooth of the neighbour | Too much power, a unit that does not listen first |
| Users of other bands, for example radio and television | Unwanted emissions |
| The link of the unit itself | A weak receiver: Art. 3(2) also asks for effective use |

## 2. Classification of the product

The laboratory asks for this information (clause 5.4.1). "Vendor" means that the module maker must confirm it (issue #49).

| Item of clause 5.4.1 | Value for Lumnal | Source |
|----------------------|------------------|--------|
| (a) Type | Other than frequency hopping | Wi-Fi 802.11 b, g, n |
| (c) Adaptivity | Adaptive. A non-adaptive mode must not exist | Vendor |
| (d) Mechanism | Listen before talk, load based | Vendor |
| (g), (h) Modes | 802.11 b, g, n; one transmit chain, one receive chain; no beamforming | Module datasheet |
| (i) Frequency range | 2412 MHz to 2472 MHz, channels 1 to 13 | Module certificate; SYS-068 |
| (j) Channel bandwidth | 20 MHz. 40 MHz is possible in the chip; **do not use it** | Owner decision, 2026-12-24 |
| (k) Equipment | Stand-alone, one radio. Bluetooth is off | SYS-068 |
| (l) Environment | [0] degC to [35] degC. **Power is measured at both ends of this range** | Working value of `../01-general/product-description.md` |
| (m) Power and antenna | At most 14 dBm conducted with 3.96 dBi, so 17.96 dBm EIRP | Section 3 |
| (n) Voltage | 5 V DC | SYS-020 |
| (o) Test modes | Modes C and D of `conformity-test-plan.md` | SYS-074 |
| (s) Location function | None | -- |

**Receiver category 1:** adaptive equipment above 10 dBm EIRP (clause 4.2.3.2.1). It has the strictest test of the receiver.

## 3. Power budget

EIRP is the power at the antenna input plus the antenna gain. The limit of 20 dBm applies to each combination (clause 4.3.2.2.3).

| Case | Conducted | Antenna gain | EIRP | Limit | Result |
|------|-----------|--------------|------|-------|--------|
| Module at full datasheet power | 20.5 dBm | 3.96 dBi | 24.46 dBm | 20 dBm | **4.5 dB too high** |
| Vendor step "16" | 16.5 dBm | 3.96 dBi | 20.46 dBm | 20 dBm | **Too high** |
| Module certificate, 802.11g and n | 16.03 dBm | 3.96 dBi | 19.99 dBm | 20 dBm | 0.01 dB margin |
| Vendor step "15" | 15 dBm | 3.96 dBi | 18.96 dBm | 20 dBm | Good for g and n; above the certificate for b |
| Module certificate, 802.11b | 14.26 dBm | 3.96 dBi | 18.22 dBm | 20 dBm | 1.8 dB margin |
| **Vendor step "14"** | 14 dBm | 3.96 dBi | 17.96 dBm | 20 dBm | **Inside the certificate for each mode** |

The steps are from the radio library documentation of Espressif (read on 2026-12-24): 2, 5, 7, 8.5, 11, 13, 14, 15, 16.5, 18 and 20 dBm. A value between two steps becomes the lower step.

**Why 802.11b is lower in the certificate:** probably the limit of 10 dBm in each MHz (clause 4.3.2.3.3), because this mode is narrow. The report of the module is not available, so this is an assumption.

**Decision of the owner (2026-12-24): one setting of 14 dBm for all modes.** It is the highest step that stays inside the certificate for each mode. The cost is 2 dB for the fast modes and less than 0.3 dB for 802.11b, compared with the certified values. The range test SYS-038 shows if this is enough. The alternative is 15 dBm with 802.11b off, but then very old access points do not work.

The gain of 3.96 dBi is for the bare module. LEDs, copper and the housing change it, so the product needs its own radiated test.

## 4. Clauses of EN 300 328

The applicability column follows from table A.1 of the standard and section 2.

| ID | Clause | Subject | Applies | Limit | How the product meets it | Evidence today |
|----|--------|---------|---------|-------|--------------------------|----------------|
| R-01 | 4.3.2.2 | RF output power | Yes | 20 dBm EIRP, also at the lowest and highest temperature | L-01, L-02, L-05 | Certificate of the module; no product test |
| R-02 | 4.3.2.3 | Power spectral density | Yes | 10 dBm in 1 MHz | L-01, L-02 | Certificate of the module; no product test |
| R-03 | 4.3.2.4 | Duty cycle, transmit sequence and gap | No | -- | Only for non-adaptive equipment | -- |
| R-04 | 4.3.2.5 | Medium utilisation | No | -- | Only for non-adaptive equipment | -- |
| R-05 | 4.3.2.6 | Adaptivity | Yes | Listen for 18 us or more; at most 13 ms on the channel; threshold -70 dBm in 1 MHz at 20 dBm | L-06 | None. **Ask the vendor** |
| R-06 | 4.3.2.7 | Occupied channel bandwidth | Yes | Inside 2400 MHz to 2483.5 MHz | L-03, L-04 | Certificate of the module |
| R-07 | 4.3.2.8 | Unwanted emissions next to the band | Yes | Mask in figure 3 of the standard | L-01, L-03, L-04 | Certificate of the module |
| R-08 | 4.3.2.9 | Unwanted emissions far from the band, transmit | Yes | -36 dBm; **-54 dBm** in 47-74, 87.5-118, 174-230 and 470-694 MHz; -30 dBm above 1 GHz | L-07 | None for the product |
| R-09 | 4.3.2.10 | Unwanted emissions, receive | Yes | **-57 dBm** from 30 MHz to 1 GHz; -47 dBm to 12.75 GHz | L-07 | None for the product |
| R-10 | 4.3.2.11 | Receiver blocking | Yes | At most 10 % lost frames with a -34 dBm signal at 2300 MHz to 2380 MHz and 2504 MHz to 2674 MHz | L-06, L-08 | Certificate of the module |
| R-11 | 4.3.2.12 | Location function | No | -- | The unit does not find its location | -- |

**R-08 and R-09 are a finding.** For a unit with an internal antenna these limits apply to the whole housing. They include the noise of the LED data line and the processor. The report of the module cannot cover this. `emc-assessment.md` section 4 gives the comparison with the EMC limits.

## 5. Locks

| ID | Lock | Requirements | Works against | State |
|----|------|--------------|---------------|-------|
| L-01 | Power fixed at the vendor step 14 dBm, set after each start of the radio | SYS-068 | A changed default; a reset of the radio | Approved |
| L-02 | No setting, flow, network or button changes the power | SYS-068, SYS-029 | A user or an attacker (C-13) | Draft |
| L-03 | Region fixed for the EU, channels 1 to 13. **The policy is "manual"** | SYS-068 | See the finding below | Approved |
| L-04 | 20 MHz channels only | SYS-068 | A wider signal with other test results | Approved |
| L-05 | Bluetooth off | SYS-068 | A second transmitter without a test | Approved |
| L-06 | Only the radio library version that was tested. A new version starts the check again | SYS-068, SYS-077 | A change by the vendor | Approved |
| L-07 | Limits for the noise of the digital circuits, in transmit and receive mode | SYS-064 | R-08, R-09 | Approved |
| L-08 | No metal near the antenna; range test with the housing | HW-005, SYS-038 | A weak link; a changed gain | Draft |

**Finding on L-03.** The default of the radio library is "follow the access point": the unit takes the country information of the network it joins. An access point with settings for Japan opens channel 14. Such an access point can be a mistake or an attack. The library has a policy "manual" that always uses its own setting. The library also stores the country in flash, so the firmware must write it at each start.

This was read in the documentation of ESP-IDF. Zephyr uses the same library through its own driver. **It was not checked if the Zephyr driver gives access to this policy** (issue #48).

## 6. Exposure of persons

The lower power helps here also. 14 dBm is 25 mW. With a transmit share of 50 % the average is 12.6 mW, which is below the 20 mW of the low-power route in section 4.2 of `../03-risk-and-safety/product-safety-risk-assessment.md`. With 100 % the average is 25 mW, which is above it. The transmit share must still be measured (SYS-067, issue #47).

## 7. Use in each member state

RED Art. 10(2) asks that the unit can operate in at least one member state. The band 2400 MHz to 2483.5 MHz is harmonised in the EU for this power *(verify)*. Thus no restriction on the packaging is expected. The declaration of Art. 10(10) is item P4 of `../06-user-information-and-labelling/labelling-and-user-information.md`.

## 8. What the module certificate covers

| Question | Certificate E1177-210536 | Needed |
|----------|--------------------------|--------|
| Which module | "ESP32-C3-MINI-1" | The variant H4X and the present chip revision |
| Which antenna | On the module, 3.96 dBi | The same antenna between LEDs, in the housing |
| Which power | 18.22 dBm and 19.99 dBm EIRP | Not more than these values in our firmware |
| Which articles | 3(1)(a), 3(1)(b), 3(2) | Also 3(3)(d) and (e) |
| Which reports | Not in our file | Ask for them |

**A partial use of EN 300 328 makes a notified body mandatory** (Art. 17(4)). So each line with "Yes" in section 4 needs a result: from the module report where the laboratory accepts it, else from a test of the product.

## 9. Points for the owner

1. Decided on 2026-12-24: 14 dBm is the one setting (D15). SYS-068 is Approved (D18).
2. Decided on 2026-12-24: 20 MHz channels only (D15).
3. Ask Espressif for the reports: R-05 and R-10 cost the most to repeat (issue #49).
