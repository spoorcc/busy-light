# SPDX-License-Identifier: Apache-2.0
"""Generated footprint library CUSTOM of the spike (plan 06 A-11): the TUSB321 RWB X2QFN-12 land pattern.

The KiCad system libraries have no X2QFN footprint. The land pattern is read from the TI drawing RWB0012A, "Example
board layout" (tusb321.pdf SLLSEZ, drawing page 23, read as an image 2026-11-07): pads 1, 2 (left) and 7, 8 (right) are
0.7 x 0.2 at x = -/+0.65, y = -/+0.2 (pitch 0.4); pads 3 to 6 (bottom) and 9 to 12 (top) are 0.2 x 0.5 at y = +/-0.75,
x = -0.6 to +0.6 (pitch 0.4). Numbering runs counter-clockwise from the top of the left side. The drawing is an
example, not a mandatory pattern; the board house and the paste stencil are not checked. Pure Python, deterministic (uuid5 of fixed keys). Used by the schematic generators (footprint link
check of ERC) and by pcb_full (the board loads this file, so board and library cannot differ).
"""
from __future__ import annotations

import uuid
from pathlib import Path

NICK = "CUSTOM"
NAME = "X2QFN-12_RWB"
_NS = uuid.UUID("5b0c2f0e-0000-4000-8000-00000000c0f9")
COURTYARD = 1.15      # pads reach 1.0 mm from the centre; 0.15 mm margin


def pads() -> list[tuple[str, float, float, float, float]]:
    """(number, x, y, width, height) in mm, in file order."""
    p = [("1", -0.65, -0.2, 0.7, 0.2), ("2", -0.65, 0.2, 0.7, 0.2)]
    p += [(str(3 + i), x, 0.75, 0.2, 0.5) for i, x in enumerate((-0.6, -0.2, 0.2, 0.6))]
    p += [("7", 0.65, 0.2, 0.7, 0.2), ("8", 0.65, -0.2, 0.7, 0.2)]
    p += [(str(9 + i), x, -0.75, 0.2, 0.5) for i, x in enumerate((0.6, 0.2, -0.2, -0.6))]
    return p


def _id(key: str) -> str:
    return str(uuid.uuid5(_NS, key))


def kicad_mod() -> str:
    L = [f'(footprint "{NAME}"', "\t(version 20240108)", '\t(generator "lumnal-custom_fp")', '\t(layer "F.Cu")',
         '\t(descr "TUSB321 RWB X2QFN-12, land pattern of drawing RWB0012A")']
    for key, val, layer, hide in (("Reference", "REF**", "F.SilkS", False), ("Value", NAME, "F.Fab", False)):
        L.append(f'\t(property "{key}" "{val}"\n\t\t(at 0 0 0)\n\t\t(layer "{layer}")\n\t\t(uuid "{_id(key)}")\n'
                 '\t\t(effects (font (size 1.27 1.27)))\n\t)')
    L.append("\t(attr smd)")
    c = COURTYARD
    L.append(f'\t(fp_rect (start {-c} {-c}) (end {c} {c}) (stroke (width 0.05) (type default)) (fill no) '
             f'(layer "F.CrtYd") (uuid "{_id("crtyd")}"))')
    for num, x, y, w, h in pads():
        L.append(f'\t(pad "{num}" smd rect (at {x} {y}) (size {w} {h}) (layers "F.Cu" "F.Mask" "F.Paste") '
                 f'(uuid "{_id("pad" + num)}"))')
    L.append(")")
    return "\n".join(L) + "\n"


USON10_NAME = "USON-10_DQA"


def uson10_pads() -> list[tuple[str, float, float, float, float]]:
    """(number, x, y, width, height) in mm of the TPD4E05U06DQAR land pattern (plan 22 S2b, ADR-0035).

    Read 2026-12-09 from the TI drawing DQA0010A "Example board layout" (SLVSBO7O page 29, rendered and read as an image):
    10 pads 0.565 mm wide, eight 0.2 mm high and the two ground pads 3 and 8 0.4 mm high, pitch 0.5 mm, outer pad edge
    0.835 mm from the centre line. Pins 1 to 5 run down the left column, 6 to 10 up the right column. The drawing DQA0010B
    joins pads 3 and 8 into one exposed pad; this pattern keeps them apart, both are ground. The drawing is an example, not
    a mandatory pattern; the board house and the paste stencil are not checked."""
    x = 0.835 - 0.565 / 2
    left = [(str(n), -x, y) for n, y in zip(range(1, 6), (-1.0, -0.5, 0.0, 0.5, 1.0))]
    right = [(str(n), x, y) for n, y in zip(range(6, 11), (1.0, 0.5, 0.0, -0.5, -1.0))]
    return [(n, round(px, 4), py, 0.565, 0.4 if n in ("3", "8") else 0.2) for n, px, py in left + right]


