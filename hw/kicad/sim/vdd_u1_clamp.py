# SPDX-License-Identifier: Apache-2.0
"""VDD_U1 level at the TVS1 hot-plug clamp, against the ratings of the U5 supervisor candidates. Analysis, not a measurement.

VDD_U1 is VBUS_IC behind R_SU1 (470 ohm) and the 5.1 V zener DZ1; U5 VDD and the R6 pull-up sit on it (ADR-0025).
Zener model: VZ_MAX at IZ_TEST plus RDIF times the extra current. The values are the BZX84-C5V1 rows
(hw/evidence/parts/bzx84c5v1.yaml: 4.8 to 5.4 V and rdif 60 ohm at 5 mA). The stored board part is the BZT52C5V1S of
LCSC C19077440 (sourcing/avl/bzt52c5v1s.yaml, owner decision 2026-12-20). Its datasheet was read on 2026-12-22
(sourcing/snapshots/evidence/tvs-zener-datasheets-2026-12-22/): VZ 4.8 to 5.4 V at 5 mA and ZZT 60 ohm at 5 mA, the same
values as used here. The load current of U1, U5 and the inputs (about 0.2 mA) is neglected, which raises the estimate
(the safe direction).
TVS1 clamp (H5VHD3BC, sourcing/avl/tvs.yaml): table maximum 14 V at 20 A and 16 V at 25 A; the datasheet's typical curve
(Fig. 4, read 2026-12-22) is about 11 V at 20 A and 15 V at 25 A. The model takes the clamp voltage as VBUS_IC. Earlier
ADR-0021 range 8 to 14 V ("measure first") is kept for the ADR. Ratings: TPS3808G01 7 V absolute maximum
(tps3808g01.yaml), TPS3808E 6.5 V absolute maximum and 6 V recommended maximum (TI tps3808e.pdf, SNVSCE0B, read
2026-12-22).
Run: python3 -I vdd_u1_clamp.py
"""
R_SU1 = 470.0          # ohm
VZ_MAX = 5.4           # V at IZ_TEST, BZX84-C5V1 C grade
IZ_TEST = 5e-3         # A
RDIF = 60.0            # ohm at IZ_TEST, BZX84-C5V1 maximum

LIMITS = {
    "TPS3808G01 abs max 7.0 V": 7.0,
    "TPS3808E abs max 6.5 V": 6.5,
    "TPS3808E recommended 6.0 V": 6.0,
}


def vdd_u1(v_in, r=R_SU1, vz=VZ_MAX, iz=IZ_TEST, rdif=RDIF):
    """Worst-case VDD_U1 for VBUS_IC = v_in. Below the zener knee VDD_U1 follows v_in (no load current)."""
    if v_in <= vz:
        return v_in
    # v = vz + rdif * ((v_in - v) / r - iz), solved for v; below iz the line is kept (pessimistic near the knee)
    return (vz + rdif * v_in / r - rdif * iz) / (1.0 + rdif / r)


def margins(v_in):
    """Margin (V) of VDD_U1 to each rating at VBUS_IC = v_in; negative means above the limit."""
    v = vdd_u1(v_in)
    return {name: lim - v for name, lim in LIMITS.items()}


def main():
    for v_in in (8.0, 11.0, 14.0, 15.0, 16.0):
        v = vdd_u1(v_in)
        parts = ", ".join(f"{k}: {m:+.2f} V" for k, m in margins(v_in).items())
        print(f"VBUS_IC {v_in:4.1f} V -> VDD_U1 {v:.2f} V ({parts})")


if __name__ == "__main__":
    main()
