#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Picture panels for the setup tutorial (plan 28, SYS-054).

The panels are drawn from the PANELS table below; nothing is drawn by hand. They use line art with
one accent colour, one action per panel, and no sentences: the words are in the captions of the page.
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
RING_LEDS = 32  # SYS-001
CENTRE_LEDS = 4  # SYS-001
SCREEN_PX = (195, 422)  # the prototype screens at half size, to keep the panels small


# ---- drawing parts -------------------------------------------------------------------------


def _hex(h: float, s: float = 0.8, v: float = 0.95) -> str:
    r, g, b = colorsys.hsv_to_rgb(h, s, v)
    return f"#{round(r * 255):02X}{round(g * 255):02X}{round(b * 255):02X}"


def line(x1: float, y1: float, x2: float, y2: float, colour: str = INK, width: int = STROKE, dash: str = "") -> str:
    extra = f' stroke-dasharray="{dash}"' if dash else ""
    return (
        f'<line x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}" stroke="{colour}" '
        f'stroke-width="{width}" stroke-linecap="round"{extra}/>'
    )


def rect(x: float, y: float, w: float, h: float, r: float = 10, fill: str = PAPER, colour: str = INK, width: int = STROKE) -> str:
    return (
        f'<rect x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h:.1f}" rx="{r}" fill="{fill}" '
        f'stroke="{colour}" stroke-width="{width}" stroke-linejoin="round"/>'
    )


def circle(cx: float, cy: float, r: float, fill: str = PAPER, colour: str = INK, width: int = STROKE) -> str:
    stroke = f' stroke="{colour}" stroke-width="{width}"' if width else ""
    return f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="{r:.1f}" fill="{fill}"{stroke}/>'


