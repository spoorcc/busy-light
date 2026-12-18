#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Picture panels for the setup tutorial (plan 28, SYS-054).

The panels are drawn from the PANELS table below; nothing is drawn by hand. They use line art with
one accent colour, one action per panel, and no sentences: the words are in the captions of the
page.
The setup screens come from the design prototype in docs/site/_prototype/setup/screens (a picture
of a draft page, not a device). The ring is a schematic of SYS-001 (32 LEDs on the ring, 4 under the
centre button), not the board.
"""

from __future__ import annotations

import base64
import colorsys
import io
import math
from collections.abc import Callable
from pathlib import Path

import docs_led_layout as layout
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
SCREENS = ROOT / "docs" / "site" / "_prototype" / "setup" / "screens"
OUT = ROOT / "docs" / "site" / "_art" / "setup"

W, H = 480, 340
INK = "#1B1E23"
ACCENT = "#308C89"
WARN = "#D32F2F"
PAPER = "#FFFFFF"
SOFT = "#E4E2DA"
STROKE = 4
RING_LEDS = layout.RING_LEDS  # SYS-001
CENTRE_LEDS = layout.CENTRE_LEDS  # SYS-001
PX_PER_MM = 2.0  # one scale for the phone and for Lumnal in the full-size panels
PHONE_W, PHONE_H = (
    142.0,
    304.0,
)  # a phone of 71 mm by 152 mm at PX_PER_MM; the screen keeps the 390:844 ratio
SCREEN_PX = (195, 422)  # the prototype screens at half size, to keep the panels small


# ---- drawing parts -------------------------------------------------------------------------


def _hex(h: float, s: float = 0.8, v: float = 0.95) -> str:
    r, g, b = colorsys.hsv_to_rgb(h, s, v)
    return f"#{round(r * 255):02X}{round(g * 255):02X}{round(b * 255):02X}"


def line(  # noqa: PLR0913, PLR0917  (the attributes of one SVG element)
    x1: float,
    y1: float,
    x2: float,
    y2: float,
    colour: str = INK,
    width: int = STROKE,
    dash: str = "",
) -> str:
    extra = f' stroke-dasharray="{dash}"' if dash else ""
    return (
        f'<line x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}" stroke="{colour}" '
        f'stroke-width="{width}" stroke-linecap="round"{extra}/>'
    )


def rect(  # noqa: PLR0913, PLR0917  (the attributes of one SVG element)
    x: float,
    y: float,
    w: float,
    h: float,
    r: float = 10,
    fill: str = PAPER,
    colour: str = INK,
    width: int = STROKE,
) -> str:
    return (
        f'<rect x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h:.1f}" rx="{r}" fill="{fill}" '
        f'stroke="{colour}" stroke-width="{width}" stroke-linejoin="round"/>'
    )


def circle(  # noqa: PLR0913, PLR0917  (the attributes of one SVG element)
    cx: float, cy: float, r: float, fill: str = PAPER, colour: str = INK, width: int = STROKE
) -> str:
    stroke = f' stroke="{colour}" stroke-width="{width}"' if width else ""
    return f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="{r:.1f}" fill="{fill}"{stroke}/>'


def text(  # noqa: PLR0913, PLR0917  (the attributes of one SVG element)
    x: float,
    y: float,
    content: str,
    size: int = 20,
    colour: str = INK,
    anchor: str = "middle",
    weight: int = 700,
) -> str:
    return (
        f'<text x="{x:.1f}" y="{y:.1f}" '
        f'font-family="Inter, Noto Sans, sans-serif" font-size="{size}" '
        f'font-weight="{weight}" fill="{colour}" text-anchor="{anchor}">{content}</text>'
    )


def badge(number: int) -> str:
    """The big step number of an assembly sheet."""
    return circle(38, 38, 26, fill=INK, width=0) + text(38, 48, str(number), size=30, colour=PAPER)


def arrow(x1: float, y1: float, x2: float, y2: float, colour: str = ACCENT) -> str:
    angle = math.atan2(y2 - y1, x2 - x1)
    head = [
        (x2 - 16 * math.cos(angle - 0.45), y2 - 16 * math.sin(angle - 0.45)),
        (x2, y2),
        (x2 - 16 * math.cos(angle + 0.45), y2 - 16 * math.sin(angle + 0.45)),
    ]
    points = " ".join(f"{px:.1f},{py:.1f}" for px, py in head)
    return (
        line(x1, y1, x2, y2, colour, 5)
        + f'<polyline points="{points}" fill="none" stroke="{colour}" stroke-width="5" '
        'stroke-linecap="round" stroke-linejoin="round"/>'
    )


def tap(cx: float, cy: float) -> str:
    """Short rays round a point: a finger touches here."""
    rays = []
    for i in range(8):
        a = i * math.pi / 4
        rays.append(
            line(
                cx + 14 * math.cos(a),
                cy + 14 * math.sin(a),
                cx + 26 * math.cos(a),
                cy + 26 * math.sin(a),
                ACCENT,
                4,
            )
        )
    return circle(cx, cy, 6, fill=ACCENT, width=0) + "".join(rays)


def tick(cx: float, cy: float, size: float = 22, colour: str = ACCENT) -> str:
    pts = (
        f"{cx - size:.1f},{cy:.1f} {cx - size / 3:.1f},{cy + size * 0.7:.1f} "
        f"{cx + size:.1f},{cy - size * 0.7:.1f}"
    )
    return (
        f'<polyline points="{pts}" fill="none" stroke="{colour}" stroke-width="8" '
        f'stroke-linecap="round" stroke-linejoin="round"/>'
    )


def cross(cx: float, cy: float, size: float = 18, colour: str = WARN) -> str:
    return line(cx - size, cy - size, cx + size, cy + size, colour, 8) + line(
        cx - size, cy + size, cx + size, cy - size, colour, 8
    )


def wifi(cx: float, cy: float, size: float = 40, colour: str = INK) -> str:
    arcs = []
    for k in (1, 2, 3):
        r = size * k / 3
        x1, y1 = cx - r * math.sin(math.radians(40)), cy - r * math.cos(math.radians(40))
        x2, y2 = cx + r * math.sin(math.radians(40)), cy - r * math.cos(math.radians(40))
        arcs.append(
            f'<path d="M{x1:.1f},{y1:.1f} A{r:.1f},{r:.1f} 0 0 1 {x2:.1f},{y2:.1f}" '
            f'fill="none" stroke="{colour}" stroke-width="{STROKE + 1}" stroke-linecap="round"/>'
        )
    return "".join(arcs) + circle(cx, cy, 4.5, fill=colour, width=0)


def ring(cx: float, cy: float, scale: float, lit: str = ACCENT) -> str:
    """The LEDs D1 to D36 at the positions of the board. `scale` is pixels per millimetre."""
    dots = []
    for i, (x, y) in enumerate(layout.led_positions()):
        centre_led = i >= RING_LEDS
        colour = SOFT if centre_led else lit
        dots.append(
            circle(
                cx + x * scale,
                cy + y * scale,
                scale * (1.2 if centre_led else 1.7),
                fill=colour,
                width=0,
            )
        )
    return "".join(dots)


def device(cx: float, cy: float, scale: float = 2.5, lit: str = ACCENT, rays: bool = False) -> str:
    """Lumnal from above: housing, connector in the right gap, centre button and LEDs."""
    housing = layout.HOUSING_RADIUS_MM * scale
    box_x, box_y, half_x, half_y = layout.connector_box_mm()
    parts = [
        circle(cx, cy, housing, fill="#F7F6F2", width=max(2, round(scale * 1.2))),
        rect(
            cx + (box_x - half_x) * scale,
            cy + (box_y - half_y) * scale,
            2 * half_x * scale,
            2 * half_y * scale,
            r=3,
            fill=SOFT,
            width=max(2, round(scale)),
        ),
        circle(cx, cy, layout.BUTTON_RADIUS_MM * scale, fill=PAPER, width=max(2, round(scale))),
        ring(cx, cy, scale, lit),
    ]
    if rays:
        for i in range(12):
            a = 2 * math.pi * i / 12
            parts.append(
                line(
                    cx + housing * 1.12 * math.cos(a),
                    cy + housing * 1.12 * math.sin(a),
                    cx + housing * 1.26 * math.cos(a),
                    cy + housing * 1.26 * math.sin(a),
                    ACCENT,
                    4,
                )
            )
    return "".join(parts)


QR_MODULES = 25  # a version 2 symbol
QR_QUIET = 2  # white modules round the symbol
FINDER_LAST = 6  # a finder pattern is 7 modules wide: its last index
FINDER_GAP = 2  # the separator is the ring of index 2 in a finder


def qr_matrix() -> list[list[bool]]:
    """A QR-like symbol of 25 x 25 modules: finder, timing and alignment patterns and about half
    dark data modules.

    The data modules come from a fixed pseudo-random sequence. The symbol encodes nothing and does
    not scan.
    """
    n = QR_MODULES
    fixed: dict[tuple[int, int], bool] = {}

    def finder(row0: int, col0: int) -> None:
        for r in range(-1, 8):  # the ring of white modules round the finder is the separator
            for c in range(-1, 8):
                row, col = row0 + r, col0 + c
                if 0 <= row < n and 0 <= col < n:
                    ring = max(abs(r - 3), abs(c - 3))
                    fixed[(row, col)] = (
                        ring in (3, 1, 0)
                        and 0 <= r <= FINDER_LAST
                        and 0 <= c <= FINDER_LAST
                        and ring != FINDER_GAP
                    )

    finder(0, 0)
    finder(0, n - 7)
    finder(n - 7, 0)
    for i in range(8, n - 8):  # the timing patterns
        fixed[(6, i)] = i % 2 == 0
        fixed[(i, 6)] = i % 2 == 0
    for r in range(-2, 3):  # the alignment pattern of version 2
        for c in range(-2, 3):
            fixed[(n - 7 + r, n - 7 + c)] = max(abs(r), abs(c)) != 1
    state = 0x2F6B
    matrix = []
    for row in range(n):
        line_ = []
        for col in range(n):
            state = (state * 1103515245 + 12345) & 0x7FFFFFFF
            line_.append(fixed.get((row, col), bool((state >> 16) & 1)))
        matrix.append(line_)
    return matrix


def qr(x: float, y: float, size: float) -> str:
    """A QR-like picture (it does not scan). `size` includes the quiet zone."""
    total = QR_MODULES + 2 * QR_QUIET
    cell = size / total
    out = [f'<rect x="{x:.1f}" y="{y:.1f}" width="{size:.1f}" height="{size:.1f}" fill="{PAPER}"/>']
    for row, cells in enumerate(qr_matrix()):
        col = 0
        while col < QR_MODULES:  # one rectangle for each run of dark modules in a row
            if not cells[col]:
                col += 1
                continue
            start = col
            while col < QR_MODULES and cells[col]:
                col += 1
            out.append(
                f'<rect x="{x + (QR_QUIET + start) * cell:.2f}" '
                f'y="{y + (QR_QUIET + row) * cell:.2f}" '
                f'width="{(col - start) * cell:.2f}" height="{cell:.2f}" '
                f'fill="{INK}" shape-rendering="crispEdges"/>'
            )
    return "".join(out)


def screen_uri(name: str) -> str:
    image = Image.open(SCREENS / name).convert("RGB").resize(SCREEN_PX, Image.Resampling.LANCZOS)
    buffer = io.BytesIO()
    image.save(buffer, "PNG", optimize=True)
    return "data:image/png;base64," + base64.b64encode(buffer.getvalue()).decode()


def phone(cx: float, y: float, screen: str = "", scale: float = 1.0) -> str:
    """The one phone of all panels, centred on cx with its top at y. Only the parts panel scales
    it."""
    w, h = PHONE_W * scale, PHONE_H * scale
    x = cx - w / 2
    out = [
        rect(x, y, w, h, r=18 * scale, fill=INK, colour=INK, width=max(1, round(STROKE * scale)))
    ]
    inner = (x + 7 * scale, y + 14 * scale, w - 14 * scale, h - 28 * scale)
    if screen:
        clip = "clip-" + Path(screen).stem
        out.append(
            f'<clipPath id="{clip}"><rect x="{inner[0]:.1f}" y="{inner[1]:.1f}" '
            f'width="{inner[2]:.1f}" height="{inner[3]:.1f}" rx="{8 * scale:.1f}"/></clipPath>'
        )
        out.append(
            f'<image href="{screen_uri(screen)}" '
            f'x="{inner[0]:.1f}" y="{inner[1]:.1f}" width="{inner[2]:.1f}" '
            f'height="{inner[3]:.1f}" preserveAspectRatio="xMidYMid slice" '
            f'clip-path="url(#{clip})"/>'
        )
    else:
        out.append(rect(*inner, r=8 * scale, fill=PAPER, colour=PAPER, width=0))
    return "".join(out)


PHONE_TOP = (H - PHONE_H) / 2


def screen_y(fraction: float) -> float:
    """The height of a point on the phone screen, as a fraction of the screen from the top."""
    return PHONE_TOP + 14 + fraction * (PHONE_H - 28)


# ---- panels --------------------------------------------------------------------------------


def _frame(body: str, label: str) -> str:
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" '
        f'role="img" aria-label="{label}">'
        f'<title>{label}</title><rect width="{W}" height="{H}" fill="{PAPER}"/>{body}</svg>\n'
    )


def parts() -> str:
    cells: list[tuple[float, float, str, Callable[[float, float], str]]] = [
        (95, 100, "Lumnal", lambda cx, cy: device(cx, cy, 0.76, lit=INK)),
        (
            240,
            100,
            "USB-C supply",
            lambda cx, cy: (
                rect(cx - 28, cy - 24, 56, 48, r=8)
                + line(cx - 12, cy - 24, cx - 12, cy - 38)
                + line(cx + 12, cy - 24, cx + 12, cy - 38)
                + line(cx + 28, cy, cx + 44, cy, width=5)
            ),
        ),
        (
            385,
            100,
            "Label",
            lambda cx, cy: (
                rect(cx - 40, cy - 32, 80, 64, r=8)
                + qr(cx - 32, cy - 26, 52)
                + line(cx + 22, cy - 12, cx + 30, cy - 12, width=3)
                + line(cx + 22, cy, cx + 30, cy, width=3)
                + line(cx + 22, cy + 12, cx + 30, cy + 12, width=3)
            ),
        ),
        (
            165,
            250,
            "Wi-Fi password",
            lambda cx, cy: (
                wifi(cx, cy - 4, 30)
                + rect(cx - 40, cy + 8, 80, 28, r=8, width=3)
                + text(cx, cy + 30, "••••", size=22)
            ),
        ),
        (315, 246, "Phone", lambda cx, cy: phone(cx, cy - 58, scale=0.38)),
    ]
    out = []
    for cx, cy, name, draw in cells:
        out.append(draw(cx, cy))
        out.append(text(cx, cy + (78 if name == "Phone" else 62), name, size=17, weight=600))
    return "".join(out)


def p_plug() -> str:
    scale = PX_PER_MM
    cx, cy = 150, 170
    port_x = cx + layout.HOUSING_RADIUS_MM * scale  # the housing edge in the connector gap
    brick = (
        rect(385, 135, 76, 70, r=10)
        + line(405, 135, 405, 112)
        + line(437, 135, 437, 112)
        + line(461, 170, 473, 170, width=3)
    )
    cable = line(port_x + 8, cy, 385, 170, width=6) + rect(
        port_x - 2, cy - 10, 16, 20, r=4, fill=INK
    )
    return badge(1) + device(cx, cy, scale, rays=True) + cable + brick


def p_scan() -> str:
    label = (
        rect(40, 105, 190, 130, r=10, fill="#F7F6F2")
        + qr(52, 115, 118)
        + line(184, 146, 214, 146, width=3)
        + line(184, 168, 214, 168, width=3)
        + line(184, 190, 214, 190, width=3)
    )
    rays = line(318, 40, 232, 128, ACCENT, 3, "8 8") + line(318, 70, 232, 190, ACCENT, 3, "8 8")
    return badge(2) + label + rays + phone(390, PHONE_TOP)


def p_join() -> str:
    body = phone(240, PHONE_TOP)
    wifi_big = wifi(240, 140, 52)
    rows = rect(186, 200, 108, 34, r=8, fill="#F7F6F2", colour=INK, width=3) + wifi(
        202, 224, 10, INK
    )
    rows += line(216, 217, 282, 217, SOFT, 6) + line(216, 228, 264, 228, SOFT, 6)
    rows += rect(186, 246, 108, 34, r=8, fill=PAPER, colour=SOFT, width=3)
    return badge(3) + body + wifi_big + rows + tap(282, 222) + tick(385, 222, 20)


def p_screen(number: int, name: str, extra: str = "") -> Callable[[], str]:
    def draw() -> str:
        return badge(number) + phone(240, PHONE_TOP, name) + extra

    return draw


def p_web_password() -> str:
    extra = circle(380, 90, 46, fill=PAPER, colour=ACCENT, width=6) + text(
        380, 100, "10+", size=34, colour=ACCENT
    )
    return p_screen(6, "03-web-password.png", extra + tap(240, screen_y(0.875)))()


def p_back() -> str:
    home = wifi(95, 150, 50) + tick(95, 215, 18)
    body = phone(330, PHONE_TOP)
    bar = rect(268, PHONE_TOP + 32, 124, 26, r=13, fill="#F7F6F2", colour=INK, width=3) + line(
        286, PHONE_TOP + 45, 374, PHONE_TOP + 45, SOFT, 6
    )
    return (
        badge(9) + home + arrow(165, 160, 250, 160) + body + bar + device(330, 190, PX_PER_MM * 0.5)
    )


def p_fail() -> str:
    return (
        phone(240, PHONE_TOP, "05-could-not-connect.png")
        + tap(240, screen_y(0.885))
        + cross(390, 120, 28)
    )


def p_hold() -> str:
    scale = 2.7
    pressed = circle(
        240, 150, layout.BUTTON_RADIUS_MM * scale, fill=PAPER, colour=ACCENT, width=6
    ) + circle(240, 150, 14, fill=ACCENT, width=0)
    return (
        device(240, 150, scale, lit=INK)
        + pressed
        + circle(
            240, 150, layout.BUTTON_RADIUS_MM * scale + 14, fill="none", colour=ACCENT, width=3
        )
        + text(240, 318, "5 s", size=40, colour=ACCENT)
    )


def p_parts() -> str:
    return parts()


PANELS: dict[str, tuple[Callable[[], str], str]] = {
    "00-parts": (
        p_parts,
        "The parts you need: Lumnal, a USB-C power supply, the label, "
        "your Wi-Fi password and a phone.",
    ),
    "01-plug": (
        p_plug,
        "A USB-C power supply is connected to the connector of Lumnal. The LED ring is lit.",
    ),
    "02-scan": (p_scan, "A phone camera points at the QR code on the label."),
    "03-join": (
        p_join,
        "The phone joins the setup network of Lumnal, shown by a Wi-Fi symbol and a tick.",
    ),
    "04-choose": (
        p_screen(4, "01-choose-network.png", tap(240, screen_y(0.94))),
        "Setup page 1 of 3 on a phone: the list of Wi-Fi networks.",
    ),
    "05-wifi-password": (
        p_screen(5, "02-wifi-password.png", tap(240, screen_y(0.875))),
        "Setup page 2 of 3 on a phone: the field for the Wi-Fi password.",
    ),
    "06-web-password": (
        p_web_password,
        "Setup page 3 of 3 on a phone: the field for the Lumnal web password. "
        "It needs 10 or more characters.",
    ),
    "07-wait": (
        p_screen(7, "04-connecting.png"),
        "The setup page shows that Lumnal is connecting.",
    ),
    "08-done": (
        p_screen(8, "06-ready.png", tap(240, screen_y(0.94))),
        "The setup page shows that Lumnal is connected, with its address and a Done button.",
    ),
    "09-back": (
        p_back,
        "The phone switches back to your Wi-Fi network and opens the address of Lumnal.",
    ),
    "x1-failed": (
        p_fail,
        "The setup page shows that Lumnal is not connected. A cross marks the failure.",
    ),
    "x2-hold": (p_hold, "A finger presses the button of Lumnal for 5 seconds."),
}


def render(name: str) -> str:
    draw, label = PANELS[name]
    return _frame(draw(), label)


def generate(out: Path = OUT) -> list[Path]:
    out.mkdir(parents=True, exist_ok=True)
    written = []
    for name in PANELS:
        path = out / f"{name}.svg"
        path.write_text(render(name), encoding="utf-8")
        written.append(path)
    return written


if __name__ == "__main__":
    for written_path in generate():
        print(written_path.relative_to(ROOT))
