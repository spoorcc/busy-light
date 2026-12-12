# SPDX-License-Identifier: Apache-2.0
"""The controlled files of the hardware quality gate equal the versions the owner approved.

HW-019 criterion (5) (plan 22 S0 item 9): `scripts/hwq/approved-hashes.json` holds, for the policy,
the thresholds, the strict rule file and the waiver file, the SHA-256 the owner approved and the
journal decision that approved it. A changed file without a new owner approval fails here.
"""

from __future__ import annotations

import hashlib
import json
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
APPROVED = ROOT / "scripts" / "hwq" / "approved-hashes.json"
CONTROLLED = {
    "scripts/hwq/policy/busy-light.json",
    "scripts/hwq/thresholds.py",
    "scripts/hwq/rules/strict.kicad_dru",
    "hw/kicad/board/known-open-violations.json",
    "docs/verification/plan-22-two-layer-criteria.md",
    "hw/kicad/gen/gnd_coverage.py",
    "hw/kicad/gen/pcb_power_check.py",
    "hw/kicad/gen/pcb_layout_check.py",
}
APPROVAL_RE = re.compile(r"^(docs/journal/[0-9]{4}-[0-9]{2}-[0-9]{2}-[a-z0-9-]+\.md)#(D[0-9]+)$")


def entries() -> list[dict[str, str]]:
    data = json.loads(APPROVED.read_text(encoding="utf-8"))
    return list(data["files"])


class ApprovedHashTests(unittest.TestCase):
    def test_every_controlled_file_has_one_entry(self) -> None:
        paths = [e["path"] for e in entries()]
        self.assertEqual(sorted(paths), sorted(CONTROLLED))

    def test_each_file_equals_its_approved_hash(self) -> None:
        for e in entries():
            digest = hashlib.sha256((ROOT / e["path"]).read_bytes()).hexdigest()
            self.assertEqual(digest, e["sha256"], f"{e['path']} differs from the approved version")

    def test_each_approval_names_a_journal_decision_that_holds_the_hash(self) -> None:
        for e in entries():
            m = APPROVAL_RE.match(e["approved"])
            self.assertIsNotNone(m, e["approved"])
            assert m is not None
            journal = (ROOT / m.group(1)).read_text(encoding="utf-8")
            row = [line for line in journal.splitlines() if line.startswith(f"| {m.group(2)} |")]
            self.assertEqual(len(row), 1, f"{m.group(2)} not found once in {m.group(1)}")
            self.assertIn(e["sha256"], row[0], f"{m.group(2)} does not record {e['path']}")