def uson10_mod() -> str:
    L = [f'(footprint "{USON10_NAME}"', "\t(version 20240108)", '\t(generator "lumnal-custom_fp")', '\t(layer "F.Cu")',
         '\t(descr "TPD4E05U06DQAR USON-10 2.5x1.0 mm, land pattern of drawing DQA0010A")']
    for key, val, layer in (("Reference", "REF**", "F.SilkS"), ("Value", USON10_NAME, "F.Fab")):
        L.append(f'\t(property "{key}" "{val}"\n\t\t(at 0 0 0)\n\t\t(layer "{layer}")\n\t\t(uuid "{_id("uson" + key)}")\n'
                 '\t\t(effects (font (size 1.27 1.27)))\n\t)')
    L.append("\t(attr smd)")
    L.append(f'\t(fp_rect (start -1.1 -1.4) (end 1.1 1.4) (stroke (width 0.05) (type default)) (fill no) '
             f'(layer "F.CrtYd") (uuid "{_id("uson-crtyd")}"))')
    for num, x, y, w, h in uson10_pads():
        L.append(f'\t(pad "{num}" smd rect (at {x} {y}) (size {w} {h}) (layers "F.Cu" "F.Mask" "F.Paste") '
                 f'(uuid "{_id("uson-pad" + num)}"))')
    L.append(")")
    return "\n".join(L) + "\n"


WSON6_NAME = "WSON-6_DRV"
WSON6_BODY = 2.0      # mm, side of the body (DRV0006A: 1.9 to 2.1)


def wson6_pads() -> list[tuple[str, float, float, float, float]]:
    """(number, x, y, width, height) in mm of the TPS25200DRVR land pattern (plan 34, ADR-0043).

    Read 2026-12-24 from the TI drawing DRV0006A "Example board layout" (SLVSCJ0F page 29, rendered and read as an image): six pads
    0.45 x 0.3 mm, 1.95 mm between the two columns, pitch 0.65 mm, and the thermal pad 7 of 1.0 x 1.6 mm. Pins 1 to 3 run down the
    left column, 4 to 6 up the right column. The two vias of the drawing are left out: an open via in the pad takes solder away, so
    the vias stand beside the pad (plan 34 section 7). The drawing is an example, not a mandatory pattern."""
    left = [(str(n), -0.975, y, 0.45, 0.3) for n, y in zip((1, 2, 3), (-0.65, 0.0, 0.65))]
    right = [(str(n), 0.975, y, 0.45, 0.3) for n, y in zip((4, 5, 6), (0.65, 0.0, -0.65))]
    return [*left, *right, ("7", 0.0, 0.0, 1.0, 1.6)]


def wson6_paste() -> list[tuple[float, float, float, float]]:
    """Paste areas of the thermal pad (x, y, width, height): two of 1.0 x 0.7 mm, 88 % of the pad (SLVSCJ0F page 30)."""
    return [(0.0, -0.45, 1.0, 0.7), (0.0, 0.45, 1.0, 0.7)]


