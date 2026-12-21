# ESP32-C3 datasheet v2.5, read 2026-12-21

- **Source:** `https://documentation.espressif.com/esp32-c3_datasheet_en.pdf` (78 pages, "ESP32-C3 Series Datasheet v2.5"). Downloaded 2026-12-21; sha256 in `SHA256SUMS`.
- **Table 5-1, Absolute Maximum Ratings (page 55):** only "Input power pins: allowed input voltage -0.3 to 3.6 V". No GPIO or I/O absolute maximum is given. Footnote 1 refers to Section 2.5 (power pins), which gives no I/O limit either.
- **Table 5-2, Recommended Operating Conditions:** VDD3P3 and VDD3P3_CPU 3.0 to 3.6 V, typ 3.3 V.
- **Table 5-4, DC Characteristics (3.3 V, 25 C):** VIH 0.75 x VDD min to **VDD + 0.3 V max** (about 3.6 V); VIL 0.3 V min to 0.25 x VDD max. This is a DC input level, not an absolute maximum.
- **Digital IO pins** are powered by VDD3P3_CPU (Table 2-9).
- **Consequence:** the processor's own limit for a GPIO pin is not stated as an absolute maximum. The closest recorded figure is the VIH ceiling of VDD + 0.3 V.
