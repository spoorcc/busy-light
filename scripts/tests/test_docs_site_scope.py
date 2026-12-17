# SPDX-License-Identifier: Apache-2.0
"""The documentation site describes the product. Build pages live in docs/contributing."""

from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
SITE = ROOT / "docs" / "site"
CONTRIBUTING = ROOT / "docs" / "contributing"
MOVED = [
    "how-to/develop-and-check.md",
    "how-to/build-the-site.md",
    "how-to/run-hardware-checks.md",
    "how-to/add-a-circuit.md",
    "tutorials/first-checks.md",
    "reference/documents.md",
    "reference/fabrication-output.md",
    "explanation/sourcing.md",
    "explanation/routing-strategy.md",
    "explanation/verification.md",
]


@pytest.mark.parametrize("name", MOVED)
def test_a_contributor_page_is_not_on_the_site(name: str) -> None:
    assert not (SITE / name).exists()
    assert (CONTRIBUTING / Path(name).name).exists()


def test_the_site_navigation_lists_no_contributor_page() -> None:
    index = (SITE / "index.md").read_text(encoding="utf-8")
    for name in MOVED:
        assert Path(name).stem not in {line.strip() for line in index.splitlines()}, name
