# SPDX-License-Identifier: Apache-2.0
"""Regression tests for scripts/check_docs_style.py."""

from pathlib import Path

import check_docs_style as cds


def test_long_step_is_reported(tmp_path: Path) -> None:
    doc = tmp_path / "a.md"
    doc.write_text("1. " + " ".join(["word"] * 25) + "\n", encoding="utf-8")
    assert any("step has 25 words" in f for f in cds.check(doc))


def test_contraction_is_reported(tmp_path: Path) -> None:
    doc = tmp_path / "b.md"
    doc.write_text("Do not press it. It doesn't work.\n", encoding="utf-8")
    assert any("contraction" in f for f in cds.check(doc))


def test_clean_text_has_no_findings(tmp_path: Path) -> None:
    doc = tmp_path / "c.md"
    doc.write_text("1. Press the button.\n", encoding="utf-8")
    assert cds.check(doc) == []


def test_user_documents_and_site_pages_are_checked(tmp_path: Path) -> None:
    for name in ("user/a.md", "site/how-to/b.md", "site/_generated/c.md", "plans/d.md"):
        (tmp_path / name).parent.mkdir(parents=True, exist_ok=True)
        (tmp_path / name).write_text("Text.\n", encoding="utf-8")
    found = [p.relative_to(tmp_path).as_posix() for p in cds.documents(tmp_path)]
    assert found == ["site/how-to/b.md", "user/a.md"]
