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