def wson6_mod() -> str:
    L = [f'(footprint "{WSON6_NAME}"', "\t(version 20240108)", '\t(generator "lumnal-custom_fp")', '\t(layer "F.Cu")',
         '\t(descr "TPS25200DRVR WSON-6 2x2 mm, land pattern of drawing DRV0006A")']
    for key, val, layer in (("Reference", "REF**", "F.SilkS"), ("Value", WSON6_NAME, "F.Fab")):
        L.append(f'\t(property "{key}" "{val}"\n\t\t(at 0 0 0)\n\t\t(layer "{layer}")\n\t\t(uuid "{_id("wson" + key)}")\n'
                 '\t\t(effects (font (size 1.27 1.27)))\n\t)')
    L.append("\t(attr smd)")
    b = WSON6_BODY / 2
    L.append(f'\t(fp_rect (start -1.35 -1.25) (end 1.35 1.25) (stroke (width 0.05) (type default)) (fill no) '
             f'(layer "F.CrtYd") (uuid "{_id("wson-crtyd")}"))')
    L.append(f'\t(fp_rect (start {-b} {-b}) (end {b} {b}) (stroke (width 0.1) (type default)) (fill no) '
             f'(layer "F.Fab") (uuid "{_id("wson-fab")}"))')
    for num, x, y, w, h in wson6_pads():
        layers = '"F.Cu" "F.Mask"' if num == "7" else '"F.Cu" "F.Mask" "F.Paste"'
        L.append(f'\t(pad "{num}" smd rect (at {x} {y}) (size {w} {h}) (layers {layers}) (uuid "{_id("wson-pad" + num)}"))')
    for i, (x, y, w, h) in enumerate(wson6_paste()):
        L.append(f'\t(pad "" smd rect (at {x} {y}) (size {w} {h}) (layers "F.Paste") (uuid "{_id(f"wson-paste{i}")}"))')
    L.append(")")
    return "\n".join(L) + "\n"


U9_NAME = "ESP32-C3-MINI-1"


def _drop_blocks(text: str, head: str) -> str:
    """Remove every s-expression that starts with `head` (balanced parentheses, quotes respected)."""
    out, i = [], 0
    while True:
        j = text.find(head, i)
        if j < 0:
            out.append(text[i:])
            return "".join(out)
        k, depth, quoted = j, 0, False
        while True:
            c = text[k]
            if quoted:
                quoted = c != '"' or text[k - 1] == "\\"
            elif c == '"':
                quoted = True
            elif c == "(":
                depth += 1
            elif c == ")":
                depth -= 1
                if depth == 0:
                    break
            k += 1
        cut = j
        while cut > i and text[cut - 1] in " \t":      # the indent of the removed block
            cut -= 1
        out.append(text[i:cut])
        i = k + 1
        if text[i:i + 1] == "\n":
            i += 1


def u9_mod(stock_text: str) -> str:
    """The ESP32-C3-MINI-1 footprint text: the stock ESP32-C6-MINI-1 footprint (same land pattern, datasheet figure 11-1
    of the C3 module) without its keep-out zone and 3D model, renamed."""
    t = stock_text.replace("ESP32-C6-MINI-1", U9_NAME)
    return silk_clean(_drop_blocks(_drop_blocks(t, "(zone"), "(model"))[0]


KELVIN_STOCK = "R_1206_3216Metric"
KELVIN_NAME = "R_1206_Kelvin"
KELVIN_PAD_W, KELVIN_PAD_H, KELVIN_GAP = 1.125, 0.80, 0.15     # plan 11 C5: 2 * 0.80 + 0.15 = 1.75 mm, the library terminal
KELVIN_X = 1.4625                                               # library pad centre, R_1206_3216Metric (not the 1.475 of an old comment)
# R22 pins (plan 11 C5, HW-017): (symbol pin, footprint pad, net). Pads 1 and 2 carry the current (-Y side), 3 and 4 sense (+Y side).
R22_KELVIN_PINS = (("1", "1", "VBUS"), ("2", "2", "VBUS_IC"), ("3", "3", "/VBUS_KS"), ("4", "4", "/VBUS_IC_KS"))


def kelvin_pads() -> list[tuple[str, float, float, float, float]]:
    """(number, x, y, width, height) in mm: 1 and 2 on -Y, 3 beside 1 and 4 beside 2 on +Y."""
    dy = (KELVIN_GAP + KELVIN_PAD_H) / 2
    return [("1", -KELVIN_X, -dy, KELVIN_PAD_W, KELVIN_PAD_H), ("2", KELVIN_X, -dy, KELVIN_PAD_W, KELVIN_PAD_H),
            ("3", -KELVIN_X, dy, KELVIN_PAD_W, KELVIN_PAD_H), ("4", KELVIN_X, dy, KELVIN_PAD_W, KELVIN_PAD_H)]


def kelvin_mod(stock_text: str) -> str:
    """CUSTOM:R_1206_Kelvin: the stock R_1206_3216Metric footprint (courtyard, fab, silk, model) with each terminal land cut
    along X into a current pad and a sense pad."""
    t = stock_text.replace('"%s"' % KELVIN_STOCK, '"%s"' % KELVIN_NAME)
    head = t.index('\t(pad "1"')
    tail = t.index("\t(embedded_fonts")
    pads_txt = "".join(
        f'\t(pad "{n}" smd rect\n\t\t(at {x:g} {y:g})\n\t\t(size {w:g} {h:g})\n\t\t(layers "F.Cu" "F.Mask" "F.Paste")\n'
        f'\t\t(uuid "{_id("kelvin" + n)}")\n\t)\n' for n, x, y, w, h in kelvin_pads())
    return silk_clean(t[:head] + pads_txt + t[tail:])[0]


