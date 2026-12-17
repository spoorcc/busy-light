# Centre button: off-centre press and FEM of the disc, 2026-12-07

- **Date:** 2026-12-07. **Author:** assistant. **Status:** Draft analysis for the owner. Nothing is printed or measured.
- **Asked by:** owner in the session: "Do mechanic simulation also consider if the button is pressed off centre".
- **Traces to:** MECH-004 (Approved, finger access to the button); MECH-010 and MECH-013 (Draft: click at [2] to [5] N within [9] mm; [20] N overload at the centre and the edge); ADR-0026, ADR-0027; plan 17 (Draft), open decisions O2 (plunger) and O3 (disc support).
- **Model as analysed:** the housing model of 2026-12-07 (65.5 mm, r58r8 board), the disc with the 4 mm plunger column and its cone, no disc support springs (plan 17 O3 open).
- **Scripts:** `mech/analysis/button_press.py` (rigid disc, contacts, tests `test_button_press.py`); `mech/analysis/fem_disc.py` (gmsh and CalculiX from the FreeCAD AppImage, tests `test_fem_disc.py` for the parts without a solver). Neither runs in CI.

## 1. How the disc moves (rigid contact model)
The flange sits under the lid; the stop ring is 0.5 mm below it; the pad is 0.1 mm above the B3U actuator. A press away from the centre tilts the disc about the far flange edge, which the lid holds down. The centre then moves only half as far as the near edge, so at the edge of the press zone the switch sees 0.25 mm when the near flange lands on the stop. A harder press lifts the far flange off the lid and rolls the disc onto the stop ring; the switch then gets N = F (1 - r / 12.4).

Force to click (N), B3U values from `sw-b3u-1000p.yaml` (pre-travel 0.15 +0.2/-0.1 mm, force 1.5 +-0.49 N), stop travel 0.5 +-0.2 mm:

| Supports | Case | r = 0 | 3 | 6 | 9 mm |
|---|---|---|---|---|---|
| none (model as built) | nominal | 1.50 | 1.21 | 1.01 | 0.87 |
| none | late (0.35 mm), strong (1.99 N) switch | 1.99 | 2.63 | 3.86 | **7.26** |
| none | late switch, short stop (0.3 mm) | never | never | never | never |
| 3 bridges 2 N/mm at r 10 | late, strong switch | 4.69 | 6.06 | 8.90 | 16.75 |
| tilt guide (k_tilt 1e5 N mm) | late, strong switch | 1.99 | 1.99 | 1.99 | 1.99 |

Findings:
1. **The stop travel against the switch travel decides everything.** With a short stop (0.3 mm) and a late switch (0.1 + 0.35 = 0.45 mm to the click) the switch never clicks, not even at the centre. The stop tolerance of +-0.2 mm is an assumption (`STOP_TOL`); the larger vertical stack of `check_tolerance` (+-1.01 mm) is not in this model and makes it worse.
2. **Off-centre presses need more force with the worst-case switch:** 7.3 N at r 9 mm, above the [5] N of MECH-010. Nominal parts click below [2] N everywhere (lighter at the edge because the lid makes a lever), which is below the lower bound of MECH-010.
3. **Springs alone make it worse:** bridges take force from the switch (16.8 N at r 9 mm with 2 N/mm bridges).
4. **A guide that keeps the disc level fixes the off-centre spread:** the click force is the switch force at every radius. The model shows what stiffness does, not how to build it (a long guided rim in the bore, plan 09 `guide_jam_length`, or a parallel linkage).

## 2. Stress and deflection (FEM)
Mesh 49,061 nodes, 27,757 second-order tetrahedra (0.5 mm); PETG E 1500 MPa, nu 0.4 (working values, plan 09 A2); supports as fixed nodes from the contact model; load through a 4 mm probe.

| Case | Supports | von Mises max (99.5 %) | Column max (99.5 %) | Largest displacement |
|---|---|---|---|---|
| L1 centre 20 N | stop ring, switch body | 10.6 (3.3) MPa | 5.5 (4.2) MPa | 0.012 mm |
| L2 edge 20 N, r 9 | stop ring, switch body | 12.7 (5.3) MPa | 2.7 (1.7) MPa | 0.046 mm |
| L3 edge 5 N, r 9 | far lid, near stop, switch 1.5 N up | 3.2 (1.4) MPa | 1.1 (0.7) MPa | 0.015 mm |
| L4 column side 6 N | flange clamped | 6.9 (3.9) MPa | 6.9 (5.1) MPa | 0.090 mm |

Findings:
5. **The disc carries the [20] N overload.** The highest stress (12.7 MPa, edge press) is in the plate and rim at the stop contact, and the peak sits at the edge of a fixed-node support (a singularity; the 99.5th percentile is 5.3 MPa). Against the assumed 20 MPa across FDM layers (half of the 40 MPa working yield) the margin is 1.6 on the peak and 3.8 on the 99.5th percentile.
6. **The 4 mm column is no longer the weak point:** 6.9 MPa at the root for a 6 N side load (the hand value without a stress raiser is 5.8 MPa; `column_bending_stress`), 2.7 MPa under the edge overload.
7. **Plate bending does not help the click:** at 5 N on the edge the pad moves 0.007 mm up, not down. The rigid model in section 1 is valid for the click.

## 3. Recommendations (for the owner; nothing is changed by this report)
- Make the stop travel larger than the gap plus the largest pre-travel with margin (for example [0.7] mm nominal), and check that the switch body then does not take the overload (B3U maximum force not yet in the evidence).
- Keep the disc level by a guide (a longer rim in the bore, or a linkage) instead of springs alone; then the press zone can reach [9] mm. Otherwise reduce the zone to about [6] mm (3.9 N worst case).
- Measure the B3U pre-travel and force on the bench first (plan 17 O2); the result above depends mostly on these two values.

## 4. Not done
No contact friction, no preload, no creep or temperature (PETG softens above 60 degC), no fatigue for the [100,000] presses, no print orientation. Supports are idealised. The stop tolerance and the layer factor are assumptions.

## 5. Picture

![Two stress plots of the centre disc seen from below: left, a 20 N press at 9 mm from the centre; right, a 6 N side load on the plunger column](images/disc-fem-stress.png)
