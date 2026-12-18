# SPDX-License-Identifier: Apache-2.0
"""Plan 26 S1: every relative link of sourcing/README.md names an existing file or folder."""

import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
README = ROOT / "sourcing" / "README.md"
MIN_LINKS = 3
LINK = re.compile(r"\]\(([^)\s]+)\)")


def _relative_links() -> list[str]:
    targets = LINK.findall(README.read_text(encoding="utf-8"))
    return [t.split("#", 1)[0] for t in targets if not t.startswith(("http://", "https://", "#"))]


def test_the_index_has_links() -> None:
    assert len(_relative_links()) >= MIN_LINKS


def test_every_relative_link_resolves() -> None:
    missing = [t for t in _relative_links() if not (README.parent / t).exists()]
    assert missing == []


def test_every_index_path_in_backticks_exists_or_is_planned() -> None:
    """Paths named in the index exist now, except the part records that plan 26 S2 adds."""
    text = README.read_text(encoding="utf-8")
    paths = re.findall(r"`((?:hw|docs|scripts)/[^`\s]+)`", text)
    missing = [p for p in paths if not (ROOT / p).exists()]
    assert missing == []