J1_STOCK = "USB_C_Receptacle_GCT_USB4085"
J1_NAME = "USB_C_Receptacle_GCT_USB4085_edge"
# the silk lines of the connector front (local coordinates): the front of the receptacle lies at the board edge of the tab,
# so these three lines are clipped by the edge (silk_edge_clearance, 2026-11-08); the owner declined a silk waiver (DEV-006)
J1_SILK_DROP = (((-1.62, 6.0), (-1.62, 8.73)), ((7.57, 6.0), (7.57, 8.73)), ((-1.62, 8.73), (7.57, 8.73)))


def j1_mod(stock_text: str) -> str:
    """The J1 footprint text: the stock GCT USB4085 footprint without the three silk lines of J1_SILK_DROP, renamed."""
    import re
    t = stock_text.replace('"%s"' % J1_STOCK, '"%s"' % J1_NAME)
    pos = 0
    while True:
        i = t.find("(fp_line", pos)
        if i < 0:
            break
        depth, k = 0, i
        while True:                                        # end of the balanced block
            depth += (t[k] == "(") - (t[k] == ")")
            if depth == 0:
                break
            k += 1
        blk = t[i:k + 1]
        m = re.search(r"\(start ([-\d.]+) ([-\d.]+)\)\s*\(end ([-\d.]+) ([-\d.]+)\)", blk)
        a, e = (float(m.group(1)), float(m.group(2))), (float(m.group(3)), float(m.group(4)))
        if '"F.SilkS"' in blk and any((a, e) == pair or (e, a) == pair for pair in J1_SILK_DROP):
            cut = i
            while cut > 0 and t[cut - 1] in " \t":
                cut -= 1
            end = k + 1 + (t[k + 1:k + 2] == "\n")
            t = t[:cut] + t[end:]
            pos = cut
        else:
            pos = k + 1
    return silk_clean(t)[0]


# ---- silkscreen and text clean-up of the project copies (plan 22 S3 item 7; DQ-04, DQ-07, D49)
# The strict gate counts silk that comes within 0.15 mm of a pad (`silk_over_copper`), of a courtyard line or of any other text or
# graphic (`silk_overlap`), and every text under 1.0 mm (`text_height`, `text_thickness`), whatever the layer. The stock
# footprints break these: Fab user texts `${REFERENCE}` of 0.4 to 0.8 mm, Value fields on F.Fab that cross the silk of the
# neighbour, silk lines that touch the pads or the courtyard. The project copies keep each footprint's name and library nickname
# (the board and the netlist do not change) and are written into CUSTOM.pretty; the project library table points the stock
# nicknames of these footprints to that directory (lib_tables.fp_lib_table), so a board footprint equals its library footprint.
SILK_CLEARANCE = 0.15      # mm, the floor `min_silk_clearance` of scripts/hwq/thresholds.py (test_custom_fp_silk.py keeps them equal)
SILK_EXTRA = 0.02          # mm margin on top of the clearance (stroke rounding, the DRC measures the outlines)
MIN_SEGMENT = 0.10         # mm: a silk piece shorter than this is dropped
MIN_TEXT_HEIGHT = 1.0      # mm, `min_text_height` of scripts/hwq/thresholds.py: a footprint note below it is removed (any layer)
SILK_LAYERS = ("F.SilkS", "B.SilkS")
COURTYARD_LAYERS = ("F.CrtYd", "B.CrtYd")
# The stock footprints of the board with strict findings (the board's stock types except U1, the fiducials and the already generated
# ones). The switch SW1 joined the list in plan 22 S5: its silk lay on a routed GND track and via (`silk_overlap` after the routing,
# owner D78: no silk in footprints). test_custom_fp_silk.py checks the list against the generated netlist.
CLEANED_STOCK = (
    ("Capacitor_SMD", "C_0402_1005Metric"), ("Capacitor_SMD", "C_0603_1608Metric"), ("Capacitor_SMD", "C_0805_2012Metric"),
    ("Capacitor_SMD", "C_1206_3216Metric"), ("Diode_SMD", "D_SOD-323"),
    ("LED_SMD", "LED_WS2812B-2020_PLCC4_2.0x2.0mm"), ("Package_TO_SOT_SMD", "SOT-23-5"), ("Package_TO_SOT_SMD", "SOT-23-6"),
    ("Package_TO_SOT_SMD", "SOT-353_SC-70-5"), ("Package_TO_SOT_SMD", "SOT-363_SC-70-6"), ("Package_TO_SOT_SMD", "SOT-666"),
    ("Package_TO_SOT_SMD", "Texas_R-PDSO-G5_DCK-5"), ("Resistor_SMD", "R_0402_1005Metric"), ("Resistor_SMD", "R_0603_1608Metric"),
    ("Resistor_SMD", "R_1206_3216Metric"), ("TestPoint", "TestPoint_Pad_D1.5mm"),
    ("Button_Switch_SMD", "SW_SPST_B3U-1000P"),
)
CLEANED_NICKS = frozenset(n for n, _ in CLEANED_STOCK)
# Footprints that keep no silk at all. The ring LEDs sit next to their capacitors, and D15 to D18 inside the courtyard of the module
# (DEV-004: the courtyards overlap), so no silk line of an LED can keep 0.15 mm from the courtyard line of the neighbour. The
# polarity stays on the Fab layer and in the placement file (rotation); the board has no silk mark on the LEDs.
NO_SILK = frozenset({"LED_WS2812B-2020_PLCC4_2.0x2.0mm"})


