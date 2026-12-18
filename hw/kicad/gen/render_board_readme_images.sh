#!/bin/sh
# SPDX-License-Identifier: Apache-2.0
# Export the README images of the stored board and of its KiKit panel (plan 08; HW-008).
# Usage: render_board_readme_images.sh <board dir> <panel.kicad_pcb> <out dir>
#   <board dir>         hw/kicad/board (lumnal.kicad_pcb, .kicad_sch and .kicad_pro)
#   <panel.kicad_pcb>   the panel of the order package: scripts/fab.sh <board> <package dir> writes it
# Writes board-schematic-1-input.png to board-schematic-4-leds.png (four crops of the sheet), board-pcb-layers.png, board-pcb-top3d.png,
# board-pcb-bottom3d.png and board-panel-top3d.png.
# Each schematic crop also gets a dark twin (same name with -dark before .png) for the dark theme of the documentation site
# (SYS-054): the same sheet exported with the KiCad colour theme SCH_DARK_THEME (default "KiCad Classic"), cut with the
# geometry of the light sheet. Set SCH_DARK_THEME=none to skip. The script stops if the theme does not give a dark page.
# Needs kicad-cli (KiCad 10), pdftoppm (poppler) and ImageMagick (convert, montage) with the DejaVu Sans font.
# The 3D views also need pcbnew in python3: render_models.py copies the board and adds the models KiCad does not have.
# Images are tool exports; nothing is edited by hand. Some models are plain solids of the body size; the 3D views
# are not a fit check. Each 3D render takes about one minute.
set -eu
[ $# -eq 3 ] || { echo "usage: render_board_readme_images.sh <board dir> <panel.kicad_pcb> <out dir>" >&2; exit 2; }
IN=$1; PANEL=$2; OUT=$3
PCB="$IN/lumnal.kicad_pcb"; SCH="$IN/lumnal.kicad_sch"
for f in "$PCB" "$SCH" "$PANEL"; do [ -f "$f" ] || { echo "not found: $f" >&2; exit 2; }; done
for t in kicad-cli pdftoppm convert montage; do command -v "$t" >/dev/null || { echo "$t not found" >&2; exit 2; }; done
T=$(mktemp -d)
trap 'rm -rf "$T"' EXIT
mkdir -p "$OUT"
FONT="-font DejaVu-Sans"

# Schematic: one A2 sheet, cut in four (input and power blocks above, MCU, button and LEDs below). ImageMagick 7 prints
# "x,y: (v)  #HEX ...", so the grey value is field 3 (the earlier field 4 never matched and the cut fell back to 55 %,
# through the first LED row; found 2026-12-06 on plan 11).
kicad-cli sch export pdf --exclude-drawing-sheet --no-background-color --exclude-pdf-property-popups \
  --exclude-pdf-metadata \
  -o "$T/sch.pdf" "$SCH" >/dev/null
pdftoppm -r 250 -png -singlefile "$T/sch.pdf" "$T/sch"
convert "$T/sch.png" -trim +repage "$T/sch_trim.png"
H=$(convert "$T/sch_trim.png" -format '%h' info:)
GEO=$(convert "$T/sch.png" -format '%@' info:)    # WxH+X+Y of the drawing on the page, pixels at 250 dpi
OX=${GEO#*+}; OX=${OX%+*}; OY=${GEO##*+}
MMPX=$(awk 'BEGIN { print 25.4 / 250 }')
# The upper blocks end and the lower blocks start about 169.5 mm from the top of the sheet (generator, layout_full.py): the
# white band of at least 20 pixel rows (2 mm) closest to that line. A share of the drawing height moved when the sheet grew.
CUT=$(convert "$T/sch_trim.png" -colorspace Gray -scale "1x$H!" -depth 8 txt:- | awk -F'[,:() ]+' -v target="$(awk -v oy="$OY" -v m="$MMPX" 'BEGIN { print 169.5 / m - oy }')" '
  function band(e) { if (s >= 0 && e - s >= 20) { m = int((s + e) / 2); d = m - target; if (d < 0) d = -d
                     if (best == "" || d < best) { best = d; cut = m } } }
  BEGIN { s = -1 }
  NR > 1 { if ($3 >= 254) { if (s < 0) s = $2 } else { band($2); s = -1 } }
  END { band(NR); print (cut == "" ? int(target) : cut) }')
# Four crops at the resolution of the export (250 dpi, 1.27 mm text = 12 px): each half is cut in a gap between words (pdftotext boxes of
# the PDF), so no text is cut: the top half between the input/supervisor blocks and the current-limit/regulator blocks, the bottom half
# between the module/button/gate blocks and the LED block. A crop is not scaled down: a 483 mm wide sheet at 900 px in a README cannot be read, the image behind the link can.
wordgap() { # wordgap <y low mm> <y high mm> <x low mm> <x high mm>: centre (mm) of the widest word-free gap, or nothing
  sed -n 's/.*xMin="\([0-9.]*\)" yMin="\([0-9.]*\)" xMax="\([0-9.]*\)" yMax="\([0-9.]*\)".*/\1 \2 \3 \4/p' "$T/words.html" |
    awk -v ya="$1" -v yb="$2" -v lo="$3" -v hi="$4" 'BEGIN { k = 25.4 / 72 }
      { c = ($2 + $4) / 2 * k; if (c >= ya && c < yb) print $1 * k, $3 * k }' |
    LC_ALL=C sort -n |
    awk -v lo="$3" -v hi="$4" 'NR == 1 { cur = $2; next }
      { if ($1 > cur + 0.8) { m = (cur + $1) / 2; w = $1 - cur; if (m >= lo && m <= hi && w > best) { best = w; mid = m } }
        if ($2 > cur) cur = $2 }
      END { if (mid != "") print mid }'
}
pdftotext -bbox "$T/sch.pdf" "$T/words.html"
YSPLIT=$(awk -v oy="$OY" -v cut="$CUT" -v m="$MMPX" 'BEGIN { print (oy + cut) * m }')
convert "$T/sch_trim.png" -crop "x$CUT+0+0" +repage "$T/sch_top.png"
convert "$T/sch_trim.png" -crop "x$((H - CUT))+0+$CUT" +repage "$T/sch_bottom.png"
cutpx() { # cutpx <mm or empty>: pixel column in the trimmed drawing, or "none"
  if [ -n "$1" ]; then awk -v x="$1" -v ox="$OX" -v m="$MMPX" 'BEGIN { print int(x / m - ox) }'; else echo "none"; fi
}
XT=$(cutpx "$(wordgap 0 "$YSPLIT" 215 270)")
XB=$(cutpx "$(wordgap "$YSPLIT" 1000 200 225)")
[ "$XT" != none ] && [ "$XB" != none ] || { echo "no word-free gap for the cut of the schematic" >&2; exit 1; }
crop4() { # crop4 <image> <x> <left name> <right name> [border colour [name suffix]]
  WW=$(convert "$1" -format '%w' info:); HH=$(convert "$1" -format '%h' info:)
  BC=${5:-white}; SUF=${6:-}
  convert "$1" -crop "${2}x${HH}+0+0" +repage -trim +repage -bordercolor "$BC" -border 20 -strip "$OUT/${3%.png}$SUF.png"
  convert "$1" -crop "$((WW - $2))x${HH}+$2+0" +repage -trim +repage -bordercolor "$BC" -border 20 -strip "$OUT/${4%.png}$SUF.png"
}
crop4 "$T/sch_top.png" "$XT" "board-schematic-1-input.png" "board-schematic-2-power.png"
crop4 "$T/sch_bottom.png" "$XB" "board-schematic-3-module.png" "board-schematic-4-leds.png"

# Dark twins of the four crops. The page is cut with the geometry of the light export ($GEO, $CUT, $XT, $XB), so the dark
# crops have the same size and the same cuts; the page background is drawn here (no --no-background-color).
SCH_DARK_THEME=${SCH_DARK_THEME:-KiCad Classic}
if [ "$SCH_DARK_THEME" != none ]; then
  kicad-cli sch export pdf --theme "$SCH_DARK_THEME" --exclude-drawing-sheet --exclude-pdf-property-popups \
    --exclude-pdf-metadata -o "$T/sch_dark.pdf" "$SCH" >/dev/null
  pdftoppm -r 250 -png -singlefile "$T/sch_dark.pdf" "$T/sch_dark"
  LUM=$(convert "$T/sch_dark.png" -crop 1x1+0+0 +repage -format '%[fx:luminance]' info:)
  awk -v l="$LUM" 'BEGIN { exit !(l < 0.3) }' ||
    { echo "colour theme '$SCH_DARK_THEME' gave a light page (luminance $LUM); set SCH_DARK_THEME to a dark theme or none" >&2; exit 1; }
  BG=$(convert "$T/sch_dark.png" -format '%[pixel:p{0,0}]' info:)
  convert "$T/sch_dark.png" -crop "$GEO" +repage "$T/sch_dark_trim.png"
  convert "$T/sch_dark_trim.png" -crop "x$CUT+0+0" +repage "$T/sch_dark_top.png"
  convert "$T/sch_dark_trim.png" -crop "x$((H - CUT))+0+$CUT" +repage "$T/sch_dark_bottom.png"
  crop4 "$T/sch_dark_top.png" "$XT" "board-schematic-1-input.png" "board-schematic-2-power.png" "$BG" -dark
  crop4 "$T/sch_dark_bottom.png" "$XB" "board-schematic-3-module.png" "board-schematic-4-leds.png" "$BG" -dark
fi

# Copper layers, each with the board outline, seen from the top; KiCad's default layer colours; 2 x 2 tiles.
kicad-cli pcb export pdf --mode-separate --layers F.Cu,In1.Cu,In2.Cu,B.Cu --common-layers Edge.Cuts \
  -o "$T/layers" "$PCB" >/dev/null
for l in F_Cu:F.Cu In1_Cu:"In1.Cu (GND plane)" In2_Cu:"In2.Cu (+5V plane)" B_Cu:"B.Cu (seen from the top)"; do
  f=${l%%:*}; label=${l#*:}
  pdftoppm -r 600 -png -singlefile "$T/layers/lumnal-$f.pdf" "$T/$f"
  # shellcheck disable=SC2086
  convert "$T/$f.png" -trim +repage -bordercolor white -border 30 -gravity north -background white -splice 0x70 \
    $FONT -pointsize 44 -fill '#222222' -annotate +0+18 "$label" "$T/$f.l.png"
done
montage "$T/F_Cu.l.png" "$T/In1_Cu.l.png" "$T/In2_Cu.l.png" "$T/B_Cu.l.png" -tile 2x2 -geometry +10+10 \
  -background white "$T/layers.png"
convert "$T/layers.png" -resize 2000x -strip "$OUT/board-pcb-layers.png"

# 3D views (raytraced), on white.
GEN=$(dirname "$0")
render() { # render <board> <side> <out>
  python3 -B "$GEN/render_models.py" "$1" "$T/m.kicad_pcb"
  kicad-cli pcb render --side "$2" --width 2400 --height 2400 --quality high --background transparent \
    -o "$T/r.png" "$T/m.kicad_pcb" >/dev/null
  convert "$T/r.png" -background white -flatten -trim +repage -bordercolor white -border 20 -resize 1400x -strip "$3"
}
render "$PCB" top "$OUT/board-pcb-top3d.png"
render "$PCB" bottom "$OUT/board-pcb-bottom3d.png"
render "$PANEL" top "$OUT/board-panel-top3d.png"
ls -l "$OUT"/board-schematic-1-input.png "$OUT"/board-schematic-2-power.png "$OUT"/board-schematic-3-module.png \
  "$OUT"/board-schematic-4-leds.png "$OUT"/board-pcb-layers.png \
  "$OUT"/board-pcb-top3d.png "$OUT"/board-pcb-bottom3d.png "$OUT"/board-panel-top3d.png
