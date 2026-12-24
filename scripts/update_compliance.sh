#!/usr/bin/env bash
# SPDX-License-Identifier: Apache-2.0
# Bring the compliance pages and the print up to date after a change in docs/regulatory/ (plan 33).
# Safe to repeat: every output is generated. --site also builds and tests the complete site.
# Needs scripts/requirements-docs.txt installed. What to do for each type of change: docs/regulatory/README.md.
set -euo pipefail
cd "$(dirname "${BASH_SOURCE[0]}")/.."

echo "1/4 pages and links"
python3 -I scripts/docs_compliance.py
python3 -I scripts/docs_requirement_refs.py
python3 -I scripts/docs_registers.py
echo "2/4 checks"
python3 -I scripts/check_traceability.py | tail -n 1
python3 -I scripts/check_docs_style.py
echo "3/4 tests"
python3 -m pytest -q -p no:cacheprovider scripts/tests/test_docs_compliance.py docs/site/browser_tests/test_compliance_print.py
echo "4/4 print"
python3 scripts/build_compliance_pdf.py
if [[ "${1:-}" == "--site" ]]; then
  echo "site"
  scripts/build_site.sh
fi
git status --short -- docs