def _top_blocks(text: str) -> list[tuple[int, int]]:
    """(start, end) of every child block of the root block of a footprint text (quoted strings respected)."""
    spans, depth, quoted, start = [], 0, False, 0
    for i, c in enumerate(text):
        if quoted:
            quoted = not (c == '"' and text[i - 1] != "\\")
        elif c == '"':
            quoted = True
        elif c == "(":
            depth += 1
            if depth == 2:                                           # noqa: PLR2004
                start = i
        elif c == ")":
            if depth == 2:                                           # noqa: PLR2004
                spans.append((start, i + 1))
            depth -= 1
    return spans


def _nums(blk: str, key: str) -> list[float] | None:
    import re
    m = re.search(r"\(%s ((?:[-\d.e]+\s*)+)\)" % key, blk)
    return [float(v) for v in m.group(1).split()] if m else None


def _layer(blk: str) -> str | None:
    import re
    m = re.search(r'\(layer "([^"]+)"\)', blk)
    return m.group(1) if m else None


def _stroke(blk: str, default: float = 0.12) -> float:
    import re
    m = re.search(r"\(stroke\s*\(width ([-\d.]+)\)", blk)
    return float(m.group(1)) if m else default


def _round_pads(text: str) -> list[tuple[float, float, float]]:
    """(x, y, radius) of the circular pads (a circular silk mark is checked against the true circle, not its bounding box)."""
    import re
    return [(float(m.group(1)), float(m.group(2)), float(m.group(3)) / 2)
            for m in re.finditer(r'\(pad "[^"]*" \w+ circle\s*\(at ([-\d.]+) ([-\d.]+)(?: [-\d.]+)?\)\s*\(size ([-\d.]+) ', text)]


def _pad_boxes(text: str) -> list[tuple[float, float, float, float]]:
    """Bounding boxes (x0, y0, x1, y1) of the pads, in the footprint frame; a rotation of 90 or 270 degrees swaps the sides.
    Every shape counts as its bounding box (conservative for the rounded and the circular ones)."""
    import re
    out = []
    for m in re.finditer(r'\(pad "[^"]*" \w+ \w+\s*\(at ([-\d.]+) ([-\d.]+)(?: ([-\d.]+))?\)\s*\(size ([-\d.]+) ([-\d.]+)\)', text):
        x, y, rot, w, h = float(m.group(1)), float(m.group(2)), float(m.group(3) or 0.0), float(m.group(4)), float(m.group(5))
        if round(rot) % 180 == 90:                                   # noqa: PLR2004
            w, h = h, w
        out.append((x - w / 2, y - h / 2, x + w / 2, y + h / 2))
    return out