def text(x: float, y: float, content: str, size: int = 20, colour: str = INK, anchor: str = "middle", weight: int = 700) -> str:
    return (
        f'<text x="{x:.1f}" y="{y:.1f}" font-family="Inter, Noto Sans, sans-serif" font-size="{size}" '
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
        rays.append(line(cx + 14 * math.cos(a), cy + 14 * math.sin(a), cx + 26 * math.cos(a), cy + 26 * math.sin(a), ACCENT, 4))
    return circle(cx, cy, 6, fill=ACCENT, width=0) + "".join(rays)


def tick(cx: float, cy: float, size: float = 22, colour: str = ACCENT) -> str:
    pts = f"{cx - size:.1f},{cy:.1f} {cx - size / 3:.1f},{cy + size * 0.7:.1f} {cx + size:.1f},{cy - size * 0.7:.1f}"
    return f'<polyline points="{pts}" fill="none" stroke="{colour}" stroke-width="8" stroke-linecap="round" stroke-linejoin="round"/>'


def cross(cx: float, cy: float, size: float = 18, colour: str = WARN) -> str:
    return line(cx - size, cy - size, cx + size, cy + size, colour, 8) + line(cx - size, cy + size, cx + size, cy - size, colour, 8)


def wifi(cx: float, cy: float, size: float = 40, colour: str = INK) -> str:
    arcs = []
    for k in (1, 2, 3):
        r = size * k / 3
        x1, y1 = cx - r * math.sin(math.radians(40)), cy - r * math.cos(math.radians(40))
        x2, y2 = cx + r * math.sin(math.radians(40)), cy - r * math.cos(math.radians(40))
        arcs.append(f'<path d="M{x1:.1f},{y1:.1f} A{r:.1f},{r:.1f} 0 0 1 {x2:.1f},{y2:.1f}" fill="none" stroke="{colour}" stroke-width="{STROKE + 1}" stroke-linecap="round"/>')
    return "".join(arcs) + circle(cx, cy, 4.5, fill=colour, width=0)


def ring(cx: float, cy: float, r: float, gap: bool = False) -> str:
    """The ring of 32 LEDs round 4 centre LEDs, as a rainbow; with `gap`, three LEDs are red."""
    dots = []
    gap_leds = (0, 1, 2, 3)
    for i in range(RING_LEDS):
        a = 2 * math.pi * i / RING_LEDS - math.pi / 2
        red = gap and i in gap_leds
        # with a gap, the rainbow skips red so that only the gap is red
        hue = 0.1 + 0.75 * (i - len(gap_leds)) / (RING_LEDS - len(gap_leds)) if gap else i / RING_LEDS
        colour = WARN if red else _hex(hue)
        dots.append(circle(cx + r * math.cos(a), cy + r * math.sin(a), r * (0.11 if red else 0.075), fill=colour, width=0))
    for i in range(CENTRE_LEDS):
        a = math.pi / 4 + i * math.pi / 2
        dots.append(circle(cx + r * 0.2 * math.cos(a), cy + r * 0.2 * math.sin(a), r * 0.06, fill=SOFT, width=0))
    return "".join(dots)


def device(cx: float, cy: float, r: float = 80, gap: bool = False, rays: bool = False) -> str:
    parts = [circle(cx, cy, r * 1.22, fill="#F7F6F2"), circle(cx, cy, r * 0.42, fill=PAPER, width=3), ring(cx, cy, r, gap)]
    if rays:
        for i in range(12):
            a = 2 * math.pi * i / 12
            parts.append(line(cx + r * 1.38 * math.cos(a), cy + r * 1.38 * math.sin(a), cx + r * 1.52 * math.cos(a), cy + r * 1.52 * math.sin(a), ACCENT, 4))
    return "".join(parts)


def qr(x: float, y: float, size: float) -> str:
    """A QR-like square (a picture, not a code that scans)."""
    n = 9
    cell = size / n
    rows = ("1101011010", "0110101101", "1011010110", "0101101011", "1110010101", "0011101010", "1010110011", "0100011101", "1101001010")
    out = [rect(x, y, size, size, r=4, fill=PAPER, width=3)]
    for row in range(n):
        for col in range(n):
            finder = (row < 3 and col < 3) or (row < 3 and col >= n - 3) or (row >= n - 3 and col < 3)
            if finder or rows[row][col] == "1":
                out.append(f'<rect x="{x + col * cell:.1f}" y="{y + row * cell:.1f}" width="{cell:.1f}" height="{cell:.1f}" fill="{INK}"/>')
    return "".join(out)


def screen_uri(name: str) -> str:
    image = Image.open(SCREENS / name).convert("RGB").resize(SCREEN_PX, Image.LANCZOS)
    buffer = io.BytesIO()
    image.save(buffer, "PNG", optimize=True)
    return "data:image/png;base64," + base64.b64encode(buffer.getvalue()).decode()


def phone(x: float, y: float, w: float, h: float, screen: str = "") -> str:
    out = [rect(x, y, w, h, r=18, fill=INK, colour=INK)]
    inner = (x + 7, y + 14, w - 14, h - 28)
    if screen:
        clip = "clip-" + Path(screen).stem
        out.append(f'<clipPath id="{clip}"><rect x="{inner[0]}" y="{inner[1]}" width="{inner[2]}" height="{inner[3]}" rx="8"/></clipPath>')
        out.append(
            f'<image href="{screen_uri(screen)}" x="{inner[0]}" y="{inner[1]}" width="{inner[2]}" '
            f'height="{inner[3]}" preserveAspectRatio="xMidYMid slice" clip-path="url(#{clip})"/>'
        )
    else:
        out.append(rect(*inner, r=8, fill=PAPER, colour=PAPER, width=0))
    return "".join(out)


# ---- panels --------------------------------------------------------------------------------


def _frame(body: str, label: str) -> str:
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" '
        f'role="img" aria-label="{label}">'
        f'<title>{label}</title><rect width="{W}" height="{H}" fill="{PAPER}"/>{body}</svg>\n'
    )


def parts() -> str:
    cells = [
        (95, 100, "Lumnal", lambda cx, cy: device(cx, cy, 34)),
        (240, 100, "USB-C supply", lambda cx, cy: rect(cx - 28, cy - 24, 56, 48, r=8) + line(cx - 12, cy - 24, cx - 12, cy - 38) + line(cx + 12, cy - 24, cx + 12, cy - 38) + line(cx + 28, cy, cx + 44, cy, width=5)),
        (385, 100, "Label", lambda cx, cy: rect(cx - 36, cy - 30, 72, 60, r=8) + qr(cx - 26, cy - 22, 36) + line(cx + 14, cy - 12, cx + 26, cy - 12, width=3) + line(cx + 14, cy, cx + 26, cy, width=3) + line(cx + 14, cy + 12, cx + 26, cy + 12, width=3)),
        (165, 250, "Wi-Fi password", lambda cx, cy: wifi(cx, cy - 4, 30) + rect(cx - 40, cy + 8, 80, 28, r=8, width=3) + text(cx, cy + 30, "••••", size=22)),
        (315, 250, "Phone", lambda cx, cy: phone(cx - 20, cy - 36, 40, 72)),
    ]
    out = []
    for cx, cy, name, draw in cells:
        out.append(draw(cx, cy))
        out.append(text(cx, cy + 62, name, size=17, weight=600))
    return "".join(out)


