# SPDX-License-Identifier: Apache-2.0
"""SYS-054: every requirement of docs/requirements/ is on the site, copied and not retyped."""

import re
from pathlib import Path

import docs_requirements as dr
import pytest

ID = re.compile(r"^#{2,4} +((?:NEED|SYS|SW|HW|MECH)-\d+)\b", re.M)


def test_the_site_copy_holds_every_requirement_of_the_sources(tmp_path: Path) -> None:
    dr.generate(out=tmp_path)
    sources = {
        i for name in dr.FILES for i in ID.findall((dr.SRC / name).read_text(encoding="utf-8"))
    }
    copied = {
        i for name in dr.FILES for i in ID.findall((tmp_path / name).read_text(encoding="utf-8"))
    }
    assert len(sources) == 128
    assert copied == sources


def test_the_summary_counts_each_file(tmp_path: Path) -> None:
    dr.generate(out=tmp_path)
    total = sum(e.count for e in dr.entries())
    assert total == 128
    assert "| [System](system.md) | 51 |" in (tmp_path / "summary.md").read_text(encoding="utf-8")


def test_a_relative_link_stops_the_build(tmp_path: Path) -> None:
    src = tmp_path / "src"
    src.mkdir()
    for name in dr.FILES:
        (src / name).write_text(
            "# Title\n\n### X-1 a\n\nsee [it](../decisions/ADR-0001.md)\n", encoding="utf-8"
        )
    with pytest.raises(ValueError, match="relative link"):
        dr.generate(out=tmp_path / "out", src=src)


def test_an_id_in_the_requirement_text_links_to_its_entry(tmp_path: Path) -> None:
    dr.generate(out=tmp_path)
    sw = (tmp_path / "sw.md").read_text(encoding="utf-8")
    # SW-001 names SYS-005 in its Parent line; the link goes to the System page entry
    assert "[SYS-005](./system.md#sys-005-" in sw
    # a heading is not changed: the ID stays plain in the heading line
    assert "## SW-001 " in sw


def test_a_test_case_id_links_to_its_heading_in_the_verification_folder(tmp_path: Path) -> None:
    dr.generate(out=tmp_path)
    sw = (tmp_path / "sw.md").read_text(encoding="utf-8")
    assert (
        "**Verified by:** [TC-101](repo:docs/verification/test-cases-sw.md"
        "#tc-101-input-limits-of-the-extractor-and-mapper)" in sw
    )


def test_every_test_case_the_requirements_name_has_a_link(tmp_path: Path) -> None:
    dr.generate(out=tmp_path)
    named = {
        i
        for name in dr.FILES
        for i in dr.TC_ID.findall((dr.SRC / name).read_text(encoding="utf-8"))
    }
    urls = dr.case_urls()
    assert named <= set(urls)
    assert len(urls) == 121
