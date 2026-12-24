# Safety: energy sources, safeguards and single faults

- **Status:** Draft. Not reviewed. **No safeguard has been tested, and no product hardware exists.**
- **Date:** 2026-12-24   **Written by:** the assistant   **Owner / approver:** Ben Spoor
- **Legal basis:** RED Art. 3(1)(a) with the safety objectives of LVD Annex I (read). It belongs to `product-safety-risk-assessment.md`, which defines the hazards (H-nn).
- **Method:** the model of EN IEC 62368-1: an energy source, a path to a person, and a safeguard between them. **The text of the standard was not read** (issue #40). The class names ES, PS, TS and RS are from general knowledge, and each limit is *(verify)*.

## 1. What must be protected

| Protected | Why it is at risk here |
|-----------|------------------------|
| Persons at the desk, for years | They look at the light and touch the button |
| Persons with photosensitive epilepsy | They do not know that a flow can change the light |
| Small children | The unit is round, coloured and lit |
| The home or office | The unit is always on, also when nobody is there |
| The user's charger or computer | It supplies the unit, and a fault can overload it |

## 2. Energy sources

| ID | Source | Highest value, and where it comes from | Expected class *(verify)* | Path to a person | Hazards |
|----|--------|-----------------------------------------|---------------------------|------------------|---------|
| S-01 | Voltage on the board | 5.5 V DC; 20 V if the source is faulty | ES1 | Touch of a contact | H-01 |
| S-02 | Power before the load switch | The source decides. A USB-C source of 5 V and 3 A gives 15 W. **There is no fuse** | PS2 | Hot track, then board and housing | H-02, H-12 |
| S-03 | Power after the load switch | 1.72 A at 5.5 V, so 9.5 W (HW-020) | PS1 | Hot part, then housing | H-02, H-15 |
| S-04 | Voltage above the rating | A faulty source can apply 9 V to 20 V. The load switch is rated 7 V, the regulator 6 V, the LED 5.3 V | -- | Parts fail and overheat | H-03 |
| S-05 | Heat of the surface | 50 degC to 97 degC, by hand calculation | TS1 to TS3 | Touch of housing or button | H-04, H-05 |
| S-06 | Light | About 41 to 83 W/(m2 sr) blue-light radiance for bare LEDs, by hand calculation | Exempt group or group 1 | Eye | H-06 |
| S-07 | Change of light | A flow can ask for any rate. LED data permit more than 100 frames in one second | none in this standard | Eye and brain | H-07 |
| S-08 | Radio waves | 24.5 dBm EIRP at full module power: 20.5 dBm with 3.96 dBi | -- | Body tissue | H-08 |
| S-09 | Mass above a person | Low mass; not measured | MS1 | Fall from a mount | H-09 |
| S-10 | Edges and loose parts | Button disc, lid, feet | -- | Hand, mouth | H-10, H-11 |
| S-11 | Substances | See `../07-supplier-declarations/material-assessment.md` | -- | Skin, mouth, waste | H-14 |
| S-12 | A wrong state on the ring | Not an energy source, but a person can act on it | -- | Decision of a person | H-13 |

## 3. Safeguards

"Kind" says what the safeguard is made of, because this decides if it survives a fault:

- **Design:** the form, the material or the voltage. It cannot switch off.
- **Hardware:** a part on the board. It works without firmware.
- **Firmware:** code. A fault, an update or an attack can remove it.
- **Supply:** a check of parts and materials before assembly.
- **Words:** a mark or an instruction. It is always the last measure.

"State" has the meaning of `../05-cybersecurity/security-mechanisms.md`: Approved, Draft or Open.

| ID | Safeguard | Kind | Works against | What it does | Requirements | Test | State |
|----|-----------|------|---------------|--------------|--------------|------|-------|
| G-01 | Low voltage only | Design | H-01 | 5 V input, no mains, no battery | SYS-020 | TC-020 | Approved |
| G-02 | Load switch with a fixed limit | Hardware | H-02, H-04, H-15 | Limits the current to 1.72 A, whatever the firmware does | HW-020 | TC-219 | Approved |
| G-03 | Current cap in firmware | Firmware | H-02, H-04, H-05, H-06 | Scales each frame to 500 mA, 850 mA or 1350 mA | SW-011, SYS-020 | TC-111, TC-020 | Approved |
| G-04 | Watchdog and safe start | Firmware | H-02, H-04, H-13 | A hung loop restarts in [10] s with the lowest cap and an unknown state | SW-010, SYS-011 | TC-110, TC-011 | Draft |
| G-05 | Housing material with a flammability class | Design | H-02 | V-1 or better at the smallest wall, or a proof that no class is needed | MECH-016 | TC-383 | Draft |
| G-06 | Board material, tracks and connector with a rating | Design | H-02, H-12 | Tracks and contacts carry the highest current; the board does not feed a flame | HW-003, HW-031 | TC-203, TC-394 | Approved |
| G-07 | Heat margin of parts, surfaces and housing | Design | H-04, H-05 | Surfaces at most [60] degC; parts below their rating; housing [15] K below softening | SYS-066, HW-013, MECH-005 | TC-373, TC-213, TC-305 | Draft |
| G-08 | Protection against a lasting over-voltage | Hardware | H-03, H-02 | **Decided, not yet in the board** (ADR-0042). In the present board TVS1 stops only short pulses | HW-032, SYS-065 | TC-401, TC-372 | Open |
| G-09 | Flash limit on the final frame | Firmware | H-07 | Holds the last permitted frame when a flow asks for more than [3] flashes in one second. The user sets the rate below this limit, or "no flashing" | SYS-057, SW-026, SYS-083 | TC-354, TC-395, TC-399 | Approved |
| G-10 | Limit for events | Firmware | H-07 | A fast source cannot drive the ring at its own rate | SW-020 | TC-367 | Approved |
| G-11 | Diffuser | Design | H-06 | Spreads the light, so that no LED is a point source | MECH-002, SYS-075 | TC-302, TC-385 | Draft |
| G-12 | Limit of the radio power | Firmware | H-08 | Fixed EU table; at most 20 dBm EIRP | SYS-068, SYS-067 | TC-375, TC-374 | Draft |
| G-13 | Lock of the mount | Design | H-09 | Three lugs with a detent hold the unit | MECH-007, MECH-008 | TC-307, TC-308 | Approved |
| G-14 | No small part, no sharp edge | Design | H-10, H-11 | Stays in one piece after drops and pulls | MECH-017 | TC-384 | Draft |
| G-15 | Only signed firmware | Firmware | H-15, H-07, H-08 | A hostile or changed image does not start | SYS-029, SYS-043, SYS-080 | TC-029, TC-043, TC-393 | Draft |
| G-16 | Honest indication | Firmware | H-13 | Old, lost and faulty data have their own patterns | SYS-010, SYS-033, SYS-058, SYS-082 | TC-010, TC-033, TC-355, TC-398 | Draft |
| G-17 | Declaration for each part and material | Supply | H-14 | No part without a declaration goes on a unit | HW-030 | TC-382 | Draft |
| G-18 | Marks, instructions and warnings | Words | H-02, H-03, H-04, H-05, H-07, H-08, H-09, H-10, H-11, H-12, H-13 | Supply, heat, water, flashing light, children, "not an alarm" | SYS-069, SYS-070, SYS-063, SYS-049 | TC-376, TC-377, TC-363, TC-326 | Draft |
| G-19 | Safe result of each single fault | Hardware | H-02, H-12, H-15 | Each fault of section 5 ends without flame and without an open housing | SYS-065 | TC-372 | Draft |

## 4. What is left when the firmware fails

**This is the most important question of a laboratory.** Firmware is not accepted as a safeguard without a special assessment *(verify)*. The figure sorts the safeguards by their kind.

- **H-07, H-08 and H-13 have only firmware and words.** No hardware on the board can count flashes, limit the radio power or know if a state is true.
- For H-07 the impact is the highest of the scale. A hardware measure was considered: a filter in the LED supply. It cannot separate a flash from a normal change of state, so it does not help. Thus the flash limit must be built and tested as a safety function. SW-026 asks for this.
- For H-08 the worst case is 24.5 dBm EIRP, which is 280 mW. The exposure assessment must show the result for this case also (SYS-067, issue #47).
- For H-13 the product is not an alarm (SYS-049). This limits the harm, and the words are important.
- **H-03 has only words today.** The hardware safeguard G-08 is decided (ADR-0042), but it is not yet in the board.
- **H-04 at the hardware limit is not solved.** At 1.72 A the calculated surface is 88 degC to 114 degC. G-02 stops the current, but at a level that can burn skin.

## 5. Single faults and abnormal use

Each line is one fault in a unit that is correct in all other points. "Expected" is a judgement from the circuit and the part ratings, **not a test result**. TC-372 tests each line.

| ID | Fault or abnormal use | Expected result | Safeguards that act | Hazards | Point to examine |
|----|-----------------------|-----------------|---------------------|---------|------------------|
| F-01 | A capacitor or TVS1 on the input shorts | The source supplies its full current until it switches off. 15 W or more can flow in one track or part | G-05, G-06, G-19 | H-02 | **No fuse.** Decided: no fuse at first, a place for one, and a test (ADR-0042, HW-031, issue #70) |
| F-02 | The load switch shorts from input to output | No current limit is left. The firmware cap still works | G-03, G-19 | H-02 | Second fault in firmware is not a single fault |
| F-03 | The limit resistor of the load switch opens or shorts | The limit changes | G-03, G-19 | H-02, H-04 | Datasheet behaviour of an open pin *(verify)* |
| F-04 | A capacitor on the 5 V rail shorts | The load switch limits to 1.72 A. It heats with up to 9.5 W until it switches off | G-02, G-19 | H-02 | Thermal switch-off of the part *(verify)* |
| F-05 | One LED shorts | Up to 9.5 W in a part of 2 mm, a few millimetres below the lid | G-02, G-05, G-07, G-19 | H-02, H-05 | Hot spot at the lid |
| F-06 | The 3.3 V regulator shorts from input to output | The module gets 5 V, and its limit is 3.6 V. It fails | G-02, G-18, G-19 | H-02, H-13 | Heat in the module |
| F-07 | The output of the regulator shorts | The regulator limits its current and heats | G-02, G-19 | H-02, H-04 | Thermal switch-off *(verify)* |
| F-08 | All LEDs stay at full white | 36 LEDs ask for 1.3 A to 1.6 A. The load switch limits the total | G-02, G-11 | H-04, H-06, H-15 | Surface at the hardware limit |
| F-09 | The firmware hangs with a bright frame | The LEDs hold the last frame. The watchdog restarts the unit | G-04 | H-13 | Time until restart |
| F-10 | The LED data line stays high or low | The LEDs hold the last frame, and the firmware does not notice | G-18 | H-13 | **No feedback from the LEDs.** Accept or design a check |
| F-11 | The source applies 9 V to 20 V | Load switch, regulator and LEDs are above their ratings | G-18 | H-03, H-02 | **No protection in the present board** (issue #41). Decided for the next board: ADR-0042, HW-032 |
| F-12 | The current detection reports 1.5 A for a weak source | The cap goes to 850 mA. The source is overloaded | G-02, G-03 | H-02 | Protection in the source (issue #63) |
| F-13 | Water bridges the input | Current through the water; corrosion; heat | G-06, G-18, G-19 | H-12, H-02 | Distance between the pads |
| F-14 | The unit is covered or in the sun | The surface gets hotter than calculated | G-03, G-07, G-18 | H-04, H-05 | **No temperature limit in the design** |
| F-15 | The flash limit has an error | The ring can flash without a limit | G-10, G-15, G-18 | H-07 | SW-026 |
| F-16 | The timer has turned the ring off, except one weak LED, or a person turned it off with the button, and the state is still a failure (normal use) | A person does not see the weak LED and thinks that nothing is wrong | G-16, G-18 | H-13 | SYS-082, RISK-085: test if the weak LED is visible in a bright room |

## 6. What this shows

1. **A fuse or a proof is needed at the input (F-01).** The present design has no safeguard that acts before the load switch. ADR-0042 (Accepted) chose a switch that withstands 28 V, fewer parts before it, and the test TC-394. A usual fuse does not open for sure on a 3 A source.
2. **Nothing reacts to temperature (F-14).** The processor has an internal sensor *(verify)*. It could lower the cap. This is a firmware safeguard, so it helps the user, but it does not satisfy F-08.
3. **The hardware limit is too high for the surface (F-08).** Three ways exist: a lower fixed limit, better spreading of heat, or a proof by test. A limit of about 0.62 A gives 54 degC to 64 degC with the model of the risk assessment. Decide after the measurement of TC-213.
4. **The LED supply rating is a normal-use problem.** A correct USB-C source can give 5.5 V, and the LED maximum is 5.3 V (RISK-056). The owner accepted this for the prototype only.

The owner decides on points 1 to 4 (issue #70, issue #41, issue #43).

## 7. Selection from EN IEC 62368-1

The clause titles are from general knowledge *(verify)*.

| Clause | Subject | Applies | Reason | Hazards |
|--------|---------|---------|--------|---------|
| 4 | General, components, tests under fault | Yes | All parts and section 5 | H-02 |
| 5 | Injury caused by electricity | Yes, short | All circuits are expected to be ES1 | H-01 |
| 6 | Fire caused by electricity | Yes, **main subject** | PS2 at the input | H-02, H-03, H-12 |
| 7 | Hazardous substances | Yes, short | No chemical, no ozone; materials only | H-14 |
| 8 | Mechanical injury | Yes | Edges, stability, wall mount | H-09, H-11 |
| 9 | Burn | Yes, **main subject** | Surface temperature | H-04 |
| 10 | Radiation | Yes | LEDs; no laser, no X-ray, no loudspeaker | H-06 |
| Annexes | Marks, instructions, fault tests, fire tests | Yes | Language and symbols | H-02, H-10 |
| **Outside this standard** | Flashing light, radio exposure, small parts, wrong indication | Own arguments | References in `../04-standards-and-testing/standards-list.md` | H-07, H-08, H-10, H-13 |
