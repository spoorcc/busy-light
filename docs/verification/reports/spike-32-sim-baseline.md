# Spike 32 (simulation baseline): software tests and build on native_sim

- **Date:** 2026-12-19
- **Plan:** `docs/plans/32-spike-jenkins-tls-ram.md`, section 2a
- **Scope:** the host simulation only. No chip, no kit, no TLS handshake over Wi-Fi. This report does not close any spike
  measurement M1 to M5. It records the software baseline the spike runs on.
- **Source:** branch `claude/gracious-meitner-nlywab` at commit `7a64d04` or later (the commit of plan 32), cloned into a
  workspace outside the repository (`/home/user/zephyrws`).
- **Toolchain:** Zephyr v4.5.0 (the pin of `sw/west.yml`), Zephyr commit `41d10b597304` as reported by twister, host GNU
  toolchain (`ZEPHYR_TOOLCHAIN_VARIANT=host`), Ninja, west v1.5.0.

## Commands and results

| Command | Result |
|---------|--------|
| `west twister -T sw/sw/app/tests -p native_sim/native/64 --inline-logs` | 4 of 4 configurations passed; 109 of 109 test cases passed; 0 failed, 0 errored |
| `west build -b native_sim/native/64 sw/sw/app --pristine` | built and linked (116 of 116 steps) |

Per suite (the case counts of `sw/app/tests/README.md`): `power_cap` 59, `led_out` 20, `power_cap_app` 12,
`power_cap_zephyr` 18. The twister run includes the `power_cap_zephyr` adapter suite, which the host-only shim could
not run earlier.

## Not run

- Coverage and sanitizers of `scripts/ci_sw.sh` (steps 3, the gcov and ASan/LSan/UBSan runs) and the mutation check.
- clang-tidy and the other checks of CI step 5 and later.
- The ESP32-C3 build (`esp32c3_devkitm`): no RISC-V toolchain.
- Anything on a chip: flash and RAM, heap under load, TLS over Wi-Fi, entropy state, LED output on a ring.

## Reading

The software passes its host tests on the pinned Zephyr release. This does not show that the firmware runs on the
ESP32-C3. It is the input to spike 32; the spike gates M1, M4 and M5 stay open.