def _courtyard_box(text: str, blocks: list[tuple[int, int]]) -> tuple[tuple[float, float, float, float], float] | None:
    """(bounding box, line width) of everything on the courtyard layers, or None."""
    xs, ys, width = [], [], 0.05
    for a, b in blocks:
        blk = text[a:b]
        if _layer(blk) not in COURTYARD_LAYERS:
            continue
        width = _stroke(blk, 0.05)
        if blk.startswith("(fp_circle"):                      # centre and one point on the circle
            c, e = _nums(blk, "center"), _nums(blk, "end")
            r = ((e[0] - c[0]) ** 2 + (e[1] - c[1]) ** 2) ** 0.5
            xs += [c[0] - r, c[0] + r]
            ys += [c[1] - r, c[1] + r]
            continue
        for key in ("start", "end", "center", "mid"):
            v = _nums(blk, key)
            if v:
                xs.append(v[0])
                ys.append(v[1])
        import re
        for x, y in re.findall(r"\(xy ([-\d.]+) ([-\d.]+)\)", blk):
            xs.append(float(x))
            ys.append(float(y))
    return ((min(xs), min(ys), max(xs), max(ys)), width) if xs else None


def _interval(a, b, box):
    """Parameter interval [t0, t1] of the segment a-b inside the box (slab method), or None."""
    t0, t1 = 0.0, 1.0
    for k in (0, 1):
        d = b[k] - a[k]
        lo, hi = box[k], box[k + 2]
        if abs(d) < 1e-12:
            if a[k] < lo or a[k] > hi:
                return None
            continue
        u0, u1 = (lo - a[k]) / d, (hi - a[k]) / d
        if u0 > u1:
            u0, u1 = u1, u0
        t0, t1 = max(t0, u0), min(t1, u1)
        if t0 >= t1:
            return None
    return t0, t1


def clip_segment(a, b, keep, cuts, min_len=MIN_SEGMENT):
    """The pieces of the segment a-b that lie inside the box `keep` and outside every box of `cuts` (open boxes), as a list of
    (p, q) at least `min_len` long. `keep` None keeps everything."""
    span = (0.0, 1.0) if keep is None else _interval(a, b, keep)
    if span is None:
        return []
    pieces = [span]
    for box in cuts:
        iv = _interval(a, b, box)
        if iv is None:
            continue
        nxt = []
        for t0, t1 in pieces:
            if iv[1] <= t0 or iv[0] >= t1:
                nxt.append((t0, t1))
                continue
            if iv[0] > t0:
                nxt.append((t0, iv[0]))
            if iv[1] < t1:
                nxt.append((iv[1], t1))
        pieces = nxt
    length = ((b[0] - a[0]) ** 2 + (b[1] - a[1]) ** 2) ** 0.5
    return [((a[0] + (b[0] - a[0]) * t0, a[1] + (b[1] - a[1]) * t0), (a[0] + (b[0] - a[0]) * t1, a[1] + (b[1] - a[1]) * t1))
            for t0, t1 in pieces if (t1 - t0) * length >= min_len]


def _grow(box, m):
    return (box[0] - m, box[1] - m, box[2] + m, box[3] + m)


def _move_inside(a, b, keep):
    """An axis-parallel line that lies outside the box `keep` across its own axis is moved inward to the box boundary (a body outline
    mark at a small passive sits 0.04 mm too far out: the line stays, 0.04 mm closer to the part); other lines are not moved."""
    if keep is None:
        return a, b
    if abs(a[0] - b[0]) < 1e-9:                       # vertical: x is the free coordinate
        x = min(max(a[0], keep[0]), keep[2])
        return (x, a[1]), (x, b[1])
    if abs(a[1] - b[1]) < 1e-9:
        y = min(max(a[1], keep[1]), keep[3])
        return (a[0], y), (b[0], y)
    return a, b


def _mark_ok(pts, keep, cuts):
    return all(clip_segment(p, q, keep, cuts, min_len=0.0) == [(p, q)] or p == q for p, q in zip(pts, pts[1:] + pts[:1]))


def _fit_mark(pts, keep, cuts):
    """The polygon of a pin 1 or polarity mark, as it is when it fits, else scaled about its centre (down to half) and moved
    (up to 2.2 mm in 16 directions) to the first place that keeps the clearances: the smallest move first, then the largest scale.
    None when there is none."""
    import math
    cx, cy = sum(p[0] for p in pts) / len(pts), sum(p[1] for p in pts) / len(pts)
    for d in [0.0] + [0.1 * k for k in range(1, 23)]:
        for f in (1.0, 0.9, 0.8, 0.7, 0.6, 0.5):
            for ang in ([0.0] if d == 0.0 else [22.5 * k for k in range(16)]):
                dx, dy = d * math.cos(math.radians(ang)), d * math.sin(math.radians(ang))
                cand = [(cx + (x - cx) * f + dx, cy + (y - cy) * f + dy) for x, y in pts]
                if _mark_ok(cand, keep, cuts):
                    return list(pts) if (d == 0.0 and f == 1.0) else cand
    return None


