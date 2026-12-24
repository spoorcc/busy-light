#!/usr/bin/env bash
# SPDX-License-Identifier: Apache-2.0
# Build the documentation site and test the result (plan 28). Needs scripts/requirements-docs.txt installed.
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"
rm -rf build/site
python3 -m sphinx -q -W --keep-going -b html -d build/site-doctrees docs/site build/site
python3 scripts/build_compliance_pdf.py --out build/site/compliance/lumnal-compliance-file.pdf
scripts/build_circuitjs.sh
python3 -m pytest -q -p no:cacheprovider docs/site/browser_tests
