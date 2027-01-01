#!/usr/bin/env bash
# SPDX-License-Identifier: Apache-2.0
# Checks of the images for the ESP32-C3 and the ESP32-C6 without a board (plan 32 section 6, SYS-037).
# Usage: sim_target.sh [c3 | c6 | all]. CI runs c3 and c6 at the same time.
# ESP32-C3:
# 1. builds esp32c3_devkitm, prints its size, fails when code of the PC simulation is in it;
# 1b. builds the same image with the push receiver on, without Wi-Fi (plan 36 N15), and limits the
#    static RAM of src/net/. No device gets this image;
# 1c. the same with the poll of Jenkins on (plan 38 M17): limits its static RAM, and expects none of
#    its code in the other images. Both images must have the locks of the TLS library;
# 1d. the same with Wi-Fi (plan 39 6.3): the image for a development board, with the closed Wi-Fi
#    libraries of Espressif. west downloads them and checks their SHA-256. It checks the RAM, the
#    size, the options and the button (check_wifi_image.py). Nothing here runs the radio;
# 2. builds esp32c3_devkitc/esp32c3/qemu, runs it for 20 s in Espressif QEMU and expects the start
#    text of the power cap exactly once (it boots and does not reset);
# 3. the same with settings in the flash (SW-023): it must start the stored flow.
# ESP32-C6 (plan 41 step 3): the image of our board without and with Wi-Fi, with the same checks and the
# pins (check_pins.py); and a start of 20 s in QEMU, without the hardware random numbers.
# QEMU has no Wi-Fi, SPI, RMT or GPIO matrix: this shows nothing about LEDs, inputs or the network.
# Needs a west workspace. Downloads the pinned Zephyr SDK and QEMU once to $SIM_TOOLS
# (default ~/.cache/lumnal-sim), unless ZEPHYR_SDK_INSTALL_DIR / ESPRESSIF_QEMU_PATH are set.
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"
PART="${1:-all}"
case "$PART" in all | c3 | c6) ;; *) echo "sim_target: unknown part $PART" >&2; exit 2 ;; esac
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
  echo "sim_target: QEMU does not start (on Ubuntu it needs the packages libslirp0, libsdl2-2.0-0 and libpixman-1-0)" >&2
  exit 1
}
export ZEPHYR_TOOLCHAIN_VARIANT=zephyr

BIN="$ZEPHYR_SDK_INSTALL_DIR/gnu/riscv64-zephyr-elf/bin/riscv64-zephyr-elf-"

static_ram() { # OBJECT...
  "${BIN}size" -A "$@" | awk '$1 ~ /^\.(s?bss|s?data|noinit)/ { sum += $2 } END { print sum + 0 }'
}

no_simulation() { # BUILD
  local symbols
  if grep -q '^CONFIG_LUMNAL_SIM_PANEL=y' "$1/zephyr/.config"; then
    echo "sim_target: the simulation panel is on in the target image" >&2
    exit 1
  fi
  symbols="$("${BIN}nm" "$1/zephyr/zephyr.elf")"
  grep -q ' power_cap_zephyr_run$' <<<"$symbols" # the list is a real one
  if grep -E 'sim_state|sim_panel|sim_wifi|wifi_port_sim|led_driver_sim' <<<"$symbols"; then
    echo "sim_target: code of the PC simulation is in the target image" >&2
    exit 1
  fi
  echo "sim: no code of the PC simulation in $1"
}

console() { # BUILD UART: the USB connector of our board is not the one of a development board (SW-033)
  grep -q "zephyr,console = &$2;" "$1/zephyr/zephyr.dts" || { echo "sim_target: the console of $1 is not $2" >&2; exit 1; }
}

prepare_wifi() { # the closed Wi-Fi libraries, and the bootloader (plan 40): sw/app/sysbuild.conf
  west blobs fetch hal_espressif
  if ! grep -q "^MCUBOOT=$(git -C bootloader/mcuboot rev-parse HEAD)$" scripts/mcuboot_sim.sh; then
    echo "sim_target: scripts/mcuboot_sim.sh tests another revision of MCUboot" >&2
    exit 1
  fi
}

tls_locks() { # BUILD...: several threads use the TLS library (RV-052)
  local build
  for build in "$@"; do
    "${BIN}nm" "$build/zephyr/zephyr.elf" >"$build/names"
    if ! grep -q ' buffer_alloc_calloc_mutexed$' "$build/names"; then
      echo "sim_target: the TLS library has no locks in $build" >&2
      exit 1
    fi
  done
  echo "sim: the TLS library has its locks"
}

