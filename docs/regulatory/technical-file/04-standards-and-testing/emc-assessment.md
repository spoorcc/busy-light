# Electromagnetic compatibility assessment

- **Status:** Draft. Not reviewed. **Nothing was measured.** Levels are not predicted, because a hand calculation of emission is not reliable.
- **Date:** 2026-12-24   **Written by:** the assistant   **Owner / approver:** Ben Spoor
- **Legal basis:** RED Art. 3(1)(b) with the essential requirements of EMCD 2014/30/EU Annex I (read).
- **Standards read on 2026-12-24:** ETSI EN 301 489-17 V3.3.1 (cited) and ETSI EN 301 489-1 V2.2.3 (not cited, but called by part 17). **Not read:** EN 55032, EN 55035 and the EN 61000-4 series.

## 1. What must keep working

EMC is not only a limit for noise. A disturbance must not make the light show something false.

| Function | Why it matters | During a continuous disturbance | After a short disturbance |
|----------|----------------|---------------------------------|---------------------------|
| Wi-Fi link | All states come through it | Stays; at most 10 % lost frames | Comes back without help |
| Shown state | A person acts on it (H-13) | Does not change | The correct state is back in [10] s |
| Never a false "success" | The worst error of this product | Never | **Never, also not for a moment longer than [1] s** |
| Current cap | Fire and burn (H-02, H-04) | Does not rise | Does not rise |
| Settings, passwords, keys | Loss makes the unit useless or open | No change | No change |
| Transmitter | Spectrum (`radio-assessment.md`) | No unwanted transmission | No unwanted transmission |

