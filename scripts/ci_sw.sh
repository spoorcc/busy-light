#!/usr/bin/env bash
# SPDX-License-Identifier: Apache-2.0
# Software checks. Same script locally and in CI.
# 1. Structural checks (no Zephyr needed): the LED choke point and the approved budget table.
# 2. Host compile of the pure C modules with -Wall -Wextra -Werror, and clang-tidy (sw/.clang-tidy).
# 3. Twister unit tests under sw/app/tests on native_sim, with gcov coverage, then again with the
#    sanitizers (ASan, LSan, UBSan). Coverage thresholds: 100 % statement and branch for led_out.c,
#    power_cap.c, net_limit.c, http_request.c, push_body.c and push_http.c of src/net, the pure files of src/poll and src/update, and the core of the settings
#    store (cfg_store.c, cfg_records.c, crc32.c), 90 % statement and 80 % branch for the other files under sw/app/src that a
#    suite builds (verification-strategy.md; plan 13 section 6).
# 4. The application build for native_sim.
# The flow format has its own checks after step 2: the validator is built for the host and compared
# with the corpus, the annex and the JSON schema (plan 30 T23, T25, T31).
# The target build (esp32c3_devkitm) is NOT in CI: it needs the RISC-V toolchain (see
# docs/verification/reports/sw-target-build-*.md). The mutation check is a separate command
# (scripts/run_mutants.sh, about 15 minutes) and does not run here.
# A missing input is reported as NOT RUN, never as a pass.
# Usage: ci_sw.sh [all | unit | sanitize [N/M]]. CI runs "unit" and the halves of "sanitize" at the
# same time; "all", the default, runs both one after the other.
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"
PART="${1:-all}"
SUBSET="${2:-1/1}"
case "$PART" in all | unit | sanitize) ;; *) echo "ci_sw: unknown part $PART" >&2; exit 2 ;; esac
SRC=sw/app/src
PURE_C=(button/button device_pattern reset power_cap led_out frame_mux crc32 cfg/cfg_store cfg/cfg_records wifi/wifi_plan wifi/wifi_record
  wifi/captive_dns wifi/radio_limit net/push_body net/text_out web/web_json web/web_login
  poll/connection poll/jenkins_body poll/poll_plan update/image_check update/update_rx update/update_confirm update/update_record)
# Flow modules (plan 30): FULL_FLOW needs 100 % statements and branches, the others 90 % and 80 %.
FULL_FLOW=(flow_parse flow_validate flow_hosts flow_nodes_logic flow_engine flow_fx flow_safety)
FLOW_C=("${FULL_FLOW[@]}" flow_desc flow_export flow_credentials)
for m in "${FLOW_C[@]}"; do PURE_C+=("flow/$m"); done
TWISTER_OUT="${TWISTER_OUT:-$ROOT/twister-out}"

if [[ "$PART" != sanitize ]]; then
echo "== sw: structural checks"
python3 -I scripts/check_led_choke_point.py
python3 -I scripts/check_power_budgets.py

echo "== sw: host compile of the pure C modules (-Wall -Wextra -Werror)"
CC="${CC:-gcc}"
for m in "${PURE_C[@]}"; do
  "$CC" -std=c11 -Wall -Wextra -Wconversion -Wpedantic -Werror -fsyntax-only -I "$SRC" "$SRC/$m.c"
done

echo "== sw: clang-tidy of the pure C modules"
if command -v clang-tidy >/dev/null; then
  for m in "${PURE_C[@]}"; do
    clang-tidy --config-file=sw/.clang-tidy "$SRC/$m.c" -- -std=c11 -I "$SRC"
  done
else
  echo "sw: clang-tidy NOT RUN - clang-tidy is not installed" >&2
  exit 1
fi

echo "== sw: flow format (host build of the validator)"
FLOW_CLI="$(CFLAGS_EXTRA="-g -fsanitize=address,undefined -fno-sanitize-recover=all" \
  scripts/build_flow_tools.sh "$TWISTER_OUT-flow-tools")"
python3 -I scripts/check_flow_corpus.py "$FLOW_CLI"
python3 -I scripts/check_flow_annex.py "$FLOW_CLI"
python3 -I scripts/check_flow_presets.py "$FLOW_CLI"
python3 scripts/flow_lin16.py --check
fi

# Zephyr's pip step refuses to run outside a virtual environment.
if [[ -z "${VIRTUAL_ENV:-}" ]]; then
  python3 -m venv "$ROOT/.venv-sw"
  # shellcheck disable=SC1091
  source "$ROOT/.venv-sw/bin/activate"
fi
python3 -m pip install --quiet west gcovr
python3 -m pip install --quiet -r scripts/requirements-ci.txt
if [[ "$PART" != sanitize ]]; then python3 scripts/check_flow_schema.py; fi
[[ -d .west ]] || west init -l sw
west update --narrow -o=--depth=1
west packages pip --install

