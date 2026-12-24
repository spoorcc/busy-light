# SPDX-License-Identifier: Apache-2.0
"""Plan 28 (TC-344, TC-345, SYS-054): content of the built site. Run by scripts/build_site.sh."""

import re
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[3]
SITE = ROOT / "build" / "site"
SOURCE = ROOT / "docs" / "site"
BOUNDARY = "it is not a safety-rated alarm"
PAGES = sorted(p for p in SITE.rglob("*.html") if not {"_static", "sim"} & set(p.parts))
SIM = SITE / "sim"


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


def test_the_simulator_carries_licence_source_and_patch() -> None:
    """GPL: the licence, the exact source, our patch and the build script are beside the program."""
    for name in (
        "COPYING.txt",
        "circuitjs-source.tar.gz",
        "circuitjs.patch",
        "build_circuitjs.sh.txt",
    ):
        assert (SIM / name).stat().st_size > 0, name


def test_the_simulator_page_loads_nothing_from_another_host() -> None:
    html = _text(SIM / "circuitjs.html")
    assert "Content-Security-Policy" in html
    assert "dropbox.com" not in html
    assert not re.search(r'(src|href)="(https?:)?//', html)


def test_circuit_pages_say_that_the_simulation_is_not_evidence() -> None:
    for name in ("usb-input", "led-data"):
        html = _text(SITE / "explanation" / f"{name}.html")
        assert f'id="circuit-{name}"' in html
        assert "not verification evidence" in html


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
        # copies of the regulatory file (plan 33): there "incident" is the term of CRA Art. 14
        if (SOURCE / "_generated" / "compliance") in page.parents:
            continue
        for section in re.split(r"(?m)^(?=#{2,3} )", _text(page)):
            if re.search(r"(?i)\b(incident|intervention)", section):
                assert BOUNDARY in " ".join(section.split()).lower(), page.name


def test_every_netlist_part_appears_on_an_explanation_page() -> None:
    shown = "".join(_text(p) for p in (SITE / "explanation").glob("*.html"))
    netlist = _text(ROOT / "hw" / "kicad" / "tests" / "data" / "board.net")
    refs = re.findall(r'\(comp\s+\(ref "([^"]+)"', netlist)
    assert refs
    assert [r for r in refs if not re.search(rf"(?<![A-Za-z0-9_]){r}(?![A-Za-z0-9_])", shown)] == []


@pytest.mark.parametrize("name", ["connect-jenkins", "teams-status"])
def test_a_guide_for_an_unbuilt_function_says_so(name: str) -> None:
    """Plan 28 amendment 2: the guide must not read as if the function works."""
    assert "Not available yet" in _text(SITE / "how-to" / f"{name}.html")


# ---- compliance file (plan 33) ----------------------------------------------------------------

COMPLIANCE = SITE / "compliance"
MIN_PAGES = 30
MIN_SHEETS = 100


def test_every_link_of_the_compliance_pages_has_a_target() -> None:
    """The drawings and the table lines use plain HTML links, which Sphinx does not check."""
    ids: dict[Path, set[str]] = {}
    lost = []
    pages = sorted(COMPLIANCE.rglob("*.html"))
    assert len(pages) > MIN_PAGES
    for page in pages:
        for href in set(re.findall(r'<a\b[^>]*\bhref="([^"]+)"', _text(page))):
            if re.match(r"[a-z]+:", href):
                continue
            path, _, anchor = href.partition("#")
            target = (page.parent / path).resolve() if path else page
            if not target.is_file():
                lost.append(f"{page.name}: {href}")
                continue
            if anchor and target.suffix == ".html":
                if target not in ids:
                    ids[target] = set(re.findall(r'\bid="([^"]+)"', _text(target)))
                if anchor not in ids[target]:
                    lost.append(f"{page.name}: {href}")
    assert lost == []


def test_the_print_file_is_there_and_complete() -> None:
    data = (COMPLIANCE / "lumnal-compliance-file.pdf").read_bytes()
    assert data.startswith(b"%PDF-")
    assert len(re.findall(rb"/Type\s*/Page\b(?!s)", data)) > MIN_SHEETS


def test_the_start_page_of_the_compliance_file_says_what_is_missing() -> None:
    html = " ".join(_text(COMPLIANCE / "index.html").split())
    assert "No test has run" in html
    assert "No page states that Lumnal is compliant" in html
