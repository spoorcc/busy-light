# WS2812-type LED lead datasheets, read 2026-12-22

Leads for D1 and the other WS2812B-2020 LEDs (BOM WS2812B-2020-V6, LCSC C52917434, JLCPCB Extended). Datasheets from the LCSC product pages (datasheet.lcsc.com links). Hashes in `SHA256SUMS`.

| File | LCSC | Pinout (pin order) | Notes |
|---|---|---|---|
| Worldsemi_WS2812C-2020-V1_C2976072.pdf | C2976072 | 1 DO, 2 GND, 3 DI, 4 VDD (same as BOM) | 9 pages. VDD abs 3.7 to 5.3 V; Topt -25 to +85 C; VIH min 2.7 V; VIL max 0.7 V; T0H 220 to 380 ns; T1H, T0L, T1L 580 ns to 1 us; RES > 280 us; "5 mA operating current per channel" (feature; luminous at 5 mA). |
| Xinglight_XL-2020RGBC-SK6812B_C5349956.pdf | C5349956 | 1 DO, 2 NC, 3 GND, 4 DI2, 5 DI, 6 VDD (6 pins; not the BOM pinout) | 18 pages, bilingual. VDD 3.5 to 5.5 V; Topt -40 to +85 C; VIH min 0.5 VDD; VIL max 0.25 VDD; reset above 80 us; ESD 2 kV. |
| OPSCO_SK6812-EC20_C2909058.pdf | C2909058 | 1 VDD, 4 DIN (other pins in the drawing; order differs from BOM) | 13 pages, bilingual. 12 mA version; 2.0 x 2.0 x 0.65 mm. |

BOM part for comparison: `hw/evidence/parts/ws2812b-2020-v6.yaml` (VDD 3.3 to 5.3 V, Topt -40 to +85 C, VIH min 0.55 VDD, T0H 220 to 380 ns, 12 mA typical).
