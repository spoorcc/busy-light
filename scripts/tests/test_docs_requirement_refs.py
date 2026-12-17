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