if [[ "$PART" != sanitize ]]; then
echo "== sw: host compile and clang-tidy of http_request.c, push_http.c and poll_http.c (they need http_parser of Zephyr)"
ZEPHYR_INCLUDE="$(west topdir)/zephyr/include"
for m in net/http_request net/push_http poll/poll_http; do
  "$CC" -std=c11 -Wall -Wextra -Wconversion -Wpedantic -Werror -fsyntax-only -I "$SRC" \
    -isystem "$ZEPHYR_INCLUDE" "$SRC/$m.c"
  clang-tidy --config-file=sw/.clang-tidy "$SRC/$m.c" -- -std=c11 -I "$SRC" \
    -isystem "$ZEPHYR_INCLUDE"
done
fi

if compgen -G "sw/app/tests/*/testcase.yaml" >/dev/null || compgen -G "sw/app/tests/*/sample.yaml" >/dev/null; then
  if [[ "$PART" != sanitize ]]; then
  echo "== sw: twister with coverage"
  rm -rf "$TWISTER_OUT"
  west twister -T sw/app/tests -p native_sim/native/64 --inline-logs --enable-coverage \
    -O "$TWISTER_OUT"
  echo "== sw: coverage thresholds"
  # The hit count of the exhaustive led_out loops exceeds the default "suspicious" bound of gcovr
  # (2^31): the counters are 64 bit, so the bound is raised. The branches inside the Zephyr LOG_*
  # macros (log level and mode checks) are not application branches and are excluded; every other
  # gap counts.
  # The data of all suites is read one time, because that takes half a minute; each threshold then
  # reads the result. Not two gcovr at the same time on one folder: they lose data.
  gcovr -r "$ROOT" --object-directory "$TWISTER_OUT" --gcov-suspicious-hits-threshold 1000000000000000 \
    --exclude-branches-by-pattern '^\s*LOG_(ERR|WRN|INF|DBG)\(' --merge-mode-functions separate \
    --filter "$ROOT/$SRC/.*" --json "$TWISTER_OUT/coverage.json"
  gcov_args=(-r "$ROOT" -a "$TWISTER_OUT/coverage.json" --merge-mode-functions separate)
  for m in button/button device_pattern power_cap led_out frame_mux crc32 cfg/cfg_store cfg/cfg_records net/http_request net/push_body net/push_http net/net_limit net/text_out wifi/wifi_plan wifi/wifi_record wifi/captive_dns wifi/radio_limit web/web_json web/web_login \
    poll/connection poll/jenkins_body poll/poll_http poll/poll_plan poll/poll_lookup poll/poll_clock update/image_check update/update_rx update/update_confirm update/update_record \
    "${FULL_FLOW[@]/#/flow/}"; do
    gcovr "${gcov_args[@]}" --filter "$ROOT/$SRC/$m.c" --txt --fail-under-line 100 \
      --fail-under-branch 100
  done
  # The other files that a suite builds from sw/app/src (power_cap_zephyr_run is excluded in the
  # source with GCOVR_EXCL_START: it never returns).
  gcovr "${gcov_args[@]}" --filter "$ROOT/$SRC/.*" --exclude "$ROOT/$SRC/(button/button|device_pattern|power_cap|led_out|frame_mux|crc32)\.c" \
    --exclude "$ROOT/$SRC/cfg/cfg_(store|records)\.c" --exclude "$ROOT/$SRC/net/(http_request|push_body|push_http|net_limit|text_out)\.c" \
    --exclude "$ROOT/$SRC/(wifi/(wifi_plan|wifi_record|captive_dns|radio_limit)|web/web_(json|login))\.c" \
    --exclude "$ROOT/$SRC/poll/(connection|jenkins_body|poll_http|poll_plan|poll_lookup|poll_clock)\.c" \
    --exclude "$ROOT/$SRC/update/(image_check|update_rx|update_confirm|update_record)\.c" \
    --exclude "$ROOT/$SRC/flow/flow_(parse|validate|hosts|nodes_logic|engine|fx|safety)\.c" \
    --exclude "$ROOT/$SRC/(main|led_driver_stub)\.c" --exclude "$ROOT/$SRC/sim/.*" --txt --fail-under-line 90 \
    --fail-under-branch 80
  # Simulation code has its own gate, so it cannot lift the figure of the product code (plan 32).
  # sim_panel.c and led_driver_sim.c are measured in scripts/ci_sim.sh.
  gcovr "${gcov_args[@]}" --filter "$ROOT/$SRC/sim/sim_(state|jenkins|wifi)\.c" --txt --fail-under-line 90 \
    --fail-under-branch 80
  fi
  if [[ "$PART" != unit ]]; then
  echo "== sw: twister with sanitizers (ASan, LSan, UBSan), part $SUBSET"
  west twister -T sw/app/tests -p native_sim/native/64 --inline-logs --enable-asan --enable-lsan \
    --enable-ubsan --timeout-multiplier 4 --subset "$SUBSET" -O "$TWISTER_OUT-san"
  fi
else
  echo "sw: unit tests NOT RUN - no testcase.yaml under sw/app/tests"
fi
if [[ "$PART" != sanitize ]]; then
echo "== sw: application build for native_sim/native/64"
west build -b native_sim/native/64 sw/app --pristine
fi
