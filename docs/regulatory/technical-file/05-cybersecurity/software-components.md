<!-- SPDX-License-Identifier: CC-BY-NC-SA-4.0 -->
# Software components of the ESP32-C3 image with Wi-Fi

- **Status:** Draft (assistant, 2026-12-26). It is a list by hand for a build check. It is **not** the software bill of materials of SYS-044: that one must come from a release build in a machine-readable form.
- **Image:** `build-c3-wifi` of `scripts/sim_target.sh`. No device uses it.
- **Source of the versions:** `west list` and `zephyr/module.yml` of the pinned workspace (`sw/west.yml`), read on 2026-12-26. The use of each library comes from the map file of the build.

| Component | Version (commit) | Origin | Licence as declared | Use |
|---|---|---|---|---|
| Zephyr | v4.5.0 | zephyrproject-rtos | Apache-2.0 | Operating system, IP stack, DHCP, DNS, mDNS, HTTP parser |
| hal_espressif | `cc81db00233a` | zephyrproject-rtos, from Espressif | Apache-2.0 | Chip support, WPA code |
| Mbed TLS | `c43f34b93797` | zephyrproject-rtos | Apache-2.0 or GPL-2.0-or-later | TLS 1.3 and TLS 1.2, certificates |
| TF-PSA-Crypto | `765af96a20a2` | zephyrproject-rtos | Apache-2.0 or GPL-2.0-or-later *(verify)* | Cryptography |
| Picolibc | `01254932e8e8` | zephyrproject-rtos | BSD and others *(verify)* | C library |

The closed libraries of Espressif in this image. West checks the SHA-256 when it downloads them.

| Library | Commit of the origin | SHA-256, first 16 digits | Use |
|---|---|---|---|
| `libnet80211.a` | `esp32-wifi-lib` `cde32e0a504e` | `d7ad3c16fc298738` | Wi-Fi |
| `libpp.a` | the same | `33c6dbd3d349594c` | Wi-Fi |
| `libmesh.a` | the same | `634c929e68b0a74d` | Linked by the library. The firmware does not use a mesh |
| `libcore.a` | the same | `2ab7647a83e8f55f` | Wi-Fi |
| `libphy.a` | `esp-phy-lib` `e37ecdc9c1e9` | `65d3591af8d982c6` | Radio |

Not known: the source code, the list of known weak points and the support period of the closed libraries. Nobody compared this list with a database of weak points.
