# SPDX-License-Identifier: Apache-2.0
"""The Board identity section of the release notes (plan 21 S3; HW-024 (2), TC-221)."""

from __future__ import annotations

import json
import subprocess
from pathlib import Path

NOTES = Path(__file__).resolve().parents[1] / "fab_release_notes.sh"


def notes(pkg: Path) -> str:
    res = subprocess.run(
        ["bash", str(NOTES), str(pkg), "label"], capture_output=True, text=True, check=True
    )
    return res.stdout


def test_an_orderable_package(tmp_path: Path) -> None:
    doc = {
        "hw_revision": "hw-1.0.0",
        "commit": "c" * 40,
        "orderable": True,
        "tag_signature": "unsigned",
    }
    (tmp_path / "manifest.json").write_text(json.dumps(doc), encoding="utf-8")
    out = notes(tmp_path)
    assert out.startswith("### Board identity")
    assert "- Revision: hw-1.0.0" in out
    assert "- Orderable: yes" in out
    assert "- Tag signature: unsigned" in out


def test_a_package_not_for_order_lists_the_reasons(tmp_path: Path) -> None:
    doc = {
        "hw_revision": "8bc0055-dirty",
        "commit": "8" * 40,
        "orderable": False,
        "not_orderable_reasons": ["dirty tree", "gate failed: strict DRC"],
        "tag_signature": "no tag",
    }
    (tmp_path / "manifest.json").write_text(json.dumps(doc), encoding="utf-8")
    out = notes(tmp_path)
    assert "- Orderable: NO" in out
    assert "  - dirty tree" in out
    assert "  - gate failed: strict DRC" in out


def test_without_a_manifest_the_section_says_not_run(tmp_path: Path) -> None:
    assert "Board identity: NOT RUN (no manifest.json)" in notes(tmp_path)
