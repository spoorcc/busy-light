# JLCPCB class of the candidate leads, read 2026-12-22

Source: `https://jlcpcb.com/partdetail/<LCSC number>`, product record field `componentLibraryType` (`base` = Basic, `expand` = Extended, which includes Promotional Extended). Read by plain HTTP GET on 2026-12-22.

| LCSC | Part | Use in the report | JLCPCB class | `preferredComponentFlag` |
|---|---|---|---|---|
| C93947 | Yageo RC0402FR-07150KL | lead for R29 (stored C25755, Basic) | Extended (`expand`) | undefined on the page |
| C105872 | Yageo RC0402FR-075K1L | lead for plan 31 R_RD (stored C25905, Basic) | Extended (`expand`) | undefined |
| C114762 | Yageo RC0402FR-072K2L | lead for plan 31 R_CS (stored C25879, Basic) | Extended (`expand`) | undefined |
| C2827646 | TECH PUBLIC TPD4E05U06DQAR | lead for U16 (stored C138714, Extended) | Extended (`expand`) | undefined |
| C601096 | Milliohm HoLR1206-1W-5mR-1%-75ppm | R22 lead (not Kelvin confirmed) | Extended (`expand`) | undefined |
| C92758 | Taiyo Yuden EMK107ABJ475KA-T | C2 lead (4.7 uF, stored C19666 Basic) | Extended (`expand`); LCSC stock 19,440 | undefined |
| C1512034 | Kyocera AVX 0603YD475KAT2A | C2 lead (4.7 uF); LCSC stock 3 | Extended (`expand`) | undefined |
| C23630 | Samsung CL10A225KO8NNNC (BOM part C5) | reference for C5 | Basic (`base`) | - |
| C19666 | Samsung CL10A475KO8NNNC (BOM part C2) | reference for C2 | Basic (`base`) | - |
| C597234 | Kyocera AVX 06036D225KAT2A | not the lead for C5 (series 06036D, not 0603YD); stock 270 | Extended (`expand`) | undefined |

No LCSC number was found for Kyocera AVX 0603YD225KAT2A (C5 lead) by search on 2026-12-22.

Notes:
- The stored parts for the plan 31 resistors (C25905, C25879) read `base` in the earlier 2026-12-21 capture.
- "Undefined" means the field is set to `$undefined` on the page, so the Promotional Extended status is not read.
- Stock was read only where it is stated (C92758, C1512034, C597234); it is not a re-check of the ordering data.
