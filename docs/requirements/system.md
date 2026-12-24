# System Requirements

- **Status:** Draft
- **Version:** 0.1
- **Owner:** Ben Spoor
- **Scope:** first release: Jenkins status pushed to the device and fetched from a REST API (decision of the owner, 2026-11-03).

Values in [square brackets] depend on the assumptions below and are not yet agreed. Nothing here is Approved.

Entries follow `docs/templates/requirement.md`. The non-functional checklist (`docs/process/README.md` section 5) is not complete yet: open items are security update path, regulatory scope, environmental limits and EMC.

## Working assumptions (owner has not confirmed; change them here first)
| ID | Assumption | Affects |
|----|------------|---------|
| A1 | Ring has 16 individually addressable RGB LEDs (confirmed) | SYS-001, SYS-020 |
| A2 | Powered from USB-C 5 V only (confirmed); battery may come in a later redesign (NEED-015) and must not be made hard; no mains inside | SYS-018 |
| A3 | Device is used on a local network (LAN) only; no cloud service. The LAN may be shared with other, untrusted users (owner, 2026-11-03) | SYS-003, SYS-004, SYS-034 |
| A4 | Cost target: EUR 10-20 per assembled PCB with components; housing is 3D printed and excluded; first order is 10 units (all confirmed). Later volume: about 1000 units per year (owner, 2026-11-03), which may need a second cost requirement at that volume. Assumed, not confirmed: the figure is the total landed cost of the order (parts, PCB, assembly, set-up fees, shipping, import tax) divided by 10; VAT is included (conservative; owner's working default 2026-11-03) | SYS-021 |
| A5 | First users are makers; less technical users later (confirmed, NEED-016) | SYS-012, SYS-013 |
| A6 | Ring is read from desk distance (about 1 to 3 m). Housing size: about 53 mm, halfway between a table-tennis ball (40 mm) and a tennis ball (about 67 mm) (NEED-014) | SYS-001 |
| A7 | The device shows one status at a time (one logical channel) | SYS-002, SYS-008 |
| A8 | Button functions in SYS-017 are proposals; short press on/off confirmed by owner 2026-11-03 | SYS-017 |

## Not yet specified (waiting for owner decisions)
Open items are listed in `docs/plans/02-system-design.md` section 10 and in `docs/reviews/RV-001-system-design-goldfish.md`. Answered since the first draft: support period (SYS-045), transport protection (SYS-034, ADR-0008), device certificate (SYS-035), unit password (SYS-013), regulatory scope (`docs/regulatory/applicability.md`).

### SYS-001 Status indicator ring

- **Statement:** The device shall show its status on a ring of [32] RGB LEDs in two arcs and on [4] RGB LEDs under the centre button, each LED controlled individually for colour and brightness.
- **Rationale:** The ring is the only display; individual control allows levels and animations. The brightness figure depends on the current that the source allows (SYS-020): at the default 500 mA the paper power budget leaves 5 to 58 % of full white depending on LED type, on a source that advertises 1.5 A the limiter does not dim (`spike-7-5-power-budget-paper.md`, section 8). At the owner's decision of 2026-11-28 the LED current budget stays as it is, so the total light of the ring is unchanged and each of the [36] LEDs gets about 44 % of the 16-LED figure (36 LEDs at full white are [540] mA, working value from 15 mA per LED). The figure is therefore to be agreed at two operating points: the default source and a source advertising 1.5 A.
- **Parent:** NEED-003
- **Acceptance criteria:** Each LED can be set to any of 256 levels per colour channel, independently of the others. The output is limited by the current budget of the power level (SYS-020, SW-011): a frame whose estimated current exceeds the budget is scaled in all channels by the same factor (ratios are kept to 8 bits only), and a frame that fits is shown unchanged. At each power level, with the status frames of the product (single-colour arcs), the ring gives a luminous intensity of at least [value per power level from S1 and the spike 7.5 measurement] measured at 0.5 m, and a person with normal colour vision can name the state colour at 2 m in 300 lux room light; for the DEFAULT level the owner may record an explicit exception instead, decided with the S1 numbers.
- **Verification method:** Test
- **Verified by:** TC-001
- **Category:** Functional
- **Regulatory:** TBD
- **Priority:** Must
- **Status:** Approved (owner, Ben Spoor, 2026-11-29, in the working session; recorded by the assistant, `docs/journal/2026-11-29-owner-decisions-requirement-texts.md`; values in square brackets stay open until measured: the LED count, the luminous intensity and the 540 mA; the LED current basis (owner gate (d)) is not settled by this approval)
- **Approved amendment, folded into the text above (owner, 2026-12-05, `docs/journal/2026-12-05-owner-approval-plan-13.md`; plan 13 annex):** Replace "on a source that advertises 1.5 A the limiter does not dim" by "the limiter reduces a frame only when its estimated current exceeds the budget of the power level (SYS-020, SW-011): then all channels of the frame are scaled by the same factor; a frame that fits is shown unchanged". Replace the basis "36 LEDs at full white are [540] mA, working value from 15 mA per LED" by the S1 value (12 mA per channel typical, about 1296 mA for full white and about 432 mA for one colour, unverified). Add: if the ring cannot show a status frame, because the dark current is above about 1.0 mA per LED (a solid white frame goes all dark at 1.008 mA, a solid single colour falls below 4 of 255 at 1.054 mA), a lit request is sent all dark, or the status palette is not distinguishable (hue error above the S1 limit), the owner decides what the product does then (the tripwire, plan sections 4 and 7). "Colour ratios stay" is not claimed: at low scale the ratio is kept only to 8 bits (an orange at `scale_q8` 2 becomes yellow), so the colour criterion at 2 m is checked per power level with the status palette, and S1 reports the lowest dark current at which the palette passes. Fate: the 256 levels per channel stay. **The luminous-intensity figure (working value 1600 mcd for the ring) and the 2 m colour criterion are checked with the status frames of the product (single-colour arcs), not only with white.** At the DEFAULT level a solid single-colour ring is about 2.4 to 10.7 % of full and the figure cannot be met: SYS-001 gets one value per power level from S1, or the owner gives an explicit exception for the default source, decided with the S1 numbers (the owner chose the limiter on 2026-12-04, not an exception). Resulting acceptance text (replaces the first acceptance sentence): Each LED can be set to any of 256 levels per colour channel, independently of the others. The output is limited by the current budget of the power level (SYS-020, SW-011): a frame whose estimated current exceeds the budget is scaled in all channels by the same factor (ratios are kept to 8 bits only), and a frame that fits is shown unchanged. At each power level, with the status frames of the product (single-colour arcs), the ring gives a luminous intensity of at least [value per power level from S1 and the spike 7.5 measurement] measured at 0.5 m, and a person with normal colour vision can name the state colour at 2 m in 300 lux room light; for the DEFAULT level the owner may record an explicit exception instead, decided with the S1 numbers.

### SYS-002 Status model

- **Statement:** The device shall support the states unknown, building, success, unstable, failure and aborted, and show each with a configurable colour and animation (steady, blink, pulse or rotate).
- **Rationale:** Jenkins results map to these states; a common model keeps later sources simple.
- **Parent:** NEED-004
- **Acceptance criteria:** Each state has a default appearance and the user can change colour and animation for each state; the state is clearly distinguishable from every other state.
- **Verification method:** Test
- **Verified by:** TC-002
- **Category:** Functional
- **Regulatory:** TBD
- **Priority:** Must
- **Status:** Draft
- **Proposed amendment (plan 30, 2026-12-19; the owner approved the plan, not this text):** The statement is met by the preset flows of SYS-061. The states and the default appearance (annex 11a) stay; the animations are the effect nodes of SYS-056 (steady = `fx.solid`, blink = `fx.blink`, pulse = `fx.pulse`, rotate = `fx.rotate`). Whether the user edits a preset copy or the flow decides the appearance.

### SYS-003 Push input

- **Statement:** The device shall accept a status event as an HTTP POST request at a documented endpoint on the local network and update the ring within [1] s of receiving a valid event.
- **Rationale:** Jenkins pushes build status when a build starts and ends.
- **Parent:** NEED-005
- **Acceptance criteria:** 95 % of valid events update the ring within 1 s of receipt (measured at the ring).
- **Verification method:** Test
- **Verified by:** TC-003
- **Category:** Performance
- **Regulatory:** TBD
- **Priority:** Must
- **Status:** Draft

### SYS-004 Push authentication

- **Statement:** The device shall reject push events that do not carry the valid access token, shall answer them with an error status, and shall not change the ring because of them.
- **Rationale:** Anyone on the network could otherwise set a false status.
- **Parent:** NEED-005
- **Acceptance criteria:** 100 % of requests without a valid token are rejected with HTTP 401 and cause no state change. The token has at least 128 bits of randomness and can be replaced by the user.
- **Verification method:** Test
- **Verified by:** TC-004
- **Category:** Security
- **Regulatory:** TBD
- **Priority:** Must
- **Status:** Draft

### SYS-005 Push robustness

- **Statement:** The device shall reject malformed, oversized (more than [1] KiB) or rate-exceeding push requests without crashing or changing state.
- **Rationale:** An open listener must not be a way to crash the device.
- **Parent:** NEED-005
- **Acceptance criteria:** A fuzz test of at least [10 000] requests causes no reset, no hang and no state change.
- **Verification method:** Test
- **Verified by:** TC-005
- **Category:** Robustness
- **Regulatory:** TBD
- **Priority:** Must
- **Status:** Draft

### SYS-006 REST polling

- **Statement:** The device shall poll a configured REST endpoint at an interval that the user sets between [5] s and [300] s (default [30] s), and extract a status value from the JSON response with a configured path.
- **Rationale:** The device fetches Jenkins status itself when push is not possible.
- **Parent:** NEED-006
- **Acceptance criteria:** The device polls at the set interval (tolerance 10 %) and extracts the configured field from a JSON response.
- **Verification method:** Test
- **Verified by:** TC-006
- **Category:** Functional
- **Regulatory:** TBD
- **Priority:** Must
- **Status:** Draft

### SYS-007 Jenkins preset

- **Statement:** The device shall provide a preset for the Jenkins job JSON API (fields building and result) with HTTP basic authentication (user name and API token), so that the user only enters the base address, job and credentials. If the address uses plain HTTP, the interface refuses to store or send credentials for it (SYS-079) and tells the user to use HTTPS.
- **Rationale:** Jenkins is the first use case.
- **Parent:** NEED-006
- **Acceptance criteria:** With the preset, a Jenkins build that is running, successful, unstable, failed or aborted is shown as the matching state within one poll interval.
- **Verification method:** Test
- **Verified by:** TC-007
- **Category:** Functional
- **Regulatory:** TBD
- **Priority:** Must
- **Status:** Draft
- **Approved amendment, folded into the text above (owner, 2026-12-24, `docs/journal/2026-12-24-cybersecurity-owner-decisions.md` D6):** The last sentence of the statement was: "If the address uses plain HTTP, the interface shows a warning that the credentials cross the network in clear text." The requirement as a whole stays Draft.

### SYS-008 Value mapping

- **Statement:** The device shall map extracted values to states through a table that the user can edit.
- **Rationale:** Other REST APIs use other words for status.
- **Parent:** NEED-007
- **Acceptance criteria:** The user can add, change and remove table rows; an unmapped value gives the state unknown.
- **Verification method:** Test
- **Verified by:** TC-008
- **Category:** Functional
- **Regulatory:** TBD
- **Priority:** Must
- **Status:** Draft
- **Proposed amendment (plan 30, 2026-12-19; the owner approved the plan, not this text):** The table is the `map_state` and `map_colour` nodes of SYS-056; rows at most [16] per node; an unmapped value gives `unknown` (state) or the transparent colour (colour).

### SYS-009 Source precedence

- **Statement:** When both push and poll are configured, the device shall use the most recent valid update from either source.
- **Rationale:** The owner wants both sources.
- **Parent:** NEED-005
- **Acceptance criteria:** With a poll result and a push event in either order, the ring shows the state of the one whose data was produced later (event time, or request start time for a poll), not the one that arrived later.
- **Verification method:** Test
- **Verified by:** TC-009
- **Category:** Functional
- **Regulatory:** TBD
- **Priority:** Should
- **Status:** Draft
- **Proposed amendment (plan 30, 2026-12-19; the owner approved the plan, not this text):** Replace "the most recent valid update from either source" by the `latest` node of SYS-056, which takes the input with the later produced-at time (event time, or request start time of a poll); presets that have two sources feeding one state use it (owner default Q-K).

### SYS-010 Stale and failed data

- **Statement:** If [3] successive polls fail, the device shall show a connection-error indication that differs from every status state.
- **Rationale:** A stale green ring would mislead the user.
- **Parent:** NEED-004
- **Acceptance criteria:** After 3 failed polls the ring shows the error indication within one poll interval, and in any case within [15] min, and returns to the status after the next successful poll. A failed poll is a timeout, a connection error, an HTTP status other than 2xx, an answer that cannot be parsed, or a value the mapping cannot use.
- **Verification method:** Test
- **Verified by:** TC-010
- **Category:** Safety
- **Regulatory:** TBD
- **Priority:** Must
- **Status:** Draft
- **Proposed amendment (plan 30, 2026-12-19; the owner approved the plan, not this text):** Enforced by the engine for every flow (SYS-058), not by the flow; a flow cannot remove it (owner decision Q-H, 2026-12-19).

### SYS-011 Safe start state

- **Statement:** After every start or reset, the device shall show the state unknown until it has a valid update.
- **Rationale:** A stored old status would be wrong data.
- **Parent:** NEED-004
- **Acceptance criteria:** After a power cycle or watchdog reset, the ring shows unknown until the first valid update.
- **Verification method:** Test
- **Verified by:** TC-011
- **Category:** Safety
- **Regulatory:** TBD
- **Priority:** Must
- **Status:** Draft

### SYS-012 Provisioning access point

- **Statement:** If the device has no Wi-Fi credentials, or the user requests it, the device shall start its own Wi-Fi access point with a name that contains a unique device identifier and serve the configuration web interface.
- **Rationale:** The user needs a way to configure the device without other software.
- **Parent:** NEED-001
- **Acceptance criteria:** A phone can join the AP, open the interface and store Wi-Fi credentials; the device then joins the network. The AP accepts one client at a time and stops after [10] min without completed setup; a new long press starts it again. The interface never shows stored credentials or keys.
- **Verification method:** Test
- **Verified by:** TC-012
- **Category:** Functional
- **Regulatory:** TBD
- **Priority:** Must
- **Status:** Draft

### SYS-013 Provisioning security
- **Statement:** The access point shall be protected by encryption with a password that is unique to each unit, and the password shall not be derivable from information that the device broadcasts (such as its name or MAC address).
- **Rationale:** The user types the home Wi-Fi password over this link (NEED-019). A shared or guessable password lets anyone nearby read it.
- **Parent:** NEED-001
- **Acceptance criteria:** In a sample of 10 units, no two units have the same password. A passive radio capture of a provisioning session does not reveal the Wi-Fi credentials. The password cannot be calculated from the SSID or MAC address. (The mechanism is a design decision, see ADR to be written.)
- **Verification method:** Test
- **Verified by:** TC-013
- **Category:** Security
- **Regulatory:** TBD
- **Priority:** Must
- **Status:** Draft

### SYS-014 Web interface

- **Statement:** The device shall serve the configuration web interface from its own storage, without needing Internet access, and the interface shall be usable on a phone screen of 360 px width.
- **Rationale:** The device may be on a network without Internet.
- **Parent:** NEED-002
- **Acceptance criteria:** The interface loads with the Internet blocked and all functions of SYS-015 work on a 360 px viewport.
- **Verification method:** Test
- **Verified by:** TC-014
- **Category:** Usability
- **Regulatory:** TBD
- **Priority:** Must
- **Status:** Draft

### SYS-015 Configurable settings

- **Statement:** The web interface shall let the user set: Wi-Fi network, device name, brightness, access token, poll source and interval, value mapping and the appearance of each state; and shall show the current state and the time of the last valid update.
- **Rationale:** These are the functions the owner described.
- **Parent:** NEED-002
- **Acceptance criteria:** Each listed setting can be changed through the interface and takes effect without a manual restart.
- **Verification method:** Test
- **Verified by:** TC-015
- **Category:** Functional
- **Regulatory:** TBD
- **Priority:** Must
- **Status:** Draft

### SYS-016 Interface access control

- **Statement:** Outside the provisioning access point, the device shall require a password for the web interface, set by the user during setup.
- **Rationale:** Anyone on the LAN could otherwise change the device.
- **Parent:** NEED-002
- **Acceptance criteria:** Requests without valid credentials receive HTTP 401; there is no default password.
- **Verification method:** Test
- **Verified by:** TC-016
- **Category:** Security
- **Regulatory:** TBD
- **Priority:** Must
- **Status:** Draft

### SYS-017 Button

- **Statement:** The device shall have one button. A short press shall switch the ring on or off; a press of [3] s shall start the configuration access point; a press of [10] s shall reset to factory settings after a clear ring confirmation.
- **Rationale:** One button controls the device (functions proposed in A8). A person who switches the ring off wants it dark, so no LED stays on and a new state does not light it (owner decision D20, `docs/journal/2026-12-24-approval-of-emc-radio-and-light-limits.md`). A reset without a visible confirmation would be a trap, so a long press lights the ring.
- **Parent:** NEED-008
- **Acceptance criteria:** Each press length gives its function; a press shorter than the long threshold never starts AP or reset; reset needs the confirmation pattern. After a short press that switches the ring off, every LED is dark until the next press or a restart, also when a new state or a fault arrives; the web interface shows the state and says that the button switched the ring off. A press of [3] s or longer lights the ring for its pattern, also from the dark state. After a restart the ring is on.
- **Verification method:** Test
- **Verified by:** TC-017
- **Category:** Functional
- **Regulatory:** TBD
- **Priority:** Must
- **Status:** Draft

### SYS-018 Device status patterns

- **Statement:** The ring shall show distinct, documented patterns for: starting, access-point mode, connecting, connection lost, update in progress and reset confirmation, and these shall differ from all job states.
- **Rationale:** The ring is the only display and must be understood without colour alone.
- **Parent:** NEED-004
- **Acceptance criteria:** Each pattern is documented, visually distinct in a blind comparison by 3 observers, and distinguishable by pattern when colour is ignored.
- **Verification method:** Test
- **Verified by:** TC-018
- **Category:** Usability
- **Regulatory:** TBD
- **Priority:** Must
- **Status:** Draft
- **Proposed amendment (plan 30, 2026-12-19; the owner approved the plan, not this text):** Add the patterns flow fault, source error, stale and idle (annex 11 of plan 30, working frames) to the list, with the same blind test. The six device patterns have no final frames yet (Q-M); step 4 of plan 30 uses test placeholders.

### SYS-019 Configuration persistence

- **Statement:** The device shall keep its settings across power loss, and a power loss during a settings write shall not corrupt them.
- **Rationale:** Users do not want to configure again after a power cut.
- **Parent:** NEED-002
- **Acceptance criteria:** After 1000 random power cuts during writes the device starts with a valid configuration (the old or the new one) every time.
- **Verification method:** Test
- **Verified by:** TC-019
- **Category:** Reliability
- **Regulatory:** TBD
- **Priority:** Must
- **Status:** Draft

### SYS-020 Power

- **Statement:** The device shall operate from a USB-C 5 V supply and shall limit its total current by limiting LED brightness: to the default limit of [500] mA until the source advertises 1.5 A or more and the advertised value has been read stably, and then to the advertised current (at most [1500] mA) minus a margin of [10] %. Until the closed-housing thermal result allows it, the limit after a stable 1.5 A reading is a lower interim value (SW-011).
- **Rationale:** A standard USB port must be able to power it. Owner decision of 2026-11-04: allow a higher current if the source advertises it. At 500 mA the Wi-Fi transmit peak leaves only 46 to 148 mA for the LEDs (`docs/verification/reports/spike-7-5-power-budget-paper.md`). The default (500 mA) applies whenever no higher current is advertised or the advertised value cannot be read.
- **Parent:** NEED-003
- **Acceptance criteria:** (1) With all LEDs commanded to full white, and again with a solid single-colour frame, in a build that forces 100 % Wi-Fi transmit, the supply current averaged over [1] s stays at or below the limit that applies (bench; inline meter of stated accuracy, checked against a reference load; a scope on R22 or its Kelvin pads shows peaks; the meter is development equipment and is no evidence for a time criterion). (2) Default source, including a USB-C to USB-A cable: [500] mA. (3) Source that advertises 1.5 A: the advertised value minus the margin, after TC-213; until then HIGH_LOCKED. (4) Advertised value not readable or not valid: [500] mA. (5) The cap is raised no later than [2] s after VBUS is applied (derived worst case about 1.4 s: hold-off up to 600 ms plus the raise time of A.7 (1); timed with a GPIO and a logic analyser). (6) On a default source a plug-in, a cable wobble and a VBUS dip of any length do not damage the board, and with the **firmware running** the current stays within the limit that applies; with the **firmware stopped** the current is bounded only by the HW-020 limit (this case is **dropped** as a 500 mA criterion). (7) A processor reset after GATE_OK_RB has fallen is allowed. (8) After every reset the firmware starts at DEFAULT. (9) At a constant advertised value and a constant load the device does not reset. (10) The non-LED load (processor, Wi-Fi radio, regulator) is assumed to be at most [453.6] mA (S1); the requirement limits the LED part only. Until the closed-housing thermal test the HIGH budget has host evidence only.
- **Verification method:** Test
- **Verified by:** TC-020
- **Category:** Safety
- **Regulatory:** TBD
- **Priority:** Must
- **Status:** Approved (owner, 2026-11-07: amendments A, B and C below; values in square brackets stay open until measured)
- **Approved amendment, folded into the text above (2026-11-05, owner decision; owner approved 2026-11-07):** Replace, in the acceptance criteria, "The limit is set within [1] s of connection" by: "On a source that advertises 1.5 A, the input limit is raised to the advertised value minus the margin within [2] s of connection, measured from the moment VBUS is applied to the board. The limit is the default value from connection until then." Owner decision (2026-11-05): relax the [1] s to [2] s. Rationale: the stable reading of SW-005 (500 ms window) comes after the hold-off of HW-010 (up to 600 ms), so the worst case is 1222 ms with the specified window and about 1175 ms with the capacitor set of the owner decision on the hold-off (six 100 nF, 553.2 ms maximum; the earlier 1198 ms belonged to a superseded capacitor set; recomputed 2026-11-06, RV-010) (`analysis-sw005-holdoff-timing.md`, P1). The 1 s figure cannot be met without a shorter hold-off or stable window, and both would weaken the checks of RISK-042. The default limit (the safe state) applies in the extra time, so the cost is a longer period at the default brightness after plug-in. The bracketed [2] s stays open until the owner sets it. Consequence: the SW-005 criterion "within [1] s of a stable reading" and the HW-010 parenthesis on the 1 s are replaced by the proposals of SW-005 and HW-010. Not run: no bench measurement of the real time from connection to the raised step (TC-020, TC-105).
- **Approved amendment, folded into the text above (2026-11-06, goldfish review RV-010 finding 15; owner approved 2026-11-07):** Replace, in the acceptance criteria, "The device does not reset in any of these cases." by: "On a source that advertises the default current, with the firmware running or stopped, a plug-in, a cable wobble and a VBUS dip of any length do not damage the board, and the input current stays within the limit that applies. A processor reset after the gate has closed is allowed. After every reset the firmware starts at the lowest step. At a constant advertised value and a constant load the device does not reset." Rationale: the gate closes within about 10 us and the 5 V rail falls in under 1 ms (hold-up about 0.07 ms at the assumed 100 uF), so a reset after a VBUS dip cannot be prevented by the firmware and the old sentence cannot be met on these figures (RV-010). The owner decides. Consequence: SW-009 and SW-007 carry the handling (shed in [X] ms, a reset during a hold-off is not counted). Not run: no bench measurement of the rail hold-up.
- **Approved amendment, folded into the text above (2026-11-07, goldfish review RV-010 finding 9 and owner decision 2 of 2026-11-07; owner approved 2026-11-07):** Add to the statement: "The device shall use three input current limits: step 1 of at most [623] mA (the default, [500] mA nominal), step 2 of [850] to [1150] mA, and step 3 of [1366] to [1577] mA, and shall select step 2 or step 3 only when the source advertises 1.5 A or more." Rationale: HW-010 builds three exclusive steps (a switch, a gate and a GPIO for the middle one) but no system requirement said what step 2 is for. The advertisements of the USB Type-C specification are the default, 1.5 A and 3 A, so a source never advertises "about 1 A"; step 2 can therefore only be a firmware choice below the advertised value. **Purpose of step 2 (owner confirmed 2026-11-07, recommendation (B)): a cap for the case that the thermal limit of HW-013 does not allow step 3.** A staged raise was considered and rejected: the source does not see an inrush from a raise, and the TPS2553 already limits the inrush at plug-in. Acceptance criterion to add: when the thermal result of HW-013 sets the allowed maximum below step 3, the firmware selects step 2 and no higher; step 2 is reachable and measured in TC-210. Revisit after TC-213: if step 3 is sustainable with margin, step 2 is dropped on the next board revision (one switch, one gate cell and one GPIO fewer; the E96 resistor set and the spike need rework). Not run: nothing.
- **Approved amendment, folded into the text above (owner, 2026-12-05, `docs/journal/2026-12-05-owner-approval-plan-13.md`; plan 13 annex):** Statement and acceptance criteria replaced (draft text of annex A.1). Rationale: SYS-020 states **total** current (advertised value minus [10] %); SW-011 budgets are **LED** current: LED budget = total limit minus the non-LED load. Firmware is the only limiter (plan section 3, option B). The words "TC-213" and the SW-011 name are in the criteria and the plan, not in the statement. Clause fates: (1) three input current limits, steps 1 to 3, 623 mA, 850 to 1150 mA, 1366 to 1577 mA: Dropped (no limit steps in hardware (O-0, A-2)). (2) 500 mA default; advertised value minus 10 %: Kept. (3) full white stays within the limit that applies: Changed (guaranteed by firmware, measured on the bench). (4) not readable gives 500 mA: Changed ("not readable" becomes "not valid" (GATE_OK_RB low), testable). (5) raise within [2] s of connection: Kept (worst case unchanged because U5 stays). (6) default source, firmware running or stopped, limit that applies: Changed ("stopped" is bounded by HW-020 only; the owner accepted the loss of the bound on 2026-12-04 (plan answer 1); this text still needs the owner's approval (plan Q10)). (7) reset after the gate has closed is allowed: Changed (after GATE_OK_RB falls). (8) after every reset the lowest step: Changed (DEFAULT cap). (9) constant value and load, no reset: Kept. (10) HW-013 sets maximum below step 3: step 2, measured in TC-210: Changed (HIGH_LOCKED until TC-213; TC-210 is withdrawn). (11) amendments A, B and C: Dropped as text (their facts stay in git history and in `analysis-sw005-holdoff-timing.md`).

### SYS-021 Unit cost
- **Statement:** The landed cost of one assembled PCB including all components (parts, PCB, assembly, set-up fees, shipping and import tax; not the housing) shall not exceed EUR [20] for an order of 10 units, with EUR [10] to [15] as the target.
- **Rationale:** This is the owner's cost target (A4) for the first order. Platform ESP32-C3 chosen by the owner on 2026-11-03 (plan 02, round 6); estimated EUR 11-19 per board, not yet quoted. At 10 units, fixed shop fees are a large part of the cost, so they are counted.
- **Parent:** NEED-009
- **Acceptance criteria:** A real quote from the chosen prototype shop, with BOM and shipping to the delivery address, gives a total order cost divided by 10 that is at or below the limit.
- **Verification method:** Analysis
- **Verified by:** TC-021
- **Category:** Cost
- **Regulatory:** TBD
- **Priority:** Must
- **Status:** Draft

### SYS-022 Orderable from a prototype shop

- **Statement:** The PCB design shall be orderable with assembly from a prototype shop using only parts that the shop offers, with all parts surface-mounted on one side, so that no hand soldering is needed (this includes the USB-C connector, the button and the Wi-Fi module).
- **Rationale:** The owner will order from a prototype shop.
- **Parent:** NEED-010
- **Acceptance criteria:** The shop's design check accepts the files, every BOM line is available in the shop's parts list, and the assembled board needs no manual soldering before the first power-up.
- **Verification method:** Inspection
- **Verified by:** TC-022
- **Category:** Manufacturability
- **Regulatory:** TBD
- **Priority:** Must
- **Status:** Draft

### SYS-023 Programming and test access

- **Statement:** The device shall be programmable and testable through the USB-C connector, and shall have a production self-test mode that checks the LEDs, the button and the Wi-Fi radio.
- **Rationale:** Low-cost production needs fast, fixture-light testing.
- **Parent:** NEED-010
- **Acceptance criteria:** A new board can be programmed and self-tested using only the USB-C cable; the self-test result is reported to the host; the per-unit password (SYS-013) can be created and recorded in the same production step.
- **Verification method:** Demonstration
- **Verified by:** TC-023
- **Category:** Testability
- **Regulatory:** TBD
- **Priority:** Must
- **Status:** Draft

### SYS-024 Version and build identity

- **Statement:** The device shall report its firmware version, build identifier and hardware revision in the web interface and in its logs, and builds shall be reproducible from the tagged source.
- **Rationale:** Auditors and users must know exactly what runs on the device.
- **Parent:** NEED-011
- **Acceptance criteria:** Two builds of the same tag give identical binaries; the reported identity matches the tag.
- **Verification method:** Test
- **Verified by:** TC-024
- **Category:** Auditability
- **Regulatory:** TBD
- **Priority:** Must
- **Status:** Draft

### SYS-025 Host-testable logic

- **Statement:** The device logic (status model, mapping, parsing, state machines) shall run in automated tests on a host computer without the target hardware.
- **Rationale:** Fast, repeatable evidence without hardware.
- **Parent:** NEED-011
- **Acceptance criteria:** The test suite runs in CI on a host build and covers every requirement that has a logic part.
- **Verification method:** Test
- **Verified by:** TC-025
- **Category:** Testability
- **Regulatory:** TBD
- **Priority:** Must
- **Status:** Draft

### SYS-026 Resource margin

- **Statement:** The firmware shall leave at least [25] % free in each of: the size of one image slot (image size at most [75] % of the slot), the settings and certificate area, and the RAM measured as the lowest free heap during the stress test.
- **Rationale:** Margin for updates and security fixes over the support period. The earlier text did not say what the 25 % refers to (RV-001 item 2); a build total hides the real limit, which is the slot.
- **Parent:** NEED-011
- **Acceptance criteria:** The release build report shows the image size against the slot size. The stress test (two TLS sessions, an update upload, a poll and LED output at the same time) records the lowest free heap. All three values are at or above the limit. If two slots plus the margin do not fit in the flash, ADR-0007 and spike 7.1 decide the remedy before this value is fixed.
- **Verification method:** Analysis
- **Verified by:** TC-026
- **Category:** Maintainability
- **Regulatory:** TBD
- **Priority:** Should
- **Status:** Draft

### SYS-027 Fault recovery

- **Statement:** If the firmware hangs, the device shall restart by itself within [10] s.
- **Rationale:** An unattended indicator must recover.
- **Parent:** NEED-011
- **Acceptance criteria:** A forced hang in a test build causes a restart within 10 s, and the device then shows the state unknown (SYS-011).
- **Verification method:** Test
- **Verified by:** TC-027
- **Category:** Reliability
- **Regulatory:** TBD
- **Priority:** Must
- **Status:** Draft

### SYS-028 Size
- **Statement:** The largest outer dimension of the finished device, without cable and plug, shall be from 48 mm to 66 mm; the design value is [65.5] mm.
- **Rationale:** The owner wants the device between a table-tennis ball (40 mm) and a tennis ball (about 67 mm) (NEED-014). NEED-014 names 53 mm, the average of the two, as the sweet spot; the round 58.5 mm board in a 65.5 mm housing (ADR-0027, accepted 2026-11-28) lies at the tennis-ball end, and the margin to the smallest ITF tennis ball (65.4 mm) is gone. NEED-014 is not changed here.
- **Parent:** NEED-014
- **Acceptance criteria:** A measurement of the printed housing with the PCB fitted gives a largest dimension from 48 mm to 66 mm. The 32 ring LEDs sit in two arcs of 16, evenly spaced along each arc, on a ring of [52] mm diameter inside the housing (ADR-0027); 4 more LEDs sit under the centre button.
- **Verification method:** Inspection
- **Verified by:** TC-028
- **Category:** Mechanical
- **Regulatory:** TBD
- **Priority:** Must
- **Status:** Approved (owner, Ben Spoor, 2026-11-29, in the working session, after the fold below; recorded by the assistant, `docs/journal/2026-11-29-owner-decisions-requirement-texts.md`; values in square brackets stay open until measured)
- **Amendment, folded into the text above (owner decision 2026-11-27, "Raise to 65mm"; superseded by the next one):** the upper limit of the largest dimension is 65 mm (58 mm before). MECH-001 (Approved) had 60 mm since 2026-11-22 while this entry still said 58 mm; both now say the same limit. The working value [53] mm is the diameter of the round body; the nose at the USB-C connector makes the largest dimension longer. The smallest ITF tennis ball is 65.4 mm, so the margin to "smaller than a tennis ball" is 0.4 mm.
- **Amendment, folded into the text above (owner decision 2026-11-28, acceptance of ADR-0027):** the upper limit is 66 mm (65 mm before) for the round 58.5 mm board in a 65.5 mm housing, without a nose. The margin to the smallest ITF tennis ball is gone (65.5 mm is inside the ITF range of 65.4 to 68.6 mm); the rationale figure "about 67 mm" still holds.
- **Fold (2026-11-29, owner choice "Fold into SYS-028 and MECH-001" in the working session; text written by the assistant; approved by the owner the same day, see the status):** the statement, the rationale and the acceptance criterion now state the 66 mm limit and the design value [65.5] mm of the two amendments above. The old statement "[53] mm, tolerance [plus or minus 5] mm" (48 to 58 mm) contradicted the housing of ADR-0027. Verification and parent are unchanged.

### SYS-029 Firmware update over the network
- **Statement:** The device shall install a new firmware image received over the network through the web interface, shall accept the image only if its signature is valid, and shall keep the previous image so that it returns to it if the new image fails to start.
- **Rationale:** Required by the owner (NEED-017). Unsigned updates would let anyone replace the firmware.
- **Parent:** NEED-017
- **Acceptance criteria:** A correctly signed image installs and runs. An image with a wrong signature or a changed byte is rejected and the device keeps running. A power loss at any point of the update leaves a working device (tested at least [100] times). A new image that does not confirm itself is restarted and replaced by the previous one within [60] s of its first start, including the time of the image swap (to be measured on hardware). Settings are kept.
- **Verification method:** Test
- **Verified by:** TC-029
- **Category:** Security
- **Regulatory:** TBD
- **Priority:** Must
- **Status:** Draft

### SYS-030 User-supplied trust certificates
- **Statement:** The user shall be able to upload, list and remove CA certificates in the configuration web interface, including during provisioning in access point mode, and the device shall store them permanently and check the certificate of every HTTPS server that it connects to against the user-supplied certificates [and the built-in public CA certificates].
- **Rationale:** The Jenkins server may use a certificate from a private authority (NEED-018). The owner wants to upload the required certificates during provisioning. Adding a trust certificate changes whom the device trusts, so the upload is allowed only through the password-protected access point (SYS-013) or the password-protected interface (SYS-016).
- **Parent:** NEED-018
- **Acceptance criteria:** In access point mode, before the device has any network connection, a certificate file in PEM format can be uploaded; a file that is not a valid certificate, or that exceeds [8] KiB or [4] certificates in total, is rejected with a clear message. Uploaded certificates are still present after a restart and after a firmware update. With the company CA added, polling an HTTPS server with a certificate from that CA works. With a certificate from an unknown CA, the poll fails and the connection-error indication of SYS-010 shows. Removing the CA stops the poll from working. Certificate checks cannot be switched off silently (a switch, if allowed, needs a clear warning in the interface).
- **Verification method:** Test
- **Verified by:** TC-030
- **Category:** Security
- **Regulatory:** TBD
- **Priority:** Must
- **Status:** Draft

### SYS-031 Time for certificate checks
- **Statement:** The device shall get the current time from a network time server (configurable) and shall not accept an HTTPS server certificate while it has no valid time.
- **Rationale:** Certificate validity needs the time, and the device has no battery-backed clock.
- **Parent:** NEED-018
- **Acceptance criteria:** After a start without time, HTTPS polls wait for the time and then work. The device shows the connection-error indication if time is not available. The time server address can be set. A time earlier than the build date of the firmware is never accepted. The rule applies to connections that the device makes; the device's own certificate is not checked against the time (ADR-0008).
- **Verification method:** Test
- **Verified by:** TC-031
- **Category:** Security
- **Regulatory:** TBD
- **Priority:** Must
- **Status:** Draft

### SYS-032 Level display

- **Statement:** The device shall show a level between 0 % and 100 % as a filled arc of the ring (two arcs, the fill passes the two gaps), starting at the LED given by SYS-047 (the fixed LED when the unit is flat), with the last lit LED set in proportion to the remainder.
- **Rationale:** The owner wants levels as well as states in the first release (NEED-004, owner answer 2026-11-03).
- **Parent:** NEED-004
- **Acceptance criteria:** For input levels 0, 25, 50, 75 and 100 % the 32 ring LEDs light 0, 8, 16, 24 and 32 LEDs fully, the fill running along the arcs and across the two gaps in the order of SYS-047; for 50 % plus half of one LED step (51.6 %) the 17th LED is lit at about half brightness; a step of 1/32 of the range (3.1 %) is visible as a change. The centre LEDs do not take part in the level display. The user can set the colour and the value range (minimum and maximum) per source.
- **Verification method:** Test
- **Verified by:** TC-032
- **Category:** Functional
- **Regulatory:** TBD
- **Priority:** Must
- **Status:** Approved (owner, Ben Spoor, 2026-11-29, in the working session; recorded by the assistant, `docs/journal/2026-11-29-owner-decisions-requirement-texts.md`; the start LED is defined by SYS-047, which stays Draft; TC-032 has no procedure yet)
- **Approved amendment, folded into the text above (owner, 2026-12-05, `docs/journal/2026-12-05-owner-approval-plan-13.md`; plan 13 annex):** Replacement of one acceptance clause (owner answer Q11, option B, 2026-12-04): "For input levels 0, 25, 50, 75 and 100 % the 32 ring LEDs light 0, 8, 16, 24 and 32 LEDs, each lit LED at the brightness that the limiter of the power level allows for the frame (full brightness where the frame fits the budget), so that on a source that advertises the default current lit LEDs may dim as the arc grows; the fill runs along the arcs and across the two gaps in the order of SYS-047; for 50 % plus half of one LED step (51.6 %) the 17th LED is lit at about half of the brightness of the other lit LEDs; S1 states the brightness of a lit LED at 8, 16, 24 and 32 LEDs and the number of partial-LED steps at each power level." Clause fates: (1) 8, 16, 24 and 32 LEDs "fully": Changed (B) (the default budget lights about 3.9 single-colour LEDs at full (plan section 4), so "fully" cannot be met at DEFAULT by construction; "fully" becomes "at the brightness that the limiter allows for the frame"; lit LEDs dim as the arc grows at DEFAULT; at HIGH_LOCKED and HIGH a single-colour frame is still full). (2) 17th LED at about half brightness: Kept (relative to the other lit LEDs of the same frame). (3) 1/32 step visible as a change: Kept (with the number of partial steps stated by S1 for the per-frame limiter (the 14, 8 and 2 steps of Draft 3 were for the fixed scale of option A and no longer apply)). (4) centre LEDs do not take part; colour and range per source: Kept. Owner answer of 2026-12-04: option B. Option A (a fixed scale through the reference frame) and option C (no amendment, SYS-032 fails at DEFAULT and the owner records a deviation) were not chosen. **SYS-002 (pulse, blink, rotate)** and **SYS-018 (status patterns)** keep their text: with a reference frame (SW-011 criterion 10) a pulse and a pattern keep one scale at DEFAULT; without it a pulse whose peak frame does not fit has a flat top. TC-002 and TC-018 are run at each power level (hand-off item of the plan); TC-032 (no procedure yet) gets the filled-arc case: 0, 25, 50, 75, 100 and 51.6 % at each power level, with the code of a lit LED recorded.

### SYS-033 Push liveness

- **Statement:** When push is the only configured source, the device shall show the stale indication of SYS-010 if it has received no valid push event or heartbeat for [5] min.
- **Rationale:** Without it, a stopped Jenkins leaves the last state on the ring (gap G2, owner answer 2026-11-03: 5 min). Jenkins sends events only when a build starts or ends, so the sender must also send a heartbeat. The owner first deferred this; after the goldfish review (RV-001, finding 1) the owner's working default of 2026-11-03 is to follow the recommendation and make it a Must for push-only use. A factory reset changes the device key, which breaks the sender's pin and is made visible by this rule.
- **Parent:** NEED-005
- **Acceptance criteria:** After 5 min (tolerance 10 s) without a valid request the ring shows the stale indication; the next valid request restores the state. A documented heartbeat request keeps the state without changing it.
- **Verification method:** Test
- **Verified by:** TC-033
- **Category:** Safety
- **Regulatory:** TBD
- **Priority:** Must
- **Status:** Draft
- **Proposed amendment (plan 30, 2026-12-19; the owner approved the plan, not this text):** Enforced by the engine for every flow (SYS-058). "Push is the only configured source" means that the enabled flows contain no `src.poll` and no `src.jenkins`; the clock starts at load.
- **Proposed amendment (detailed design of plan 30, owner answer 2026-12-19 "all sources"; this text is Draft and not approved):** Every `src.poll` and `src.jenkins` node also goes stale: when it has had neither a valid post nor a failed-poll report for the larger of 3 x its interval and [5] min (counted from load or its last post), the ring shows the stale indication until the next valid post. Rationale: a poller whose glue hangs without reporting an error would otherwise leave the last state on the ring (finding F15 of RV-040). Acceptance criterion to add: a fake source that posts nothing and reports no error produces the stale indication after that time (tolerance 10 s), and a valid post restores the state. Annex 6.7.

### SYS-034 LAN transport protection

- **Statement:** Outside the provisioning access point, the device shall serve the web interface and accept push events only over TLS with a key pair that the device creates itself, and shall show the certificate fingerprint in the web interface.
- **Rationale:** The LAN may be shared with untrusted users (owner answer 2026-11-03), so the web password and the push token must not travel in clear text (gap G3). The mechanism is a design decision (ADR-0008).
- **Parent:** NEED-002
- **Acceptance criteria:** A plain HTTP request to the web interface or push endpoint on the LAN gets no data and no credentials are accepted; the fingerprint shown equals that of the certificate served; the private key cannot be read through the network, the web interface or the access point (a flash dump over USB is possible on prototypes without fuses and is a recorded limitation, ADR-0007); a new key pair is created after a factory reset.
- **Verification method:** Test
- **Verified by:** TC-034
- **Category:** Security
- **Regulatory:** TBD
- **Priority:** Must
- **Status:** Draft

### SYS-035 User-supplied device certificate

- **Statement:** The device shall let the user upload a certificate chain and private key for the device's own HTTPS server, shall use them instead of the self-created pair, and shall return to a self-created pair on request.
- **Rationale:** Owner answer 2026-11-03 (NEED-018, second reading): the user may load the device's own certificate. A company can then use its own CA for the web interface and the push endpoint. Browser warnings at first use are accepted (SYS-034).
- **Parent:** NEED-018
- **Acceptance criteria:** A PEM chain of at most [8] KiB and its matching key can be uploaded only through the password-protected interface or the provisioning access point; a key that does not match, or an invalid file, is rejected with a clear message; the key cannot be read back through the network, the web interface or the access point; the new certificate is served after the next connection and its fingerprint is shown; the data survives restart and firmware update; a factory reset removes it.
- **Verification method:** Test
- **Verified by:** TC-035
- **Category:** Security
- **Regulatory:** TBD
- **Priority:** Must
- **Status:** Draft

### SYS-036 Headroom for WPA2-Enterprise

- **Statement:** The hardware platform and the firmware design shall keep enough flash, RAM and certificate storage, and a Wi-Fi chip with supplicant support, so that WPA2-Enterprise (EAP-TLS and PEAP) can be added later without a hardware change.
- **Rationale:** Owner answer 2026-11-03: the design must not add hardware limits that rule out WPA2-Enterprise. Risk with ESP32-C3: the chip supports it in Espressif's own SDK (from memory), but in the Zephyr v4.5.0 source the ESP32 driver maps the EAP types to the Espressif blob (desk survey E0); build-only measurement (E12 follow-up): about +70 KB flash and +6 KB static RAM with `CONFIG_ESP32_WIFI_ENTERPRISE=y`; run-time heap use and function are not tested. Shared company networks often need it. The feature itself is not in the first release.
- **Parent:** NEED-001
- **Acceptance criteria:** The Wi-Fi chip documentation states support for WPA2-Enterprise in station mode. The release build report shows free flash and RAM of at least the size that a spike build with EAP-TLS enabled adds ([to be measured]), on top of the margin of SYS-026. The settings store has room for a client certificate and key.
- **Verification method:** Analysis
- **Verified by:** TC-036
- **Category:** Maintainability
- **Regulatory:** TBD
- **Priority:** Must
- **Status:** Draft

### SYS-037 Firmware runs in PC simulation

- **Statement:** The application firmware (everything above the hardware abstraction layer) shall build and run on a host computer in a simulator with simulated LED ring, button, network interface and persistent storage, and shall allow a test to cut power at a chosen moment.
- **Rationale:** Owner wish 2026-11-03: simulate as much as possible on the PC. It gives repeatable tests without hardware, including power-loss tests that are hard to do on a bench (SYS-019, SYS-029). Wi-Fi radio behaviour is not simulated; it is verified on hardware.
- **Parent:** NEED-011
- **Acceptance criteria:** One command builds and starts the simulation in CI; a test can press the button, send push events through the network interface, read the 16 LED values, and cut and restore power at [1000] random points; the ring output of a scripted test is compared with expected frames. The list of what the simulation does not cover (radio, RF, timing of real LED drive) is documented.
- **Verification method:** Test
- **Verified by:** TC-037
- **Category:** Testability
- **Regulatory:** TBD
- **Priority:** Must
- **Status:** Draft

### SYS-038 Wi-Fi range

- **Statement:** The device shall keep a Wi-Fi link to an access point at a distance of [10] m through one interior wall, with a packet loss of at most [5] % over 1 minute.
- **Rationale:** SYS-001 and ADR-0003 have no range figure. The antenna sits inside a ring of LEDs (ADR-0003); a figure is needed to decide between the antenna options. Working default of the owner, 2026-11-03.
- **Parent:** NEED-001
- **Acceptance criteria:** In a test room with a reference access point, the loss measured with the finished housing is at most 6 dB worse than a bare module of the same type (ADR-0003 criterion), and the packet loss stays at or below the limit at 10 m through one wall.
- **Verification method:** Test
- **Verified by:** TC-038
- **Category:** Performance
- **Regulatory:** TBD
- **Priority:** Must
- **Status:** Draft

### SYS-039 Web password rules

- **Statement:** The device shall store the web interface password only as a salted hash, shall require a password of at least [10] characters, and shall delay each further login attempt by [60] s after [5] failed attempts in a row.
- **Rationale:** SYS-016 requires a password but gives no rules. Brute force from a shared LAN is a stated threat (A3). The password is chosen during setup and is not the access point passphrase (ADR-0006).
- **Parent:** NEED-002
- **Acceptance criteria:** A password shorter than 10 characters is rejected at setup; the stored value does not contain the password; after 5 failures the next attempt within 60 s is refused even with the right password; the token and password comparison does not depend on how many characters match (timing check).
- **Verification method:** Test
- **Verified by:** TC-039
- **Category:** Security
- **Regulatory:** TBD
- **Priority:** Must
- **Status:** Draft

### SYS-040 Push request format

- **Statement:** The device shall accept a push event as an HTTPS POST with a JSON body of the form {"state": "<name>"} or {"level": <number>} or {"heartbeat": true}, shall reject any other body with HTTP 400, and shall reject a body larger than [1] KiB.
- **Rationale:** ADR-0005 item 7 chooses a neutral body so that the push path needs no mapping. The sender is under the user's control. The heartbeat supports SYS-033.
- **Parent:** NEED-005
- **Acceptance criteria:** Each valid form changes the ring or, for the heartbeat, only the liveness timer; an unknown state name, a non-numeric level, a body above the limit and a body with extra fields each get HTTP 400 and no change; the format is documented with an example script.
- **Verification method:** Test
- **Verified by:** TC-040
- **Category:** Functional
- **Regulatory:** TBD
- **Priority:** Must
- **Status:** Draft
- **Proposed amendment (plan 30, 2026-12-19; the owner approved the plan, not this text):** `src.push` is this one endpoint with its fixed body forms; each value is delivered to every `src.push` node of the enabled flows. There are no channels.

### SYS-041 Factory reset scope

- **Statement:** A factory reset shall keep only the unit passphrase, shall remove all other user data (Wi-Fi credentials, settings, web password, user certificates and keys, user CA certificates), and shall create a new device key pair and a new push token.
- **Rationale:** SYS-017, 030, 034, 035 and ADR-0006 disagreed about what survives (RV-001, finding 18). The passphrase identifies the unit (ADR-0006). A new key and token mean that an old sender cannot keep access. Working default of the owner, 2026-11-03.
- **Parent:** NEED-008
- **Acceptance criteria:** After a reset, each of the items above is checked one by one: the passphrase is unchanged; every other item is absent or new. A power cut at any point during a reset leaves the device in either the old or the new state, never a mix, and a started reset is completed at the next start.
- **Verification method:** Test
- **Verified by:** TC-041
- **Category:** Security
- **Regulatory:** TBD
- **Priority:** Must
- **Status:** Draft
- **Proposed amendment (plan 30, 2026-12-19; the owner approved the plan, not this text):** Add to the list of what a factory reset removes: user flows, credential slots and the approved host list (R17 of plan 30; verified by TC-370). The preset flows come from the image and stay.

### SYS-042 Stable device name

- **Statement:** The device shall announce a host name that contains its unit identifier through mDNS on the LAN, so that the user can reach it without knowing its IP address.
- **Rationale:** A changed IP address after a DHCP renewal breaks the sender silently (gap G13).
- **Parent:** NEED-016
- **Acceptance criteria:** A PC on the same LAN resolves the name to the current address of the device within [5] s after the device joins; after a DHCP renewal with a new address, the name resolves to the new address.
- **Verification method:** Test
- **Verified by:** TC-042
- **Category:** Usability
- **Regulatory:** TBD
- **Priority:** Should
- **Status:** Draft

### SYS-043 Secure boot and flash encryption

- **Statement:** Every unit that leaves the owner's control shall start only a bootloader signed with the secure-boot key and run only application images signed with the release key, and its flash content shall be encrypted, with the chip's one-time settings locked.
- **Rationale:** Owner request of 2026-11-03: security is important and the product may be sold. Without it, someone with the board and a programmer can read the device key, the token and the unit passphrase, and run other firmware. The 10 internal prototypes are exempt (staged plan in ADR-0007).
- **Parent:** NEED-017
- **Acceptance criteria:** On a unit prepared with the production procedure: an image signed with another key does not start; reading the flash with a programmer shows no readable secret; the download mode and the debug port cannot be used to read or write flash (checked on a sacrificial board). The record of each unit states its stage (prototype without locks, or locked).
- **Verification method:** Test
- **Verified by:** TC-043
- **Category:** Security
- **Regulatory:** CRA Annex I Part I (2)(e), (f) *(verify)*; EN 18031-1 *(verify)*
- **Priority:** Must
- **Status:** Draft

### SYS-044 Software bill of materials

- **Statement:** Every release shall include a machine-readable software bill of materials that lists all software components with name, version, licence and origin, including binary blobs.
- **Rationale:** Required for the technical file under the CRA *(verify)* and for licence checks of the Wi-Fi binary blobs (RISK-020).
- **Parent:** NEED-011
- **Acceptance criteria:** A release build produces an SPDX or CycloneDX file; the file lists every component in the build and the hash of each binary blob; a check fails the release build if a component has no licence entry.
- **Verification method:** Inspection
- **Verified by:** TC-044
- **Category:** Auditability
- **Regulatory:** CRA Annex I Part II (1) *(verify)*
- **Priority:** Must
- **Status:** Draft

### SYS-045 Vulnerability handling and support period

- **Statement:** The project shall publish a contact for vulnerability reports and shall provide security updates for [5] years after the last unit is supplied.
- **Rationale:** Owner decision of 2026-11-03: support period 5 years, as short as the rules allow. The CRA requires vulnerability handling for products placed on the market *(verify)*.
- **Parent:** NEED-017
- **Acceptance criteria:** A `security.txt` or equivalent contact is published; a written process states who receives reports, the time to a first answer ([14] days) and how a fix is released; the support end date is stated in the user information.
- **Verification method:** Inspection
- **Verified by:** TC-045
- **Category:** Security
- **Regulatory:** CRA Art. 13 and Annex I Part II *(verify)*
- **Priority:** Must
- **Status:** Draft

### SYS-046 Recovery of a locked unit

- **Statement:** A unit with secure boot and flash encryption enabled shall be recoverable over USB, with a correctly signed image only, without weakening the lock.
- **Rationale:** The locks of SYS-043 restrict the chip's download mode. A unit with a broken image must not need replacement (SYS-023, SYS-029), and recovery must not open an unsigned path.
- **Parent:** NEED-010
- **Acceptance criteria:** On a sacrificial locked board with a broken application image: a signed recovery image loads over USB and the unit works again; an unsigned or wrongly signed image is refused; the passphrase and device key are not erased by the recovery.
- **Verification method:** Test
- **Verified by:** TC-046
- **Category:** Security
- **Regulatory:** none
- **Priority:** Should
- **Status:** Draft

### SYS-047 Automatic ring orientation

- **Statement:** The device shall measure its orientation and shall start the level display (SYS-032) at the top of the ring within [2] s of a change when the ring plane is more than [30] degrees from horizontal, and at a fixed position on the ring given in the hardware design (proposed: opposite the USB-C connector) when the ring plane is within [30] degrees of horizontal, without user action.
- **Rationale:** NEED-020. An accelerometer gives the direction of gravity, so "up" is known only when the ring plane is not horizontal. A level gauge that starts at a different place in each orientation is hard to read. A fixed zero for the flat case is the only automatic rule that gravity allows.
- **Parent:** NEED-020
- **Acceptance criteria:** With the unit rotated in steps of 90 degrees (plus or minus [10] degrees) in a vertical plane, the zero of a 0 to 100 percent level lies at the top (plus or minus 1 LED). With the unit flat, the zero lies at the fixed position. A change takes effect within [2] s and does not flicker at the [30] degree limit (hysteresis of at least [5] degrees). With the sensor missing or failed, the zero is the fixed position, a fault event is logged and the status display still works (SYS-003).
- **Verification method:** Test
- **Verified by:** TC-047
- **Category:** Functional
- **Regulatory:** none
- **Priority:** Should
- **Status:** Draft

### SYS-048 One product name in live artefacts

- **Statement:** Every tracked file and path of the repository, except the historical records and the allow-listed lines named in `scripts/product_name.toml`, shall be free of the former product name `busy-light` in every spelling.
- **Rationale:** NEED-023. Two names for years confuse users and builders, and a stale name on a board, a label or a technical-file page is an audit finding. A mechanical check is the only way to know the rename is complete.
- **Parent:** NEED-023
- **Acceptance criteria:** (1) `python3 -I scripts/check_product_name.py` exits 0 with 0 findings and 0 stale allow entries. (2) Every allow entry has a written reason and the excluded paths are only the historical folders of `docs/process/README.md` section 9 and the fixtures with author paths. (3) The stored board, its project files and the firmware devicetree use the new name, and the stored board differs from the old one in names only (copper, outline, nets identical). (4) The board marking is the one of HW-024.
- **Verification method:** Test (1, 2, 3); Inspection (4)
- **Verified by:** TC-321, TC-322, TC-323, TC-324, TC-325, TC-327, TC-328, TC-329
- **Category:** Auditability
- **Regulatory:** Product and manufacturer identification in the technical file and on labels (RED, CRA) *(guidance; no compliance row and no claim until the name is cleared)*
- **Priority:** Should
- **Status:** Approved (owner, Ben Spoor, 2026-12-16, decision D98 in `docs/journal/2026-12-16-plan-25-s0b-approval.md`; recorded by the assistant)

### SYS-049 Not a safety alarm

- **Statement:** The product description and the user documentation shall state, wherever they list incident or intervention signalling as a use, that Lumnal is an indicator and not a safety-rated alarm.
- **Rationale:** RISK-060. The product text names incident and intervention use. A reader can take the light for a safety function that the project does not claim, design or verify. The statement is a claim boundary, not a feature.
- **Parent:** NEED-004
- **Acceptance criteria:** `README.md` and `docs/requirements/needs.md` each contain the sentence "Lumnal is an indicator. It is not a safety-rated alarm" in every section that lists incident or intervention use, and the same list carries the words "future directions" and "not built" (test `scripts/tests/test_concept_wording.py`). The user documentation carries the sentence in the introduction when a procedure for such use is written.
- **Verification method:** Test; Inspection (user documentation)
- **Verified by:** TC-326
- **Category:** Safety
- **Regulatory:** none (a statement about the absence of a safety function; no standard is claimed)
- **Priority:** Must
- **Status:** Approved (owner, Ben Spoor, 2026-12-16, decision D98 in `docs/journal/2026-12-16-plan-25-s0b-approval.md`; recorded by the assistant)

### SYS-054 Documentation for makers and contributors

- **Statement:** The project shall publish documentation for makers and contributors that is divided into tutorials, how-to guides, reference and explanation, and that explains the USB power input and the LED data drive with interactive simulations.
- **Rationale:** Owner request of 2026-12-17. A source-available design is of little use if it cannot be understood. More circuits are added by a later amendment.
- **Parent:** NEED-012, NEED-011
- **Acceptance criteria:** TC-340 to TC-349 pass. Each circuit page states that the simulation is not verification evidence.
- **Verification method:** Test, Demonstration
- **Verified by:** TC-340, TC-341, TC-342, TC-343, TC-344, TC-345, TC-346, TC-347, TC-348, TC-349
- **Category:** Functional
- **Regulatory:** none
- **Priority:** Should
- **Status:** Approved (owner, Ben Spoor, 2026-12-17, `docs/journal/2026-12-17-plan-28-approval.md`; recorded by the assistant)
- **Approved amendment (owner, Ben Spoor, 2026-12-17, `docs/journal/2026-12-17-plan-28-approval.md`; recorded by the assistant):** the documentation shall also state, for every component of the board, its purpose and how it works. Simulations of the other circuits follow later.

### SYS-055 Teams status on the ring

- **Statement:** The device shall show the state that matches the user's Microsoft Teams availability, which it fetches from Microsoft Graph or receives through the push input (SYS-040), without a program on the user's computer and without a Lumnal cloud service.
- **Rationale:** Owner request of 2026-12-17. A busy light is a first release use case. Owner decision of 2026-12-17: the device fetches a status or has it pushed; it does not depend on a PC program.
- **Parent:** NEED-004, NEED-006
- **Acceptance criteria:** A pushed state is handled as in SYS-040 and SYS-033, with no sign-in and no Internet access. For fetching: with a work or school account, the user signs in once with a code that the web interface shows (OAuth 2.0 device authorization grant). A change of availability changes the ring within [60] s. The mapping from each availability value to a state uses the table of SYS-008. The device asks for no permission to the account other than reading presence and keeping the sign-in. The sign-in token is never shown or exported through a network or user interface, and a factory reset removes it (SYS-041). When the sign-in ends or is refused, the device shows the indication of SYS-010.
- **Verification method:** Test, Demonstration
- **Verified by:** TC-350
- **Category:** Functional
- **Regulatory:** TBD (the device stores an account token and processes personal data; CRA and RED cybersecurity to be checked)
- **Priority:** Should
- **Status:** Draft
- **Open points:** Microsoft's own change notifications need a public address, so a push needs a sender that can reach the device; the project does not provide one. Fetching needs Internet access, so it conflicts with assumption A3 (LAN only, no cloud service). It needs certificate time (SYS-031) and public CA certificates (SYS-030). Who registers the application is open. An organisation can block the sign-in method. RAM for a second TLS client is not measured. An ADR is needed before any code.

### SYS-056 Flow engine

- **Statement:** The device shall run flows built from a closed set of node types (sources, logic, light effects), shall start, replace, hold and end each light effect by the six lifetime rules of plan 30 section 4.3, and shall show at each LED the opaque effect with the highest priority.
- **Rationale:** NEED-024: one mechanism replaces fixed per-source tables and lets a user combine sources and effects. A closed set keeps time and memory bounded (SYS-005).
- **Parent:** NEED-024, NEED-004, NEED-007
- **Acceptance criteria:** Each node type of the annex `docs/schema/lumnal-flow-1-nodes.md` gives the documented output for normal, edge and invalid inputs. An effect that receives an equal value does not restart. An effect with the colour `none` shows nothing. When the highest-priority effect ends, the next lower one shows. Two enabled flows write to one composed frame; priority and start time decide. Every node runs at most once per event.
- **Verification method:** Test
- **Verified by:** TC-351
- **Category:** Functional
- **Regulatory:** none
- **Priority:** Must
- **Status:** Approved (owner, Ben Spoor, 2026-12-19, chat answer "Approve the drafted requirements and ADR-0040"; recorded by the assistant, `docs/journal/2026-12-19-plan-30-requirements-adr-approval.md`)

### SYS-057 Flash limit of light effects

- **Statement:** The device shall not output a frame sequence in which any region of the ring (`arc_a`, `arc_b`, `centre`, whole ring) has more than [3] flashes in any one second, where a flash is two consecutive opposite changes of at least [10] percentage points of luminance or [5] percentage points of saturated-red level, whatever the flows are.
- **Rationale:** NEED-025: flashing light can trigger seizures in photosensitive people. The check sits on the final composed frame so that no effect combination, event rate or zone overlap bypasses it. Basis: guidance "no more than three flashes in any one second" from memory *(verify)*; the owner adopted it as working design basis on 2026-12-19; the analysis is open (`flow-flash-safety-basis.md`).
- **Parent:** NEED-025, SYS-001, SYS-018
- **Acceptance criteria:** With flows that blink at 10 Hz, toggle two solid effects at event rate, rotate or scroll a gradient, overlap zones, or alternate red and green, the output has at most [3] flashes per second in every region. A steady frame and the device indications pass unchanged. The numbers [3], [10] and [5] are confirmed or changed by the analysis before the requirement is Approved.
- **Verification method:** Test, Analysis
- **Verified by:** TC-354
- **Category:** Safety
- **Regulatory:** GPSR (EU) 2023/988 risk assessment; flash guidance *(verify)*; compliance matrix section of plan 30 (F34)
- **Priority:** Must
- **Status:** Approved (owner, Ben Spoor, 2026-12-19, chat answer "Approve the drafted requirements and ADR-0040"; recorded by the assistant, `docs/journal/2026-12-19-plan-30-requirements-adr-approval.md`)

### SYS-058 Precedence of device indications over flows

- **Statement:** The device shall show, in this order of precedence, device off, a device pattern of SYS-018, the flow fault indication, the source error indication, the stale indication, the flow output and the idle pattern, and shall pass every frame through the current limiter of SW-011.
- **Rationale:** No flow may hide a device state or a failed or stale source (SYS-010 and SYS-033 are Safety requirements, owner decision Q-H of 2026-12-19). Only `frame_mux` reaches the limiter.
- **Parent:** NEED-025, SYS-010, SYS-017, SYS-018, SW-011
- **Acceptance criteria:** With a flow that fills the ring at priority 7, each higher indication still shows when active. A flow without error handling still shows the source error indication after [3] successive failed polls and the stale indication after [5] min without a valid push on a push-only configuration. The reference frame is set for flow frames and cleared for device indications. `scripts/check_led_choke_point.py` fails when a file other than `frame_mux.c` (and the files of `led_out`) names `led_out_submit`.
- **Verification method:** Test
- **Verified by:** TC-355
- **Category:** Safety
- **Regulatory:** none
- **Priority:** Must
- **Status:** Approved (owner, Ben Spoor, 2026-12-19, chat answer "Approve the drafted requirements and ADR-0040"; recorded by the assistant, `docs/journal/2026-12-19-plan-30-requirements-adr-approval.md`)

### SYS-059 Export of a flow

- **Statement:** The device shall export a flow as one text file in the canonical form of `lumnal.flow/1`, without credentials, device identity or Wi-Fi data, so that two exports of one flow are byte-identical.
- **Rationale:** NEED-024: sharing. Secrets must not leave the device (SYS-041). A canonical form makes flows comparable and diffable.
- **Parent:** NEED-024, SYS-041
- **Acceptance criteria:** Export, import and export again give identical bytes. An imported non-canonical foreign file exports in canonical order. The output contains no credential slot secret, no device name, no Wi-Fi name. The page warns that URLs and host names are included.
- **Verification method:** Test
- **Verified by:** TC-356
- **Category:** Security
- **Regulatory:** CRA Annex I Part I (2)(e), (f) *(verify)*; GDPR for `author` text *(verify)*
- **Priority:** Must
- **Status:** Approved (owner, Ben Spoor, 2026-12-19, chat answer "Approve the drafted requirements and ADR-0040"; recorded by the assistant, `docs/journal/2026-12-19-plan-30-requirements-adr-approval.md`)

### SYS-060 Import of a flow

- **Statement:** The device shall store an imported flow disabled, shall show before enabling a summary generated from the stored flow that lists every host, credential slot, zone and priority it uses, and shall enable it only after the user confirms.
- **Rationale:** A shared flow is untrusted input that makes the device contact hosts and drive the light. No silent enable.
- **Parent:** NEED-024, SYS-005, SYS-016
- **Acceptance criteria:** An import never enables a flow. The summary is complete against a model written from the flow in the test and cannot be hidden by a long name (names are at most [32] characters). The hosts of an enabled flow are added to the host list.
- **Verification method:** Test
- **Verified by:** TC-357
- **Category:** Security
- **Regulatory:** CRA Annex I Part I (2)(h)-(j) *(verify)*
- **Priority:** Must
- **Status:** Approved (owner, Ben Spoor, 2026-12-19, chat answer "Approve the drafted requirements and ADR-0040"; recorded by the assistant, `docs/journal/2026-12-19-plan-30-requirements-adr-approval.md`)

### SYS-061 Predefined flows

- **Statement:** The device shall ship predefined flows that give the behaviour of SYS-002, SYS-007, SYS-008, SYS-011 and SYS-032 with the default appearance of annex section 11a of plan 30.
- **Rationale:** NEED-024 asks for predefined flows; this makes them the first implementation of the status behaviour (no fixed mapper exists).
- **Parent:** NEED-024, NEED-004, NEED-006
- **Acceptance criteria:** For each preset the frame sequence for the trigger sequences of its golden table equals the table; no difference is allowed; the first frame after start shows the state `unknown`. The default appearance (owner-approved proposal, Q-L) is: unknown white 20 %, building blue rotate, success green, unstable yellow, failure red blink at 1 Hz, aborted purple.
- **Verification method:** Test
- **Verified by:** TC-359
- **Category:** Functional
- **Regulatory:** none
- **Priority:** Must
- **Status:** Approved (owner, Ben Spoor, 2026-12-19, chat answer "Approve the drafted requirements and ADR-0040"; recorded by the assistant, `docs/journal/2026-12-19-plan-30-requirements-adr-approval.md`)

### SYS-062 Flow fault indication and recovery

- **Statement:** The device shall show the flow fault indication at the first fault of a flow, shall disable only the faulty flow, shall keep the web interface and the watchdog running, and shall not enable a flow again at start if it faulted within [10] s of the previous start.
- **Rationale:** A bad flow must not turn the device into a stale green or a brick (SYS-027, SYS-010).
- **Parent:** NEED-025, SYS-027, SYS-018
- **Acceptance criteria:** A flow that exceeds the time budget, overflows the event queue or has an internal error shows the fault indication at once and never a stale success state. The other flows keep working. After [3] consecutive faulty starts the flow stays disabled until the user enables it or restores the presets.
- **Verification method:** Test
- **Verified by:** TC-360
- **Category:** Reliability
- **Regulatory:** none
- **Priority:** Must
- **Status:** Approved (owner, Ben Spoor, 2026-12-19, chat answer "Approve the drafted requirements and ADR-0040"; recorded by the assistant, `docs/journal/2026-12-19-plan-30-requirements-adr-approval.md`)

### SYS-063 User documentation of flows

- **Statement:** The user documentation shall describe every node, the three example flows, the import warning and the flashing-light warning, in the style of `docs/standards/writing.md`.
- **Rationale:** CLAUDE.md rule 8: user documentation is part of the product.
- **Parent:** NEED-024, NEED-016
- **Acceptance criteria:** `python3 -I scripts/check_docs_style.py` reports no finding; a person builds the three example flows from the text alone without a step that fails (usability finding list kept); the glossary has an entry for flow, node, wire, zone, effect and credential slot.
- **Verification method:** Inspection, Demonstration
- **Verified by:** TC-363
- **Category:** Usability
- **Regulatory:** CRA Annex II user information *(verify)*
- **Priority:** Must
- **Status:** Approved (owner, Ben Spoor, 2026-12-19, chat answer "Approve the drafted requirements and ADR-0040"; recorded by the assistant, `docs/journal/2026-12-19-plan-30-requirements-adr-approval.md`)

### SYS-064 Electromagnetic compatibility

- **Statement:** The device, with a USB-C supply and a cable, shall stay below the class B emission limits and the limits of EN 300 328 for unwanted emissions, and shall keep its function under the immunity tests of the EMC standards selected in `docs/regulatory/technical-file/04-standards-and-testing/standards-list.md`.
- **Rationale:** RED Art. 3(1)(b). Open since 2026-11-03 as finding F2 of the compliance matrix. Class B because use at home is intended. The LED data line, the LED current steps, the radio module and the cable are the expected sources; the connector and the button are the entry points for electrostatic discharge.
- **Parent:** NEED-011
- **Acceptance criteria:** (1) A pre-scan of the product in its housing shows at least [6] dB margin to both sets of limits, with the light on, in transmit and in receive mode; the receive limit of EN 300 328 is -57 dBm from 30 MHz to 1 GHz. (2) An accredited report for the released revision shows a pass. (3) During and after each immunity test the current cap does not rise, the device does not show a false success state for longer than [1] s, and it recovers without the user or as the standard permits. (4) The report names the supply, the cable and the cap in force.
- **Verification method:** Test
- **Verified by:** TC-371
- **Category:** Regulatory
- **Regulatory:** RED 2014/53/EU Art. 3(1)(b); EN 301 489-17, EN 301 489-1, EN 55032, EN 55035
- **Priority:** Must
- **Status:** Approved (owner, Ben Spoor, 2026-12-24, chat answer "Approve all three drafts, 5% ok, button fully dark"; recorded by the assistant, `docs/journal/2026-12-24-approval-of-emc-radio-and-light-limits.md` D18)

### SYS-065 Safety with any single fault

- **Statement:** The device shall not cause ignition, melting of the housing or access to a hazardous energy source in normal use, in abnormal use and with any single fault, including a firmware that asks for the highest load, when it is supplied from a USB-C source.
- **Rationale:** RED Art. 3(1)(a) applies the safety objectives of the LVD with no voltage limit. The current cap is firmware (ADR-0030), and a safeguard in software needs its own assessment, so the device must be safe at the hardware limit of HW-020. Hazards H-02, H-03, H-12 and H-15 of the product safety risk assessment.
- **Parent:** NEED-011
- **Acceptance criteria:** (1) A table lists each circuit with its electrical and power class in normal and single-fault conditions, with the edition of the standard. (2) Tests on [3] samples: each power semiconductor and each capacitor on the input and the 5 V rail shorted, the load switch shorted, the firmware cap removed, the unit covered, water bridging the input; no flame, no molten metal, no opening of the housing. (3) The result for a lasting over-voltage of the source is recorded and meets the decision on input protection.
- **Verification method:** Test, Analysis
- **Verified by:** TC-372
- **Category:** Safety
- **Regulatory:** RED 2014/53/EU Art. 3(1)(a), LVD 2014/35/EU Annex I; EN IEC 62368-1 *(verify clauses)*
- **Priority:** Must
- **Status:** Draft (proposed by the assistant on 2026-12-24; the owner has not approved it)

### SYS-066 Temperature of surfaces that a person can touch

- **Statement:** No surface that a person can touch, including the button and the plug, shall exceed [60] degC in normal use at the highest rated ambient temperature of [35] degC and the highest cap that is unlocked.
- **Rationale:** Burn hazard H-04. A hand calculation gives a mean surface of 50 to 58 degC at the default cap, 61 to 74 degC at the interim cap and 76 to 97 degC at the top cap, so a cap above the default may not be possible in a closed housing. MECH-005 protects the material, not the person. The limit is a working value: the standard gives it by material and touch time.
- **Parent:** NEED-011, SYS-020
- **Acceptance criteria:** In the closed housing at the rated ambient temperature, after thermal equilibrium, horizontal and vertical, each accessible point is at or below the limit for each unlocked cap. The value at the hardware limit of HW-020 is recorded against the limit for abnormal conditions.
- **Verification method:** Test
- **Verified by:** TC-373
- **Category:** Safety
- **Regulatory:** RED 2014/53/EU Art. 3(1)(a); EN IEC 62368-1 *(verify limit)*
- **Priority:** Must
- **Status:** Draft (proposed by the assistant on 2026-12-24; the owner has not approved it)

### SYS-067 Exposure of persons to radio waves

- **Statement:** The exposure of a person to the radio waves of the device shall stay within the general-public limits of Recommendation 1999/519/EC at any distance, including contact with the housing.
- **Rationale:** RED Art. 3(1)(a) covers health. The user touches the button, so a minimum distance is not realistic. First estimate: 40 mW conducted power, 20 mW average at 50 % transmit duty, which is the low-power exclusion *(verify)*.
- **Parent:** NEED-011
- **Acceptance criteria:** An assessment for the released firmware names the method, the highest conducted power, the antenna gain and the measured transmit duty over [6] minutes in the busiest normal use and in access-point mode, and shows the limits are met at 0 mm. If a distance is needed, the owner decides and the manual states it.
- **Verification method:** Analysis, Test
- **Verified by:** TC-374
- **Category:** Safety
- **Regulatory:** RED 2014/53/EU Art. 3(1)(a); EN 50663 and EN 62479, or EN IEC 62311
- **Priority:** Must
- **Status:** Draft (proposed by the assistant on 2026-12-24; the owner has not approved it)

### SYS-068 Radio parameters for the EU

- **Statement:** The device shall transmit only in 2 400 MHz to 2 483.5 MHz on Wi-Fi channels 1 to 13, with at most 20 dBm EIRP including the antenna gain, with Bluetooth switched off, and shall give no user or network a way to exceed these limits.
- **Rationale:** RED Art. 3(2). The module datasheet gives up to 20.5 dBm conducted power, and the module certificate gives 3.96 dBi antenna gain, together about 24.5 dBm EIRP. The product firmware must therefore limit the power. The certificate of the module gives a conducted power of 14.26 dBm for 802.11b and 16.03 dBm for 802.11g and n, and the radio library has steps of 14, 15 and 16.5 dBm. So 14 dBm is the highest step inside the certificate for each mode. The library follows the country information of the access point by default. A default of Zephyr or of the vendor binary can change with an update.
- **Parent:** NEED-011, NEED-001
- **Acceptance criteria:** (1) A release build has a fixed EU region, the library policy "manual", 20 MHz channels and one power setting of [14] dBm; a test fails the build if they differ from the reviewed values. (2) A country element from an access point, a setting or a flow cannot widen the limits. (3) Bluetooth does not transmit. (4) A radiated test of the product shows at most 20 dBm EIRP and a pass of the applicable clauses of EN 300 328. (5) The check is repeated for each change of the radio library.
- **Verification method:** Test, Inspection
- **Verified by:** TC-375
- **Category:** Regulatory
- **Regulatory:** RED 2014/53/EU Art. 3(2), 10(2); EN 300 328 V2.2.2
- **Priority:** Must
- **Status:** Approved (owner, Ben Spoor, 2026-12-24, chat answer "Approve all three drafts, 5% ok, button fully dark"; recorded by the assistant, `docs/journal/2026-12-24-approval-of-emc-radio-and-light-limits.md` D18)

### SYS-069 Marking of the product

- **Statement:** Each unit that is placed on the market shall carry the items of section 1 of `docs/regulatory/technical-file/06-user-information-and-labelling/labelling-and-user-information.md`, and its packaging the items of section 2.
- **Rationale:** RED Art. 10(6), 10(7), 19, 20; WEEE Art. 14(4); CRA Art. 13(15), 13(16). The label area of MECH-006 is small.
- **Parent:** NEED-011
- **Acceptance criteria:** A first-article unit and its packaging are inspected against each item: present, correct, legible and not removed by [15] s of rubbing with water and then with [petroleum spirit] *(verify the durability test)*. A fallback to the packaging has a written reason.
- **Verification method:** Inspection
- **Verified by:** TC-376
- **Category:** Regulatory
- **Regulatory:** RED Art. 10, 19, 20; WEEE Art. 14; CRA Art. 13; PPWR Art. 15
- **Priority:** Must
- **Status:** Draft (proposed by the assistant on 2026-12-24; the owner has not approved it)

### SYS-070 User information for safety, radio and security

- **Statement:** The information supplied with each unit shall contain the items of section 3 of `docs/regulatory/technical-file/06-user-information-and-labelling/labelling-and-user-information.md` in the language that the member state of sale requires.
- **Rationale:** RED Art. 10(8) and 10(9), CRA Annex II, WEEE Art. 14(2). Several risk controls need information for the user (safety assessment section 8).
- **Parent:** NEED-011, NEED-016
- **Acceptance criteria:** Inspection of the printed and online information against each item; each number comes from a verified requirement or a report; the text limits the USB-C cable to [3] m; `python3 -I scripts/check_docs_style.py` gives no finding.
- **Verification method:** Inspection
- **Verified by:** TC-377
- **Category:** Regulatory
- **Regulatory:** RED Art. 10(8), 10(9); CRA Annex II; WEEE Art. 14(2)
- **Priority:** Must
- **Status:** Draft (proposed by the assistant on 2026-12-24; the owner has not approved it)

### SYS-071 Power use with the light off

- **Statement:** With the ring off (one weak LED can stay on, SYS-082) and the network connected, the device with its supply shall take at most [2.00] W from the mains.
- **Rationale:** Regulation (EU) 2023/826, networked standby of equipment without high network availability. The scope is not settled; designing to the limit avoids a late change. The 0.50 W limit of the regulation applies when the wireless connection is switched off by the user. The unit relies on one wireless connection, so it needs no such switch (Annex III, read). Whether showing a status is the main function, so that an active ring is not standby, is part of the open question.
- **Parent:** NEED-011
- **Acceptance criteria:** Measured at the mains side of a named USB-C charger over [30] min in the state ring off, network connected, and also while the network is lost and the unit searches for it. The mode, the time to reach it (SYS-082) and the values are in the user information.
- **Verification method:** Test
- **Verified by:** TC-378
- **Category:** Regulatory
- **Regulatory:** Regulation (EU) 2023/826 Annex II point 2, Annex III
- **Priority:** Must
- **Status:** Draft (proposed by the assistant on 2026-12-24; the owner has not approved it)

### SYS-072 Automatic security updates

- **Statement:** The device shall look for signed security updates, shall install them without an action of the user as the default setting, shall tell the user before it does so, and shall let the user postpone the installation or turn the function off.
- **Rationale:** CRA Annex I Part I (2)(c) asks for this where applicable. SYS-029 gives only an update that the user starts. The owner may instead record why automatic updates are not applicable to this product. A download place that the project runs does not exist, and the check must not send personal data.
- **Parent:** NEED-011, SYS-029
- **Acceptance criteria:** (1) A new unit has the function on. (2) A published signed test update installs within [7] days at a time that the user can set. (3) Postpone and off work and stay after a restart. (4) An unsigned, wrong or older image is refused. (5) The request contains no more than type and version.
- **Verification method:** Test
- **Verified by:** TC-379
- **Category:** Security
- **Regulatory:** CRA (EU) 2024/2847 Annex I Part I (2)(c), Part II (7), (8)
- **Priority:** Must
- **Status:** Draft (proposed by the assistant on 2026-12-24; the owner has not approved it)

### SYS-073 Security event log

- **Statement:** The device shall record security events (failed and successful sign-in, change of a password, credential or certificate, update result, refused image, integrity error, factory reset), shall show them to the signed-in user, and shall let the user turn the record off.
- **Rationale:** CRA Annex I Part I (2)(d), (f) and (l): report possible unauthorised access and corruption, record relevant internal activity, with an opt-out. SW-016 covers flows only. The record must hold no secret and as little personal data as possible.
- **Parent:** NEED-011, SYS-016
- **Acceptance criteria:** (1) Each listed event gives one record with time (or uptime) and type. (2) The last [100] records survive a restart. (3) No record holds a password, token or key. (4) The web interface shows a notice after [5] failed sign-ins. (5) Off stops the record after a confirmation. (6) A factory reset removes the log.
- **Verification method:** Test
- **Verified by:** TC-380
- **Category:** Security
- **Regulatory:** CRA (EU) 2024/2847 Annex I Part I (2)(d), (f), (l); EN 18031-2 *(verify)*
- **Priority:** Must
- **Status:** Draft (proposed by the assistant on 2026-12-24; the owner has not approved it)

### SYS-074 Test modes for conformity tests

- **Statement:** The firmware shall provide, only in a separately signed test build, the modes B to F of `docs/regulatory/technical-file/04-standards-and-testing/conformity-test-plan.md`.
- **Rationale:** Laboratories need fixed channels, continuous transmission, the worst-case light load and the load without the cap. These modes break limits of SYS-068 and SW-011, so they must not exist in a release image.
- **Parent:** SYS-023
- **Acceptance criteria:** Each mode can be selected over USB and reports itself; a check of the release image shows that the mode code is absent; a locked unit of SYS-043 refuses the test build.
- **Verification method:** Test, Inspection
- **Verified by:** TC-381
- **Category:** Testability
- **Regulatory:** RED 2014/53/EU Annex V (h) (supports the test reports)
- **Priority:** Must
- **Status:** Draft (proposed by the assistant on 2026-12-24; the owner has not approved it)

### SYS-075 Optical radiation

- **Statement:** The light of the device shall be in the exempt group of EN 62471 at a distance of 200 mm at the highest cap that is unlocked.
- **Rationale:** Hazard H-06. The estimate for bare LEDs is 41 to 83 W/(m2 sr) blue-light radiance against a limit of 100 *(verify)*. The user looks at the ring for long times from a short distance.
- **Parent:** NEED-011, SYS-001
- **Acceptance criteria:** An assessment by measurement of the product with its diffuser at full white, full blue and the highest cap gives the risk group. The same measurement gives the luminous flux and the chromaticity for the scope question of Regulation (EU) 2019/2020. A higher risk group needs an owner decision and a warning.
- **Verification method:** Test, Analysis
- **Verified by:** TC-385
- **Category:** Safety
- **Regulatory:** RED 2014/53/EU Art. 3(1)(a); EN 62471
- **Priority:** Must
- **Status:** Draft (proposed by the assistant on 2026-12-24; the owner has not approved it)

### SYS-076 List of permitted cryptography

- **Statement:** The device shall use only the cryptographic algorithms, key lengths and protocol versions of one list in the technical file, with TLS 1.2 as the lowest version, and shall take every secret that it creates from the hardware random generator after the generator is ready.
- **Rationale:** Threats C-06 and C-24 of the cybersecurity risk assessment. Today the choices are spread over ADR-0006, ADR-0007 and ADR-0008, and no list can be checked against the state of the art.
- **Parent:** SYS-013, SYS-034
- **Acceptance criteria:** The list names each algorithm, its use, its key length and its source. A scan of the TLS server and a capture of each outgoing connection show no other algorithm. The build configuration enables no algorithm outside the list. A test shows that no secret is created before the generator is ready.
- **Verification method:** Test, Inspection
- **Verified by:** TC-386
- **Category:** Security
- **Regulatory:** CRA (EU) 2024/2847 Annex I Part I (2)(e), (f); prEN 40000-1-4 CRY-1, CCK-2 *(verify)*
- **Priority:** Must
- **Status:** Approved (owner, Ben Spoor, 2026-12-24, chat answer "I agree with all your proposals, record the decisions"; recorded by the assistant, `docs/journal/2026-12-24-cybersecurity-owner-decisions.md`)

### SYS-077 No release with a known exploitable vulnerability

- **Statement:** A release shall be blocked when a component of its bill of materials has a known exploitable vulnerability without a recorded assessment that shows why it cannot be exploited in the device.
- **Rationale:** Threat C-08. CRA Annex I Part I (2)(a) asks for this at the time of supply. SYS-044 gives the list, but nothing compares it with the public databases.
- **Parent:** SYS-044, SYS-045
- **Acceptance criteria:** The release build compares the bill of materials with the public databases on the day of the release and stores the result. A test release with a component that has a known vulnerability fails. An exception names the vulnerability, the reason, the person and the date.
- **Verification method:** Test, Inspection
- **Verified by:** TC-387
- **Category:** Security
- **Regulatory:** CRA (EU) 2024/2847 Annex I Part I (2)(a); prEN 40000-1-4 GEC-1 *(verify)*
- **Priority:** Must
- **Status:** Approved (owner, Ben Spoor, 2026-12-24, chat answer "I agree with all your proposals, record the decisions"; recorded by the assistant, `docs/journal/2026-12-24-cybersecurity-owner-decisions.md`)

### SYS-078 Security of the link to the home network

- **Statement:** The device shall join a Wi-Fi network only with WPA2 or a later method, and shall not change to a weaker method for a network that it already knows.
- **Rationale:** Threats C-05 and C-22. The requirements protect the set-up network (SYS-013), but they do not state a lowest level for the network that the device joins.
- **Parent:** NEED-001, SYS-013
- **Acceptance criteria:** The device refuses an open network and a network with WEP or WPA, with a clear message. An access point with the name of the known network and a weaker method is not joined. Networks with WPA2 and with mixed WPA2 and WPA3 work.
- **Verification method:** Test
- **Verified by:** TC-388
- **Category:** Security
- **Regulatory:** CRA (EU) 2024/2847 Annex I Part I (2)(b), (e); RED 2014/53/EU Art. 3(3)(d)
- **Priority:** Must
- **Status:** Approved (owner, Ben Spoor, 2026-12-24, chat answer "I agree with all your proposals, record the decisions"; recorded by the assistant, `docs/journal/2026-12-24-cybersecurity-owner-decisions.md`)

### SYS-079 No credential over plain HTTP

- **Statement:** The device shall not send a password, token or other credential to a source over plain HTTP, and shall refuse to store a credential for an address that uses plain HTTP.
- **Rationale:** Threat C-16 and RISK-015. The Jenkins token would cross the network in clear text. A warning alone leaves the choice to a user who cannot judge it.
- **Parent:** SYS-007, SYS-004
- **Acceptance criteria:** (1) The interface refuses a credential for an `http` address, with a message that names HTTPS as the solution. (2) An imported flow and a stored setting that join a credential with an `http` address do not run. (3) A capture shows no `Authorization` header and no credential in the address on a connection without TLS. (4) A Jenkins server with a certificate of a private authority works after the user adds that authority (SYS-030). (5) A source on plain HTTP without a credential works, with a warning that others can read and change the state.
- **Verification method:** Test
- **Verified by:** TC-392
- **Category:** Security
- **Regulatory:** CRA (EU) 2024/2847 Annex I Part I (2)(e); RED 2014/53/EU Art. 3(3)(d); prEN 40000-1-4 SCM-3 *(verify)*
- **Priority:** Must
- **Status:** Approved (owner, Ben Spoor, 2026-12-24, chat answer "I agree with all four, record the decisions"; recorded by the assistant, `docs/journal/2026-12-24-cybersecurity-owner-decisions.md` D6)

### SYS-080 Refusal of older firmware

- **Statement:** A unit that is placed on the market shall refuse a signed firmware image whose security counter is lower than that of the installed image.
- **Rationale:** Threat C-04 and RISK-014. An old signed image can hold a known vulnerability. The counter is separate from the version, so that a user can go back to an older version that has no known vulnerability. ADR-0041 compares the methods.
- **Parent:** SYS-029
- **Acceptance criteria:** (1) An image with a lower counter and a valid signature is refused at upload with a clear message, and the bootloader refuses it also when it is written directly to the second slot. (2) An image with an equal or higher counter installs. (3) An image without a counter is refused. (4) A new image that does not confirm itself is still replaced by the previous one (SYS-029), also when the counter of the new image is higher. (5) The release build fails when an image has no counter, or a lower one than the last release.
- **Verification method:** Test
- **Verified by:** TC-393
- **Category:** Security
- **Regulatory:** CRA (EU) 2024/2847 Annex I Part I (2)(a), (c), (f); prEN 40000-1-4 SUM-2 *(verify)*
- **Priority:** Must
- **Status:** Approved (owner, Ben Spoor, 2026-12-24, chat answer "I agree with all four, record the decisions"; recorded by the assistant, `docs/journal/2026-12-24-cybersecurity-owner-decisions.md` D7)

### SYS-081 No history of presence and no hidden receiver of data

- **Statement:** The device shall not store or send a history of presence states, shall not contain a person's name in a default name, and shall send data only to receivers that the user has set or that the user information names.
- **Rationale:** RED Art. 3(3)(e), CRA Annex I Part I (2)(g). One presence value is harmless, but a record shows when a person works and leaves. The inventory `docs/regulatory/technical-file/05-cybersecurity/personal-data.md` found that no requirement excludes such a record.
- **Parent:** NEED-011, SYS-055
- **Acceptance criteria:** (1) After a day of changing states, the storage and the exported logs hold no list of presence values with times. The present value and the time of its last change are permitted. (2) The default device name comes from the unit identifier only. (3) A capture of the traffic of a new unit shows only the receivers that the user information names. (4) No telemetry exists.
- **Verification method:** Test, Inspection
- **Verified by:** TC-397
- **Category:** Security
- **Regulatory:** RED 2014/53/EU Art. 3(3)(e); CRA (EU) 2024/2847 Annex I Part I (2)(g); GDPR Art. 5, 25 *(verify)*
- **Priority:** Must
- **Status:** Approved (owner, Ben Spoor, 2026-12-24, chat answer "Approve new reqs, 2 yes, your recommendations ok"; recorded by the assistant, `docs/journal/2026-12-24-approval-of-the-new-requirements.md` D14)

### SYS-082 Ring off after a time without a change

- **Statement:** The device shall turn the ring off, except one weak LED in the colour of the state, when nothing that it shows has changed for a time that the user can set, with this function on and set to [20] min at delivery and after a factory reset.
- **Rationale:** Owner direction D10 of 2026-12-24. Regulation (EU) 2023/826 Annex III, if it applies, asks for this function, limits the default to 20 min, and lets the user switch it off after a warning. A dark ring can be read as "nothing is wrong" (hazard H-13), so each change must light the ring again, and one LED stays on as a reminder (owner decision D13).
- **Parent:** NEED-011, NEED-001
- **Acceptance criteria:** (1) The user can set [1] min to [24] h, or "never", in the web interface. (2) At each choice of more than [20] min or "never", the interface warns that the unit uses more energy. The set-up procedure does not offer this choice. (3) A new state, a new device pattern, a fault, a source error or a stale indication lights the ring within [1] s and starts the time again. A repeated equal state does not, and a moving effect alone does not. (4) A short press of the button lights the ring again and shows the present state. (5) The web interface shows the present state also when the ring is off, and it says that the ring is off by the timer. (6) After a factory reset the function is on with [20] min. (7) The LED that stays on is steady, has at most [5] % of full brightness and follows each change of state. (8) Criteria 3 and 7 apply when the timer turned the ring off. When the button turned it off, SYS-017 applies: every LED is dark until the next press.
- **Verification method:** Test
- **Verified by:** TC-398
- **Category:** Functional
- **Regulatory:** (EU) 2023/826 Annex III, power management for networked equipment (scope open, issue #57)
- **Priority:** Must
- **Status:** Approved (owner, Ben Spoor, 2026-12-24, chat answer "Approve new reqs, 2 yes, your recommendations ok"; recorded by the assistant, `docs/journal/2026-12-24-approval-of-the-new-requirements.md` D12, D13; `docs/journal/2026-12-24-approval-of-emc-radio-and-light-limits.md` D19, D20)

### SYS-083 Flash rate set by the user

- **Statement:** The device shall let the user set the rate of its flashing state indications from [0.25] to [2] flashes in one second, with a default of [1], and shall offer the choice "no flashing", which replaces each flash by a slow fade.
- **Rationale:** Owner direction D11 of 2026-12-24. Some persons are disturbed by flashing, and "no flashing" removes the risk of hazard H-07 for a person who knows of their sensitivity. The highest rate stays below the limit of SYS-057, because a change of state or a second effect can add a flash in the same second. The limit itself is not a setting (SW-026).
- **Parent:** NEED-025, SYS-002, SYS-057
- **Acceptance criteria:** (1) The rate of a flashing state is within 10 % of the setting. (2) The interface and the network input refuse a value outside the range. (3) At the highest rate, with changes of state at the same time, SYS-057 holds and its limiter does not act on a single steady flashing state. (4) With "no flashing", no state, device pattern or flow gives a flash in the sense of SYS-057, a fade takes at least [2] s, and the patterns of SYS-018 stay different from each other. (5) A flow can use its own times, but "no flashing" also covers flows.
- **Verification method:** Test
- **Verified by:** TC-399
- **Category:** Functional
- **Regulatory:** GPSR (EU) 2023/988 *(verify)*; flash guidance as for SYS-057 *(verify)*
- **Priority:** Must
- **Status:** Approved (owner, Ben Spoor, 2026-12-24, chat answer "Approve new reqs, 2 yes, your recommendations ok"; recorded by the assistant, `docs/journal/2026-12-24-approval-of-the-new-requirements.md` D12)

### SYS-084 Luminous flux of units for sale

- **Statement:** A unit that is supplied to another person shall give a luminous flux of less than [60] lm at each cap that its firmware can use.
- **Rationale:** Owner decision D17 of 2026-12-24. A light source in the sense of Regulation (EU) 2019/2020 starts at 60 lm, so a unit below this value is outside its scope. Less light also gives a cooler surface (H-04) and less glare (H-06). A status light does not need to light a room.
- **Parent:** NEED-011, SYS-001
- **Acceptance criteria:** (1) The flux of a unit in its housing, at full white and at the highest cap in the release, is below [60] lm, with the uncertainty of the measurement and the spread of the LED bins included. (2) A release for supply does not contain a cap above the measured one. (3) The measurement is repeated when the LED, the diffuser or the cap changes.
- **Verification method:** Test, Inspection
- **Verified by:** TC-400
- **Category:** Regulatory
- **Regulatory:** Regulation (EU) 2019/2020 Art. 2 (scope open, issue #58)
- **Priority:** Must
- **Status:** Approved (owner, Ben Spoor, 2026-12-24, chat answer "Approve all three drafts, 5% ok, button fully dark"; recorded by the assistant, `docs/journal/2026-12-24-approval-of-emc-radio-and-light-limits.md` D18)
