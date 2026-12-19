# SPDX-License-Identifier: Apache-2.0
"""Draw the top marking of the ESP32-C3-MINI-1 shield as a PNG (brushed silver, light print).

Run: python3 -I scripts/make_esp32_marking.py <out.png>
Used by scripts/render_pcb_photoreal.py as the colour texture of the module's metal can. It follows a
photo of a real module (ESP32-C3-MINI-1 top: Espressif mark, part number, FCC/CMIIT/IC lines, CE, the
manufacturer line in Chinese, a DataMatrix code, the lot code and a pin-1 dot). The Espressif logo is a
simplified ring, not the vendor artwork; the FCC/CMIIT/IC IDs are blank in the photo and stay blank.
The image is drawn by this script; nothing is edited by hand.
"""

import random
import sys

from PIL import Image, ImageDraw, ImageFilter, ImageFont

W, H = 1120, 1000
FONT_BOLD = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
FONT = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
INK = (236, 238, 240)  # light print on silver


def font(path, size):
    try:
        return ImageFont.truetype(path, size)
    except OSError:
        return ImageFont.load_default()


def main(out):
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

    # wordmark and part number
    d.text((300, 66), "ESPRESSIF", font=font(FONT_BOLD, 96), fill=INK)
    d.text((80, 232), "ESP32-C3-MINI-1", font=font(FONT_BOLD, 88), fill=INK)

    # regulatory lines (IDs blank, as on the photo)
    small = font(FONT_BOLD, 40)
    d.text((80, 360), "FCC ID:", font=small, fill=INK)
    d.text((80, 412), "CMIIT ID:", font=small, fill=INK)
    d.text((80, 464), "IC ID:", font=small, fill=INK)

    # CE mark: two arcs and a C-shape
    d.arc([80, 560, 240, 720], start=50, end=310, fill=INK, width=26)
    d.arc([260, 560, 420, 720], start=130, end=230, fill=INK, width=26)
    d.arc([260, 560, 420, 720], start=-50, end=50, fill=INK, width=26)

    # manufacturer line (Chinese, drawn with WenQuanYi Zen Hei)
    zh = font("/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc", 44)  # CJK glyphs
    d.text((80, 760), "乐鑫信息科技（上海）", font=zh, fill=INK)
    d.text((80, 820), "股份有限公司", font=zh, fill=INK)

    # pin-1 dot
    d.ellipse([88, 900, 124, 936], fill=(40, 42, 44))

    # DataMatrix: a 14 x 14 module block, light modules on the silver
    x0, y0, m = 640, 560, 26
    d.rectangle([x0 - 12, y0 - 12, x0 + 14 * m + 12, y0 + 14 * m + 12], fill=(246, 246, 246))
    for i in range(14):
        for j in range(14):
            on = (i in (0, 13) and j % 2 == 0) or (j in (0, 13) and i % 2 == 1) or rnd.random() < 0.45
            if on:
                d.rectangle([x0 + i * m, y0 + j * m, x0 + i * m + m - 3, y0 + j * m + m - 3], fill=INK)

    # lot code
    d.text((560, 940), "E10H32", font=font(FONT_BOLD, 52), fill=INK)

    img.save(out)
    print(f"wrote {out}")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        print("usage: make_esp32_marking.py <out.png>", file=sys.stderr)
        sys.exit(2)
    main(sys.argv[1])
