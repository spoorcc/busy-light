#!/usr/bin/env bash
# SPDX-License-Identifier: Apache-2.0
# Checks of the PC simulation (plan 32, SYS-037, TC-037). Same script locally and in CI.
# 1. The LED layout against the board file. 2. The simulation in a browser, built with ASan and
# UBSan, with messages over TLS (plan 36). 3. Coverage of the simulation code. 4. The ESP32-C3 image: no simulation code, boot in QEMU. 5. The same for the ESP32-C6.
# Needs: a C compiler, cmake, ninja, dtc, the packages in the simulation job of ci.yml, and Chromium for Playwright
# (python -m playwright install --with-deps chromium).
# Usage: ci_sim.sh [all | browser | target | target-c6]: "browser" is 1 to 3, "target" is 4, "target-c6" is 5. CI runs them at the
# same time; "all", the default, runs one after the other.
set -euo pipefail
PART="${1:-all}"
case "$PART" in all | browser | target | target-c6) ;; *) echo "ci_sim: unknown part $PART" >&2; exit 2 ;; esac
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

if [[ "$PART" != target* ]]; then
echo "== sim: LED layout against the board file"
python3 -m pytest -q scripts/tests/test_sim_led_layout.py
echo "== sim: build for the PC (ASan, UBSan, gcov)"
rm -rf build-sim-check
scripts/sim_run.sh --check --build-only
echo "== sim: the simulation in a browser"
# The simulation has fixed ports, so each test file gets a network of its own; most tests wait. The
# longest files start first.
LOGS="$(mktemp -d)"
export LOGS
run_file() {
  unshare -rn bash -c 'ip link set lo up && exec python3 -m pytest -q -p no:cacheprovider --durations=3 "$0"' \
    "$1" >"$LOGS/$(basename "$1").log" 2>&1
}
export -f run_file
unshare -rn true || {
  echo "ci_sim: no user namespaces. On Ubuntu: sudo sysctl -w kernel.apparmor_restrict_unprivileged_userns=0" >&2
  exit 1
}
RC=0
wc -c sw/app/sim_tests/test_*.py | sed '$d' | sort -rn | awk '{print $2}' |
  xargs -P 4 -I{} bash -c 'run_file "$1"' _ {} || RC=$?
for log in "$LOGS"/*.log; do
  echo "-- $(basename "$log" .log)"
  cat "$log"
done
[[ $RC -eq 0 ]] || { echo "ci_sim: a test file failed" >&2; exit 1; }
echo "== sim: coverage of the simulation code"
gcovr -r "$ROOT" --object-directory build-sim-check --filter "$ROOT/sw/app/src/sim/sim_panel.c" \
  --filter "$ROOT/sw/app/src/led_driver_sim.c" \
  --exclude-branches-by-pattern '^\s*LOG_(ERR|WRN|INF|DBG)\(' --txt --fail-under-line 90 \
  --fail-under-branch 80
fi
case "$PART" in
  all) scripts/sim_target.sh all ;;
  target) scripts/sim_target.sh c3 ;;
  target-c6) scripts/sim_target.sh c6 ;;
esac
