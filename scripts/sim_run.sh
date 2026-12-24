#!/usr/bin/env bash
# SPDX-License-Identifier: Apache-2.0
# Builds the firmware for the PC (native_sim) and starts it with the simulation panel in the
# browser (plan 32, SYS-037). Guide: docs/contributing/simulation.md.
# Usage: sim_run.sh [--check] [--build-only] [-- ARGUMENTS OF THE SIMULATION]
#   --check       build with ASan, UBSan and gcov in build-sim-check/, for the tests
#   --build-only  do not start it
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"
BUILD=build-sim
EXTRA=()
START=1
while [[ $# -gt 0 ]]; do
  case "$1" in
    --check) BUILD=build-sim-check; EXTRA=(-DCONFIG_ASAN=y -DCONFIG_UBSAN=y -DCONFIG_COVERAGE=y) ;;
    --build-only) START=0 ;;
    --) shift; break ;;
    *) echo "sim_run: unknown argument $1" >&2; exit 2 ;;
  esac
  shift
done
if [[ ! -d .west ]] || ! command -v west >/dev/null; then
  echo "sim_run: no west workspace. Do the setup in docs/contributing/simulation.md first." >&2
  exit 2
fi
ZEPHYR_TOOLCHAIN_VARIANT=host west build -b native_sim/native/64 -d "$BUILD" sw/app -- "${EXTRA[@]}"
if [[ $START -eq 1 ]]; then
  echo "== The panel: http://127.0.0.1:8081/ (stop with Ctrl+C)"
  # the settings stay in this file; a second simulation needs another one (plan 33 section 5.3)
  exec "$BUILD/zephyr/zephyr.exe" "--flash=$BUILD/flash.bin" "$@"
fi
