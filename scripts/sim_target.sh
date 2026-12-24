#!/usr/bin/env bash
# SPDX-License-Identifier: Apache-2.0
# Checks of the ESP32-C3 image without a board (plan 32 section 6, SYS-037):
# 1. builds esp32c3_devkitm, prints its size, fails when code of the PC simulation is in it;
# 2. builds esp32c3_devkitc/esp32c3/qemu, runs it for 20 s in Espressif QEMU and expects the start
#    text of the power cap exactly once (it boots and does not reset).
# QEMU has no Wi-Fi, SPI, RMT or GPIO matrix: this shows nothing about LEDs, inputs or the network.
# Needs a west workspace. Downloads the pinned Zephyr SDK and QEMU once to $SIM_TOOLS
# (default ~/.cache/lumnal-sim), unless ZEPHYR_SDK_INSTALL_DIR / ESPRESSIF_QEMU_PATH are set.
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"
TOOLS="${SIM_TOOLS:-$HOME/.cache/lumnal-sim}"
RUN_S=20
SDK=1.0.1
SDK_URL="https://github.com/zephyrproject-rtos/sdk-ng/releases/download/v$SDK"
QEMU_TAG=esp-develop-9.2.2-20261109
QEMU_FILE=qemu-riscv32-softmmu-esp_develop_9.2.2_20261109-x86_64-linux-gnu.tar.xz

fetch() { # URL SHA256 FOLDER: download, check, unpack
  local file
  file="$(mktemp)"
  curl -sSL --fail --retry 3 -o "$file" "$1"
  echo "$2  $file" | sha256sum -c --quiet -
  mkdir -p "$3"
  tar -xf "$file" -C "$3"
  rm -f "$file"
}

if [[ ! -d .west ]] || ! command -v west >/dev/null; then
  echo "sim_target: no west workspace. Do the setup in docs/contributing/simulation.md first." >&2
  exit 2
fi
if [[ -z "${ZEPHYR_SDK_INSTALL_DIR:-}" ]]; then
  export ZEPHYR_SDK_INSTALL_DIR="$TOOLS/zephyr-sdk-$SDK"
  if [[ ! -d "$ZEPHYR_SDK_INSTALL_DIR/gnu/riscv64-zephyr-elf" ]]; then
    fetch "$SDK_URL/zephyr-sdk-${SDK}_linux-x86_64_minimal.tar.xz" \
      ca9bc0ff66fafca1dac9d592a36d953cf16d096a9d09b1c0357f021cf9f6a7eb "$TOOLS"
    fetch "$SDK_URL/toolchain_gnu_linux-x86_64_riscv64-zephyr-elf.tar.xz" \
      01750834c471fbdb335c1b8b8aee17010a1968938957db85640c366235771a38 "$ZEPHYR_SDK_INSTALL_DIR/gnu"
  fi
fi
if [[ -z "${ESPRESSIF_QEMU_PATH:-}" ]]; then
  export ESPRESSIF_QEMU_PATH="$TOOLS/$QEMU_TAG/qemu/bin"
  if [[ ! -x "$ESPRESSIF_QEMU_PATH/qemu-system-riscv32" ]]; then
    fetch "https://github.com/espressif/qemu/releases/download/$QEMU_TAG/$QEMU_FILE" \
      afa59465495295b8aa4f804768983fa30b0bbf33d0f68a047f9caa436b9164c0 "$TOOLS/$QEMU_TAG"
  fi
fi
QEMU="$ESPRESSIF_QEMU_PATH/qemu-system-riscv32"
"$QEMU" --version >/dev/null || {
  echo "sim_target: QEMU does not start (on Ubuntu it needs the package libslirp0)" >&2
  exit 1
}
export ZEPHYR_TOOLCHAIN_VARIANT=zephyr

echo "== sim: ESP32-C3 image (esp32c3_devkitm), with its size"
west build -b esp32c3_devkitm -d build-c3 sw/app
if grep -q '^CONFIG_LUMNAL_SIM_PANEL=y' build-c3/zephyr/.config; then
  echo "sim_target: the simulation panel is on in the target image" >&2
  exit 1
fi
symbols="$("$ZEPHYR_SDK_INSTALL_DIR/gnu/riscv64-zephyr-elf/bin/riscv64-zephyr-elf-nm" build-c3/zephyr/zephyr.elf)"
grep -q ' power_cap_zephyr_run$' <<<"$symbols" # the list is a real one
if grep -E 'sim_state|sim_panel|led_driver_sim' <<<"$symbols"; then
  echo "sim_target: code of the PC simulation is in the target image" >&2
  exit 1
fi
echo "sim: no code of the PC simulation in the target image"

echo "== sim: ESP32-C3 image in QEMU, $RUN_S s"
west build -b esp32c3_devkitc/esp32c3/qemu -d build-qemu sw/app
log=build-qemu/qemu.log
rc=0
timeout "$RUN_S" "$QEMU" -nographic -icount 3 -machine esp32c3 \
  -drive file=build-qemu/zephyr/flash_image.bin,if=mtd,format=raw </dev/null >"$log" 2>&1 || rc=$?
starts="$(grep -c 'power cap started' "$log" || true)"
if [[ $rc -ne 124 || $starts -ne 1 ]]; then
  cat "$log"
  echo "sim_target: expected one start in $RUN_S s, got $starts (exit code $rc)" >&2
  exit 1
fi
echo "sim: the image booted once and ran for $RUN_S s without a reset"
