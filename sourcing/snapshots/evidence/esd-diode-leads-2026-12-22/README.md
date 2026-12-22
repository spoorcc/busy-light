# MCC ESDSLC3V3D3B-TP datasheet (LCSC C779170), read 2026-12-22

- **Source:** LCSC copy, linked from the LCSC product page for C779170 (stock 0 on the page read 2026-12-22). 4 pages, SOD-323, rev 3-5-08012020 (MCC rev).
- **Why saved:** TVS2 second-source lead (report `docs/verification/reports/second-sources-2026-12-21.md`, section 3d). It is the only lead found that meets the 1 pF class of H3V3SD3B.
- **Read values:** VRWM 3.3 V; VBR min 4 V at 1 mA; IR 0.1 uA max at 3.3 V; VC 8 V at IPP 1 A (8/20 us); CJ 0.8 pF typ, 1.5 pF max at VR 0 V, 1 MHz; IPP 20 A; PPK 350 W; IEC 61000-4-2 contact +-30 kV.
- **Not stated in the text read:** directionality (bidirectional or unidirectional), air discharge rating, the clamp at 20 A.
- **Directionality source (not this datasheet):** the 2026-12-22 search index shows MCC's product table row ("1 Bidirectional"), and Arrow and DigiKey list it as bidirectional. The datasheet text read does not state it; the product page fetched directly returned a bot-check page, and cdn.mccsemi.com is refused by the proxy. Confirm from the datasheet before use.
- **sha256:** 91c04965cbc5218f (full value in `SHA256SUMS`).

## MCC datasheet, current revision (added 2026-12-22 after cdn.mccsemi.com was allowed)

- **File:** `MCC_ESDSLC3V3D3B_rev3-6-12012020_cdn.pdf`, 4 pages, rev 3-6-12012020. Source: https://cdn.mccsemi.com/pdf/products/ESDSLC3V3D3B(SOD-323).pdf. sha256 in `SHA256SUMS`. It is newer than the LCSC copy (rev 3-5-08012020); the electrical values are the same.
- **Directionality:** the text does not use the word "bidirectional". Page 1 "Internal Structure" shows two terminals and four diode elements arranged to clamp in both polarities, which is the bidirectional topology. Fig. 3 (clamping voltage) and Fig. 4 (capacitance) are plotted for positive polarity only.
- **Values (page 1 and 2):** IEC 61000-4-2 contact +-30 kV; IPP 20 A (8/20 us); PPK 350 W; VRWM 3.3 V; VBR min 4 V at 1 mA; IR 0.1 uA max at 3.3 V; VC 8 V at IPP 1 A; CJ 0.8 pF typ, 1.5 pF max (VR 0 V, 1 MHz). Air discharge rating is not in the table.
- **Suggested solder pad (page 1):** 1.88 mm, 0.69 mm and 0.56 mm (pad drawing as printed).
