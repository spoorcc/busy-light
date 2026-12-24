# SPDX-License-Identifier: Apache-2.0
"""Plan 33 (SYS-054): the compliance file on paper. Run by scripts/build_site.sh."""

import re
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "scripts"))
import build_compliance_pdf as pdf  # noqa: E402
import docs_compliance_data as dc  # noqa: E402

MODEL = dc.load()
MIN_LINKS = 200
TWO = 2


@pytest.fixture(scope="module")
def printed() -> str:
    parts = pdf.chunks(MODEL, "0" * 40, dirty=False)
    return pdf.page_html(parts, {c.key: n for n, c in enumerate(parts, 1)}, "0" * 40)


def test_each_link_in_the_print_has_a_target(printed: str) -> None:
    ids = re.findall(r'\bid="([^"]+)"', printed)
    wanted = set(re.findall(r'href="#([^"]+)"', printed))
    assert len(wanted) > MIN_LINKS
    assert sorted(wanted - set(ids)) == []
    double = {i for i in ids if ids.count(i) != 1} & wanted
    assert double == set()


def test_the_print_holds_every_file_and_every_named_entry(printed: str) -> None:
    for doc in MODEL.docs.values():
        assert f'<a id="{doc.key}"></a>' in printed
    annexes = pdf.named(MODEL)
    assert {"SYS-065", "MECH-009"} <= set(annexes["A"])  # MECH-009: only inside a range
    assert "RISK-068" in annexes["B"]
    assert "TC-372" in annexes["C"]


def test_the_print_says_that_it_is_a_draft(printed: str) -> None:
    assert "This is a draft, not a statement of conformity." in printed
    assert "No document exists for this section yet." in printed
    assert "Lumnal compliance file · Draft" in printed


def test_pages_are_counted_from_the_page_objects() -> None:
    assert (
        pdf.count_pages(b"<</Type /Page\n/Parent 1>> <</Type /Pages /Kids[]>> <</Type/Page>>")
        == TWO
    )
