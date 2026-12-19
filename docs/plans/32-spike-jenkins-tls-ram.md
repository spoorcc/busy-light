# 32 -- Spike: TLS server and client on the ESP32-C3 for the Jenkins flow (design doc)

- **Status:** Draft. The owner has not approved it. Owner decision (2026-12-19): no kit; the spike runs in simulation where it can. Section 2a says which measurements it can and cannot answer.
- **Date:** 2026-12-19  **Owner:** Ben Spoor
- **Area:** sw (exploratory; no product code; the spike firmware is not committed to `sw/app`)
- **Requirements addressed:** SYS-003 to SYS-007 (Approved 2026-12-19), SYS-026 (Draft), SYS-031 (Draft), SYS-034 (Draft)
- **Decision records:** ADR-0002 (platform), ADR-0008 (transport, the open RAM and key-creation measurements), ADR-0040 (ports)
- **Relation to spike 7.1 (plan 03):** this plan does not repeat spike 7.1. It runs the subset of its measurements that plan 31 needs (E2, E5, E6, E7, E8), with pass rules for the Jenkins push and poll adapters. Procedures are those of plan 03; where they differ, this plan says so.
- **EGM review record:** not run.

## 1. Problem definition

Plan 31 step 0 needs one answer before any adapter code: do a TLS server (push) and a TLS client (poll) fit on the ESP32-C3 next to Wi-Fi, LED output and the update path? ADR-0008 lists the RAM and key-creation measurements as still open, and plan 31 section 7 R1 names the risk. Without the answer, the push and poll adapters cannot be sized, and ADR-0008 cannot be accepted with its numbers.

Out of scope: the full spike 7.1 (E0, E1, E3, E4, E9 to E14), the provisioning access point (plan 29), the Jenkins job, the hardware board, and anything fused on a kit.

## 2. Constraints and assumptions

- The pinned Zephyr release and the board are those of spike 7.1 (E0 and E1 record them). Nothing new is pinned here.
- The spike firmware lives outside `sw/app` (a scratch directory named in the report). No file under `sw/` changes.
- Keys are spike-only, labelled "SPIKE-ONLY", never used for a release, and kept out of Git (as spike 7.1 section 8).
- Requirements used as pass rules are the bracketed values as written in SYS-026, SYS-031, SYS-034 and plan 31 section 6. Where a value is still in brackets, the report states the value used.
- Assumption: a LAN time server and a Jenkins-like HTTPS test server run on a PC on the same network (a Python script, as in spike 7.1 E5).

## 2a. Simulation (owner decision, no kit)

The owner has no ESP32-C3 kit and chose simulation. The simulator is `native_sim/native/64` (the project's software test
target, CI step 3 and 4, and the one the suites use). It runs the application on the host, not on the chip. What it can
answer for this spike:

| Id | Simulation result | Why |
|----|-------------------|-----|
| M1 | Cannot answer | Flash and RAM of the ESP32-C3 need the RISC-V build. `native_sim` gives host sizes only. A build for `esp32c3_devkitm` would give the flash image size and static RAM (not the heap under load); it needs the RISC-V toolchain, which is not installed (section 2a.2) |
| M2 | Logic only | The handshake depends on the device TLS stack. A host run tests the request handling and the token check, not the handshake time on the chip |
| M3 | Logic only | Same: the pinned-fingerprint check can be tested on the host; the handshake time cannot |
| M4 | Cannot answer | The heap of `native_sim` is the host heap. The ESP32-C3 lowest-free-heap figure needs the chip |
| M5 | Cannot answer | The entropy driver's seeded state with Wi-Fi on is a chip property |
| M6 | Answerable | The clock gate is logic: no outgoing HTTPS before a valid time. A fake-clock test on `native_sim` covers it |

Result of the simulation run: section 2a.1. Plan 31 step 0 stays open until M1, M4 and M5 are measured on a chip. The
simulation can close M6 and the logic part of M2 and M3.

### 2a.1 What was run

- `west twister -T sw/sw/app/tests -p native_sim/native/64` with the workspace at the session branch (Zephyr v4.5.0, the
  pin of `sw/west.yml`): 4 configurations, 109 of 109 test cases passed (the suites `power_cap`, `led_out`,
  `power_cap_app` and `power_cap_zephyr`).
- `west build -b native_sim/native/64 sw/sw/app --pristine`: built and linked.
- The report of this run is `docs/verification/reports/spike-32-sim-baseline.md`.

### 2a.2 Not run

