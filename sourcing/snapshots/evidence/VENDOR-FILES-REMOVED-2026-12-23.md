# Vendor documents removed from the working tree, 2026-12-23

Owner choice on 2026-12-23 (chat, question 2 of the decision list): remove the vendor PDF and HTML files from the
repository and keep their SHA-256 hashes and the records that cite them. ADR-0017 and `hw/evidence/README.md` say
vendor documents stay outside the repository.

The files stay in git history: the commits that added them are on `origin/claude/quirky-babbage-moz57s`. Removing them
from that history needs a rewritten branch and is a separate owner decision. The HTML files contain presigned storage
links with security tokens; those are not reproduced here and may have expired.

Records that cite a file keep its old path. Those paths no longer exist in the repository.

| File (path as it was) | SHA-256 | Bytes | Cited by (other files) |
|---|---|---|---|
| `sourcing/snapshots/evidence/c2-4u7-leads-2026-12-22/TaiyoYuden_EMK107ABJ475KA-T_C92758_22SA07_2023-12.pdf` | `d5f1e170062c289f7d27eef572524a67b0aee6bebfa487f0b8e2068d704f4065` | 511117 | sourcing/snapshots/evidence/c2-4u7-leads-2026-12-22/SHA256SUMS |
| `sourcing/snapshots/evidence/esd-diode-leads-2026-12-22/MCC_ESDSLC3V3D3B-TP_LCSC_C779170.pdf` | `91c04965cbc5218f065a92f70ecaa2fb26bc210fe84938780c610dd487a8460d` | 367647 | sourcing/snapshots/evidence/esd-diode-leads-2026-12-22/SHA256SUMS |
| `sourcing/snapshots/evidence/esd-diode-leads-2026-12-22/MCC_ESDSLC3V3D3B_rev3-6-12012020_cdn.pdf` | `d5c14b078942a539aa900bf69c876c6fe596354ca1f53bc2af81f1897d59a826` | 716468 | sourcing/snapshots/evidence/esd-diode-leads-2026-12-22/README.md sourcing/snapshots/evidence/esd-diode-leads-2026-12-22/SHA256SUMS |
| `sourcing/snapshots/evidence/esp32c3-ds-v2.5-2026-12-21/esp32-c3_datasheet_en_v2.5.pdf` | `fede706c39ce663c861136724ffe32dff3f1407fa7f2dac18bbd0d21f0634205` | 902304 | sourcing/snapshots/evidence/esp32c3-ds-v2.5-2026-12-21/SHA256SUMS |
| `sourcing/snapshots/evidence/h5vsd3b-2026-12-21/H5VSD3B_C20615806_datasheet_rev2.1.pdf` | `f78a7bf6f6607cbc04566af682fc0378d8ac2f6d46e34bca1829c224795c3275` | 225862 | sourcing/snapshots/evidence/h5vsd3b-2026-12-21/SHA256SUMS |
| `sourcing/snapshots/evidence/led-ws2812-leads-2026-12-22/OPSCO_SK6812-EC20_C2909058.pdf` | `d1cb5122035cf36a138e4d3a7e63f02ed77731cbd0bb5a689aaf8819ea7f8660` | 811998 | sourcing/snapshots/evidence/led-ws2812-leads-2026-12-22/README.md sourcing/snapshots/evidence/led-ws2812-leads-2026-12-22/SHA256SUMS |
| `sourcing/snapshots/evidence/led-ws2812-leads-2026-12-22/Worldsemi_WS2812C-2020-V1_C2976072.pdf` | `a4af6ef511cb2ec3d8e7d4513cdd5733a1812a1a1249aea7da05844a0a872f0c` | 630231 | sourcing/snapshots/evidence/led-ws2812-leads-2026-12-22/README.md sourcing/snapshots/evidence/led-ws2812-leads-2026-12-22/SHA256SUMS |
| `sourcing/snapshots/evidence/led-ws2812-leads-2026-12-22/Xinglight_XL-2020RGBC-SK6812B_C5349956.pdf` | `7c507169cd2887210f525ae123c1203ee9d29d26b59f91118ff3d852e382d2c1` | 1592806 | sourcing/snapshots/evidence/led-ws2812-leads-2026-12-22/README.md sourcing/snapshots/evidence/led-ws2812-leads-2026-12-22/SHA256SUMS |
| `sourcing/snapshots/evidence/shop-class-resistors-2026-12-21/jlc_c25879.html` | `a5f2ba4e973e108c7aac26d5f54e79742e2c3ad4b54d6cdcea87020f92b2c4a5` | 335310 | sourcing/snapshots/evidence/shop-class-resistors-2026-12-21/SHA256SUMS sourcing/snapshots/shop-class-resistors-2026-12-21.md |
| `sourcing/snapshots/evidence/shop-class-resistors-2026-12-21/jlc_c25905.html` | `78e438690f7f8ac9a5c332cd6d8ddc8e46a756079857dcc064ffc589a8592f5d` | 350633 | sourcing/snapshots/evidence/shop-class-resistors-2026-12-21/SHA256SUMS sourcing/snapshots/shop-class-resistors-2026-12-21.md |
| `sourcing/snapshots/evidence/shop-class-resistors-2026-12-21/lcsc_c25879.html` | `cc0ec448db696d8dcb2e6f5fe35f7dd29c4d04238aab53cfcb34376f39401a46` | 418093 | sourcing/snapshots/evidence/shop-class-resistors-2026-12-21/SHA256SUMS sourcing/snapshots/shop-class-resistors-2026-12-21.md |
| `sourcing/snapshots/evidence/shop-class-resistors-2026-12-21/lcsc_c25905.html` | `dd75519de8764a99f637ed94ef7fc9fa3ae3d0890f661a2acd725b84cccae68f` | 417365 | sourcing/snapshots/evidence/shop-class-resistors-2026-12-21/SHA256SUMS sourcing/snapshots/shop-class-resistors-2026-12-21.md |
| `sourcing/snapshots/evidence/ta-i-rlm12-2026-12-22/TRLM-120S032E_RLM12_2020-01-13.pdf` | `6f3e3568fbc984eff0e33b56bd7b67a29b05c0c06751f6b6058e31d32f5043d5` | 556369 | sourcing/snapshots/evidence/ta-i-rlm12-2026-12-22/SHA256SUMS |
| `sourcing/snapshots/evidence/tps25221-2026-12-22/SLVSDT3D_TPS25221_2019-12.pdf` | `b66c85ce8ef151d46a7ba074678ac5f06c1f694ea688b792ad0789aa3b766e17` | 1856569 | sourcing/snapshots/evidence/tps25221-2026-12-22/SHA256SUMS |
| `sourcing/snapshots/evidence/tps3808e-2026-12-22/TPS3808E_datasheet_ti.pdf` | `0ccb3a039bc61a3037f941bab28b0247417c8e98277eb41791cf4299799fee66` | 1399946 | sourcing/snapshots/evidence/tps3808e-2026-12-22/SHA256SUMS |
| `sourcing/snapshots/evidence/tvs-datasheets-2026-12-21/H3V3SD3B_C20615802_rev2.1.pdf` | `3f1a0dc7c56de1a0cb828a7591c42462022f11699fda44849cd92c949a079614` | 225958 | sourcing/snapshots/evidence/tvs-datasheets-2026-12-21/SHA256SUMS |
| `sourcing/snapshots/evidence/tvs-datasheets-2026-12-21/H5VHD3BC_C20615804_rev2.1.pdf` | `98c0da9ded87ecae096ecf599bae3bcccc4c10479ba1c3ed093cef154c725103` | 227328 | sourcing/snapshots/evidence/tvs-datasheets-2026-12-21/SHA256SUMS |
| `sourcing/snapshots/evidence/tvs-zener-datasheets-2026-12-22/BZT52C5V1S_C19077440_zhuhai_rev2.2.pdf` | `3d9882637a5b80be777b6d42817035de230997ffe42e6afd07792b32f5dcf617` | 307815 | sourcing/snapshots/evidence/tvs-zener-datasheets-2026-12-22/SHA256SUMS |
| `sourcing/snapshots/evidence/tvs-zener-datasheets-2026-12-22/PESD5V0S1BA_C19224_nexperia.pdf` | `6546e415b8885ea3790c91629034c6b4e5c6961d5fde734e55dfa479dd8dc49a` | 223015 | sourcing/snapshots/evidence/tvs-zener-datasheets-2026-12-22/SHA256SUMS |
| `sourcing/snapshots/evidence/wsk0612-kelvin-lead-2026-12-22/Vishay_WSK0612_end-of-life_C5128247.pdf` | `d9c78fc00288f3b0c4ba5e107025174a117d2c70031e4cb32ddb0ae2ecc8cd4c` | 116232 | sourcing/snapshots/evidence/wsk0612-kelvin-lead-2026-12-22/SHA256SUMS |
| `sourcing/snapshots/evidence/wsk0612-kelvin-lead-2026-12-22/Vishay_WSKW0612_rev2024-04-04_doc30332.pdf` | `de70ede250a90fb9ccbf3091c56a2fa432d8d372a5eda3bc89933d59a87f22d5` | 141531 | sourcing/snapshots/evidence/wsk0612-kelvin-lead-2026-12-22/README.md sourcing/snapshots/evidence/wsk0612-kelvin-lead-2026-12-22/SHA256SUMS |
