# SPDX-License-Identifier: Apache-2.0
"""Draw the top marking of the ESP32-C3-MINI-1-H4X module as a PNG (brushed silver, light print).

Run: python3 -I scripts/make_esp32_marking.py <out.png>
Used by scripts/render_pcb_photoreal.py as the colour texture of the module's metal can.

Layout and fields follow Espressif's "ESP32-C3 Product Packaging Information" (release master,
file 6047ff81-esp-packaging-en-master-esp32c3.pdf, sha256
178f3deb96cae071948e2910f762edee5327f4219ae8f622939d0bea58906b5b), section 2.1
"Module Silk Marking", pages 10 to 11:
  - Fig. 11: Espressif logo, module name, certification IDs (CE; FCC ID, IC ID, CMIIT ID),
    company name (Chinese line), specification identifier, data matrix.
  - Fig. 12 and the convention below it: the specification identifier. The variant in
    sourcing/avl/esp32-c3-mini-1.yaml (ESP32-C3-MINI-1-H4X, decision D102) gives "XXH4".
The module convention has no pin-1 mark and no lot code, so neither is drawn.

Not drawn from evidence: the certification IDs (FCC, IC, CMIIT) are blank, because the IDs are
not in the repository. The data matrix is a decorative pattern, not an encoded 18-character code
(section 2.1 gives its content: 2 reserved characters, 4 characters of week and year, 12 characters
of module MAC ID). The Espressif logo is a simplified ring, not the vendor artwork.
The image is drawn by this script; nothing is edited by hand.
"""

import random
import re
import sys

from PIL import Image, ImageDraw, ImageFilter, ImageFont

W, H = 1120, 1000
FONT_BOLD = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
FONT = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
INK = (236, 238, 240)  # light print on silver
ARGC = 2  # program name and the output path
FILL_DENSITY = 0.45  # share of the data matrix cells that are filled
DM_INK = (40, 42, 44)  # data matrix modules print dark on the light label

MODULE_NAME = "ESP32-C3-MINI-1"
COMPANY_LINES = ("乐鑫信息科技（上海）", "股份有限公司")  # Espressif Systems (Shanghai) Co., Ltd
REGULATORY_LINES = ("FCC ID:", "IC ID:", "CMIIT ID:")  # order as in Fig. 11; IDs blank
SPEC_FLASH_MB = (2, 4, 8, 16, 32)  # PDF section 2.1, flash on module
SPEC_TEMPERATURE = ("N", "H")  # N: -40 to +85 C, H: -40 to +105 C
SPEC_STATUS = ("XX", "MN")  # mass production; MN for new chip revisions


def spec_identifier(flash_mb: int, temperature: str, status: str = "XX") -> str:
    """Specification Identifier of a module without PSRAM (PDF section 2.1, Fig. 12).

    No PSRAM field and no reserved field: the mass-production form, e.g. "XXN4" or "XXH4".
    """
    if status not in SPEC_STATUS:
        raise ValueError(f"product status {status!r} is not XX or MN")
    if temperature not in SPEC_TEMPERATURE:
        raise ValueError(f"temperature {temperature!r} is not N or H")
    if flash_mb not in SPEC_FLASH_MB:
        raise ValueError(f"flash {flash_mb!r} MB is not one of {SPEC_FLASH_MB}")
    return f"{status}{temperature}{flash_mb}"


def spec_from_mpn(mpn: str) -> str:
    """Specification Identifier for an MPN such as ESP32-C3-MINI-1-H4X.

    The temperature letter and the flash size in MB come from the MPN suffix.
    """
    m = re.fullmatch(r"ESP32-C3-MINI-1-([NH])(\d+)X", mpn)
    if not m:
        raise ValueError(f"MPN {mpn!r} is not an ESP32-C3-MINI-1 N/H variant")
    return spec_identifier(int(m.group(2)), m.group(1))


def font(path: str, size: int) -> ImageFont.ImageFont | ImageFont.FreeTypeFont:
    try:
        return ImageFont.truetype(path, size)
    except OSError:
        return ImageFont.load_default()


def build_image(spec: str | None = None) -> Image.Image:
    """The marking as a PIL image (W x H, RGB)."""
    spec = spec or spec_from_mpn("ESP32-C3-MINI-1-H4X")
    rnd = random.Random(7)  # fixed seed: the same image every run
    img = Image.new("RGB", (W, H), (168, 170, 172))
    d = ImageDraw.Draw(img)

    # brushed silver: fine horizontal streaks of varying brightness
    for y in range(H):
        v = 160 + rnd.randint(-7, 7)
        d.line([(0, y), (W, y)], fill=(v, v + 2, v + 4))
    img = img.filter(ImageFilter.GaussianBlur(0.6))
    d = ImageDraw.Draw(img)

    # Espressif mark (simplified): three arcs and a ring
    cx, cy, r = 180, 120, 62
    for k, width in enumerate((14, 14, 14)):
        box = [cx - r + k * 12, cy - r + k * 12, cx + r - k * 12, cy + r - k * 12]
        d.arc(box, start=200, end=160, fill=INK, width=width)
    d.ellipse([cx - 10, cy - 10, cx + 10, cy + 10], fill=INK)

    # wordmark and module name
    d.text((300, 66), "ESPRESSIF", font=font(FONT_BOLD, 96), fill=INK)
    d.text((80, 232), MODULE_NAME, font=font(FONT_BOLD, 88), fill=INK)

    # regulatory lines (IDs blank, as in the repository)
    small = font(FONT_BOLD, 40)
    for k, line in enumerate(REGULATORY_LINES):
        d.text((80, 360 + 52 * k), line, font=small, fill=INK)

    # CE mark: two arcs and a C-shape
    d.arc([80, 560, 240, 720], start=50, end=310, fill=INK, width=26)
    d.arc([260, 560, 420, 720], start=130, end=230, fill=INK, width=26)
    d.arc([260, 560, 420, 720], start=-50, end=50, fill=INK, width=26)

    # company name (Chinese, drawn with WenQuanYi Zen Hei)
    zh = font("/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc", 44)  # CJK glyphs
    d.text((80, 740), COMPANY_LINES[0], font=zh, fill=INK)
    d.text((80, 800), COMPANY_LINES[1], font=zh, fill=INK)

    # specification identifier, bottom left (Fig. 11)
    d.text((80, 870), spec, font=font(FONT, 72), fill=INK)

    # DataMatrix position (right): decorative 14 x 14 module block, light modules on the silver
    x0, y0, m = 640, 560, 26
    d.rectangle([x0 - 12, y0 - 12, x0 + 14 * m + 12, y0 + 14 * m + 12], fill=(246, 246, 246))
    for i in range(14):
        for j in range(14):
            edge = (i in (0, 13) and j % 2 == 0) or (j in (0, 13) and i % 2 == 1)
            if edge or rnd.random() < FILL_DENSITY:
                x, y = x0 + i * m, y0 + j * m
                d.rectangle([x, y, x + m - 3, y + m - 3], fill=DM_INK)

    return img


def main(out: str, spec: str | None = None) -> None:
    build_image(spec).save(out)
    print(f"wrote {out}")


if __name__ == "__main__":
    if len(sys.argv) != ARGC:
        print("usage: make_esp32_marking.py <out.png>", file=sys.stderr)
        sys.exit(2)
    main(sys.argv[1])
