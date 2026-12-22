# TA-I RLM12 datasheet TRLM-120S032E, read 2026-12-22

- **Part:** RLM12FTCM, 5 mohm, 1 %, 1 W, 1206, metal alloy, TA-I Tech (LCSC C316225, BOM shunt R22).
- **Source:** `https://datasheet.lcsc.com/datasheet/pdf/a7dac5091d02b191b43074db769ad646.pdf` (the copy hosted by LCSC, linked from C316225). Document TRLM-120S032E, issued 2020-01-13, 6 pages. sha256 in `SHA256SUMS`.
- **Terminal structure (pages 1 and 3):** the outline shows a **two-terminal** chip (two end electrodes, C = 0.5 +-0.30 mm for 2 to 50 mohm, t = 0.6 mm). It is not a four-terminal part.
- **Recommended pad (page 3, section 6):** a copper trace pad per end, and a thin **sensing trace** branching from each pad. Dimensions for 0.002 to 0.050 ohm: a = 1.8 mm, b = 1.7 mm, L = 1.6 mm. The figure is the only source of these meanings; the drawing does not label every dimension, so the reading of b and L is an interpretation.
- **Ratings:** TCR +-50 ppm/C (page 2); +-1 % tolerance; 1 W with the 300 mm trace note; rated current I = sqrt(P/R) (page 3).
- **Not in the datasheet:** a four-terminal (Kelvin) version. Kelvin sensing with this part is done only by the pad layout.
