# SPDX-License-Identifier: Apache-2.0
"""Plan 28 (TC-344, TC-345, SYS-054): content of the built site. Run by scripts/build_site.sh."""

import re
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[3]
SITE = ROOT / "build" / "site"
SOURCE = ROOT / "docs" / "site"
BOUNDARY = "it is not a safety-rated alarm"
PAGES = sorted(p for p in SITE.rglob("*.html") if "_static" not in p.parts)


def _text(path: Path) -> str:
    return path.read_text(encoding="utf-8")


def test_the_site_was_built_with_the_four_parts() -> None:
    assert PAGES, "build the site first: scripts/build_site.sh"
    for part in ("tutorials", "how-to", "reference", "explanation"):
        assert list((SITE / part).glob("*.html")), part


@pytest.mark.parametrize("page", PAGES, ids=lambda p: str(p.relative_to(SITE)))
def test_every_page_has_the_banner_policy_and_commit(page: Path) -> None:
    html = _text(page)
    assert "Do not build or change hardware from these pages" in html
    assert "Content-Security-Policy" in html
    assert re.search(r"built from commit [0-9a-f]{12}", html)


@pytest.mark.parametrize("page", PAGES, ids=lambda p: str(p.relative_to(SITE)))
def test_no_page_loads_a_resource_from_another_host(page: Path) -> None:
    html = _text(page)
    loaded = re.findall(r'<(?:script|img|iframe|source)\b[^>]*\bsrc="([^"]+)"', html)
    loaded += re.findall(r'<link\b[^>]*rel="(?:stylesheet|preload|icon)"[^>]*href="([^"]+)"', html)
    assert [u for u in loaded if re.match(r"(https?:)?//", u)] == []


def test_no_stylesheet_loads_from_another_host() -> None:
    for sheet in SITE.rglob("*.css"):
        assert not re.search(r"(url\(|@import )\s*['\"]?(https?:)?//", _text(sheet)), sheet.name


def test_repository_links_point_at_files_that_exist() -> None:
    targets = [
        t
        for page in SOURCE.rglob("*.md")
        if "_generated" not in page.parts
        for t in re.findall(r"\]\(repo:([^)#]+)", _text(page))
    ]
    assert targets
    assert [t for t in targets if not (ROOT / t).is_file()] == []


def test_incident_use_carries_the_claim_boundary() -> None:
    """SYS-049."""
    for page in SOURCE.rglob("*.md"):
        for section in re.split(r"(?m)^(?=#{2,3} )", _text(page)):
            if re.search(r"(?i)\b(incident|intervention)", section):
                assert BOUNDARY in " ".join(section.split()).lower(), page.name


def test_every_netlist_part_appears_on_an_explanation_page() -> None:
    shown = "".join(_text(p) for p in (SITE / "explanation").glob("*.html"))
    netlist = _text(ROOT / "hw" / "kicad" / "tests" / "data" / "board.net")
    refs = re.findall(r'\(comp\s+\(ref "([^"]+)"', netlist)
    assert refs
    assert [r for r in refs if not re.search(rf"(?<![A-Za-z0-9_]){r}(?![A-Za-z0-9_])", shown)] == []
