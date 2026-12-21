# 2026-12-20 Extended-part swaps to cut the JLCPCB order cost

Source: owner chat message of 2026-12-20 after the report `docs/verification/reports/order-cost-and-coupon-gate-2026-12-20.md`: "Swap as Much as possible to bring cost down". The assistant records it here; the journal is not itself an approval. The owner did not name parts, so the assistant applied the decision to every swap that keeps value, package and electrical figures, and left out the rest (HW-026, HW-028).

| # | Decision |
|---|---|
| D1 | 100 nF 0603 (C8 to C23, C35 to C54 and the other 100 nF 0603 lines): CL10B104KB8NNNC C1591 (Samsung, extended) becomes CC0603KRX7R9BB104 C14663 (Yageo, basic). |
| D2 | C34 1 nF 0402: CL05B102KB5NNNC C14442 (Samsung, extended) becomes 0402B102K500NT C1523 (FH, basic). |
| D3 | DZ1 zener: BZT52C5V1S C545356 (LGE, extended, stock 1650) becomes BZT52C5V1S C19077440 (hongjiacheng, preferred extended in the JLCPCB parts search, stock 386916). |

Not swapped, with the reason:
- **R29 180 k to 200 k (basic C25764):** at the worst case (DZ1 5.4 V, resistors 1 %) GPIO6 reaches 3.62 V, above the 3.6 V limit used in ADR-0036. Rejected.
- **R29 to 150 k (C25755, preferred extended):** worst-case high level at U5 release (VDD_U1 4.30 V) is 2.56 V against VIH 2.48 V: 84 mV of margin, before leakage and the R_SU1 drop. Left for the owner (the analysis of ADR-0036 is still not done).
- **TVS1, TVS2, U1 to U16, U9, LED, J1, SW1, C1, R21, R22, R26, R_ILIM1:** no basic or preferred part of the same function found, or the part sets a protection or timing value. TVS1 and TVS2 have preferred parts with other clamp figures (for example H5VLD3B, 12 V clamp); a change needs a surge analysis (ADR-0021). Not searched further.

Not checked: the JLCPCB fee page (a preferred-extended part is understood to carry no extended-part fee; not read), the datasheets of the three new parts, the DC-bias curve of C14663, footprint fit on the physical parts (same package names as before).


## Owner decisions of 2026-12-21

Source: owner chat message of 2026-12-21, after `docs/verification/reports/analysis-order-cost-swaps-2026-12-20.md`: "Yes, do both swaps, and find even more swaps, I'm not married to the exact components, I want the functionality." The assistant records it here; the journal is not itself an approval of any document.

| # | Decision |
|---|---|
| D4 | R29 180 k becomes 150 k: UNI-ROYAL 0402WGF1503TCE C25755 (Promotional Extended; the 180 k part C25760 was Extended). HOLD_OK reads high from VBUS_IC about 4.5 V instead of about 4.2 V. Note in ADR-0036 and RISK-049 text. |
| D5 | TVS1 PESD5V0S1BA,115 C19224 (Nexperia, Extended) becomes H5VHD3BC C20615804 (Zhuhai Hongjiacheng, Promotional Extended): same SOD-323 footprint, bidirectional, 5 V stand-off, 25 A rating. Clamp at 1 A is not in its datasheet (bounded by VBR 9 V). ADR-0021 stays "measure first" (TC-217). |

Not done for D5: no evidence file for H5VHD3BC (the claims need a second reader); the Nexperia evidence file stays as the reference of the former part.
