# SPDX-License-Identifier: Apache-2.0
"""SYS-054: the requirement hierarchy and the test cases on the site come from the sources."""

import re
from pathlib import Path

import docs_trace as dt
import pytest

SOURCE_TC = len(
    [
        h
        for name in dt.TC_FILES
        for h in re.findall(r"^### TC-\d{3}\b", (dt.TC_SRC / name).read_text(), re.M)
    ]
)


Model = tuple[dict[str, dt.Req], dict[str, dt.Case]]


@pytest.fixture(scope="module")
def model() -> Model:
    return dt.requirements(), dt.cases()


def test_the_model_holds_every_requirement_and_test_case(model: Model) -> None:
    reqs, tcs = model
    assert len(reqs) == 167
    assert len(tcs) == SOURCE_TC
    assert {r.kind for r in reqs.values()} == {"NEED", "SYS", "SW", "HW", "MECH"}


def test_every_parent_and_test_case_named_in_the_sources_exists(model: Model) -> None:
    reqs, tcs = model
    for r in reqs.values():
        assert all(p in reqs for p in r.parents), r.id
        assert all(t in tcs for t in r.tests), r.id
    for c in tcs.values():
        assert all(v in reqs for v in c.verifies), c.id


def test_a_system_requirement_traces_to_a_need_and_a_domain_requirement_to_a_system_one(
    model: Model,
) -> None:
    reqs, _ = model
    assert reqs["SYS-001"].parents == ["NEED-003"]
    assert "SYS-020" in reqs["SW-005"].parents
    assert dt.children(reqs)["SYS-020"]
    assert dt.unreached(reqs) == []


def test_a_requirement_has_its_test_cases_from_both_directions() -> None:
    reqs = {"SYS-001": dt.Req("SYS-001", "a", "system", "a", tests=["TC-001"])}
    tcs = {
        "TC-001": dt.Case("TC-001", "a", "f", "system", "a", verifies=["SYS-001"]),
        "TC-002": dt.Case("TC-002", "b", "f", "system", "b", verifies=["SYS-001"]),
    }
    assert dt.tests_of(reqs, tcs) == {"SYS-001": ["TC-001", "TC-002"]}


@pytest.mark.parametrize(
    ("fields", "states"),
    [
        (("TBD", "TBD", "TBD"), ("tbd", "tbd", "open")),
        (("Run the script", "yes (S3)", "pass (local run)"), ("written", "yes", "pass")),
        (("see below", "no", "see `docs/x.md`"), ("written", "no", "report")),
        (("", "", "not run"), ("written", "tbd", "open")),
    ],
)
def test_the_state_of_a_test_case_is_read_from_its_fields(
    fields: tuple[str, str, str], states: tuple[str, str, str]
) -> None:
    case = dt.Case(
        "TC-001",
        "t",
        "f",
        "system",
        "t",
        procedure=fields[0],
        automated=fields[1],
        evidence=fields[2],
    )
    assert (case.procedure_state, case.automated_state, case.evidence_state) == states


def test_generate_writes_the_overview_and_the_test_pages(tmp_path: Path) -> None:
    dt.generate(out=tmp_path)
    layers = (tmp_path / "requirements" / "overview-layers.md").read_text()
    assert layers.count('class="n ') == 167 + SOURCE_TC  # one cell for each entry
    assert 'data-id="SYS-001"' in layers and 'data-id="TC-001"' in layers
    tree = (tmp_path / "requirements" / "overview-tree.md").read_text()
    assert tree.count('class="hier-node hier-need"') == 25
    assert "\n\n" not in tree.strip()  # a blank line would end the HTML block
    assert 'href="system.html#sys-001-status-indicator-ring"' in tree
    for name in dt.TC_FILES:
        text = (tmp_path / "tests" / name).read_text()
        assert text.count("\n## TC-") + text.startswith("## TC-") == len(
            [c for c in dt.cases().values() if c.file == name]
        )
    matrix = (tmp_path / "tests" / "matrix.md").read_text()
    assert "[SYS-001](../requirements/system.md#sys-001-status-indicator-ring)" in matrix
    assert "(to do)" in matrix


def test_a_requirement_opens_its_children_once() -> None:
    reqs = {
        "NEED-001": dt.Req("NEED-001", "n", "needs", "n"),
        "SYS-001": dt.Req("SYS-001", "s1", "system", "s1", parents=["NEED-001"]),
        "SYS-002": dt.Req("SYS-002", "s2", "system", "s2", parents=["NEED-001"]),
        "HW-001": dt.Req("HW-001", "h", "hardware", "h", parents=["SYS-001", "SYS-002"]),
        "SW-001": dt.Req("SW-001", "w", "software", "w", parents=["HW-001"]),
    }
    html = dt.tree(reqs, {}, {k: [] for k in reqs})
    assert html.count(">SW-001</a>") == 1  # under HW-001 once, not under both parents
    assert html.count(">HW-001</a>") == 2  # one row under each parent


def test_a_test_case_that_names_incident_use_states_the_claim_boundary(tmp_path: Path) -> None:
    """SYS-049: the browser test of the built site requires it in every such section."""
    dt.generate(out=tmp_path)
    text = (tmp_path / "tests" / "test-cases-system.md").read_text()
    for section in re.split(r"(?m)^(?=#{2,3} )", text):
        if re.search(r"(?i)\b(incident|intervention)", section):
            assert dt.BOUNDARY in " ".join(section.split()).lower()


def test_each_cell_carries_a_label_for_the_hover_tip(tmp_path: Path) -> None:
    dt.generate(out=tmp_path)
    layers = (tmp_path / "requirements" / "overview-layers.md").read_text()
    assert 'data-title="Status indicator ring|Approved"' in layers
    assert 'aria-label="SYS-001 ' in layers
