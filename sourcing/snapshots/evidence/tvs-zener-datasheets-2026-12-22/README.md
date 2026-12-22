# TVS and zener datasheets read 2026-12-22

Saved to close two open items: the PESD5V0S1BA clamp figures that ADR-0021 quotes from web text, and the BZT52C5V1S data that ADR-0025 says was not read.

## PESD5V0S1BA (LCSC C19224, Nexperia; the former TVS1 part)
- Source: `https://datasheet.lcsc.com/datasheet/pdf/dd1aa251f61f8aba7aba621165608b08.pdf?productCode=C19224`, 11 pages.
- VRWM 5 V; IRM 5 nA typ, 100 nA max at 5 V; Cd 35 typ, 45 max pF.
- VCL 10 V at IPP = 1 A; 14 V at IPPM = 12 A (8/20 us, IEC 61000-4-5). Rated PPPM 130 W, IPPM 12 A.
- **ADR-0021's clamp figures are confirmed** (10 V at 1 A, 14 V at 12 A).
- Not rated above 12 A. No clamp value is given above 12 A.

## BZT52C5V1S (LCSC C19077440, Zhuhai Hongjiacheng; the zener DZ1 on the board)
- Source: `https://datasheet.lcsc.com/datasheet/pdf/da7020b76914ad0b2f5b3664460f5791.pdf?productCode=C19077440`, 4 pages, rev 2.2.
- VZ 4.8 V min, 5.1 V nom, 5.4 V max at IZT = 5 mA.
- ZZT 60 ohm max at IZT = 5 mA (dynamic impedance). ZZK 480 ohm at IZK = 1 mA.
- **These are the values in `hw/kicad/sim/vdd_u1_clamp.py` (VZ_MAX 5.4 V, RDIF 60 ohm).** The ADR-0025 caveat "rdif not read" is closed.
- PD 200 mW.

## Checksums
See `SHA256SUMS`.
