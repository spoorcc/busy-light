#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Picture panels for the Jenkins and Teams guides (plan 28, SYS-054).

Same assembly-sheet style as the setup tutorial (docs_setup_panels.py): line art with one accent
colour,
one action per panel, a step number in the corner and no sentences; the words are in the captions of
the page. Nothing is drawn by hand: the panels come from the PANELS table below.

The panels show ideas, not a device. The ring is a schematic of SYS-001 and has one neutral colour,
because the pattern of the ring is not defined. Names such as `building` and `Presence.Read` come
from
the two guides. The code on the Teams sign-in panel is empty cells: its format is not known.
"""

from __future__ import annotations

import re
from collections.abc import Callable
from pathlib import Path

import docs_setup_panels as base
import docs_status_gifs as gifs
from docs_setup_panels import (
    ACCENT,
    INK,
    PAPER,
    SOFT,
    WARN,
    arrow,
    badge,
    circle,
    cross,
    device,
    line,
    rect,
    tap,
    text,
    tick,
)

ROOT = Path(__file__).resolve().parents[1]
JENKINS_SVG = (
    Path(__file__).resolve().parent / "assets" / "jenkins.svg"
)  # simple-icons, CC0 file; see assets/README.md
OUT = ROOT / "docs" / "site" / "_art"
TINT = "#F7F6F2"
SCALE = 1.45  # Lumnal in the flow panels, pixels per millimetre
FLOW_Y = 175


# ---- drawing parts -------------------------------------------------------------------------


def browser(x: float, y: float, w: float, h: float, body: str = "") -> str:
    """A browser window: a bar with three dots, then the page."""
    dots = "".join(circle(x + 20 + 16 * k, y + 17, 4.5, fill=SOFT, width=0) for k in range(3))
    return rect(x, y, w, h, r=12) + line(x, y + 34, x + w, y + 34, INK, 3) + dots + body


def server(cx: float, cy: float, w: float = 110, h: float = 126) -> str:
    """A server: a box with three drive slots."""
    out = [rect(cx - w / 2, cy - h / 2, w, h, r=10)]
    for k in range(3):
        top = cy - h / 2 + 14 + k * 38
        out.append(rect(cx - w / 2 + 12, top, w - 24, 28, r=6, fill=TINT, width=3))
        out.append(circle(cx + w / 2 - 28, top + 14, 4.5, fill=ACCENT, width=0))
    return "".join(out)


def key(cx: float, cy: float, s: float = 1.0, angle: float = 135) -> str:
    """A key, for a token: an outlined bow, shaft and teeth in the line style of the panels.

    The angle is the turn of the key about its centre. The diagonal follows the Ionicons key
    (MIT licence), which has a hollow bow at the top right and the teeth at the lower left.
    """
    ring_x = cx - 22 * s
    bow_r = 16 * s
    shaft_h = 10 * s
    shaft_end = cx + 44 * s
    teeth = rect(cx + 22 * s, cy, 7 * s, 14 * s, r=2, fill=PAPER) + rect(
        shaft_end - 14 * s, cy, 6 * s, 10 * s, r=2, fill=PAPER
    )
    # Teeth and shaft first; the bow is drawn last, so it covers the joint.
    body = (
        teeth
        + rect(ring_x, cy - shaft_h / 2, shaft_end - ring_x, shaft_h, r=2, fill=PAPER)
        + circle(ring_x, cy, bow_r, fill=PAPER)
    )
    return f'<g transform="rotate({angle:.0f} {cx:.1f} {cy:.1f})">{body}</g>'


def lock(cx: float, cy: float, s: float = 1.0, colour: str = INK, shut: bool = True) -> str:
    """A padlock; open when `shut` is false."""
    lift = 0 if shut else -8 * s
    shackle = (
        f'<path d="M{cx - 9 * s:.1f},{cy - 4 * s:.1f} v{-9 * s + lift:.1f} '
        f"a{9 * s:.1f},{9 * s:.1f} 0 0 1 {18 * s:.1f},0 "
        f'v{(9 * s) if shut else 0:.1f}" fill="none" stroke="{colour}" '
        f'stroke-width="{5 * s:.1f}" stroke-linecap="round"/>'
    )
    return shackle + rect(
        cx - 17 * s,
        cy - 4 * s,
        34 * s,
        28 * s,
        r=6 * s,
        fill=PAPER,
        colour=colour,
        width=max(2, round(4 * s)),
    )


def clock(cx: float, cy: float, r: float = 50) -> str:
    return (
        circle(cx, cy, r)
        + line(cx, cy, cx, cy - r * 0.62, INK, 5)
        + line(cx, cy, cx + r * 0.45, cy + r * 0.1, ACCENT, 5)
        + circle(cx, cy, 4.5, fill=INK, width=0)
    )


def cloud(cx: float, cy: float, s: float = 1.0) -> str:
    """A cloud, for a service on the Internet."""

    def p(x: float, y: float) -> str:
        return f"{cx + x * s:.1f},{cy + y * s:.1f}"

    path = (
        f"M{p(-42, 26)} L{p(42, 26)} A{22 * s:.1f},{22 * s:.1f} 0 0 0 {p(42, -18)} "
        f"A{27 * s:.1f},{27 * s:.1f} 0 0 0 {p(2, -36)} "
        f"A{25 * s:.1f},{25 * s:.1f} 0 0 0 {p(-38, -10)} "
        f"A{19 * s:.1f},{19 * s:.1f} 0 0 0 {p(-42, 26)} Z"
    )
    return (
        f'<path d="{path}" fill="{PAPER}" stroke="{INK}" '
        f'stroke-width="{base.STROKE}" stroke-linejoin="round"/>'
    )


def person(cx: float, cy: float, s: float = 1.0) -> str:
    body = (
        f'<path d="M{cx - 32 * s:.1f},{cy + 34 * s:.1f} '
        f'a{32 * s:.1f},{32 * s:.1f} 0 0 1 {64 * s:.1f},0 z" fill="{PAPER}" '
        f'stroke="{INK}" stroke-width="{base.STROKE}" stroke-linejoin="round"/>'
    )
    return body + circle(cx, cy - 22 * s, 17 * s)


def play(cx: float, cy: float, size: float = 22, colour: str = ACCENT) -> str:
    pts = (
        f"{cx - size * 0.7:.1f},{cy - size:.1f} "
        f"{cx + size:.1f},{cy:.1f} {cx - size * 0.7:.1f},{cy + size:.1f}"
    )
    return (
        f'<polygon points="{pts}" fill="{colour}" '
        f'stroke="{colour}" stroke-width="4" stroke-linejoin="round"/>'
    )


def job(cx: float, cy: float, lit: int = -1) -> str:
    """A Jenkins job as a box with three steps; step `lit` is marked."""
    w, h = 130, 126
    out = [rect(cx - w / 2, cy - h / 2, w, h, r=10)]
    for k in range(3):
        top = cy - h / 2 + 14 + k * 38
        on = k == lit
        out.append(
            rect(
                cx - w / 2 + 12,
                top,
                w - 24,
                28,
                r=6,
                fill=ACCENT if on else TINT,
                colour=ACCENT if on else INK,
                width=3,
            )
        )
    return "".join(out)


def jenkins_mark(cx: float, cy: float, size: float = 44, colour: str = INK) -> str:
    """The Jenkins butler mark, centred on (cx, cy), `size` pixels high."""
    match = re.search(r'<path d="([^"]+)"', JENKINS_SVG.read_text(encoding="utf-8"))
    assert match, JENKINS_SVG
    k = size / 24
    return (
        f'<g transform="translate({cx - 12 * k:.1f} {cy - 12 * k:.1f}) scale({k:.3f})">'
        f'<path d="{match.group(1)}" fill="{colour}"/></g>'
    )


def bar(x: float, y: float, w: float, colour: str = SOFT) -> str:
    return line(x, y, x + w, y, colour, 6)


def lumnal(cx: float = 395, cy: float = FLOW_Y) -> str:
    return device(cx, cy, SCALE)


def sent(x1: float, x2: float, y: float = FLOW_Y) -> str:
    return arrow(x1, y, x2, y)


# ---- panels --------------------------------------------------------------------------------


def p_route(source: Callable[[float, float], str], asks: bool) -> str:
    """Lumnal and a source of status. Lumnal asks and gets an answer, or the source sends."""
    body = lumnal(100) + source(385, FLOW_Y)
    if asks:
        return body + arrow(165, 138, 318, 138) + arrow(318, 212, 165, 212)
    return body + arrow(318, FLOW_Y, 165, FLOW_Y)


def p_token_copy() -> str:
    """Copy the token from the Lumnal web page and store it as a secret on a server."""
    page = browser(28, 105, 170, 140, key(113, 180, 1.1))
    secret = server(385, FLOW_Y, 104, 120) + lock(420, 232, 0.9)
    return badge(1) + page + sent(208, 300) + secret


def p_send(number: int, lit: int, words: list[str]) -> str:
    """A job step sends a state to Lumnal."""
    out = badge(number) + job(85, FLOW_Y, lit) + lumnal(405) + sent(160, 335)
    for k, word in enumerate(words):
        out += text(248, 140 - 22 * (len(words) - 1 - k), word, size=18, colour=ACCENT)
    return out


def p_heartbeat(number: int) -> str:
    """The sender repeats a short message to Lumnal at least every 5 minutes."""
    out = badge(number) + server(85, FLOW_Y, 104, 120) + lumnal(405)
    for x in (160, 225, 290):
        out += arrow(x, 215, x + 45, 215)
    return out + clock(245, 120, 32) + text(245, 190, "5 min", size=22, colour=ACCENT)


def p_start_build() -> str:
    return (
        badge(1)
        + job(125, FLOW_Y, 0)
        + circle(355, FLOW_Y, 48, fill=PAPER, colour=ACCENT, width=6)
        + play(362, FLOW_Y, 24)
        + tap(405, 135)
    )


def p_ring_shows(number: int, word: str, mark: str = "") -> str:
    return (
        badge(number)
        + device(240, FLOW_Y, 2.4)
        + text(240, 312, word, size=28, colour=ACCENT)
        + mark
    )


def p_lost() -> str:
    return (
        device(215, FLOW_Y, 2.2)
        + cross(405, 105, 28)
        + text(240, 312, "no news", size=28, colour=WARN)
    )


def p_https() -> str:
    bad = (
        lock(120, 150, 1.9, WARN, shut=False)
        + text(120, 250, "http", size=34, colour=WARN)
        + cross(120, 292, 14)
    )
    good = (
        lock(360, 150, 1.9, ACCENT, shut=True)
        + text(360, 250, "https", size=34, colour=ACCENT)
        + tick(360, 292, 16)
    )
    return line(240, 50, 240, 310, SOFT, 4) + bad + good


def p_registry() -> str:
    """Pick a list entry on the Lumnal web page."""
    rows = ""
    for k in range(3):
        y = 100 + k * 56
        on = k == 1
        rows += rect(
            90,
            y,
            300,
            42,
            r=8,
            fill=TINT if not on else PAPER,
            colour=ACCENT if on else SOFT,
            width=5 if on else 3,
        )
        if not on:
            rows += bar(110, y + 21, 140 + 30 * k)
    return rows


def p_preset(label: str) -> str:
    rows = (
        p_registry()
        + text(158, 187, label, size=22, colour=ACCENT, anchor="start")
        + jenkins_mark(126, 177, 38, ACCENT)
    )
    return badge(2) + browser(60, 62, 360, 240, rows) + tap(372, 177)


def p_fields() -> str:
    rows = ""
    for k, width in enumerate((200, 90, 120, 0)):
        y = 98 + k * 48
        rows += rect(90, y, 300, 36, r=8, fill=PAPER, colour=INK, width=3)
        rows += (
            bar(106, y + 18, width)
            if width
            else text(106, y + 27, "••••••", size=24, anchor="start")
        )
    return badge(3) + browser(60, 62, 360, 240, rows)


def p_interval() -> str:
    return badge(4) + clock(240, 150, 78) + text(240, 300, "30 s", size=38, colour=ACCENT)


def p_token_create() -> str:
    return (
        badge(1)
        + server(120, FLOW_Y)
        + jenkins_mark(120, 290, 76)
        + sent(200, 275)
        + key(365, FLOW_Y, 1.7)
    )


def p_admin() -> str:
    card = rect(255, 120, 190, 80, r=12, fill=TINT, colour=ACCENT, width=5) + text(
        350, 170, "Presence.Read", size=21, colour=INK
    )
    return badge(1) + person(105, 155, 1.5) + sent(180, 240) + card + tick(430, 214, 14)


def p_pick_teams() -> str:
    rows = p_registry() + text(110, 187, "Teams", size=22, colour=ACCENT, anchor="start")
    return badge(2) + browser(60, 62, 360, 240, rows) + tap(372, 177)


def p_code() -> str:
    cells = "".join(
        rect(34 + 20 * k, 175, 17, 28, r=4, fill=PAPER, colour=ACCENT, width=3) for k in range(6)
    )
    window = browser(18, 105, 168, 130, cells)
    phone = base.phone(385, base.PHONE_TOP) + rect(
        325, base.PHONE_TOP + 32, 120, 24, r=12, fill=TINT, colour=INK, width=3
    )
    fields = "".join(
        rect(338 + 20 * k, 195, 17, 28, r=4, fill=PAPER, colour=ACCENT, width=3)
        for k in range(0, 4)
    )
    return badge(3) + window + sent(195, 285) + phone + fields + tap(385, 262)


def p_signin() -> str:
    body = base.phone(240, base.PHONE_TOP)
    avatar = (
        circle(240, 100, 26, fill=TINT)
        + circle(240, 94, 9, fill=INK, width=0)
        + line(226, 112, 254, 112, INK, 5)
    )
    fields = (
        bar(190, 160, 100)
        + rect(185, 190, 110, 32, r=8, fill=PAPER, colour=INK, width=3)
        + text(205, 214, "••••", size=22, anchor="start")
    )
    button = rect(190, 250, 100, 38, r=19, fill=ACCENT, colour=ACCENT, width=0)
    return badge(4) + body + avatar + fields + button + tap(240, 269) + lock(405, 150, 1.4, ACCENT)


def p_colours() -> str:
    swatches = ""
    for k, name in enumerate(("teams-available", "teams-busy", "teams-away", "teams-offline")):
        colour = next(look.colour for look in gifs.LOOKS if look.name == name)
        swatches += circle(90 + 100 * k, 120, 38, fill=colour, colour=INK, width=4)
    return badge(5) + swatches + tap(330, 168) + device(240, 265, 1.0)


def p_state_sent() -> str:
    return (
        badge(2)
        + server(85, FLOW_Y, 104, 120)
        + lumnal(405)
        + sent(160, 335)
        + text(248, 140, "failure", size=20, colour=ACCENT)
    )


def cloud_source(cx: float, cy: float) -> str:
    return cloud(cx - 6, cy - 6, 1.2) + text(cx - 6, cy + 62, "Microsoft", size=19, weight=600)


def server_source(cx: float, cy: float) -> str:
    return server(cx, cy)


def jenkins_source(cx: float, cy: float) -> str:
    return server(cx, cy) + jenkins_mark(cx, cy + 112, 76)


PANELS: dict[str, tuple[Callable[[], str], str]] = {
    "jenkins/00-ask": (
        lambda: p_route(jenkins_source, True),
        "Lumnal sends a question to the Jenkins server. The server sends the build state back.",
    ),
    "jenkins/00-tell": (
        lambda: p_route(jenkins_source, False),
        "The Jenkins server sends the build state to Lumnal. Lumnal does not ask.",
    ),
    "jenkins/a1-token": (
        p_token_create,
        "A Jenkins server gives a key. The key stands for an API token.",
    ),
    "jenkins/a2-preset": (
        lambda: p_preset("Jenkins"),
        "The Lumnal web page shows a list of presets. A finger taps the Jenkins preset.",
    ),
    "jenkins/a3-fields": (
        p_fields,
        "The Lumnal web page shows four fields: address, job, user name and API token.",
    ),
    "jenkins/a4-interval": (
        p_interval,
        "A clock shows 30 seconds, the default time between two questions.",
    ),
    "jenkins/ax-https": (
        p_https,
        "An open lock with a cross marks the http address. "
        "A closed lock with a tick marks the https address.",
    ),
    "jenkins/t1-token": (
        p_token_copy,
        "The key from the Lumnal web page goes into a secret store on the Jenkins server.",
    ),
    "jenkins/t2-start": (
        lambda: p_send(2, 0, ["building"]),
        "The first step of a Jenkins job sends the state building to Lumnal.",
    ),
    "jenkins/t3-end": (
        lambda: p_send(3, 2, ["success · unstable", "failure · aborted"]),
        "The last step of a Jenkins job sends the result of the build to Lumnal.",
    ),
    "jenkins/t4-heartbeat": (
        lambda: p_heartbeat(4),
        "The Jenkins server sends a short message to Lumnal at least every 5 minutes.",
    ),
    "jenkins/c1-start": (p_start_build, "A finger starts a build of the Jenkins job."),
    "jenkins/c2-building": (
        lambda: p_ring_shows(2, "building"),
        "The ring of Lumnal shows the state building while the build runs.",
    ),
    "jenkins/c3-result": (
        lambda: p_ring_shows(3, "result", tick(405, 100, 20)),
        "The ring of Lumnal shows the result when the build ends, marked with a tick.",
    ),
    "jenkins/cx-lost": (
        p_lost,
        "The ring of Lumnal shows a connection error when no news arrives. "
        "A cross marks the failure.",
    ),
    "teams/00-ask": (
        lambda: p_route(cloud_source, True),
        "Lumnal sends a question to Microsoft. Microsoft sends your Teams status back.",
    ),
    "teams/00-tell": (
        lambda: p_route(server_source, False),
        "A server sends your Teams status to Lumnal. Lumnal does not ask.",
    ),
    "teams/a1-admin": (
        p_admin,
        "An administrator registers Lumnal with the permission Presence.Read, marked with a tick.",
    ),
    "teams/a2-teams": (p_pick_teams, "The Lumnal web page shows a list. A finger taps Teams."),
    "teams/a3-code": (
        p_code,
        "The Lumnal web page shows a code. "
        "A phone shows the Microsoft address and a field for the code.",
    ),
    "teams/a4-signin": (
        p_signin,
        "A phone shows the work account sign-in of Microsoft. A closed lock marks the sign-in.",
    ),
    "teams/a5-colours": (
        p_colours,
        "Four colours, one for each Teams state. A finger taps a colour for Lumnal.",
    ),
    "teams/b1-token": (
        p_token_copy,
        "The key from the Lumnal web page goes into a secret store on your server.",
    ),
    "teams/b2-state": (
        p_state_sent,
        "Your server sends a state to Lumnal when your Teams status changes.",
    ),
    "teams/b3-heartbeat": (
        lambda: p_heartbeat(3),
        "Your server sends a short message to Lumnal at least every 5 minutes.",
    ),
}


def render(name: str) -> str:
    draw, label = PANELS[name]
    return base._frame(draw(), label)


def generate(out: Path = OUT) -> list[Path]:
    written = []
    for name in PANELS:
        path = out / f"{name}.svg"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(render(name), encoding="utf-8")
        written.append(path)
    return written


if __name__ == "__main__":
    for written_path in generate():
        print(written_path.relative_to(ROOT))
