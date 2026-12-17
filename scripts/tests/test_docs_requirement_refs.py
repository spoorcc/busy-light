# SPDX-License-Identifier: Apache-2.0
"""SYS-054: the requirement references of the documentation site name real requirements and are up to date."""

import docs_requirement_refs as rr


def test_every_mapped_id_is_a_requirement_of_the_sources() -> None:
    known = rr.requirements()
    unknown = sorted({i for ids in rr.MAP.values() for i in ids} - set(known))
    assert unknown == []


def test_the_anchor_matches_the_heading_of_the_site_build() -> None:
    assert rr.slug("SYS-013 Provisioning security") == "sys-013-provisioning-security"
    assert rr.slug("MECH-015 Sharp ends of the light arcs") == "mech-015-sharp-ends-of-the-light-arcs"


def test_the_requirement_blocks_are_up_to_date() -> None:
    assert rr.run(check=True) == 0


def test_a_named_id_in_running_text_becomes_a_link_to_its_entry() -> None:
    reqs = rr.requirements()
    page = rr.SITE / "explanation" / "x.md"
    out = rr.linkify("The housing has a label (MECH-006) and SYS-013 applies.", page, reqs)
    assert "[MECH-006](../reference/requirements/mechanics.md#mech-006-label-area)" in out
    assert "[SYS-013](../reference/requirements/system.md#sys-013-provisioning-security)" in out


def test_ids_in_code_links_and_headings_are_not_changed() -> None:
    reqs = rr.requirements()
    page = rr.SITE / "explanation" / "x.md"
    text = "## SYS-013 heading\n\n`SYS-013` in code, [SYS-013](here.md) as a link\n"
    assert rr.linkify(text, page, reqs) == text
