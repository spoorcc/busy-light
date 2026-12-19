# SPDX-License-Identifier: Apache-2.0
"""The web interface design prototype (SYS-014, SYS-015, SYS-016; plan 30 flow overview)."""

import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
PROTO = ROOT / "docs" / "site" / "_static" / "web"
HTML = (PROTO / "index.html").read_text(encoding="utf-8")
JS = (PROTO / "web.js").read_text(encoding="utf-8")

# The approved default appearance of each state (SYS-061): state, colour, pattern.
SYS_061 = {
    "unknown": ("#ffffff", "steady"),
    "building": ("#1f78d1", "rotate"),
    "success": ("#2e9e44", "steady"),
    "unstable": ("#f2c12e", "steady"),
    "failure": ("#d32f2f", "blink"),
    "aborted": ("#7b3fb0", "steady"),
}


def _screen_ids() -> set[str]:
    return set(re.findall(r'<section class="screen" id="([^"]+)"', HTML))


def test_every_screen_named_in_the_script_exists() -> None:
    listed = re.search(r"var SCREENS = \[([^\]]+)\]", JS)
    assert listed is not None
    for name in re.findall(r'"([a-z]+)"', listed.group(1)):
        assert name in _screen_ids(), name


def test_every_link_and_go_target_points_to_a_screen() -> None:
    targets = set(re.findall(r'href="#([a-z]+)"', HTML)) | set(
        re.findall(r'data-go="([a-z]+)"', HTML)
    )
    missing = targets - _screen_ids()
    assert missing == set(), missing


def test_every_flow_frame_opens_a_screen() -> None:
    frames = re.findall(r'\{ id: "([a-z]+)"', JS)
    assert frames and set(frames) <= _screen_ids()


def test_the_appearance_defaults_are_the_approved_table_of_sys_061() -> None:
    for state, (colour, pattern) in SYS_061.items():
        row = re.search(
            rf'<tr data-state-row="{state}" data-colour="([^"]+)" data-pattern="([a-z]+)"', HTML
        )
        assert row is not None, state
        assert (row.group(1), row.group(2)) == (colour, pattern), state


def test_the_prototype_is_marked_as_a_design_and_not_the_device() -> None:
    assert "Design prototype" in HTML
    assert "not the device" in HTML.lower()


def test_the_ring_uses_the_led_positions_of_the_setup_page() -> None:
    """The web ring and the setup ring draw the same two arches (SYS-001, ADR-0027)."""
    setup_js = (ROOT / "docs" / "site" / "_prototype" / "setup" / "setup.js").read_text(
        encoding="utf-8"
    )

    def angles(text: str) -> list[str]:
        match = re.search(r"var ANGLES = \[([^\]]+)\]", text)
        assert match is not None
        return re.findall(r"[0-9.]+", match.group(1))

    assert angles(JS) == angles(setup_js)
    assert len(angles(JS)) == 32
