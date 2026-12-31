#!/usr/bin/env bash
# SPDX-License-Identifier: Apache-2.0
# The simulator of MCUboot with the flash of Lumnal (plan 40 S4, SYS-029): it stops an update, and the way
# back, at each flash step, starts again, and expects a complete firmware. It is the code of the bootloader
# on a PC: this shows nothing about the flash chip or a real power cut.
# mcuboot-sim-lumnal.patch adds our slots (448 blocks of 4096 bytes, writes of 4 bytes) and leaves the other
# devices out. The features are the options of sw/app/sysbuild.conf and sw/app/sysbuild/mcuboot.conf.
# Needs cargo, a C compiler and git. It downloads MCUboot, three files of Mbed TLS and the Rust packages of
# Cargo.lock. About 5 minutes.
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
WORK="${MCUBOOT_SIM_DIR:-$ROOT/build-mcuboot-sim}"
# The revision of zephyr/west.yml. scripts/sim_target.sh compares it.
MCUBOOT=725d63c9d5bc1bb572d802e7a768daf504186daf
FEATURES=sig-ecdsa,swap-offset,validate-primary-slot

fetch() { # URL REVISION FOLDER: one revision, without history
  git init -q "$3"
  git -C "$3" fetch -q --depth 1 "$1" "$2"
  git -C "$3" checkout -q FETCH_HEAD
}

command -v cargo >/dev/null || { echo "mcuboot_sim: NOT RUN - cargo is not installed" >&2; exit 2; }
SRC="$WORK/mcuboot"
rm -rf "$SRC"
mkdir -p "$SRC"
fetch https://github.com/zephyrproject-rtos/mcuboot "$MCUBOOT" "$SRC"
mbedtls="$(git -C "$SRC" ls-tree HEAD ext/mbedtls-3.6.0 | awk '{print $3}')"
fetch https://github.com/Mbed-TLS/mbedtls "$mbedtls" "$SRC/ext/mbedtls-3.6.0"
git -C "$SRC" apply "$ROOT/scripts/mcuboot-sim-lumnal.patch"
cd "$SRC/sim"
CARGO_TARGET_DIR="$WORK/target" cargo test --locked --release --features "$FEATURES" --test core \
  2>&1 | tee "$WORK/log"
# a test that does not exist does not fail
for name in basic_revert perm_with_fails revert_with_fails bad_secondary_slot; do
  grep -q "^test $name \.\.\. ok$" "$WORK/log" || { echo "mcuboot_sim: $name did not run" >&2; exit 1; }
done
