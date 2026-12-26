# Evidence: USB side of the housing and the three accessories (MECH-004, MECH-007 to MECH-009, MECH-016 to MECH-019)

- **Date:** 2026-12-25. **Author:** assistant. **Status:** Evidence of a model run and of calculations (plan 37, rows M1 to M8 and M10). Nothing is printed and nothing is measured. This does not verify the requirements.
- **Code:** `mech/freecad/` (FreeCAD 1.1.4), `mech/analysis/check_accessories.py`, `mech/analysis/check_tolerance.py`. Run: `scripts/ci_mech.sh`.

## Model

| Row | Observed |
|---|---|
| M1 | The base has no overlap with the board (also +0.2 mm), the shell of J1, a plug of 12.35 x 6.5 mm, a plug body of 16 x 9 mm and an angled plug, the plugs 0.3 mm deeper than nominal. Gap around the shell: 0.83 mm. The crush ribs press 0.28 mm3 into the largest board. A board that is turned 3 degrees hits the key |
| M2 | The largest board goes in from 30 degrees to 0 degrees in 41 steps, overlap at most 0.0009 mm3. The noses of the spring hooks and the crush ribs are left out |
| M4 | The ring and both heads lock in 3 positions. A pull of 0.5 mm and a turn back of 2.5 degrees are blocked; for the ring also a further turn of 3 degrees. The finger bends at most 1.0 mm on the way (limit 1.1 mm) |
| M6 | The jaw is clear and locked at 8.3, 22.3 and 42.3 mm. The front part covers 5.00 mm of the monitor. The light is 4.25 mm above the edge |
| M7 | Each screw head is at least 10.3 mm outside the antenna box in the marked position. In the two other positions a screw is in the box |
| M8 | Largest dimension of the base 65.5 mm. The centre of the back stays free |
| M10 | The plate turns 149 degrees to each side and stops before 153 degrees. The clip ring, the arm and the pawl hold at a move of 0.4 to 0.6 mm. A cable of 4.5 mm has a free path on the stand (bend radius 9 mm) and on a monitor of 20 and 40 mm (11 mm) |
| Print | No surface that looks down is wider than 8.2 mm (limit 13 mm), in the print positions of `print_check.py` |

## Calculation

```text
check_accessories (material and FDM values assumed, nothing measured)
  Connector mouth -0.07 to +1.07 mm in front of the face; opening reserve 0.16 x 0.24 mm
  Push of 20 N on the plug: 16.2 N on each stop, 1.9 MPa contact, move 0.32 mm; across the plug 0.42 mm, lip 9.4 MPa
  Spring hook: strain 0.57 %, 8.6 MPa, 0.6 N
  Release finger: strain 0.70 %, 10.5 MPa, 1.1 N
  Jaw spring: strain 0.67 %, 10.1 MPa, 1.6 N
  Nub holds 0.50 mm at worst case
  Lug: 19.7 N at a side pull of 15 N, 20.0 N at a straight pull of 60 N; groove lip 22.2 MPa
  Stand, solid print: reserve 58 Nmm on the centre, 13 Nmm at 9 mm, -32 Nmm at 15 degrees out of square; friction 0.61; cable pull 46 Nmm
  Stand, half the mass: reserve 32 Nmm on the centre, -13 Nmm at 9 mm, -58 Nmm at 15 degrees out of square; friction 0.68; cable pull 20 Nmm
  Cable loop: 20 mm more length for a turn of 150 deg
  Monitor mount: jaw 13.6 N, lip 18.6 N (0.09 MPa); tongue 12.6, strip 15.1, paddle 10.8 MPa
RESULT: PASS (analysis only)
```

## Findings

1. The mouth of the connector is at -0.07 to +1.07 mm from the flat face. MECH-004 has [0] to [1] mm in brackets. The print decides.
2. The stand tips when it is printed with half the mass, or when the push is 15 degrees out of square.
3. On a desk the foot needs a friction value of 0.61. No friction is measured.
4. The groove lip, the arm slot and the undersides of the hooks are the places where the print can fail. The coupons of `coupons.py` have each of them.

## Not run

Prints, fits, forces, heat, the range with an accessory, a real angled cable, the movement of the cable in a turn (only its length is calculated). The material limits and the print tolerances are assumptions. Nobody has reviewed the generators independently yet.
