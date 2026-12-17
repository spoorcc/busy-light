# SPDX-License-Identifier: Apache-2.0
"""Pinned GitHub Actions of every workflow run on Node.js 24 (Node.js 20 is deprecated on the
runners), and no workflow step still names the deleted spike gate (CI maintenance of 2026-12-08;
HW-008, HW-009 build path)."""

from __future__ import annotations

import re
import unittest
from pathlib import Path

WORKFLOWS = sorted((Path(__file__).resolve().parents[2] / ".github" / "workflows").glob("*.yml"))
USES = re.compile(r"uses:\s*([\w.-]+/[\w.-]+)@([0-9a-f]{40})\s*#\s*(v[\d.]+)")
# Each SHA was resolved from the release tag, and its action.yml reads `runs.using: node24`
# (checked 2026-12-08).
NODE24 = {
    "3d3c42e5aac5ba805825da76410c181273ba90b1": ("actions/checkout", "v7.0.1"),
    "6d4fd22b20465ccc0f7354476588e8df7c9ca0e0": ("actions/setup-python", "v7.1.0"),
    "cf430e030ddbb5b0abf93d22962f4752f3646cd9": ("actions/upload-artifact", "v7.0.2"),
    "8fccf151e3ba8038c300f83b40c8fd1e94f9c5ce": ("actions/setup-node", "v7.2.0"),
    "368f82528645a54fb793d4d04e342629a3f51346": ("actions/deploy-pages", "v5.0.1"),
    # a composite action; its own step uses actions/upload-artifact v7.0.0 (checked 2026-12-17)
    "fc324d3547104276b827a68afc52ff2a11cc49c9": ("actions/upload-pages-artifact", "v5.0.0"),
}


class WorkflowActions(unittest.TestCase):
    def test_every_action_is_a_known_node24_pin(self) -> None:
        found = 0
        for wf in WORKFLOWS:
            text = wf.read_text(encoding="utf-8")
            uses = [ln for ln in text.splitlines() if "uses:" in ln]
            for ln in uses:
                m = USES.search(ln)
                where = f"{wf.name}: {ln.strip()}"
                self.assertIsNotNone(m, f"not pinned by SHA with a version comment: {where}")
                assert m is not None
                self.assertEqual(NODE24.get(m.group(2)), (m.group(1), m.group(3)), where)
                found += 1
        self.assertGreater(found, 0)

    def test_no_step_names_the_spike_gate(self) -> None:
        for wf in WORKFLOWS:
            for ln in wf.read_text(encoding="utf-8").splitlines():
                if ln.strip().startswith("- name:"):
                    self.assertNotIn("spike", ln.lower(), f"{wf.name}: {ln.strip()}")


if __name__ == "__main__":
    unittest.main()
