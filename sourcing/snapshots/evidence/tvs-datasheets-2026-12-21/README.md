# Datasheets of the two TVS lines, saved 2026-12-21

Both from Zhuhai Hongjiacheng (R+O on LCSC), rev 2.1, 3 pages each. Fetched from the LCSC preview links of each part (`https://www.lcsc.com/datasheet/C20615804.pdf` and `.../C20615802.pdf` lead to these files). sha256 in `SHA256SUMS`.

## H5VHD3BC (TVS1, LCSC C20615804)
- Bidirectional 5 V, high capacitance, SOD-323. Reverse working voltage 5 V max.
- VBR 6 V min, 9 V max at 1 mA. Leakage 0.2 uA max at 5 V.
- VC 14 V at 20 A and 16 V at 25 A (8/20 us). IPP 25 A. Peak pulse power 400 W.
- **CJ 100 pF max** (VR 0 V, 1 MHz).
- ESD +-30 kV air and contact (IEC 61000-4-2).

## H3V3SD3B (TVS2, LCSC C20615802)
- Bidirectional 3.3 V, small capacitance, SOD-323. Reverse working voltage 3.3 V max.
- VBR 5 V min, 8 V max at 1 mA. Leakage 0.5 uA max at 3.3 V.
- VC 9.5 V at 1 A and 19 V at 20 A (8/20 us). IPP 20 A. Peak pulse power 380 W.
- **CJ 1.0 pF typ, 1.5 pF max** (VR 0 V, 1 MHz).
- ESD +-30 kV air and contact (IEC 61000-4-2).

## Correction
The H5VSD3B datasheet saved in `../h5vsd3b-2026-12-21/` (1.5 pF max, 5 V) is **not** a match for H5VHD3BC (100 pF max). The earlier note calling H5VSD3B a lead for TVS1 is withdrawn.
