#!/usr/bin/env bash
# SPDX-License-Identifier: Apache-2.0
# Builds the host command line of the flow validator (plan 30 section 5.1) and prints its path.
# Usage: build_flow_tools.sh OUT_DIR      CC and CFLAGS_EXTRA (for example a sanitizer) are used.
set -euo pipefail
if [[ $# -ne 1 ]]; then
  echo "usage: build_flow_tools.sh OUT_DIR" >&2
  exit 3
fi
APP="$(cd "$(dirname "${BASH_SOURCE[0]}")/../sw/app" && pwd)"
mkdir -p "$1"
OUT="$(cd "$1" && pwd)/flow_validate_cli"
# Only these modules: a use of the engine or the effects in the validator fails at the link.
# shellcheck disable=SC2086
"${CC:-gcc}" -std=c11 -Wall -Wextra -Wconversion -Wpedantic -Werror ${CFLAGS_EXTRA:-} -I "$APP/src" \
  "$APP"/src/flow/flow_{desc,hosts,parse,validate,export}.c "$APP/src/crc32.c" "$APP/tools/flow_validate_cli.c" -o "$OUT"
echo "$OUT"
