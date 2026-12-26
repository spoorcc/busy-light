#!/usr/bin/env bash
# SPDX-License-Identifier: Apache-2.0
# Build the Order package from a board (plan 08 sections 4.5 and 4.6; HW-008, HW-009).
#   scripts/fab.sh [--release-tag <tag>] <board.kicad_pcb> <out dir>
# Board identity (plan 21, HW-024, ADR-0034): the revision is computed from git (scripts/fab_identity.py) and stamped
# into a work copy of the board folder; the panel and the Gerbers are made from that copy, the other gates read the
# stored board. Only a clean build of an annotated hw-x.y.z tag on main, given as --release-tag (or FAB_RELEASE_TAG),
# with its release record and every gate passed is orderable; any other package gets NOT-FOR-ORDER.txt. Orderable
# does not change the exit code.
# Needs: kicad-cli and KiCad's Python (pcbnew) 10.0.x, KiKit 1.8.1, numpy and scipy (scripts/requirements-fab.txt), git.
# The schematic <board>.kicad_sch must be next to the board (strict ERC, assembly BOM fields, full BOM).
# Every step runs even when an earlier one fails, so the package shows all findings. Exit codes: 0 every gate
# passed; 1 a gate failed (strict ERC or DRC, pcb_fabcheck with no via in SMD pads, power check, placement rules,
# copper checks, panel tab check, fab_check); 2 a tool or an
# input is missing, or the panel or the order files could not be made. The out dir must be empty or new.
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
STRICT="$ROOT/hw/kicad/gen/kicad_strict.py"
FABCHECK="$ROOT/hw/kicad/gen/pcb_fabcheck.py"
POWER="$ROOT/hw/kicad/gen/pcb_power_check.py"
LAYOUT="$ROOT/hw/kicad/gen/pcb_layout_check.py"
LAYOUT_GATE="$ROOT/scripts/layout_gate.py"
PRESET="$ROOT/scripts/panel.json"
MISSING_LCSC="$ROOT/sourcing/waivers/fab_missing_lcsc.txt"
# Owner waivers for must-place parts without an LCSC number (fab_check MUST_PLACE; RV-016 row 1). Only the owner adds lines.
OWNER_WAIVERS="$ROOT/sourcing/waivers/fab_owner_waivers.txt"
# Mechanical azimuths of the panel tabs (scripts/panel_tabs.py explains the choice and the checks).
# Equal to hw/kicad/gen/pcb_rules.py TAB_AZIMUTHS (the placer keeps the LED capacitors away from these).
TAB_AZIMUTHS="${TAB_AZIMUTHS:-105,217.5,285,330}"

