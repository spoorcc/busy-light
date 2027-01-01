#!/usr/bin/env bash
# SPDX-License-Identifier: Apache-2.0
# Mutation check of the power cap and the LED limiter (plan 13 S2, section 6) and of the flow input
# (plan 30 M1).
# For each patch listed in sw/app/tests/mutants/mutants.json: copy sw/app to a scratch folder, apply
# the patch there, run the test suite named for the mutant with Twister on native_sim, expect a
# FAILING suite, and print a table. The working tree is never changed. A baseline run of every
# suite on the unmodified copy must pass first, or a "killed" result would mean nothing.
# A mutant that does not build is NOT killed (a build error is not a test result).
#
# Usage: run_mutants.sh [--list] [--only NAME]...     Exit 0 all killed, 1 a survivor, a build
# error, a patch that does not apply or a failing baseline, 2 a missing tool or file.
# Environment: MUTANT_ROOT (repository root, default: this one), ZEPHYR_TOOLCHAIN_VARIANT (default
# host), MUTANT_TWISTER (the command that runs Twister, default "west twister").
set -euo pipefail
ROOT="${MUTANT_ROOT:-$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)}"
MUT_DIR="$ROOT/sw/app/tests/mutants"
LIST="$MUT_DIR/mutants.json"
export ZEPHYR_TOOLCHAIN_VARIANT="${ZEPHYR_TOOLCHAIN_VARIANT:-host}"
TWISTER="${MUTANT_TWISTER:-west twister}"

list_only=0
only=()
while [[ $# -gt 0 ]]; do
  case "$1" in
    --list) list_only=1 ;;
    --only) shift; [[ $# -gt 0 ]] || { echo "run_mutants: --only needs a name" >&2; exit 2; }; only+=("$1") ;;
    *) echo "run_mutants: unknown argument $1" >&2; exit 2 ;;
  esac
  shift
done

[[ -f "$LIST" ]] || { echo "run_mutants: MISSING $LIST" >&2; exit 2; }
# name<TAB>patch<TAB>suite, one line per mutant
mapfile -t ROWS < <(python3 -I - "$LIST" <<'PY'
import json
import sys

for m in json.load(open(sys.argv[1], encoding="utf-8"))["mutants"]:
    print(f"{m['name']}\t{m['patch']}\t{m['suite']}")
PY
)
if [[ $list_only -eq 1 ]]; then
  for row in "${ROWS[@]}"; do echo "${row%%$'\t'*}"; done
  exit 0
fi
command -v patch >/dev/null || { echo "run_mutants: MISSING tool: patch" >&2; exit 2; }

SCRATCH="$(mktemp -d)"
trap 'rm -rf "$SCRATCH"' EXIT

# Prints killed | survived | build_error | no_result for a Twister JSON report.
verdict() {
  python3 -I - "$1" <<'PY'
import json
import sys

try:
    data = json.load(open(sys.argv[1], encoding="utf-8"))
except (OSError, ValueError):
    print("no_result")
    raise SystemExit(0)
status = [
    str(tc.get("status", ""))
    for suite in data.get("testsuites", [])
    for tc in suite.get("testcases", [])
]
suite_status = [str(s.get("status", "")) for s in data.get("testsuites", [])]
if any(s == "failed" for s in status) or any(s == "failed" for s in suite_status):
    print("killed")
elif any(s == "error" for s in status + suite_status):
    print("build_error")
elif "passed" in status and set(status) <= {"passed", "skipped"}:  # a scenario can skip a case
    print("survived")
else:
    print("no_result")
PY
}

run_suite() { # <tree> <suite> <outdir>
  local tree="$1" suite="$2" out="$3"
  # shellcheck disable=SC2086
  (cd "$ROOT" && $TWISTER -T "$tree/sw/app/tests/$suite" -p native_sim/native/64 \
    -O "$out" --inline-logs >"$out.log" 2>&1) || true
  verdict "$out/twister.json"
}

fresh_copy() { # <dir>
  mkdir -p "$1/sw"
  cp -a "$ROOT/sw/app" "$1/sw/app"
  # the flow suites generate their corpus header with this script
  if [[ -f "$ROOT/scripts/flow_corpus_to_c.py" ]]; then
    mkdir -p "$1/scripts"
    cp "$ROOT/scripts/flow_corpus_to_c.py" "$1/scripts/"
  fi
  if [[ -f "$ROOT/scripts/update_key_to_c.py" ]]; then # for the suite image_sign
    mkdir -p "$1/scripts"
    cp "$ROOT"/scripts/{update_key_to_c,check_update_key}.py "$1/scripts/"
  fi
}

failures=0
ran=0
declare -A baseline_done
results=()

for row in "${ROWS[@]}"; do
  IFS=$'\t' read -r name patch suite <<<"$row"
  if [[ ${#only[@]} -gt 0 ]]; then
    keep=0
    for want in "${only[@]}"; do [[ "$want" == "$name" ]] && keep=1; done
    [[ $keep -eq 1 ]] || continue
  fi
  ran=$((ran + 1))
  if [[ -z "${baseline_done[$suite]:-}" ]]; then
    fresh_copy "$SCRATCH/base-$suite"
    base="$(run_suite "$SCRATCH/base-$suite" "$suite" "$SCRATCH/out-base-$suite")"
    baseline_done[$suite]=1
    if [[ "$base" != "survived" ]]; then # "survived" = every test passed
      results+=("BASELINE|$suite|baseline of the suite did not pass ($base)")
      failures=$((failures + 1))
      baseline_done[$suite]=bad
    fi
  fi
  if [[ "${baseline_done[$suite]}" == "bad" ]]; then
    results+=("$name|$suite|not run (baseline failed)")
    continue
  fi
  tree="$SCRATCH/m-$name"
  fresh_copy "$tree"
  if ! patch -p1 -s -d "$tree" <"$MUT_DIR/$patch" >"$tree.patchlog" 2>&1; then
    results+=("$name|$suite|PATCH DOES NOT APPLY")
    failures=$((failures + 1))
    continue
  fi
  verdict_now="$(run_suite "$tree" "$suite" "$SCRATCH/out-$name")"
  case "$verdict_now" in
    killed) results+=("$name|$suite|killed") ;;
    survived) results+=("$name|$suite|SURVIVED"); failures=$((failures + 1)) ;;
    build_error) results+=("$name|$suite|BUILD ERROR (not killed)"); failures=$((failures + 1)) ;;
    *) results+=("$name|$suite|NO RESULT"); failures=$((failures + 1)) ;;
  esac
done

if [[ $ran -eq 0 ]]; then
  echo "run_mutants: no mutant selected" >&2
  exit 2
fi
printf '%-34s %-18s %s\n' MUTANT SUITE RESULT
for r in "${results[@]}"; do
  IFS='|' read -r a b c <<<"$r"
  printf '%-34s %-18s %s\n' "$a" "$b" "$c"
done
if [[ $failures -gt 0 ]]; then
  echo "run_mutants: $failures problem(s); the suites do not kill every mutant" >&2
  exit 1
fi
echo "run_mutants: every mutant killed"