def silk_clean(text: str, drop_silk: bool = False) -> tuple[str, dict[str, int]]:
    """Plan 22 S3 item 7: the footprint text with (1) every `${REFERENCE}` user text and every other footprint note under MIN_TEXT_HEIGHT removed, (2) the Value field
    hidden, (3) the silk graphics clipped to keep SILK_CLEARANCE (plus the stroke and SILK_EXTRA) from every pad and to stay inside the
    courtyard by the same margin (`drop_silk` removes all of it): a line is cut, a filled polygon (a pin 1 or polarity mark) is scaled down about its centre until it
    fits (to half its size) and dropped when it does not, a circle is widened until it clears the pads and dropped when it then
    leaves the courtyard. Returns the text and a count of what was done: removed_fab_text, hidden_value, lines_cut, lines_dropped,
    marks_shrunk, marks_dropped."""
    import re
    blocks = _top_blocks(text)
    pads = _pad_boxes(text)
    court = _courtyard_box(text, blocks)
    rep = dict(removed_fab_text=0, hidden_value=0, lines_cut=0, lines_dropped=0, marks_shrunk=0, marks_dropped=0)
    edits: list[tuple[int, int, str]] = []          # (start, end, replacement) on the original text
    for a, b in blocks:
        blk = text[a:b]
        layer = _layer(blk)
        if blk.startswith("(fp_text user") and ("${REFERENCE}" in blk or (_nums(blk, "size") or [1.0])[0] < MIN_TEXT_HEIGHT):
            edits.append((a, b, ""))
            rep["removed_fab_text"] += 1
        elif blk.startswith('(property "Value"') and "(hide yes)" not in blk:
            edits.append((a, b, re.sub(r"(\n\s*)\(effects", r"\1(hide yes)\1(effects", blk, count=1)))
            rep["hidden_value"] += 1
        elif drop_silk and layer in SILK_LAYERS and blk.split()[0] in ("(fp_line", "(fp_poly", "(fp_circle", "(fp_arc", "(fp_rect"):
            edits.append((a, b, ""))
            rep["lines_dropped"] += 1
        elif layer in SILK_LAYERS and blk.split()[0] in ("(fp_line", "(fp_poly", "(fp_circle", "(fp_arc", "(fp_rect"):
            w = _stroke(blk)
            m_pad = SILK_CLEARANCE + w / 2 + SILK_EXTRA
            cuts = [_grow(p, m_pad) for p in pads]
            keep = None
            if court is not None:
                keep = _grow(court[0], -(SILK_CLEARANCE + w / 2 + court[1] / 2 + SILK_EXTRA))
            kind = blk.split()[0]
            if kind == "(fp_line":
                s0, e0 = _nums(blk, "start"), _nums(blk, "end")
                s0, e0 = _move_inside(tuple(s0), tuple(e0), keep)
                pieces = clip_segment(s0, e0, keep, cuts)
                if pieces == [(s0, e0)] and (s0, e0) == (tuple(_nums(blk, "start")), tuple(_nums(blk, "end"))):
                    continue
                new = "".join(re.sub(r"\(start [^)]*\)", "(start %.4f %.4f)" % p, re.sub(r"\(end [^)]*\)", "(end %.4f %.4f)" % q, blk))
                              .join(("\t", "\n")) for p, q in pieces)
                rep["lines_cut" if pieces else "lines_dropped"] += 1
                edits.append((a, b, new.strip("\t\n") if new else ""))
            elif kind == "(fp_poly":
                pts = [(float(x), float(y)) for x, y in re.findall(r"\(xy ([-\d.]+) ([-\d.]+)\)", blk)]
                fit = _fit_mark(pts, keep, cuts)
                if fit is None:
                    edits.append((a, b, ""))
                    rep["marks_dropped"] += 1
                    continue
                if fit != pts:
                    it = iter(fit)
                    edits.append((a, b, re.sub(r"\(xy [-\d.]+ [-\d.]+\)", lambda _m: "(xy %.4f %.4f)" % next(it), blk)))
                    rep["marks_shrunk"] += 1
            elif kind == "(fp_circle":
                c, e0 = _nums(blk, "center"), _nums(blk, "end")
                r = ((e0[0] - c[0]) ** 2 + (e0[1] - c[1]) ** 2) ** 0.5

                rounds = _round_pads(text)
                square = [bx for bx, (px0, py0, px1, py1) in zip(cuts, [_grow(q, -m_pad) for q in cuts]) if not any(
                    abs((px0 + px1) / 2 - rx) < 1e-6 and abs((py0 + py1) / 2 - ry) < 1e-6 for rx, ry, _ in rounds)]

                def clear(radius):
                    import math
                    for n in range(72):
                        x, y = c[0] + radius * math.cos(math.radians(5 * n)), c[1] + radius * math.sin(math.radians(5 * n))
                        if any(bx[0] < x < bx[2] and bx[1] < y < bx[3] for bx in square):
                            return False
                        if any(math.hypot(x - rx, y - ry) < rr + m_pad for rx, ry, rr in rounds):
                            return False
                        if keep is not None and not (keep[0] <= x <= keep[2] and keep[1] <= y <= keep[3]):
                            return False
                    return True
                new_r = r
                while not clear(new_r) and new_r < r + 2.0:
                    new_r += 0.02
                if clear(new_r):
                    if new_r != r:
                        edits.append((a, b, re.sub(r"\(end [^)]*\)", "(end %.4f %.4f)" % (c[0] + new_r, c[1]), blk, count=1)))
                        rep["marks_shrunk"] += 1
                else:
                    edits.append((a, b, ""))
                    rep["marks_dropped"] += 1
            else:                                                   # arcs and rectangles on silk: not in the board's footprints
                edits.append((a, b, ""))
                rep["lines_dropped"] += 1
    for a, b, new in sorted(edits, reverse=True):
        if new == "":                                                # drop the line of the block with its indent
            cut = a
            while cut > 0 and text[cut - 1] in " \t":
                cut -= 1
            end = b + (text[b:b + 1] == "\n")
            text = text[:cut] + text[end:]
        else:
            text = text[:a] + new + text[b:]
    return text, rep


