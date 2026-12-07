# SPDX-License-Identifier: Apache-2.0
"""Labels of the failed gates in the document of pcb_layout_check.py (plan 11 S3; HW-018).

Usage: python3 -I scripts/layout_gate.py < layout_rules.json
Prints one label per line and exits 0; exits 2 when the input is not a JSON object. `fab.sh`
appends each label to its list of failed gates.

"placement rules": a rule is missed or a rule part is missing. "copper checks": a copper check of
the board failed (`copper_failed`; the key is absent in a document of before plan 20). A
missing copper item counts in `missing`, so it is a placement-rule label as well; the checker
exits 2 for it and `fab.sh` stops before it reads the labels.
"""

from __future__ import annotations

import json
import sys
from typing import Any

PLACEMENT = "placement rules"
COPPER = "copper checks"


def labels(doc: dict[str, Any]) -> list[str]:
    """Failed-gate labels of one document, placement rules first."""
    out: list[str] = []
    if int(doc.get("missed", 0)) > 0 or int(doc.get("missing", 0)) > 0:
        out.append(PLACEMENT)
    if int(doc.get("copper_failed", 0)) > 0:
        out.append(COPPER)
    return out


def main() -> int:
    try:
        doc = json.load(sys.stdin)
    except ValueError:
        print("layout_gate: input is not JSON", file=sys.stderr)
        return 2
    if not isinstance(doc, dict):
        print("layout_gate: input is not a JSON object", file=sys.stderr)
        return 2
    for label in labels(doc):
        print(label)
    return 0


if __name__ == "__main__":
    sys.exit(main())
