# SPDX-License-Identifier: Apache-2.0
"""Plan 25 (TC-326, SYS-049, RISK-060): incident and intervention lists carry the claim boundary."""

import re
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
BOUNDARY = "it is not a safety-rated alarm"


def sections(text: str) -> list[str]:
    return re.split(r"(?m)^(?=#{2,3} )", text)


@pytest.mark.parametrize("rel", ["README.md", "docs/requirements/needs.md"])
def test_each_incident_list_says_not_built_and_not_a_safety_alarm(rel: str) -> None:
    text = (ROOT / rel).read_text(encoding="utf-8")
    listed = [s for s in sections(text) if re.search(r"(?i)\b(incident|intervention)", s)]
    assert listed, f"{rel}: the future directions are missing"
    for section in listed:
        flat = " ".join(section.split()).lower()
        assert BOUNDARY in flat, (rel, section[:60])
        assert "future directions" in flat and "not built" in flat, (rel, section[:60])
