# Closed-housing temperature per current limit (MECH-005, HW-013; RV-027 finding A3)

Desk analysis of 2026-12-22, not a measurement. It replaces the thermal estimate of `mech-concept-analysis.md` for the current design (that one covers 16 LEDs in a 53 to 55 mm shell; the current board has 36 LEDs in a 65.5 mm shell). Script: `mech/analysis/thermal_lumped.py` (tests `test_thermal_lumped.py`).

## Model

The whole input power leaves through one isothermal shell by natural convection and radiation. Inputs: housing D 65.5 mm x H 16.45 mm (`housing_params.py`), current limits from `docs/verification/power-budgets.json`. Assumed: 5.0 V, emissivity 0.9, h_conv 10 or 5 W/(m2 K), room 25 or 35 degC (35 degC is the ambient of HW-013), 2 end faces exchanging heat (upright or on feet) or 1 (flat on a desk). Material limit: heat deflection temperature (HDT) minus [15] K (MECH-005); PETG HDT 69 to 78 degC (ADR-0011 E2), ASA 103 degC.

The load is the worst case: the full current limit held, as with solid white for an hour. Normal status colours draw less.

## Results (script output)

Housing D 65.5 mm x H 16.45 mm; area 101.2 cm2, bottom excluded 67.5 cm2

| Level | mA | W | faces | h_conv | room degC | mean shell degC |
|---|---|---|---|---|---|---|
| DEFAULT | 500 | 2.50 | 2 | 10 | 35 | 50 |
| DEFAULT | 500 | 2.50 | 2 | 10 | 25 | 41 |
| DEFAULT | 500 | 2.50 | 2 | 5 | 35 | 56 |
| DEFAULT | 500 | 2.50 | 2 | 5 | 25 | 47 |
| DEFAULT | 500 | 2.50 | 1 | 10 | 35 | 57 |
| DEFAULT | 500 | 2.50 | 1 | 10 | 25 | 48 |
| DEFAULT | 500 | 2.50 | 1 | 5 | 35 | 66 |
| DEFAULT | 500 | 2.50 | 1 | 5 | 25 | 58 |
| HIGH_LOCKED | 850 | 4.25 | 2 | 10 | 35 | 60 |
| HIGH_LOCKED | 850 | 4.25 | 2 | 10 | 25 | 51 |
| HIGH_LOCKED | 850 | 4.25 | 2 | 5 | 35 | 70 |
| HIGH_LOCKED | 850 | 4.25 | 2 | 5 | 25 | 62 |
| HIGH_LOCKED | 850 | 4.25 | 1 | 10 | 35 | 72 |
| HIGH_LOCKED | 850 | 4.25 | 1 | 10 | 25 | 63 |
| HIGH_LOCKED | 850 | 4.25 | 1 | 5 | 35 | 85 |
| HIGH_LOCKED | 850 | 4.25 | 1 | 5 | 25 | 77 |
| HIGH | 1350 | 6.75 | 2 | 10 | 35 | 74 |
| HIGH | 1350 | 6.75 | 2 | 10 | 25 | 65 |
| HIGH | 1350 | 6.75 | 2 | 5 | 35 | 88 |
| HIGH | 1350 | 6.75 | 2 | 5 | 25 | 80 |
| HIGH | 1350 | 6.75 | 1 | 10 | 35 | 91 |
| HIGH | 1350 | 6.75 | 1 | 10 | 25 | 83 |
| HIGH | 1350 | 6.75 | 1 | 5 | 35 | 109 |
| HIGH | 1350 | 6.75 | 1 | 5 | 25 | 102 |

Power and current that keep the mean shell at HDT - 15 K, room 35 degC, h_conv 10:

| Material | limit degC | faces | W | mA at 5 V |
|---|---|---|---|---|
| PETG low | 54 | 2 | 3.18 | 637 |
| PETG low | 54 | 1 | 2.12 | 425 |
| PETG high | 63 | 2 | 4.77 | 955 |
| PETG high | 63 | 1 | 3.18 | 637 |
| ASA | 88 | 2 | 9.50 | 1899 |
| ASA | 88 | 1 | 6.34 | 1267 |

## Reading (room 35 degC)

| Level | Mean shell, all cases | PETG limit 54 to 63 degC | ASA limit 88 degC |
|---|---|---|---|
| DEFAULT 500 mA | 50 to 66 degC | met in 3 of 4 cases for the better PETG, 1 of 4 for the worse | met |
| HIGH_LOCKED 850 mA | 60 to 85 degC | met in 1 of 4 cases for the better PETG, none for the worse | met |
| HIGH 1350 mA | 74 to 109 degC | met in no case | met only with both faces (74 and 88 degC) |

