# SPDX-License-Identifier: Apache-2.0
"""The compliance view (plan 33, SYS-054): complete and true to the controlled files."""

import copy
import re
import xml.etree.ElementTree as ET
from collections.abc import Callable
from pathlib import Path
from typing import Any

import docs_compliance as view
import docs_compliance_art as draw
import docs_compliance_data as dc
import pytest
import yaml

MODEL = dc.load()
NAV = yaml.safe_load(dc.NAV.read_text(encoding="utf-8"))
Change = Callable[[dict[str, Any]], object]


def test_every_controlled_file_is_in_the_view_once() -> None:
    assert {d.path for d in MODEL.docs.values()} == set(dc.REG.rglob("*.md"))


def test_the_parts_reach_every_hazard_line_and_open_point() -> None:
    risk = MODEL.docs[dc.RISK_DOC].text
    assert set(MODEL.hazards) == set(re.findall(r"(?m)^\| (H-\d\d) \|", risk))
    assert {h.hid for p in MODEL.parts for h in p.hazards} == set(MODEL.hazards)
    assert {r.key for p in MODEL.parts for r in p.rows} == {r.key for r in MODEL.rows}
    register = MODEL.docs[dc.ISSUE_DOC].text
    listed = {int(n) for n in re.findall(r"(?m)^\| #(\d+) \|", register)}
    assert {i.number for p in MODEL.parts for i in p.issues} == listed


@pytest.mark.parametrize(
    ("change", "message"),
    [
        (lambda n: n["parts"][7]["hazards"].remove("H-09"), "H-09"),
        (lambda n: n["parts"][6]["issues"].remove(62), "62"),
        (lambda n: n["parts"][4]["rows"].remove("LVD 2(d)"), "lvd-2-d"),
        (lambda n: n["parts"][0]["hazards"].append("H-99"), "H-99"),
        (lambda n: n["parts"][0]["rows"].append("LVD 9"), "LVD 9"),
        (lambda n: n["parts"][0]["read"].append(["applicability", "9.9"]), "9.9"),
        (lambda n: n["dates"][0].update(proof="since 13 Aug 2026"), "is gone"),
        (lambda n: n["state"]["evidence"].update(proof="All tests have run."), "is gone"),
    ],
)
def test_a_map_that_does_not_fit_the_files_stops_the_build(change: Change, message: str) -> None:
    nav = copy.deepcopy(NAV)
    change(nav)
    with pytest.raises(dc.NavigationError, match=re.escape(message)):
        dc.load(nav)


def test_all_gaps_come_in_one_message() -> None:
    nav = copy.deepcopy(NAV)
    nav["parts"][7]["hazards"].remove("H-09")
    nav["parts"][6]["issues"].remove(62)
    with pytest.raises(dc.NavigationError, match=r"H-09.*62"):
        dc.load(nav)


def test_numbers_and_dates_are_counted_not_typed() -> None:
    said = {q["ask"]: dc.answer(q, MODEL.docs) for q in NAV["questions"] if "answer" in q}
    laws = len(dc.table(MODEL.docs["applicability"], "2.1")[1])
    assert said["Which laws apply?"].startswith(dc.WORDS[laws].capitalize())
    assert said["What stops a sale today?"].startswith("Eight things")
    assert f"**Date of this assessment:** {MODEL.assessed}" in MODEL.docs["applicability"].text


def test_two_runs_give_the_same_pages(tmp_path: Path) -> None:
    for name in ("a", "b"):
        view.generate(tmp_path / name)
    first = {p.name: p.read_text(encoding="utf-8") for p in (tmp_path / "a").iterdir()}
    assert first == {p.name: p.read_text(encoding="utf-8") for p in (tmp_path / "b").iterdir()}


def _words(text: str) -> str:
    """The text without anchors, links and figures, so that only the words are left."""
    text = re.sub(r"(?s)```\{raw\} html.*?```\n", "", text)
    text = re.sub(r'<span id="[^"]+"></span>', "", text)
    text = re.sub(
        r"\[((?:[^\[\]]|\[[^\]]*\])*?)\]\((?:evidence:|repo:|https:|\.\./)[^)]*\)", r"\1", text
    )
    text = re.sub(r"</?s>", "~~", text)
    return " ".join(text.split())


