# SPDX-License-Identifier: Apache-2.0
"""TC-376 (SYS-054): the parts dashboard in a browser. Run by scripts/build_site.sh."""

from __future__ import annotations

import re
import sys
from collections.abc import Iterator
from pathlib import Path

import pytest
from playwright.sync_api import Browser, Page, expect
from test_experiments import PREFIX, browser, origin  # noqa: F401 - fixtures

PHONE = 390
ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "scripts"))
import docs_bom  # noqa: E402
import docs_links  # noqa: E402

LINES = docs_bom.load_lines()
FEES = docs_bom.load_fees()


@pytest.fixture
def page(browser: Browser, origin: str) -> Iterator[Page]:  # noqa: F811
    context = browser.new_context(viewport={"width": 1400, "height": 1000})
    tab = context.new_page()
    errors: list[str] = []
    tab.on("pageerror", lambda e: errors.append(str(e)))
    tab.goto(f"{origin}{PREFIX}reference/parts.html")
    expect(tab.locator("#bom")).to_have_class(re.compile("ready"))
    yield tab
    context.close()
    assert errors == []


@pytest.mark.parametrize("boards", docs_bom.QUANTITIES)
def test_the_page_and_the_generator_give_the_same_cost(page: Page, boards: int) -> None:
    page.click(f'button[data-boards="{boards}"]')
    cost = docs_bom.estimate(LINES, FEES, boards)["total"] / boards
    expect(page.locator('[data-kpi="board"]')).to_have_text(f"${cost:.2f}")
    risk = sum(docs_bom.supply(x, boards) != "ok" for x in LINES)
    expect(page.locator('[data-kpi="risk"]')).to_have_text(str(risk))


def test_every_part_opens_from_its_card_without_a_script_word(page: Page) -> None:
    for line in LINES:
        page.click(f'.bom-card[data-line="{line.stem}"]')
        detail = page.locator("[data-detail]")
        expect(detail).to_contain_text(line.record["part"]["mpn"])
        for c in line.candidates:
            expect(detail).to_contain_text(c["mpn"])
        text = detail.inner_text()
        assert not re.search(r"\b(false|undefined|null|NaN)\b", text), line.stem


def test_a_part_on_the_board_opens_and_the_address_names_it(page: Page) -> None:
    page.locator('.bom-mark[data-ref="U9"]').click()
    expect(page.locator("[data-detail]")).to_contain_text("ESP32-C3-MINI-1-H4X")
    assert page.url.endswith("#part-esp32-c3-mini-1")
    page.go_back()
    expect(page.locator("[data-detail]")).to_contain_text("Where the money goes")


def test_an_address_with_a_reference_opens_its_part(page: Page) -> None:
    page.goto(page.url.split("#")[0] + "#part-R31")
    expect(page.locator("[data-detail]")).to_contain_text("0402WGF1001TCE")


def test_search_and_function_filter_the_cards(page: Page) -> None:
    page.fill("[data-find]", "tps25200")
    assert page.locator(".bom-card:visible").count() == 1
    page.fill("[data-find]", "")
    page.click('button[data-block="button"]')
    shown = page.locator(".bom-card:visible").count()
    assert shown == sum("button" in x.blocks for x in LINES)


def test_the_datasheet_links_point_at_a_section_of_the_register(page: Page, origin: str) -> None:  # noqa: F811
    keys = {docs_bom.evidence_key(x.record["part"]["mpn"]) for x in LINES} - {""}
    keys |= {docs_bom.evidence_key(c["mpn"]) for x in LINES for c in x.candidates} - {""}
    page.goto(f"{origin}{PREFIX}reference/evidence-register.html")
    slugs = [re.sub(r"[^a-z0-9]+", "-", k.lower()) for k in keys]
    assert [s for s in slugs if page.locator(f'[id="{s}"]').count() == 0] == []


def test_the_records_of_a_part_open_a_real_entry(page: Page, origin: str) -> None:  # noqa: F811
    wanted: dict[str, set[str]] = {}
    for line in LINES:
        for found in docs_links.records(line.mpn).values():
            for e in found:
                if not e.url.startswith("repo:"):
                    path, _, anchor = e.url.partition("#")
                    wanted.setdefault(path, set()).add(anchor)
    assert len(wanted) > 1
    for path, anchors in wanted.items():
        page.goto(f"{origin}{PREFIX}reference/{path}")
        ids = set(page.evaluate("[...document.querySelectorAll('[id]')].map((e) => e.id)"))
        assert anchors - ids == set(), path


def test_a_part_shows_its_records(page: Page) -> None:
    page.goto(page.url.split("#")[0] + "#part-U7")
    detail = page.locator("[data-detail]")
    detail.get_by_text("Requirements (").click()
    expect(detail.get_by_role("link", name="HW-020")).to_be_visible()
    expect(detail).to_contain_text("datasheet facts")


def test_a_small_screen_does_not_scroll_sideways(browser: Browser, origin: str) -> None:  # noqa: F811
    context = browser.new_context(viewport={"width": PHONE, "height": 800})
    tab = context.new_page()
    tab.goto(f"{origin}{PREFIX}reference/parts.html#part-U7")
    assert tab.evaluate("document.documentElement.scrollWidth") <= PHONE
    context.close()
