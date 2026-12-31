# SPDX-License-Identifier: Apache-2.0
"""scripts/lumnal_jenkins.groovy and its guide (TC-398). It needs no Jenkins: the run with a real
Jenkins is a manual step, docs/verification/reports/jenkins-plugin-script.md."""

from __future__ import annotations

import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SCRIPT = (ROOT / "scripts/lumnal_jenkins.groovy").read_text(encoding="utf-8")
GUIDE = (ROOT / "docs/site/how-to/connect-jenkins.md").read_text(encoding="utf-8")
FLOW = json.loads(
    (ROOT / "sw/app/src/flow/presets/default-status.json").read_text(encoding="utf-8")
)


def test_the_flow_shows_each_state_of_the_script() -> None:
    known = {
        row[0] for n in FLOW["nodes"] if n["type"] == "map_colour" for row in n["params"]["rows"]
    }
    table = re.search(r"def states = \[(.*?)\]", SCRIPT)
    assert table
    sent = set(re.findall(r"'(\w+)'", table[1])) | {"building", "unknown"}
    assert sent == known


def test_the_script_has_no_secret_and_no_real_fingerprint() -> None:
    assert re.findall(r"pin: '([^']*)'", SCRIPT) == ["FINGERPRINT", "FINGERPRINT"]
    assert not re.search(r"\b[0-9a-f]{32}\b", SCRIPT)


def test_the_fingerprint_is_checked_before_the_token_goes_out() -> None:
    assert "!= light.pin" in SCRIPT
    assert SCRIPT.index("tls.init(") < SCRIPT.index("'Authorization'")


def test_the_guide_has_the_fields_and_the_messages_of_the_script() -> None:
    for field in ("url", "pin", "credential", "agent", "job"):
        assert f"| `{field}` |" in GUIDE
        assert re.search(rf"\b{field}: '", SCRIPT)
    for text in ("no credential of the kind Secret text", "another fingerprint"):
        assert text in SCRIPT
        assert text in GUIDE
    assert "answer ${c.responseCode}" in SCRIPT
    assert "repo:scripts/lumnal_jenkins.groovy" in GUIDE