- The RISC-V build for `esp32c3_devkitm` (no toolchain; a download of the Zephyr SDK would be needed; not done).
- Any measurement on a chip, the TLS handshake over Wi-Fi, the entropy state, and the heap under load.

## 3. Measurements and pass rules

| Id | Measurement | Procedure (from plan 03) | Pass rule for plan 31 | If it fails |
|----|-------------|--------------------------|-----------------------|-------------|
| M1 | Flash and RAM budget with Wi-Fi, TLS server, TLS client, HTTP server and JSON extractor | E2b: build, `size`, largest free heap block | Image at most [75] % of the slot; settings and certificate area at least [25] % free (SYS-026) | Owner decides between a smaller stack and fewer features (plan 31 R1) |
| M2 | Push: TLS server handshake from a Jenkins-style `curl` request | E5 (server side) and E5b (curl, Chrome, Firefox) | Cold handshake and first byte within [3] s; a valid token gets a reply; an invalid one gets 401 with no change (SYS-004) | Record the cipher and key used; if the handshake cannot run in the RAM, go to M5 |
| M3 | Poll: TLS client with a pinned SHA-256 fingerprint (plan 31 Q1) | E5 (client side) with `curl --pinnedpubkey` as the reference | Handshake within [5] s; a changed fingerprint is refused and the connection closed (plan 31 R4) | Record the library gap; no poll adapter until fixed |
| M4 | Two sessions at once with Wi-Fi and LED output: one poll, one push | E6 with E7 running | Lowest free heap at least [25] % of the heap; no reset in [30] min; LED frames intact on the logic analyser (E7) | Lower the session limit to one (plan 03 E6); if that also fails, the owner decides |
| M5 | Key creation for the device certificate, and the seeded state | E8 | Key created only when the entropy driver reports the seeded state with Wi-Fi on (ADR-0008 item 2); key creation time recorded | Key creation waits for Wi-Fi; record the cost |
| M6 | Clock gate: the TLS client refuses to connect before SNTP sets the time (plan 31 Q2) | new, on the kit: start with no time server, then with one | No outgoing HTTPS before valid time; push still accepted (plan 31 Q2) | Record the behaviour; not a pass by default |

Pass for plan 31 step 0 means M1 to M5 pass. M6 is required before the poll adapter is merged, not before the spike ends.

## 4. Procedure

1. Record the kit: board name, module, flash size, Zephyr release, toolchain and the spike's `prj.conf` (plan 03 E1).
2. Build the spike with the smallest configuration that includes the M1 set. Run M1 with `size` and the heap report. Repeat M1 at the end on the final configuration (plan 03 E2b).
3. Run M2 with a PC script as the reference client and a Chrome or Firefox request; record handshake times over ten cold starts (median and worst).
4. Run M3 against the same test server, pinned to its fingerprint; then change the fingerprint and confirm refusal.
5. Run M4: the two sessions for 30 min with an LED animation on the data line; capture with a logic analyser at 8 MS/s or more (plan 03 E7). Log the lowest free heap every minute.
6. Run M5 after a cold start with Wi-Fi on; record the entropy state before key creation.
7. Run M6 with the time server stopped and started.
8. Write the report `docs/verification/reports/spike-32-tls-ram.md` with the kit, configuration, commands, raw numbers and each pass or fail. Each number has its unit and its tool.

## 5. Risks and open questions

- **Kit.** The repository does not say whether an ESP32-C3 dev kit is owned or ordered. Until one is available, M1 to M6 are not run and plan 31 step 0 stays open. The owner says whether a kit exists or should be bought (spike 7.1 E0 rule: no purchase before the desk survey is done).
- **Board difference.** The dev kit's USB-serial bridge differs from the final board's native USB (plan 03, section 7). Programming tests on the kit may not transfer.
- **Library gaps.** Spike 7.1 found that the entropy driver gives extra entropy only with Wi-Fi on (ADR-0008 item 2, R2). M5 measures this on the kit.
- **Measurement noise.** Lowest free heap depends on traffic order. Ten cold starts and two orders of request are the minimum before a number is recorded.

## 6. Traceability and rollout

- Results change plan 31 section 8 step 0 and the bracketed values of plan 31 and ADR-0008 only through the owner's decision.
- The report is `docs/verification/reports/spike-32-tls-ram.md`. Until it exists, the Jenkins how-to and all adapter work stay blocked.
- Run `python3 -I scripts/check_traceability.py` after this document changes.
