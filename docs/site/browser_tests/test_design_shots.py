# SPDX-License-Identifier: Apache-2.0
"""TC-379 (SYS-054): the layout check finds each kind of fault. Run by scripts/build_site.sh."""

from __future__ import annotations

import sys
from pathlib import Path

import pytest
from playwright.sync_api import Browser
from test_experiments import browser  # noqa: F401 - fixture

sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "scripts"))
import design_shots  # noqa: E402

PAGE = """<!DOCTYPE html><meta name="viewport" content="width=device-width"><title>x</title>
<style>body {{ margin: 16px; background: #fff; color: #111; font-size: 16px; }}</style>
<article><section><p>Text</p>{}</section></article>"""


def findings(browser: Browser, folder: Path, body: str) -> str:  # noqa: F811
    (folder / "p.html").write_text(PAGE.format(body), encoding="utf-8")
    server, origin = design_shots.serve(folder)
    try:
        return "\n".join(design_shots.measure(browser, origin, "p.html", None))
    finally:
        server.shutdown()


@pytest.mark.parametrize(
    ("body", "text"),
    [
        ('<div style="width: 2000px">wide</div>', "page scrolls sideways"),
        ('<div style="margin-left: -9px">out</div>', "outside its column"),
        ('<button style="height: 40px">Go</button>', "control lower than 44 px"),
        ('<button style="height: 20px">Go</button>', "control lower than 32 px"),
        ('<p style="font-size: 10px">small</p>', "text smaller than 12 px"),
        ('<p style="color: #999">pale</p>', "contrast 2.8:1"),
        (
            '<p style="width: 40px; overflow: hidden; white-space: nowrap">long text</p>',
            "text is cut",
        ),
    ],
)
def test_a_fault_is_found(browser: Browser, tmp_path: Path, body: str, text: str) -> None:  # noqa: F811
    assert text in findings(browser, tmp_path, body)


def test_a_good_page_has_no_findings(browser: Browser, tmp_path: Path) -> None:  # noqa: F811
    good = (
        '<h2 style="margin: 0 -8px; padding: 0 8px">T</h2><button style="height: 44px">Go</button>'
    )
    assert findings(browser, tmp_path, good) == ""


def test_the_pages_of_the_circuit_simulator_are_left_out() -> None:
    """Its real place in the built site is sim/ (scripts/build_circuitjs.sh)."""
    assert (design_shots.SITE / "sim/circuitjs.html").is_file()
    pages = design_shots.site_pages(design_shots.SITE)
    assert "index.html" in pages
    assert [p for p in pages if "circuitjs" in p] == []