run_qemu() { # CHIP LOG SECONDS FLASH_IMAGE: one start and no reset
  local rc=0 starts
  timeout "$3" "$QEMU" -nographic -icount 3 -machine "$1" \
    -drive "file=$4,if=mtd,format=raw" </dev/null >"$2" 2>&1 || rc=$?
  starts="$(grep -c 'power cap started' "$2" || true)"
  if [[ $rc -ne 124 || $starts -ne 1 ]]; then
    cat "$2"
    echo "sim_target: expected one start in $3 s, got $starts (exit code $rc)" >&2
    exit 1
  fi
}

expect() { # LOG TEXT
  grep -qF "$2" "$1" || { cat "$1"; echo "sim_target: no '$2' in $1" >&2; exit 1; }
}

part_c6() {
  local options="push_check.conf;poll_check.conf;wifi_check.conf" board=esp32c6_devkitc/esp32c6/hpcore

  echo "== sim: ESP32-C6 image, with its size"
  west build -b $board -d build-c6 sw/app
  no_simulation build-c6
  console build-c6 usb_serial

  echo "== sim: ESP32-C6 image with Wi-Fi (build check only)"
  prepare_wifi
  west build --sysbuild -b $board -d build-c6-wifi sw/app -- "-Dapp_EXTRA_CONF_FILE=$options"
  python3 -I scripts/check_wifi_image.py build-c6-wifi "$BIN" sw/app/{prj,push_check,poll_check,wifi_check}.conf
  console build-c6-wifi/app usb_serial
  tls_locks build-c6-wifi/app
  python3 -I scripts/check_pins.py --dts build-c6/zephyr/zephyr.dts
  python3 -I scripts/check_pins.py --dts build-c6-wifi/app/zephyr/zephyr.dts
  scripts/flash_board.sh --check build-c6{,-wifi} # no image can write an eFuse
  python3 -I scripts/check_firmware_options.py build-c6{,-wifi/app}/zephyr/.config

  echo "== sim: ESP32-C6 image in QEMU, $RUN_S s"
  west build -b $board/qemu -d build-c6-qemu sw/app
  run_qemu esp32c6 build-c6-qemu/qemu.log "$RUN_S" build-c6-qemu/zephyr/flash_image.bin
  expect build-c6-qemu/qemu.log 'flow: flow default-status'
  expect build-c6-qemu/qemu.log 'stack_guard: stack guard on'
  echo "sim: the image booted once and ran for $RUN_S s without a reset"
}

if [[ "$PART" != c3 ]]; then part_c6; fi
if [[ "$PART" == c6 ]]; then exit 0; fi

echo "== sim: ESP32-C3 image (esp32c3_devkitm), with its size"
west build -b esp32c3_devkitm -d build-c3 sw/app
no_simulation build-c3

echo "== sim: ESP32-C3 image with the push receiver (build check only)"
NET_RAM_MAX=16384 # one thread (ADR-0047, plan 39 step 1); plan 36 section 4.8 gave 28672 for two
west build -b esp32c3_devkitm -d build-c3-push sw/app -- -DEXTRA_CONF_FILE=push_check.conf
net_ram="$(static_ram build-c3-push/CMakeFiles/app.dir/src/net/*.obj)"
echo "sim: static RAM of src/net/: $net_ram bytes of $NET_RAM_MAX"
if ((net_ram == 0 || net_ram > NET_RAM_MAX)); then
  echo "sim_target: the static RAM of src/net/ is not in its limit" >&2
  exit 1
fi

echo "== sim: ESP32-C3 image with the poll of Jenkins (build check only)"
POLL_RAM_MAX=20480 # plan 38 section 4.8: src/poll/ and the second area of the store
west build -b esp32c3_devkitm -d build-c3-poll sw/app -- \
  "-DEXTRA_CONF_FILE=push_check.conf;poll_check.conf"
store=CMakeFiles/app.dir/src/cfg/cfg_service.c.obj
poll_ram="$(static_ram build-c3-poll/CMakeFiles/app.dir/src/poll/*.obj)"
area_ram="$(($(static_ram "build-c3-poll/$store") - $(static_ram "build-c3-push/$store")))"
echo "sim: static RAM of src/poll/ and the second area: $poll_ram + $area_ram bytes of $POLL_RAM_MAX"
if ((poll_ram == 0 || area_ram <= 0 || poll_ram + area_ram > POLL_RAM_MAX)); then
  echo "sim_target: the static RAM of the poll is not in its limit" >&2
  exit 1
