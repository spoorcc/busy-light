#!/usr/bin/env bash
# SPDX-License-Identifier: Apache-2.0
# Checks of the PC simulation (plan 32, SYS-037, TC-037). Same script locally and in CI.
# 1. The LED layout against the board file. 2. The simulation in a browser, built with ASan and
# UBSan, with messages over TLS (plan 36). 3. Coverage of the simulation code. 4. The ESP32-C3 image: no simulation code, boot in QEMU.
# Needs: a C compiler, cmake, ninja, dtc, the packages in the simulation job of ci.yml, and Chromium for Playwright
# (python -m playwright install --with-deps chromium).
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"
if [[ -z "${VIRTUAL_ENV:-}" ]]; then
  python3 -m venv "$ROOT/.venv-sw"
  # shellcheck disable=SC1091
  source "$ROOT/.venv-sw/bin/activate"
fi
python3 -m pip install --quiet --require-hashes -r scripts/requirements-docs.txt # pytest, playwright
python3 -m pip install --quiet west gcovr
[[ -d .west ]] || west init -l sw
west update --narrow -o=--depth=1
west packages pip --install

echo "== sim: LED layout against the board file"
python3 -m pytest -q scripts/tests/test_sim_led_layout.py
echo "== sim: build for the PC (ASan, UBSan, gcov)"
rm -rf build-sim-check
scripts/sim_run.sh --check --build-only
echo "== sim: the simulation in a browser"
python3 -m pytest -q sw/app/sim_tests
echo "== sim: coverage of the simulation code"
gcovr -r "$ROOT" --object-directory build-sim-check --filter "$ROOT/sw/app/src/sim/sim_panel.c" \
  --filter "$ROOT/sw/app/src/led_driver_sim.c" \
  --exclude-branches-by-pattern '^\s*LOG_(ERR|WRN|INF|DBG)\(' --txt --fail-under-line 90 \
  --fail-under-branch 80
scripts/sim_target.sh
