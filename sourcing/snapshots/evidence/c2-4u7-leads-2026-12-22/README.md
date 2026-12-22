# C2 lead datasheet: Taiyo Yuden EMK107ABJ475KA-T (LCSC C92758), read 2026-12-22

- **Source:** the datasheet linked from `https://www.lcsc.com/product-detail/C92758.html` (datasheet.lcsc.com, productCode C92758). 3 pages, document 22SA07, dated 2023.12. sha256 in `SHA256SUMS`.
- **Ratings (page 1):** 4.7 uF +-10 %, 16 V, X5R, 0603, tan delta max 10 %, -55 to +85 C, IR min 100 MOhm.uF, t 0.8 mm (0603).
- **DC bias (page 2, chart, no numeric table):** dC/C about 0 % at 0 V, about -40 % at 4 V, about -52 % at 5.25 V, about -63 % at 6 V, about -80 % at 10 V. These are read from the graph at about +-3 points, so the retention at 5.25 V is about 0.48 (screening value only). Compare the model's Samsung curve for the C2 part: 0.4705 at 5.36 V (`hw/sim/scripts/dc_bias_caps.py`).
- **Temperature (page 2):** dC/C about +2 % at -15 C, -14 % at +85 C (chart).
- **Not established:** the numeric DC-bias data, and the 25 C and 85 C bias data, are not in a table. A numeric check needs the maker's data file.