@pytest.mark.parametrize("key", list(MODEL.docs))
def test_a_page_keeps_the_words_of_its_controlled_file(key: str) -> None:
    doc = MODEL.docs[key]
    shown = _words(view.controlled(doc, MODEL, view.SiteLinks(MODEL, "../")))
    want = doc.text
    by_path = {d.path: d for d in MODEL.docs.values()}
    for m in set(re.findall(dc.PATH, want)):
        target = dc._find(doc, m)
        if target in by_path:
            title = by_path[target].short
            lines = want.split("\n")  # a heading keeps the file name: it is the anchor
            want = "\n".join(x if x[:1] == "#" else x.replace(f"`{m}`", title) for x in lines)
    assert shown == _words(want)


def test_references_become_links() -> None:
    doc = MODEL.docs[dc.RISK_DOC]
    to = view.SiteLinks(MODEL, "../")
    text = dc.link(
        "H-02 and SYS-065, issue #41, in section 4.1, `../../open-issues.md`", doc, to, MODEL.docs
    )
    assert "[H-02](evidence:../file/03-product-safety-risk-assessment.html#h-02)" in text
    assert "[SYS-065](../../reference/requirements/system.md#sys-065-" in text
    assert "[issue #41](evidence:../file/00-open-issues.html#issue-41)" in text
    assert (
        "[section 4.1](../file/03-product-safety-risk-assessment.md#41-surface-temperature)" in text
    )
    assert "[00 Register of open compliance points](../file/00-open-issues.md)" in text


def test_code_and_existing_links_stay_as_they_are() -> None:
    doc = MODEL.docs[dc.RISK_DOC]
    for text in ("`SYS-065`", "[SYS-065](x)", "plan 05 section 4.1", "# H-02"):
        assert dc.link(text, doc, view.SiteLinks(MODEL, ""), MODEL.docs) == text


def test_scores_and_states_come_from_the_tables() -> None:
    fire = MODEL.hazards["H-02"]
    assert (fire.initial, fire.level, fire.target) == ((5, 2), "High", (5, 1))
    assert MODEL.hazards["H-03"].target is None
    assert {r.state for r in MODEL.rows} == {"gap", "planned", "na"}
    assert all(draw.level(*h.initial) == h.level.lower() for h in MODEL.hazards.values())
    with pytest.raises(dc.NavigationError):
        dc._score("5 x 2 = 11 High")


def _drawings() -> dict[str, str]:
    out = {n: draw.figure(n, MODEL, lambda h: f"#{h}") for n in MODEL.nav["figures"]}
    out["timeline"] = draw.timeline(MODEL)
    out["stack"] = draw.stack(MODEL, lambda nr: f"#{nr}")
    out["exploded"] = draw.exploded(MODEL, lambda p: f"#{p.key}")
    out |= {p.key: draw.exploded(MODEL, lambda q: f"#{q.key}", p.key) for p in MODEL.parts}
    return out


@pytest.mark.parametrize(("name", "svg"), _drawings().items())
def test_a_drawing_is_valid_named_and_plain(name: str, svg: str) -> None:
    root = ET.fromstring(svg)
    assert root.get("aria-label"), name
    assert root.get("role") in ("img", "group")
    assert "Gradient" not in svg
    assert not re.search(r"#[0-9a-fA-F]{6}", svg), "colours belong in the stylesheet"


def test_the_drawing_has_one_balloon_per_part() -> None:
    svg = draw.exploded(MODEL, lambda p: f"#{p.key}", "radio")
    assert re.findall(r'<a class="call p\d+(?: current)?" href="#([\w-]+)"', svg) == [
        p.key for p in MODEL.parts
    ]
    assert svg.count('aria-current="page"') == 1
    assert "unknown" in draw.title_block(MODEL)


def test_every_hazard_stands_in_both_grids() -> None:
    svg = draw.risk_matrix(MODEL, lambda h: h)
    for h in MODEL.hazards:
        assert svg.count(f'href="{h}"') == (1 if MODEL.hazards[h].target is None else 2)


def test_the_committed_pages_are_up_to_date() -> None:
    assert view.run(check=True) == 0


def test_a_sheet_answers_the_four_questions() -> None:
    page = view.part_page(MODEL.parts[5], MODEL)
    for heading in (
        "What can go wrong",
        "What the law asks",
        "What is still open",
        "Read the full text",
    ):
        assert f"\n## {heading}\n" in page
