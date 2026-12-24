# Hardware simulation and analysis

- `spice/` -- ngspice netlists/models (with provenance and assumptions in a header comment). Empty: the power-up
  netlist of the gate is in `hw/kicad/sim/powerup.cir`.
- `scripts/` -- Python analyses, each with a unit test (`test_<name>.py`). The default `pytest` run includes them
  (`pyproject.toml` testpaths, since 2026-11-21), so `ci.yml` runs them on every push and pull request. The surge tests
  need ngspice and skip without it; the `ci.yml` job installs it:

| Script | Question | Requirement, decision |
|--------|----------|-----------------------|
| `ampacity.py` | IPC-2221 track width for the HW-020 maximum current (the 0.6 mm VBUS tracks are 0.035 mm under the 1.72 A width, owner item D4) | HW-020, HW-017, plan 13 |
| `bulk_cap_bounds.py` | Lower and upper bound of the +5V rail capacitance | HW-014 |
| `dc_bias_caps.py` | Effective capacitance of the board capacitors under DC bias (the 36 ring capacitors of the round board) | HW-014, HW-015 |
| `load_switch.py` | Input of the board with the TPS25200: limit window, supply of U1, levels, threshold of U5, via current | HW-020, HW-021, ADR-0043, plan 34 |
| `board_supply_options.py` | Peak at a plug-in and at a loose plug, with and without damping | RISK-046, ADR-0043 |
| `power_budget.py` | Non-LED load, LED current budgets and the U7 limit bracket for the no-gate design (table `docs/verification/power-budgets.json`) | SW-011, HW-020, plan 13 |
| `regulator_heat.py` | Heat of the 3.3 V linear regulator for realistic Wi-Fi use | HW-010, HW-013 |
| `surge_supply_pin.py` | Surge at the supply pin of a 6 V part on VBUS_IC | HW-010, ADR-0016 |
| `u7_thermal.py` | Junction temperature of U7 at the limit and in the clamp state | HW-020, ADR-0043 |

- `analysis-ilim-switch-leakage.md` -- the write-up of `ilim_switch_leakage.py` (a gate-only model, deleted in plan 18 S1; last commit with it: 46b16a2). Kept as a record. The other write-ups are in
  `docs/verification/reports/analysis-*.md`.

The board-level analyses next to the generators (hold-off capacitor and its tolerance, current-limit steps, supervisor
options, VDD_U1 clamp, power-up netlist) are in `hw/kicad/sim/`; the read-back margin model went with the gate in plan 18 S1. The board checks (strict ERC and DRC, fab minimums, supply drops) are in
`hw/kicad/gen/` and run in `scripts/ci_hw.sh`.

Results are referenced by `TC-nnn` and archived per `docs/process/verification-strategy.md`. All analyses use vendor
values that are not yet verified claims in `hw/evidence/` (HW-012, Draft).
