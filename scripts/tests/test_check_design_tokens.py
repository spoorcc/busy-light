# SPDX-License-Identifier: Apache-2.0
"""TC-378: the page styles use the design tokens only (SYS-054, DESIGN.md section 3)."""

import check_design_tokens as cdt
import pytest

TOKENS = {"--space-8": ".5rem", "--text-14": ".875rem", "--radius-12": "12px"}


def test_the_stored_styles_have_no_findings() -> None:
    assert cdt.main() == 0


@pytest.mark.parametrize(
    "rule",
    [
        "a { padding: .7rem; }",
        "a { margin: 0 -5px; }",
        "a { gap: calc(3px + 1%); }",
        "a { font-size: 13px }",
        "a { font: 700 .7rem/1.4 serif; }",
        "a { border-radius: 14px; }",
        "a { padding: var(--space-9); }",
        "a { padding: var(--radius-12); }",
        "@media (max-width: 640px) { a { color: red; } }",
    ],
)
def test_a_value_outside_the_scale_is_found(rule: str) -> None:
    assert len(cdt.check_text(rule, "x.css", TOKENS)) == 1


@pytest.mark.parametrize(
    "rule",
    [
        "a { padding: var(--space-8) 0 1px auto; margin: calc(var(--space-8) * -1); }",
        "a { border-radius: 50%; width: 220px; }",
        "text { font: 700 34px serif; }",
        "/* padding: 3px */",
        "a { margin: -110px 0; /* token-exempt: half of the disc */ }",
        "@media (max-width: 42rem) { a { color: red; } }",
    ],
)
def test_a_correct_rule_passes(rule: str) -> None:
    assert cdt.check_text(rule, "x.css", TOKENS) == []


def test_a_page_in_one_file_repeats_the_tokens_correctly() -> None:
    page = (
        "<style>:root { --space-8: 9px; } a { padding: var(--space-8); font-size: var(--text-14); }"
    )
    assert cdt.check_text(page, "p.html", TOKENS) == [
        "p.html: --space-8 is 9px, tokens.css has .5rem",
        "p.html: --text-14 is used and not defined in the page",
    ]
