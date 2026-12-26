#!/usr/bin/env bash
# SPDX-License-Identifier: Apache-2.0
# Hardware checks (ADR-0012). Same script locally and in CI.
#   scripts/ci_hw.sh          run ERC, DRC, BOM export and the regeneration check on hw/kicad
# Needs: kicad-cli (KiCad 10.0.x). The regeneration check needs the venv (see pyproject.toml).
# A missing input is reported as NOT RUN, never as a pass.
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"
command -v kicad-cli >/dev/null || { echo "ERROR: kicad-cli not found" >&2; exit 2; }
kicad-cli version
OUT="${HW_CI_OUT:-$(mktemp -d)}"; mkdir -p "$OUT"
shopt -s nullglob globstar
sch=(hw/kicad/**/*.kicad_sch); pcb=(hw/kicad/**/*.kicad_pcb)
# Test data (hw/kicad/**/tests/data) are frozen analysis inputs, not stored boards: the 46 mm board kept for the plan 09 button analysis
# (plan 08 S6a) would fail the strict DRC of the stitched-<n>l profile. Dropped before the "nothing to check" test.
keep() { local f; for f in "$@"; do [[ "$f" == */tests/data/* ]] || printf '%s\n' "$f"; done; }
mapfile -t sch < <(keep "${sch[@]}"); mapfile -t pcb < <(keep "${pcb[@]}")
((${#sch[@]} + ${#pcb[@]})) || { echo "hw: NOT RUN - no .kicad_sch or .kicad_pcb file in hw/kicad"; exit 0; }
# The generated board (hw/kicad/board) has known, waived findings: the antenna keep-out overlaps (DEV-004,
# ADR-0003). Its checks go through the strict wrapper, which fails on every
# finding outside the waiver list (hw/kicad/board/known-open-violations.json). Every other file keeps the raw check.
hwq_total=0   # worst exit code of the plan 12 quality gate over all boards; used after the last step
# A finding (1) outranks a step that did not run (2); otherwise the larger code wins (standard hw-quality-rules.md section 6).
hwq_worse() { if (($1 == 1 || $2 == 1)); then echo 1; else echo $(($1 > $2 ? $1 : $2)); fi; }
STRICT=hw/kicad/gen/kicad_strict.py
is_product_board() { [[ "$1" == hw/kicad/board/* ]]; }   # the stored board (plan 18 S2)
for f in "${sch[@]}"; do
  echo "== ERC $f"
  if is_product_board "$f"; then
    SPIKE_ALLOW_KNOWN_OPEN=0 python3 "$STRICT" erc "$f" full --out "$OUT/$(basename "$f").erc.json"
  else
    kicad-cli sch erc --severity-all --exit-code-violations --output "$OUT/$(basename "$f").erc.rpt" "$f"
  fi
  kicad-cli sch export bom --output "$OUT/$(basename "$f" .kicad_sch).bom.csv" "$f"
done
for f in "${pcb[@]}"; do
  echo "== DRC $f"
  if is_product_board "$f"; then
    layers="$(python3 -I scripts/hwq/boardlayers.py "$f")"   # the waiver profile follows the copper layer count (plan 22 S3 item 8)
    SPIKE_ALLOW_KNOWN_OPEN=0 python3 "$STRICT" drc "$f" "stitched-${layers}l" --out "$OUT/$(basename "$f").drc.json"
    if [[ "$f" == hw/kicad/board/* ]]; then   # plan 08: no via in an SMD pad (owner answer 9), supply paths
      echo "== fab check and power check $f"
      python3 hw/kicad/gen/pcb_fabcheck.py --no-via-in-pad "$f" > "$OUT/$(basename "$f").fabcheck.json"
      python3 hw/kicad/gen/pcb_power_check.py "$f" "$OUT/$(basename "$f").power.json" > /dev/null
      python3 - "$OUT/$(basename "$f").power.json" <<'PY'
import json
import sys

nets = json.load(open(sys.argv[1], encoding="utf-8"))["nets"]
bad = [n for n, v in sorted(nets.items()) if not v["within_50mv"] or v.get("full_width_path") is False]
for n, v in sorted(nets.items()):
    print("   %-8s %s mV, full-width path %s" % (n, v["drop_mv"], v.get("full_width_path")))
sys.exit("power check FAILED: " + ", ".join(bad) if bad else 0)
PY
      # Plan 12 (Draft): quality gate on the schematic, the routing and the settings (docs/standards/hw-quality-rules.md),
      # then the strict DRC with scripts/hwq/rules/strict.kicad_dru. Both read the policy and the thresholds of scripts/hwq,
      # not the generators. REPORT-ONLY until the owner answers question 1 of plan 12: the result is printed and the exit
      # code is kept in `hwq_total`, but the job does not fail. HWQ_BLOCKING=1 makes it fail (after every step has run).
      echo "== quality gate $f (plan 12)"
      stem="${f%.kicad_pcb}"
      # The first live run of the netlist export is unproven (plan 12 S6). A failed export must not abort the script
      # (set -e): the gate then runs without --netlist, SQ-00 is NOT RUN and the gate exits 2.
      net_args=()
      if kicad-cli sch export netlist --format kicadsexpr --output "$OUT/$(basename "$stem").net" "$stem.kicad_sch"; then
        net_args=(--netlist "$OUT/$(basename "$stem").net")
      else
        echo "hw: netlist export FAILED for $stem.kicad_sch; SQ-00 is NOT RUN"
      fi
      # The waiver ceilings (DQ-05) are compared with the DRC report of THIS run, not a stored one.
      drc_report="$OUT/$(basename "$f").drc.json"
      # HW-009 reports: the DRC of the board as stored first (plan 21), else the newest finishing pass (plan 18 S2)
      [[ -f "$drc_report" ]] || drc_report=docs/verification/reports/hw-drc/drc_stored.json
      [[ -f "$drc_report" ]] || drc_report="$(printf '%s\n' docs/verification/reports/hw-drc/drc_pass*.json | sort -V | tail -1)"
      gate_rc=0
      python3 -I scripts/hwq/gate.py --policy scripts/hwq/policy/lumnal.json \
        --sch "$stem.kicad_sch" --pcb "$f" --pro "$stem.kicad_pro" --dru "$stem.kicad_dru" \
        ${net_args[@]+"${net_args[@]}"} --known-open hw/kicad/board/known-open-violations.json \
        --drc-profile "stitched-${layers}l" --drc-report "$drc_report" --out "$OUT/$(basename "$f").hwq.json" || gate_rc=$?
      # Plan 34: draft rules, report only until the owner decides (hw-quality-rules.md section 2a)
      python3 -I scripts/hwq/draft_rules.py --policy scripts/hwq/policy/lumnal-draft.json --sch "$stem.kicad_sch" --pcb "$f" \
        || echo "hw: draft rules NOT RUN for $f"
      drc_rc=0
      python3 -I scripts/hwq/drc_strict.py "$f" --allow hw/kicad/board/known-open-violations.json \
        --drc-profile "stitched-${layers}l" --out "$OUT/$(basename "$f").strict-drc.json" || drc_rc=$?
      # 1 = finding, 2 = not run; each command keeps its own code and both are printed.
      if ((gate_rc || drc_rc)); then
        echo "hw: quality gate for $f: gate.py exit $gate_rc, drc_strict.py exit $drc_rc (1 finding, 2 not run)"
        hwq_total=$(hwq_worse "$hwq_total" "$(hwq_worse "$gate_rc" "$drc_rc")")
      fi
    fi
  else
    kicad-cli pcb drc --severity-all --exit-code-violations --schematic-parity \
      --output "$OUT/$(basename "$f").drc.rpt" "$f"
  fi
done
if [[ -f hw/kicad/src/generate.py ]]; then
  echo "== regeneration check (committed files must equal generator output)"
  python3 hw/kicad/src/generate.py --check
else
  echo "hw: regeneration check NOT RUN - no hw/kicad/src/generate.py"
fi
echo "== supply windows (PC-1, draft)"
python3 -I hw/sim/scripts/supply_windows.py || echo "hw: PC-1 has findings (report only)"
echo "hw: reports in $OUT"
if ((hwq_total)); then
  if [[ "${HWQ_BLOCKING:-0}" == 1 ]]; then
    echo "hw: FAIL - quality gate exit $hwq_total (HWQ_BLOCKING=1)"
    exit "$hwq_total"
  fi
  echo "hw: quality gate exit $hwq_total is REPORT-ONLY (set HWQ_BLOCKING=1 to fail on it; plan 12 question 1)"
fi