die() { echo "fab: $*" >&2; exit 2; }
release_tag="${FAB_RELEASE_TAG:-}"
if [[ "${1:-}" == "--release-tag" ]]; then
  (($# >= 2)) || die "usage: scripts/fab.sh [--release-tag <tag>] <board.kicad_pcb> <out dir>"
  release_tag="$2"
  shift 2
fi
(($# == 2)) || die "usage: scripts/fab.sh [--release-tag <tag>] <board.kicad_pcb> <out dir>"
[[ -f "$1" && "$1" == *.kicad_pcb ]] || die "board not found: $1"
board="$(cd "$(dirname "$1")" && pwd)/$(basename "$1")"
# One board, no profile (plan 20): a board of another outline is refused by the panel step (panel_tabs.py radius check).
sch="${board%.kicad_pcb}.kicad_sch"
[[ -f "$sch" ]] || die "schematic not found next to the board: $sch"
if [[ -e "$2" && -n "$(ls -A "$2")" ]]; then die "out dir is not empty: $2"; fi
for tool in kicad-cli python3 git; do command -v "$tool" >/dev/null || die "$tool not found"; done
python3 -c 'import pcbnew, kikit' 2>/dev/null || die "pcbnew or kikit is not importable by python3"
cd "$ROOT"
rel() { realpath --relative-to="$ROOT" "$1"; } # repository-relative paths in reports and the manifest
board_rel="$(rel "$board")"
sch_rel="$(rel "$sch")"
stem="$(basename "${board%.kicad_pcb}")"
work="$(mktemp -d)"
trap 'rm -rf "$work"' EXIT

# 0. Board identity, before the out dir exists (an untracked out dir in the checkout must not count as a change).
python3 scripts/fab_identity.py revision --repo "$ROOT" --board "$board" --release-tag "$release_tag" --json \
  >"$work/revision.json" || die "the revision could not be read (scripts/fab_identity.py revision)"
hw_text="$(python3 -c 'import json,sys; print(json.load(open(sys.argv[1]))["text"])' "$work/revision.json")"
python3 scripts/fab_identity.py stamp --repo "$ROOT" --board "$board" --out "$work/stamped" --text "$hw_text" \
  >/dev/null || die "the board could not be stamped with '$hw_text' (scripts/fab_identity.py stamp)"
stamped="$work/stamped/$stem.kicad_pcb"
mkdir -p "$2"
out="$(cd "$2" && pwd)"
cp "$stamped" "$out/stamped_$stem.kicad_pcb"

failed=()
blocked=()
# run NAME LOG CMD...: run a step, keep its output in LOG (in the package) and on the console.
run() {
  local name="$1" log="$2" rc=0
  shift 2
  echo "== $name"
  "$@" >"$log" 2>&1 || rc=$?
  cat "$log"
  if ((rc != 0)); then
    echo "   -> $name: exit $rc"
    failed+=("$name")
  fi
  return $rc
}
kikit() { python3 -m kikit.ui "$@" 2>&1 | grep -v -e 'Debug: Adding duplicate image handler' -e 'swig/python detected a memory leak'; return "${PIPESTATUS[0]}"; }

kicad_version="$(kicad-cli version)"
kikit_version="$(python3 -c 'import kikit; print(kikit.__version__)')"
git_describe="$(python3 -c 'import json,sys; print(json.load(open(sys.argv[1]))["describe"])' "$work/revision.json")"
echo "fab: board $board_rel, KiCad $kicad_version, KiKit $kikit_version, source $git_describe, board text 'lumnal $hw_text'"

# 1. Strict gate of the board (profile and waivers as in scripts/ci_hw.sh) and the fabricator minimums.
run "strict ERC" "$out/erc.txt" env SPIKE_ALLOW_KNOWN_OPEN=0 python3 "$STRICT" erc "$sch_rel" full --out "$out/erc.json" || true
layers="$(python3 -I scripts/hwq/boardlayers.py "$board_rel")"   # the waiver profile follows the copper layer count (plan 22 S3 item 8)
run "strict DRC" "$out/drc.txt" env SPIKE_ALLOW_KNOWN_OPEN=0 python3 "$STRICT" drc "$board_rel" "stitched-${layers}l" --out "$out/drc.json" || true
# The ordered board is the stamped copy: its strict DRC must equal the stored board's (plan 21; only drc-parity decides,
# the findings themselves are counted by the step above).
echo "== strict DRC of the stamped board"
env SPIKE_ALLOW_KNOWN_OPEN=0 python3 "$STRICT" drc "$stamped" "stitched-${layers}l" --out "$out/drc_stamped.json" \
  >"$work/drc_stamped.txt" 2>&1 || true
rc=0
python3 scripts/fab_identity.py drc-parity "$out/drc.json" "$out/drc_stamped.json" || rc=$?
if ((rc == 1)); then failed+=("stamped DRC"); elif ((rc != 0)); then blocked+=("stamped DRC"); fi
echo "== pcb_fabcheck"
rc=0
python3 "$FABCHECK" --no-via-in-pad "$board_rel" >"$out/pcb_fabcheck.json" || rc=$?     # owner answer 9: no via in pad
cat "$out/pcb_fabcheck.json"
((rc == 0)) || { echo "   -> pcb_fabcheck: exit $rc"; failed+=("pcb_fabcheck"); }
# Supply nets: drop within the analyst's 50 mV and no thin track in the current path (full_width_path; batch p1b7).
echo "== power check"
rc=0
python3 "$POWER" "$board_rel" "$out/power_check.json" >/dev/null || rc=$?
((rc == 0)) || die "power check did not run (exit $rc)"
python3 - "$out/power_check.json" <<'PY' || failed+=("power check")
import json
import sys

nets = json.load(open(sys.argv[1], encoding="utf-8"))["nets"]
bad = []
for n, v in sorted(nets.items()):
    print("   %-8s %s mV, full-width path %s" % (n, v["drop_mv"], v.get("full_width_path")))
    if not v["within_50mv"] or v.get("full_width_path") is False:
        bad.append(n)
ip = json.load(open(sys.argv[1], encoding="utf-8")).get("input_path")
if ip:  # HW-017 amendment 2026-11-22: J1 to U7 at most budget_mv at 1.5 A with R22 at its 10 mohm maximum
    print("   J1 to U7: %s mV copper; with R22 10 mohm %s mV (budget %s mV), 20 mohm %s mV"
          % (ip["copper_drop_mv"], ip["drop_with_r22_10_mohm_mv"], ip["budget_mv"], ip["drop_with_r22_20_mohm_mv"]))
    if not ip["within_budget"]:
        bad.append("J1 to U7")
sys.exit(1 if bad else 0)
PY

# Placement rules on the board (ADR-0016 proximity, plan 08 input path; RV-016 rows 11 and 12: the placer can keep a seed
# that misses a rule).
echo "== placement rules"
rc=0
python3 "$LAYOUT" "$board_rel" --json "$out/layout_rules.json" >/dev/null || rc=$?
((rc == 2)) && die "placement rule check could not measure every rule (exit 2)"
# Plan 11 S3: the labels come from layout_gate.py. A missed rule is "placement rules", a failed copper check is
# "copper checks". Exit 1 with no label (unreadable JSON) still fails the package.
if ((rc != 0)); then
  n_labels=0
  while IFS= read -r label; do
    [[ -n "$label" ]] || continue
    echo "   -> $label: layout check exit $rc"
    failed+=("$label")
    n_labels=$((n_labels + 1))
  done < <(python3 -I "$LAYOUT_GATE" < "$out/layout_rules.json" || true)
  ((n_labels > 0)) || failed+=("layout check")
fi

# 2. Panel: tab annotations on a copy of the board, then KiKit (scripts/panel.json).
mkdir -p "$work/tabbed" "$work/panel" "$work/fab"
for ext in kicad_pro kicad_dru; do
  if [[ -f "${stamped%.kicad_pcb}.$ext" ]]; then cp "${stamped%.kicad_pcb}.$ext" "$work/tabbed/"; fi
done
echo "== panel tabs ($TAB_AZIMUTHS deg)"
rc=0
python3 scripts/panel_tabs.py "$stamped" "$work/tabbed/$stem.kicad_pcb" --azimuths "$TAB_AZIMUTHS" \
  --report "$out/panel_tabs.json" >/dev/null || rc=$?
python3 -c 'import json,sys; d=json.load(open(sys.argv[1])); print(d["verdict"]); [print("  " + f) for f in d["failures"]]' \
  "$out/panel_tabs.json" || rc=2
((rc == 0)) || { echo "   -> panel tabs: exit $rc"; failed+=("panel tabs"); }
cp "$PRESET" "$out/panel.json"
if run "kikit panelize" "$work/panelize.log" kikit panelize -p "$PRESET" "$work/tabbed/$stem.kicad_pcb" "$work/panel/panel.kicad_pcb"; then
  cp "$work/panel/panel.kicad_pcb" "$out/panel.kicad_pcb"
  # Size of the panel (plan 08 section S: about 58.5 x 72.5 mm for the round 58.5 mm board; read here, not asserted).
  echo "== panel Edge.Cuts bounding box"
  python3 scripts/pcb_edge_bbox.py "$work/panel/panel.kicad_pcb" | tee "$out/panel_bbox.txt" ||
    blocked+=("panel bounding box")
  # 3. Order files from the panel, so Gerbers, drill, BOM and CPL share one origin.
  ignore="$(python3 scripts/fab_package.py ignore-refs "$board_rel")"
  if run "kikit fab jlcpcb" "$work/fab.log" kikit fab jlcpcb --no-drc --assembly --schematic "$sch_rel" --field LCSC \
    --ignore "$ignore" "$work/panel/panel.kicad_pcb" "$work/fab"; then
    cp "$work/fab/gerbers.zip" "$out/gerbers.zip"
    echo "== panel identity"
    rc=0
    python3 scripts/fab_identity.py check-panel "$work/panel/panel.kicad_pcb" "$hw_text" --panel-json "$PRESET" || rc=$?
    if ((rc == 1)); then failed+=("panel identity"); elif ((rc != 0)); then blocked+=("panel identity"); fi
    cp "$work/fab/bom.csv" "$out/jlcpcb_bom.csv"
    cp "$work/fab/pos.csv" "$out/jlcpcb_cpl.csv"
    grep -e WARNING "$work/fab.log" >"$out/kikit_fab_warnings.txt" || true
    # GitHub refuses an empty release asset (HTTP 400), so the file is never empty (fab-release run 46269338258).
    [[ -s "$out/kikit_fab_warnings.txt" ]] || echo "no WARNING line in the KiKit log of this run" >"$out/kikit_fab_warnings.txt"
  else
    blocked+=("kikit fab jlcpcb")
  fi
else
  blocked+=("kikit panelize")
fi

# 4. Assembly drawings (top and bottom side, scaled to the page, values left out for legibility, DNP parts crossed out; plan 22 S3
#    item 7: the references of the parts are on the Fab layer, the drawings are where they are read, owner decision D63)
#    and full BOM of the board (every part, DNP marked).
run "assembly PDF" "$work/pdf.log" kicad-cli pcb export pdf --layers F.Fab,F.SilkS,Edge.Cuts --mode-single \
  --scale 0 --exclude-value --crossout-DNP-footprints-on-fab-layers -o "$out/assembly.pdf" "$board_rel" ||
  blocked+=("assembly PDF")
run "assembly PDF bottom" "$work/pdf_bottom.log" kicad-cli pcb export pdf --layers B.Fab,B.SilkS,Edge.Cuts --mode-single \
  --scale 0 --exclude-value --crossout-DNP-footprints-on-fab-layers -o "$out/assembly-bottom.pdf" "$board_rel" ||
  blocked+=("assembly PDF bottom")
# shellcheck disable=SC2016 # ${DNP} and ${QUANTITY} are kicad-cli field names, not shell variables
if run "full BOM" "$work/bom.log" kicad-cli sch export bom -o "$work/bom_full_raw.csv" \
  --fields 'Reference,Value,Footprint,${DNP},MPN,Manufacturer,LCSC,${QUANTITY}' \
  --labels 'Refs,Value,Footprint,DNP,MPN,Manufacturer,LCSC,Qty' \
  --group-by 'Value,Footprint,${DNP},MPN,Manufacturer,LCSC' --ref-range-delimiter '' "$sch_rel"; then
  python3 scripts/fab_package.py full-bom "$work/bom_full_raw.csv" "$out/bom_full.csv" --schematic "$sch_rel"
else
  blocked+=("full BOM")
fi

# 5. Order checks (missing LCSC numbers: the committed list, printed in the release notes; owner waivers for
#    must-place parts, also printed).
cp "$ROOT/scripts/order_notes.txt" "$out/order_notes.txt"
cp "$MISSING_LCSC" "$out/fab_missing_lcsc.txt"
cp "$OWNER_WAIVERS" "$out/fab_owner_waivers.txt"
if [[ -f "$out/jlcpcb_bom.csv" ]]; then
  run "fab_check" "$out/fab_check.txt" python3 scripts/fab_check.py "$out" "$board_rel" \
    --missing-lcsc-file "$(rel "$MISSING_LCSC")" --owner-waiver-file "$(rel "$OWNER_WAIVERS")" || true
fi

# 6. Orderable (plan 21): the release conditions of fab_identity.py and every gate passed.
reasons=()
while IFS= read -r line; do [[ -n "$line" ]] && reasons+=("$line"); done < <(
  python3 -c 'import json,sys; [print(r) for r in json.load(open(sys.argv[1]))["reasons"]]' "$work/revision.json")
for step in "${failed[@]}"; do reasons+=("gate failed: $step"); done
for step in "${blocked[@]}"; do reasons+=("not made: $step"); done
reason_args=()
for r in "${reasons[@]}"; do reason_args+=(--not-orderable-reason "$r"); done
if ((${#reasons[@]})); then
  orderable=no
  not_for_order_args=()
  for r in "${reasons[@]}"; do not_for_order_args+=(--reason "$r"); done
  python3 scripts/fab_package.py not-for-order "$out" "${not_for_order_args[@]}"
else
  orderable=yes
fi

# 7. Manifest last: it hashes every file of the package.
python3 scripts/fab_package.py manifest "$out" --revision "$work/revision.json" --orderable "$orderable" \
  ${reason_args[@]+"${reason_args[@]}"} \
  --tool "kicad=$kicad_version" --tool "kikit=$kikit_version" \
  --input "board=$board_rel" --input "schematic=$sch_rel" --input "panel_json=$(rel "$PRESET")" \
  --input "missing_lcsc_list=$(rel "$MISSING_LCSC")" --input "owner_waivers=$(rel "$OWNER_WAIVERS")"

echo "== fab summary: package in $out"
if [[ "$orderable" == no ]]; then
  echo "NOT FOR ORDER: board text 'lumnal $hw_text'; ${reasons[*]}"
else
  echo "ORDERABLE: board text 'lumnal $hw_text' (release $release_tag)"
fi
if ((${#blocked[@]})); then
  echo "NOT MADE: ${blocked[*]}"
  exit 2
fi
if ((${#failed[@]})); then
  echo "FAILED: ${failed[*]}"
  exit 1
fi
echo "all gates passed"
