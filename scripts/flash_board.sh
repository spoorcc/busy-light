#!/usr/bin/env bash
# SPDX-License-Identifier: Apache-2.0
# Flash a build to a board with an ESP32-C3 or ESP32-C6 (plan 40 section 6.5, plan 41 step 4). It first
# refuses each image that can write an eFuse, or that has an option for secure boot or flash encryption:
# nobody can undo that. The search looks for the functions of the chip, for its registers and for names of
# the library. It finds the known ways; it is not a proof. Settings on the board stay. The chip comes from
# the build; esptool stops when another chip is on the port.
# Usage: flash_board.sh --check BUILD... | flash_board.sh BUILD PORT
# BUILD is a folder of `west build`, with or without --sysbuild.
# ESPTOOL (version 5) and OBJDUMP and NM name the tools.
set -euo pipefail

SDK_BIN="${ZEPHYR_SDK_INSTALL_DIR:-}/gnu/riscv64-zephyr-elf/bin/riscv64-zephyr-elf-"
OBJDUMP="${OBJDUMP:-${SDK_BIN}objdump}"
NM="${NM:-${SDK_BIN}nm}"
ESPTOOL="${ESPTOOL:-esptool}"
# ets_efuse_program and ets_efuse_write_key in the ROM; the registers EFUSE_CONF and EFUSE_CMD.
declare -A ADDRESSES=(
  [esp32c3]='\b0*(400006d4|400006dc|600088cc|600088d4)\b'
  [esp32c6]='\b0*(40000804|4000080c|600b09cc|600b09d4)\b'
)
declare -A WORDS=( # the same as data
  [esp32c3]='\xd4\x06\x00\x40|\xdc\x06\x00\x40|\xcc\x88\x00\x60|\xd4\x88\x00\x60'
  [esp32c6]='\x04\x08\x00\x40|\x0c\x08\x00\x40|\xcc\x09\x0b\x60|\xd4\x09\x0b\x60'
)
CHIP="" # of the build that is checked
NAMES=' [tTwW] \w*efuse\w*(write|burn|program)'
OPTIONS='^CONFIG_(SECURE_\w+|(ESP\w*_)?(SECURE_BOOT|FLASH_ENCRYPTION)\w*)=y'
TRAILERS=(0x1df000 0x39f000) # the last block of each slot
APP_AT=0x20000

refuse() {
  echo "flash_board: REFUSED: $*" >&2
  exit 1
}

check_image() { # FOLDER with zephyr.elf, zephyr.bin and .config
  local dir="$1" code names chip
  for file in zephyr.elf zephyr.bin .config; do
    [[ -s "$dir/$file" ]] || refuse "$dir/$file is missing"
  done
  chip="$(sed -n 's/^CONFIG_SOC_SERIES_\(ESP32C[36]\)=y$/\L\1/p' "$dir/.config")"
  [[ -n "$chip" && -n "${ADDRESSES[$chip]:-}" ]] || refuse "$dir is not for the ESP32-C3 or the ESP32-C6"
  [[ -z "$CHIP" || "$CHIP" == "$chip" ]] || refuse "$dir is for the $chip, and the bootloader for the $CHIP"
  CHIP="$chip"
  if grep -E "$OPTIONS" "$dir/.config" >&2; then
    refuse "$dir has an option that locks the chip"
  fi
  code="$("$OBJDUMP" -d "$dir/zephyr.elf")" || refuse "$dir: the code cannot be read"
  names="$("$NM" "$dir/zephyr.elf")" || refuse "$dir: the names cannot be read"
  # a search in nothing finds nothing
  grep -q '<z_cstart>:' <<<"$code" && grep -q ' z_cstart$' <<<"$names" || refuse "$dir: no code to search"
  if grep -E "${ADDRESSES[$CHIP]}" <<<"$code" >&2 || grep -E "$NAMES" <<<"$names" >&2 ||
    LC_ALL=C grep -qaP "${WORDS[$CHIP]}" "$dir/zephyr.bin"; then
    refuse "$dir can write an eFuse"
  fi
  echo "flash_board: $dir ($CHIP): no eFuse write found, no option that locks the chip"
}

check_build() {
  CHIP=""
  if [[ -d "$1/mcuboot" ]]; then
    check_image "$1/mcuboot/zephyr"
    check_image "$1/app/zephyr"
    [[ -s "$1/app/zephyr/zephyr.signed.bin" ]] || refuse "$1 has no signed file"
  else
    check_image "$1/zephyr"
  fi
}

if [[ "${1:-}" == --check && $# -ge 2 ]]; then
  shift
  for build in "$@"; do check_build "$build"; done
  exit 0
fi
if [[ $# -ne 2 || "$1" == -* ]]; then
  sed -n '8,10s/^# //p' "$0" >&2
  exit 2
fi
check_build "$1"
if [[ -d "$1/mcuboot" ]]; then
  files=(0x0 "$1/mcuboot/zephyr/zephyr.bin" "$APP_AT" "$1/app/zephyr/zephyr.signed.bin")
else
  files=(0x0 "$1/zephyr/zephyr.bin")
fi
# A version that was not confirmed leaves its trailer in the last block. The bootloader would then
# put the old image back over the one from USB.
for block in "${TRAILERS[@]}"; do
  "$ESPTOOL" --chip "$CHIP" --port "$2" erase-region "$block" 0x1000
done
"$ESPTOOL" --chip "$CHIP" --port "$2" write-flash "${files[@]}"