def p_plug() -> str:
    brick = rect(40, 135, 76, 70, r=10) + line(62, 135, 62, 112) + line(94, 135, 94, 112) + line(40, 170, 28, 170, width=3)
    cable = line(116, 170, 238, 170, width=6) + rect(232, 160, 18, 20, r=4, fill=INK)
    return badge(1) + brick + cable + device(340, 170, 70, rays=True)


def p_scan() -> str:
    label = rect(110, 44, 170, 126, r=10, fill="#F7F6F2") + qr(130, 62, 90) + line(236, 86, 262, 86, width=3) + line(236, 108, 262, 108, width=3) + line(236, 130, 262, 130, width=3)
    rays = line(335, 150, 190, 176, ACCENT, 3, "8 8") + line(370, 150, 250, 176, ACCENT, 3, "8 8")
    return badge(2) + label + rays + phone(320, 150, 80, 180)


def p_join() -> str:
    body = phone(160, 24, 160, 292)
    wifi_big = wifi(240, 150, 56)
    rows = rect(180, 200, 120, 34, r=8, fill="#F7F6F2", colour=INK, width=3) + wifi(198, 224, 10, INK)
    rows += line(214, 217, 286, 217, SOFT, 6) + line(214, 228, 262, 228, SOFT, 6)
    rows += rect(180, 246, 120, 34, r=8, fill=PAPER, colour=SOFT, width=3)
    return badge(3) + body + wifi_big + rows + tap(300, 222) + tick(380, 222, 20)


def p_screen(number: int, name: str, extra: str = "") -> Callable[[], str]:
    def draw() -> str:
        return badge(number) + phone(170, 12, 140, 316, name) + extra

    return draw


def p_web_password() -> str:
    extra = circle(380, 90, 46, fill=PAPER, colour=ACCENT, width=6) + text(380, 100, "10+", size=34, colour=ACCENT)
    return p_screen(6, "03-web-password.png", extra + tap(240, 278))()


def p_back() -> str:
    home = wifi(95, 150, 50) + tick(95, 215, 18)
    body = phone(270, 24, 130, 292)
    bar = rect(280, 52, 110, 26, r=13, fill="#F7F6F2", colour=INK, width=3) + line(298, 65, 372, 65, SOFT, 6)
    return badge(9) + home + arrow(165, 160, 250, 160) + body + bar + device(335, 180, 38)


def p_fail() -> str:
    return phone(60, 12, 140, 316, "05-could-not-connect.png") + tap(130, 281) + arrow(225, 170, 280, 170) + device(380, 170, 56, gap=True) + cross(380, 285, 14)


def p_hold() -> str:
    pressed = circle(240, 150, 40, fill=PAPER, colour=ACCENT, width=6) + circle(240, 150, 22, fill=ACCENT, width=0)
    return device(240, 150, 80) + pressed + circle(240, 150, 56, fill="none", colour=ACCENT, width=3) + text(240, 300, "5 s", size=44, colour=ACCENT)


def p_parts() -> str:
    return parts()


PANELS: dict[str, tuple[Callable[[], str], str]] = {
    "00-parts": (p_parts, "The parts you need: Lumnal, a USB-C power supply, the label, your Wi-Fi password and a phone."),
    "01-plug": (p_plug, "A USB-C power supply is connected to Lumnal. The ring lights in a rainbow."),
    "02-scan": (p_scan, "A phone camera points at the QR code on the label."),
    "03-join": (p_join, "The phone joins the setup network of Lumnal, shown by a Wi-Fi symbol and a tick."),
    "04-choose": (p_screen(4, "01-choose-network.png", tap(240, 297)), "Setup page 1 of 3 on a phone: the list of Wi-Fi networks."),
    "05-wifi-password": (p_screen(5, "02-wifi-password.png", tap(240, 278)), "Setup page 2 of 3 on a phone: the field for the Wi-Fi password."),
    "06-web-password": (p_web_password, "Setup page 3 of 3 on a phone: the field for the Lumnal web password. It needs 10 or more characters."),
    "07-wait": (p_screen(7, "04-connecting.png"), "The setup page shows that Lumnal is connecting."),
    "08-done": (p_screen(8, "06-ready.png", tap(240, 297)), "The setup page shows that Lumnal is connected, with its address and a Done button."),
    "09-back": (p_back, "The phone switches back to your Wi-Fi network and opens the address of Lumnal."),
    "x1-failed": (p_fail, "The setup page shows that Lumnal is not connected. The ring has a red gap."),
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