fi

echo "== sim: ESP32-C3 image with Wi-Fi (build check only)"
prepare_wifi
for build in build-c3-wifi build-c3-measure; do # a folder of a build without --sysbuild cannot be used
  [[ -d "$build/mcuboot" ]] || rm -rf "$build"
done
west build --sysbuild -b esp32c3_devkitm -d build-c3-wifi sw/app -- \
  "-Dapp_EXTRA_CONF_FILE=push_check.conf;poll_check.conf;wifi_check.conf"
python3 -I scripts/check_wifi_image.py build-c3-wifi "$BIN" sw/app/{prj,push_check,poll_check,wifi_check}.conf
west build --sysbuild -b esp32c3_devkitm -d build-c3-measure sw/app -- -Dapp_EXTRA_DTC_OVERLAY_FILE=dev_board.overlay \
  "-Dapp_EXTRA_CONF_FILE=push_check.conf;poll_check.conf;wifi_check.conf;measure.conf"
console build-c3 usb_serial
console build-c3-wifi/app usb_serial
console build-c3-measure/app uart0
scripts/flash_board.sh --check build-c3{,-push,-poll,-wifi,-measure} # no image can write an eFuse
python3 -I scripts/check_firmware_options.py build-c3{,-push,-poll,-wifi/app}/zephyr/.config
if grep -E '^CONFIG_LUMNAL_(MEASURE|DEVKIT_LED)=y' build-c3{,-push,-poll,-wifi/app}/zephyr/.config; then
  echo "sim_target: the measurement or the LED of a development board is in an image for the device" >&2
  exit 1
fi
if grep -E '^CONFIG_(LUMNAL_)?WIFI=y' build-c3/zephyr/.config; then
  echo "sim_target: Wi-Fi is in build-c3 before the memory was measured on a board (D121, D123)" >&2
  exit 1
fi

tls_locks build-c3-push build-c3-poll build-c3-wifi/app
poll_names="$("${BIN}nm" --defined-only build-c3-poll/CMakeFiles/app.dir/src/poll/*.obj \
  | awk '$2 == "T" { print "T " $3 }')"
poll_symbols="$("${BIN}nm" build-c3-poll/zephyr/zephyr.elf)"
grep -q ' T poll_thread_start$' <<<"$poll_symbols" # the code is really in this image

no_poll() { # BUILD...: the names are those of the image that has the code
  local build
  for build in "$@"; do
    if grep '^CONFIG_LUMNAL_POLL=y' "$build/zephyr/.config" \
      || "${BIN}nm" "$build/zephyr/zephyr.elf" | grep -wF "$poll_names"; then
      echo "sim_target: the poll of Jenkins is in $build" >&2
      exit 1
    fi
  done
  echo "sim: no poll of Jenkins in $*"
}

no_poll build-c3 build-c3-push
if grep '^CONFIG_LUMNAL_POLL_LOOPBACK=y' build-c3*/zephyr/.config; then
  echo "sim_target: an image for the ESP32-C3 permits a server on the device itself" >&2
  exit 1
fi

echo "== sim: ESP32-C3 image in QEMU, $RUN_S s"
west build -b esp32c3_devkitc/esp32c3/qemu -d build-qemu sw/app
no_poll build-qemu
flash=build-qemu/zephyr/flash_image.bin

run_qemu esp32c3 build-qemu/qemu.log "$RUN_S" "$flash"
expect build-qemu/qemu.log 'flow: flow default-status'
expect build-qemu/qemu.log 'stack_guard: stack guard on' # that it finds an overflow is a test on a board
echo "sim: the image booted once and ran for $RUN_S s without a reset"

# The address of cfg_partition in sw/app/boards/partitions.dtsi.
offset="$(sed -n 's/.*cfg_partition: partition@\([0-9a-f]*\).*/0x\1/p' sw/app/boards/partitions.dtsi)"
cp "$flash" build-qemu/flash_settings.bin
python3 -I scripts/sim_settings_image.py build-qemu/flash_settings.bin "$offset" level-gauge
run_qemu esp32c3 build-qemu/qemu_settings.log 5 build-qemu/flash_settings.bin
expect build-qemu/qemu_settings.log 'cfg: area 0: 0, number 1, sector 0'
expect build-qemu/qemu_settings.log 'flow: flow level-gauge'
echo "sim: the image started the stored flow"
