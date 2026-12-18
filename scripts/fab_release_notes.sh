#!/usr/bin/env bash
# SPDX-License-Identifier: Apache-2.0
# Markdown notes of a Order package (plan 08 section 4.5, RV-014 readiness B2, RV-016 row 1): the board identity and
# whether the package may be ordered (plan 21), the fab_check result,
# the parts without an LCSC number and the owner waivers for must-place parts, read from the package itself.
#   scripts/fab_release_notes.sh <package dir> <label>
set -euo pipefail
(($# == 2)) || { echo "usage: scripts/fab_release_notes.sh <package dir> <label>" >&2; exit 2; }
pkg="$1"
# entries FILE NONE: the non-comment lines of FILE as a list, or NONE when there are none.
entries() {
  local text=""
  [[ -f "$1" ]] && text="$(sed -e 's/#.*//' -e '/^[[:space:]]*$/d' -e 's/^/- /' "$1")"
  echo "${text:-$2}"
}
echo "### Board identity (plan 21, HW-024)"
if [[ -f "$pkg/manifest.json" ]]; then
  python3 - "$pkg/manifest.json" <<'PY'
import json
import sys

m = json.load(open(sys.argv[1], encoding="utf-8"))
print(f"- Revision: {m.get('hw_revision', '?')} (board text: lumnal {m.get('hw_revision', '?')})")
print(f"- Commit: {m.get('commit', '?')}")
if m.get("orderable"):
    print("- Orderable: yes")
else:
    print("- Orderable: NO")
    for r in m.get("not_orderable_reasons", []):
        print(f"  - {r}")
print(f"- Tag signature: {m.get('tag_signature', '?')}")
PY
else
  echo "- Board identity: NOT RUN (no manifest.json)"
fi
echo "### Order checks ($2)"
if [[ -f "$pkg/fab_check.txt" ]]; then
  echo "- $(grep -m1 '^RESULT:' "$pkg/fab_check.txt" || echo 'RESULT: not found')"
else
  echo "- fab_check: NOT RUN (no fab_check.txt)"
fi
echo "### Parts without an LCSC number (sourcing/waivers/fab_missing_lcsc.txt)"
entries "$pkg/fab_missing_lcsc.txt" "- none listed"
echo "### Owner waivers for must-place parts (sourcing/waivers/fab_owner_waivers.txt)"
entries "$pkg/fab_owner_waivers.txt" "- none"
