#!/usr/bin/env bash
# SPDX-License-Identifier: Apache-2.0
# Software checks. Same script locally and in CI.
# 1. Structural checks (no Zephyr needed): the LED choke point and the approved budget table.
# 2. Host compile of the pure C modules with -Wall -Wextra -Werror, and clang-tidy (sw/.clang-tidy).
# 3. Twister unit tests under sw/app/tests on native_sim, with gcov coverage, then again with the
#    sanitizers (ASan, LSan, UBSan). Coverage thresholds: 100 % statement and branch for led_out.c
#    and power_cap.c, 90 % statement and 80 % branch for the other files under sw/app/src that a
#    suite builds (verification-strategy.md; plan 13 section 6).
# 4. The application build for native_sim.
# The target build (esp32c3_devkitm) is NOT in CI: it needs the RISC-V toolchain (see
# docs/verification/reports/sw-target-build-*.md). The mutation check is a separate command
# (scripts/run_mutants.sh, about 15 minutes) and does not run here.
# A missing input is reported as NOT RUN, never as a pass.
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"
SRC=sw/app/src
PURE_C=(power_cap led_out)
TWISTER_OUT="${TWISTER_OUT:-$ROOT/twister-out}"

echo "== sw: structural checks"
python3 -I scripts/check_led_choke_point.py
python3 -I scripts/check_port_boundary.py
python3 -I scripts/check_power_budgets.py

echo "== sw: host compile of the pure C modules (-Wall -Wextra -Werror)"
CC="${CC:-gcc}"
for m in "${PURE_C[@]}"; do
  "$CC" -std=c11 -Wall -Wextra -Wconversion -Wpedantic -Werror -fsyntax-only -I "$SRC" "$SRC/$m.c"
done
# ADR-0041: the application layer is pure C too; it must compile without Zephyr (ports only).
"$CC" -std=c11 -Wall -Wextra -Wconversion -Wpedantic -Werror -fsyntax-only -I "$SRC" "$SRC/app/power_cap_app.c"
# Plan 30 (increment 1a): the pure flow modules, no Zephyr include (ADR-0042, plan 30 section 5.1).
FLOW_C=(flow/flow_hosts flow/flow_credentials)
for m in "${FLOW_C[@]}"; do
  "$CC" -std=c11 -Wall -Wextra -Wconversion -Wpedantic -Werror -fsyntax-only -I "$SRC" -I "$SRC/flow" "$SRC/$m.c"
done

echo "== sw: clang-tidy of the pure C modules"
if command -v clang-tidy >/dev/null; then
  for m in "${PURE_C[@]}"; do
    clang-tidy --config-file=sw/.clang-tidy "$SRC/$m.c" -- -std=c11 -I "$SRC"
  done
  clang-tidy --config-file=sw/.clang-tidy "$SRC/app/power_cap_app.c" -- -std=c11 -I "$SRC"
  for m in "${FLOW_C[@]}"; do
    clang-tidy --config-file=sw/.clang-tidy "$SRC/$m.c" -- -std=c11 -I "$SRC" -I "$SRC/flow"
  done
else
  echo "sw: clang-tidy NOT RUN - clang-tidy is not installed" >&2
  exit 1
fi

# Zephyr's pip step refuses to run outside a virtual environment.
if [[ -z "${VIRTUAL_ENV:-}" ]]; then
  python3 -m venv "$ROOT/.venv-sw"
  # shellcheck disable=SC1091
  source "$ROOT/.venv-sw/bin/activate"
fi
python3 -m pip install --quiet west gcovr
[[ -d .west ]] || west init -l sw
west update --narrow -o=--depth=1
west packages pip --install

if compgen -G "sw/app/tests/*/testcase.yaml" >/dev/null || compgen -G "sw/app/tests/*/sample.yaml" >/dev/null; then
  echo "== sw: twister with coverage"
  rm -rf "$TWISTER_OUT"
  west twister -T sw/app/tests -p native_sim/native/64 --inline-logs --enable-coverage \
    -O "$TWISTER_OUT"
  echo "== sw: coverage thresholds"
  # The hit count of the exhaustive led_out loops exceeds the default "suspicious" bound of gcovr
  # (2^31): the counters are 64 bit, so the bound is raised. The branches inside the Zephyr LOG_*
  # macros (log level and mode checks) are not application branches and are excluded; every other
  # gap counts.
  gcov_args=(-r "$ROOT" --object-directory "$TWISTER_OUT" --gcov-suspicious-hits-threshold 1000000000000000
    --exclude-branches-by-pattern '^\s*LOG_(ERR|WRN|INF|DBG)\(')
  for m in "${PURE_C[@]}"; do
    gcovr "${gcov_args[@]}" --filter "$ROOT/$SRC/$m.c" --txt --fail-under-line 100 \
      --fail-under-branch 100
  done
  # The other files that a suite builds from sw/app/src (power_cap_zephyr_run is excluded in the
  # source with GCOVR_EXCL_START: it never returns).
  gcovr "${gcov_args[@]}" --filter "$ROOT/$SRC/.*" --exclude "$ROOT/$SRC/(power_cap|led_out)\.c" \
    --exclude "$ROOT/$SRC/(main|led_driver_stub)\.c" --txt --fail-under-line 90 \
    --fail-under-branch 80
  # Plan 30 section 5.1: 100 % statement and branch for the flow host and slot functions (SW-014).
  gcovr "${gcov_args[@]}" --filter "$ROOT/$SRC/flow/flow_hosts\.c" --filter "$ROOT/$SRC/flow/flow_credentials\.c" \
    --txt --fail-under-line 100 --fail-under-branch 100
  echo "== sw: twister with sanitizers (ASan, LSan, UBSan)"
  west twister -T sw/app/tests -p native_sim/native/64 --inline-logs --enable-asan --enable-lsan \
    --enable-ubsan --timeout-multiplier 4 -O "$TWISTER_OUT-san"
else
  echo "sw: unit tests NOT RUN - no testcase.yaml under sw/app/tests"
fi
echo "== sw: application build for native_sim/native/64"
west build -b native_sim/native/64 sw/app --pristine
