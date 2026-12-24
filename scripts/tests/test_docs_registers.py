# SPDX-License-Identifier: Apache-2.0
"""The risk register and the evidence register on the site: complete, linked, and not quoting."""

from pathlib import Path

import docs_registers as dg
import docs_requirement_refs as refs
import pytest
import yaml


def test_every_risk_of_the_register_is_parsed_once() -> None:
    items = dg.risks()
    assert len(items) == 81
    assert len({r.rid for r in items}) == 81
    assert all(r.status != "-" and r.initial != "-" for r in items)


def test_every_claim_of_the_evidence_register_is_parsed_once() -> None:
    items = dg.claims()
    sources = sum(
        len(yaml.safe_load(p.read_text(encoding="utf-8"))["claims"] or [])
        for p in dg.EVIDENCE_SRC.glob("*.yaml")
    )
    assert len(items) == sources == 511
    assert len({c.cid for c in items}) == 511


def test_the_risk_anchor_is_the_heading_anchor_of_the_site_build() -> None:
    assert dg.risk_anchor("RISK-001", "False green from stale or push-only data") == (
        "risk-001-false-green-from-stale-or-push-only-data"
    )
    assert refs.slug("RISK-013 Private key or token readable on prototypes") == (
        "risk-013-private-key-or-token-readable-on-prototypes"
    )


def test_the_risk_page_has_one_entry_per_risk() -> None:
    page = dg.risk_page()
    assert page.count("\n### RISK-") == 81
    assert "| [RISK-077](#" in page


def test_the_evidence_page_shows_no_quotation_of_a_document() -> None:
    page = dg.evidence_page()
    long_quotes = [
        c["source"]["quote"]
        for p in dg.EVIDENCE_SRC.glob("*.yaml")
        for c in (yaml.safe_load(p.read_text(encoding="utf-8")).get("claims") or [])
        if isinstance(c.get("source"), dict) and len(str(c["source"].get("quote", ""))) > 40
    ]
    assert long_quotes
    assert not [q for q in long_quotes if q in page]


def test_a_claim_row_carries_its_anchor() -> None:
    page = dg.evidence_page()
    assert '<span id="claim-tps3808g01-vit-ref"></span>`vit_ref`' in page


def test_a_risk_id_in_running_text_links_to_its_entry() -> None:
    out = dg.link_all("The prototype flash is not protected (RISK-013).", "../reference")
    assert (
        "[RISK-013](../reference/risk-register.md#risk-013-private-key-or-token-readable-on-prototypes)"
        in out
    )


def test_a_claim_id_links_but_a_longer_name_does_not() -> None:
    out = dg.link_all("Source: datasheet claim TPS3808G01.vit_ref, not TPS3808G01.vit_refx.", ".")
    assert "[TPS3808G01.vit_ref](evidence:evidence-register.html#claim-tps3808g01-vit-ref)" in out
    assert "TPS3808G01.vit_refx" in out and "[TPS3808G01.vit_refx]" not in out


def test_code_and_links_are_not_changed() -> None:
    text = "`RISK-013` and [RISK-013](x.md) and TPS3808G01.vit_ref in code: `TPS3808G01.vit_ref`"
    out = dg.link_all(text, ".")
    assert "`RISK-013`" in out and "`TPS3808G01.vit_ref`" in out
    assert out.count("](") == 2


def test_linking_is_idempotent() -> None:
    once = dg.link_all("RISK-001 and RISK-042, TPS3808G01.vit_ref.", "..")
    assert dg.link_all(once, "..") == once


def test_an_unknown_risk_is_an_error() -> None:
    with pytest.raises(ValueError, match="RISK-999"):
        dg.link_all("This names RISK-999.", ".")


def test_the_hand_written_pages_carry_the_links() -> None:
    assert dg.run(check=True) == 0


def test_the_generated_copies_are_written(tmp_path: Path) -> None:
    dg.generate(out=tmp_path)
    assert "## Summary" in (tmp_path / "risk-register.md").read_text(encoding="utf-8")
    assert "81 risks" in (tmp_path / "risk-register.md").read_text(encoding="utf-8")
    assert "511 claims from 40 parts" in (tmp_path / "evidence-register.md").read_text(
        encoding="utf-8"
    )


def test_a_part_reads_like_a_datasheet() -> None:
    page = dg.evidence_page()
    block = page[page.index("### TPS2553") :].split("\n### ", 1)[0]
    assert "**Absolute maximum ratings**" in block
    assert "| Parameter | Conditions | Min | Typ | Max | Unit | Source | Claim |" in block
    assert "| Voltage range from IN to OUT |  | -7 |  | 7 | V | p5 ✓ |" in block