**These criteria are our own, and this is necessary.** The citation of EN 301 489-17 in the Official Journal gives no presumption of conformity if clause 6 of that standard, its performance criteria, is applied. So the table must be at least as strict as clause 6, and it must fit the product. EN 55035 is cited without this notice. The laboratory confirms the approach (issue #50).

## 2. Ports

| Port | Classification | Reason |
|------|----------------|--------|
| Enclosure, with the antenna | Applies | The antenna is inside |
| DC power, USB-C | Applies, with cable length **at most 3 m** | The manual must state this length (SYS-070) |
| AC mains | Does not exist on the unit. **The charger is the open point**, section 5 | No charger in the box |
| Signal or control: USB data | Used only for programming and service | Not connected in normal use |
| Wired network | Does not exist | USB is not a network port in the sense of clause 3.1 |

## 3. Noise that leaves the unit

| ID | Source | Frequencies | Way out | Measures | Judgement |
|----|--------|-------------|---------|----------|-----------|
| N-01 | LED data line: 800 kHz with fast edges, 5 V | Multiples of 800 kHz up to some 100 MHz | Tracks, above all the long links between the rings; the USB cable | B-01, B-02, B-03, B-10 | **Largest unknown** |
| N-02 | Steps of the LED current: each LED switches its current on and off at its own rate | From 1 kHz *(verify)* to some MHz | USB cable, back to the charger | B-04, B-05, B-10 | Unknown; it grows with the cap |
| N-03 | Clocks of the processor: 40 MHz crystal, 80 MHz and 160 MHz *(verify)* | Multiples up to 1 GHz | Module, 3.3 V supply | B-03, B-06 | Low; inside a tested module |
| N-04 | Radio transmitter | 2.4 GHz, and its multiples | Antenna | B-07 | See `radio-assessment.md` |
| N-05 | Radio current pulses: up to 350 mA | Some 100 Hz to some MHz | 3.3 V supply, then the cable | B-04, B-05, B-06 | Low |
| N-06 | USB data, only in service | 12 MHz and multiples | Cable | B-03, B-08 | Low; not in normal use |
| N-07 | The user's charger | 100 kHz to 300 MHz | Mains and cable | B-09 | **Not in our hands** |

The board has no switching regulator, because the 3.3 V supply is linear. This removes one usual source.

## 4. Which limit applies to the housing

This was not clear before. The text of the standards gives this result:

- EN 301 489-17 does **not** limit the radiation of the housing of a radio unit. A note in clause 7.1 refers to the radio standard.
- So EN 300 328 decides: -57 dBm in receive mode, and -54 dBm or -36 dBm in transmit mode, up to 1 GHz.
- The change list of V3.3.1 says the opposite: that the scope now covers the housing. The laboratory must give its opinion.

To compare a power with a field strength, the free-space formula was used. Real rooms differ, and the detectors differ, so this is a first estimate.

| Range | Receive mode, -57 dBm, as field at 10 m | Class B of EN 55032 at 10 m *(verify)* | Stricter |
|-------|------------------------------------------|----------------------------------------|----------|
| 30 MHz to 230 MHz | about 30 dBuV/m | 30 dBuV/m | equal |
| 230 MHz to 1000 MHz | about 30 dBuV/m | 37 dBuV/m | **Radio standard, by about 7 dB** |

**Consequence:** a pass of class B does not prove a pass of the radio standard. **The pre-scan must use both limits, with the light on and the radio in receive mode.** SYS-064 now says this.

Class B stays in the plan. It is the usual limit for a home, and it covers the wires.

## 5. Disturbances that enter the unit

Levels are from EN 301 489-1, clause 9. "A" means no effect during the test. "B" means that the unit recovers by itself.

| ID | Disturbance | Level | Port | Applies | Criterion | Weak point of Lumnal | Measures |
|----|-------------|-------|------|---------|-----------|----------------------|----------|
| I-01 | Radio field | 3 V/m, 80 MHz to 6 GHz, without 2280 MHz to 2603.5 MHz | Enclosure | Yes | A | LED data line; sense line of the USB-C current | B-01, B-03, B-11 |
| I-02 | Electrostatic discharge | 4 kV contact, 8 kV air | Enclosure | Yes | B | **Gap around the button; USB-C shell; seam of the lid** | B-08, B-12, B-11, B-13 |
| I-03 | Fast transients on the DC cable | 0.5 kV | DC power | No, if the cable is at most 3 m | B | Reset of the processor | B-05, B-08 |
| I-04 | Radio signal on the DC cable | 3 V, 150 kHz to 80 MHz | DC power | No, if the cable is at most 3 m | A | Current detection | B-05, B-11 |
| I-05 | Fast transients, surges, dips at the mains | 1 kV; dips of 10 ms to 5 s | AC mains of the charger | **Open** | B or C | The charger passes a dip to the unit | B-05, B-09, B-13 |
| I-06 | Hot plug of the cable | No test in the standards | DC power | Own test | B | Peak above the ratings of 5.3 V to 7 V | B-08, B-14 |

**I-05 and conducted noise need an answer.** The standard measures a unit with a short DC cable at the mains side of its own power supply. Lumnal has no own supply: the user has one. The plan is to name one charger as test equipment. The laboratory confirms this (issue #50).

## 6. Measures

| ID | Measure | Requirements | Works against | State |
|----|---------|--------------|---------------|-------|
| B-01 | Series resistor of 330 ohm at the data line: slows the edges | HW-002 | N-01, I-01 | Draft |
| B-02 | Short data path; the long links between the rings are known and few | HW-001 | N-01 | Approved |
| B-03 | Solid ground layer directly below the signals | HW-025 | N-01, N-03, N-06, I-01 | Approved |
| B-04 | Capacitors at the LEDs and at the module | HW-018 | N-02, N-05 | Approved |
| B-05 | Capacitance on the 5 V rail | HW-014 | N-02, N-05, I-03, I-04, I-05 | Draft |
| B-06 | Regulator next to the module | HW-018 | N-03, N-05 | Approved |
| B-07 | Fixed radio limits | SYS-068 | N-04 | Draft |
| B-08 | Protection parts at the connector: TVS1 for the supply, a four-line part for data and CC | HW-003 | N-06, I-02, I-03, I-06 | Approved |
| B-09 | Text in the manual: which charger, cable at most 3 m | SYS-070 | N-07, I-05 | Draft |
| B-10 | **Reserve:** place for a ferrite in the supply | HW-017 | N-01, N-02 | Approved |
| B-11 | Firmware sends each frame again at a fixed rate and reads its inputs more than once | SW-027, SW-011 | I-01, I-02, I-04 | Draft |
| B-12 | Housing without metal at the outside; distance from the gap of the button to the board | none yet | I-02 | Open |
| B-13 | Watchdog, safe start with the lowest cap and an unknown state | SW-010 | I-02, I-05 | Approved |
| B-14 | Measurement of the hot-plug peak | HW-017 | I-06 | Approved |

## 7. What this shows

1. **The LEDs do not answer.** They keep a wrong colour after a disturbance until the next frame. A state can stay for hours, so the firmware must send the frame again, also when nothing changes. SW-027 (Draft) asks for this. It costs no part.
2. **The pre-scan needs two limits** (section 4).
3. **ESD at the button is the most probable failure.** A finger with a charge touches exactly this place. The distance through the gap to the nearest copper is not known. Measure it in the model before the housing is final.
4. **The place for a ferrite is the only reserve.** It works for the cable, not for the board. If the data line radiates too much, a higher series resistor is the first change.

## 8. Order of work

1. Near-field scan of the prototype board: LED data line, long links, cable.
2. ESD trial on a sacrificed prototype in a printed housing.
3. Ask two laboratories the questions of sections 1, 4 and 5 (issue #50, issue #51).
4. Pre-scan with modes A, B and D of `conformity-test-plan.md`.
5. Accredited test of the released revision (TC-371).

## 9. Points for the owner

1. Agree with the criteria of section 1, above all "never a false success for longer than [1] s".
2. Approve SW-027.
3. Agree that the manual limits the cable to 3 m. A longer cable adds two tests.