- **HIGH does not pass this estimate with PETG.** It also conflicts with the [70] degC CC IC ambient of HW-013: the mean shell is at least 74 degC if all power becomes heat (69 degC if 20 % of the LED power leaves as light), and the air inside is hotter than the shell. The firmware keeps HIGH locked by default (`CONFIG_LUMNAL_HIGH_UNLOCKED`, SYS-020).
- **The interim level HIGH_LOCKED is not safe by this estimate either.** RV-027 A3 asked for an interim cap set from this analysis.
- **Changes to the board copper do not move the mean shell temperature.** It depends on the total power, the shell area and the material. Board-level thermal tools are for hot spots (U7, the regulator, the LEDs).

## Options (owner decision, none taken)

1. Lower the interim cap. With room 35 degC and h_conv 10, the PETG limit allows 425 to 955 mA total (material grade and orientation).
2. Print the base and lid in ASA (ADR-0011 keeps PETG for the prototype).
3. Make the shell larger or vented (MECH-001 limits the diameter to 66 mm).
4. Limit the time at high power. This needs a transient estimate and a requirement.

Recommendation: do not unlock HIGH on the present housing. Before the first use of HIGH_LOCKED in a closed PETG housing, run TC-213 at that level, or lower the cap to the DEFAULT value until it has run.

## Limits of this analysis

- One mean temperature. The lid over the LEDs and local hot spots are higher, so a pass here is not a pass of HW-013.
- h_conv and the emissivity are assumptions. All electrical power is taken as heat; light that leaves lowers the real value. With 20 % of the LED power leaving as light (an assumption) the HIGH shell is 5 to 8 K lower (69 to 101 degC) and still exceeds the PETG limit in every case.
- Not evaluated: warm-up time, touch temperature limits of EN 62368-1 (standard not read), photobiological safety (EN 62471), any measurement.

## Parts in the housing (HW-013: every part within its rated limit)

The board is warmer than the shell. `analysis-thermal-board-kitherm-2026-12-23.md` estimates by how much.

Script: `mech/analysis/part_temperatures.py` (tests `test_part_temperatures.py`). The air and the parts in the housing are at least as warm as the shell, so the four mean shell temperatures at room 35 degC are used as the lowest ambient of a part. The real values are higher.

| Level | Mean shell, four cases (degC) |
|---|---|
| DEFAULT | 50, 56, 57, 66 |
| HIGH_LOCKED | 60, 70, 72, 85 |
| HIGH | 74, 88, 91, 109 |

Cases of four in which the shell alone is above the part rating:

| Part | Rating degC | DEFAULT | HIGH_LOCKED | HIGH | Source |
|---|---|---|---|---|---|
| U1 TUSB321 (CC detection) | 70 | 0 | 2 | 4 | TUSB321.rec_ta |
| SW1 B3U-1000P (button) | 70 | 0 | 2 | 4 | web search, not the maker's sheet |
| D1 to D36 WS2812B-2020 | 85 | 0 | 0 | 3 | WS2812B-2020-V6.abs_max_topt |
| J1 USB-C receptacle | 85 | 0 | 0 | 3 | USB-C-RECEPTACLE.temp_range |
| X5R capacitors (C2, C3, C5 to C7) | 85 | 0 | 0 | 3 | class definition |
| U9 ESP32-C3-MINI-1-H4X | 105 | 0 | 0 | 1 | esp32-c3-mini-1.yaml, part description |

Junction temperature (degC), lowest and highest case; the limit is 125 degC:

| Part and case | DEFAULT | HIGH_LOCKED | HIGH |
|---|---|---|---|
| U7 | 55 to 71 | 75 to 102 | 118 to 158 |
| U8 polling, DBV EVM | 63 to 79 | 73 to 98 | 87 to 122 |
| U8 polling, DBV JEDEC | 81 to 96 | 91 to 115 | 104 to 140 |
| U8 firmware download, DBV EVM | 85 to 101 | 95 to 120 | 109 to 144 |
| U8 firmware download, DBV JEDEC | 130 to 146 | 140 to 165 | 153 to 189 |

Reading:

- **DEFAULT:** no ambient rating is exceeded by the shell alone. This does not show that they are met.
- **HIGH_LOCKED:** the CC detection IC (U1, 0 to 70 degC) and the button (to 70 degC) are exceeded in two of four cases.
- **HIGH:** U1 and the button are exceeded in all cases; the LEDs, the USB receptacle and the X5R capacitors in three; the module in one.
- **U8, the 3V3 regulator (DBV package), is the tightest junction.** During a firmware download it is 130 to 146 degC already at DEFAULT with the JEDEC thermal resistance, and 85 to 101 degC with the figure of TI's evaluation board. The stored four-layer board lies between the two; where is not known. `analysis-regulator-heat.md` found the same risk and the owner chose the DBV package with a firmware limit on the transmit duty; that limit has to hold in the warm housing too.
- **U7** at HIGH reaches 118 to 158 degC.

Consequences (owner decisions): a requirement that the firmware lowers the LED cap while it downloads an update would reduce the U8 case; TC-213 should record the U8 and U1 temperatures, with one run during a download.