def write_library(outdir, fp_root="/usr/share/kicad/footprints/") -> Path:
    """Write <outdir>/CUSTOM.pretty/X2QFN-12_RWB.kicad_mod, ESP32-C3-MINI-1, the J1 edge part, R_1206_Kelvin and the cleaned copies of
    the stock footprints of CLEANED_STOCK; return the .pretty directory."""
    pretty = Path(outdir) / f"{NICK}.pretty"
    pretty.mkdir(parents=True, exist_ok=True)
    (pretty / f"{NAME}.kicad_mod").write_text(kicad_mod(), encoding="utf-8")
    (pretty / f"{USON10_NAME}.kicad_mod").write_text(uson10_mod(), encoding="utf-8")
    (pretty / f"{WSON6_NAME}.kicad_mod").write_text(wson6_mod(), encoding="utf-8")
    stock = Path(fp_root) / "RF_Module.pretty" / "ESP32-C6-MINI-1.kicad_mod"
    if stock.exists():
        (pretty / f"{U9_NAME}.kicad_mod").write_text(u9_mod(stock.read_text(encoding="utf-8")), encoding="utf-8")
    j1 = Path(fp_root) / "Connector_USB.pretty" / f"{J1_STOCK}.kicad_mod"
    if j1.exists():
        (pretty / f"{J1_NAME}.kicad_mod").write_text(j1_mod(j1.read_text(encoding="utf-8")), encoding="utf-8")
    for nick, name in CLEANED_STOCK:                     # plan 22 S3 item 7: project copies of the stock footprints, same names
        src = Path(fp_root) / f"{nick}.pretty" / f"{name}.kicad_mod"
        if src.exists():
            (pretty / f"{name}.kicad_mod").write_text(silk_clean(src.read_text(encoding="utf-8"), drop_silk=name in NO_SILK)[0],
                                                      encoding="utf-8")
    kel = Path(fp_root) / "Resistor_SMD.pretty" / f"{KELVIN_STOCK}.kicad_mod"
    if kel.exists():
        (pretty / f"{KELVIN_NAME}.kicad_mod").write_text(kelvin_mod(kel.read_text(encoding="utf-8")), encoding="utf-8")
    return pretty
