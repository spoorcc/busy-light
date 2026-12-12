# SPDX-License-Identifier: Apache-2.0
"""G-K1 coupon (plan 11 S1, HW-017): a small 2-layer board with CUSTOM:R_1206_Kelvin.

It is for the JLCPCB order preview.

Usage: kelvin_coupon.py <outdir> [--fp-root DIR]
Writes <outdir>/CUSTOM.pretty, <outdir>/kelvin_coupon.kicad_pcb, <outdir>/gerber/*,
<outdir>/drc.json and drc.txt.
Needs pcbnew and kicad-cli (run in the KiCad container: hw/kicad/gen/run_in_kicad.sh).
Built only through the pcbnew API (rule 12); a coupon, not a product board: never ordered
as the board.
The four pads sit on four nets, each led to a 1.5 mm test pad by a 0.3 mm track
(current pads 0.6 mm), so the preview shows the real pad gap and the real mask web.
"""

from __future__ import annotations

import shutil
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "hw" / "kicad" / "gen"))
import custom_fp  # type: ignore[import-not-found,unused-ignore]  # noqa: E402

PRO = HERE.parent / "hw" / "kicad" / "board" / "busy_light.kicad_pro"

BOARD_W, BOARD_H = 24.0, 16.0  # mm
NETS = {
    "1": "VBUS",
    "2": "VBUS_IC",
    "3": "VBUS_KS",
    "4": "VBUS_IC_KS",
}  # pad number -> net (R22_KELVIN_PINS)
TP_D = 1.5  # test pad diameter, mm
TRACK = {"1": 0.6, "2": 0.6, "3": 0.3, "4": 0.3}
LABEL = "G-K1 Kelvin coupon"


def build(outdir: Path, fp_root: str) -> Path:  # noqa: PLR0915 - one linear board recipe
    import pcbnew  # type: ignore[import-not-found,unused-ignore]  # noqa: PLC0415 - KiCad container only

    mm = pcbnew.FromMM
    pretty = custom_fp.write_library(outdir, fp_root)
    brd = pcbnew.BOARD()
    brd.SetCopperLayerCount(2)
    ds = brd.GetDesignSettings()  # the rules of the product board (hw/kicad/board .kicad_pro)
    ds.m_MinClearance = mm(0.15)
    ds.m_CopperEdgeClearance = mm(0.3)
    ds.m_SolderMaskExpansion = 0
    ds.m_NetSettings.GetDefaultNetclass().SetClearance(mm(0.15))
    cx, cy = mm(BOARD_W / 2), mm(BOARD_H / 2)
    for a, b in (((0, 0), (1, 0)), ((1, 0), (1, 1)), ((1, 1), (0, 1)), ((0, 1), (0, 0))):
        s = pcbnew.PCB_SHAPE(brd)
        s.SetShape(pcbnew.SHAPE_T_SEGMENT)
        s.SetLayer(pcbnew.Edge_Cuts)
        s.SetStart(pcbnew.VECTOR2I(mm(a[0] * BOARD_W), mm(a[1] * BOARD_H)))
        s.SetEnd(pcbnew.VECTOR2I(mm(b[0] * BOARD_W), mm(b[1] * BOARD_H)))
        s.SetWidth(mm(0.1))
        brd.Add(s)
    nets = {}
    for name in NETS.values():
        n = pcbnew.NETINFO_ITEM(brd, name)
        brd.Add(n)
        nets[name] = n
    fp = pcbnew.FootprintLoad(str(pretty), custom_fp.KELVIN_NAME)
    fp.SetReference("R22")
    fp.SetValue("5m 1% 1W")
    fp.SetPosition(pcbnew.VECTOR2I(cx, cy))
    brd.Add(fp)
    for pad in fp.Pads():
        pad.SetNet(nets[NETS[pad.GetNumber()]])
    for pad in list(fp.Pads()):  # a copy: the loop adds the test pads to the footprint
        num = pad.GetNumber()
        px = pad.GetPosition().x
        sign = -1 if px < cx else 1
        py = pad.GetPosition().y
        tp = pcbnew.PAD(fp)  # test pad: a free-standing board pad kept in the footprint
        tp.SetNumber(f"T{num}")
        tp.SetShape(pcbnew.PAD_SHAPE_CIRCLE)
        tp.SetAttribute(pcbnew.PAD_ATTRIB_SMD)
        tp.SetLayerSet(pcbnew.PAD.SMDMask())
        tp.SetSize(pcbnew.VECTOR2I(mm(TP_D), mm(TP_D)))
        tx = px + sign * mm(4.5)
        ty = py + (mm(-3.0) if py < cy else mm(3.0))
        tp.SetPosition(pcbnew.VECTOR2I(tx, ty))
        tp.SetNet(pad.GetNet())
        fp.Add(tp)
        for a, b in (((px, py), (px + sign * mm(2.2), py)), ((px + sign * mm(2.2), py), (tx, ty))):
            t = pcbnew.PCB_TRACK(brd)
            t.SetLayer(pcbnew.F_Cu)
            t.SetStart(pcbnew.VECTOR2I(*a))
            t.SetEnd(pcbnew.VECTOR2I(*b))
            t.SetWidth(mm(TRACK[num]))
            t.SetNet(pad.GetNet())
            brd.Add(t)
    txt = pcbnew.PCB_TEXT(brd)
    txt.SetText(LABEL)
    txt.SetLayer(pcbnew.F_SilkS)
    txt.SetPosition(pcbnew.VECTOR2I(cx, mm(1.8)))
    txt.SetTextSize(pcbnew.VECTOR2I(mm(1.0), mm(1.0)))  # the text floors of the product board rules (min_text_height 1.0 mm)
    txt.SetTextThickness(mm(0.15))  # and min_text_thickness 0.15 mm (plan 22: the stored project has them)
    brd.Add(txt)
    out = outdir / "kelvin_coupon.kicad_pcb"
    pcbnew.SaveBoard(str(out), brd)
    # kicad-cli reads the rules from the project file: take the rules of the product board
    shutil.copyfile(PRO, out.with_suffix(".kicad_pro"))
    return out


def run(cmd: list[str]) -> int:
    return subprocess.run(cmd, check=False).returncode  # noqa: S603


def main(argv: list[str]) -> int:
    if not argv or argv[0].startswith("-"):
        print(__doc__)
        return 2
    outdir = Path(argv[0]).resolve()
    fp_root = (
        argv[argv.index("--fp-root") + 1] if "--fp-root" in argv else "/usr/share/kicad/footprints/"
    )
    outdir.mkdir(parents=True, exist_ok=True)
    pcb = build(outdir, fp_root)
    rc = run(
        [
            "kicad-cli",
            "pcb",
            "drc",
            "--format",
            "json",
            "--severity-all",
            "--refill-zones",
            "-o",
            str(outdir / "drc.json"),
            str(pcb),
        ]
    )
    rc2 = run(
        [
            "kicad-cli",
            "pcb",
            "drc",
            "--format",
            "report",
            "--severity-all",
            "-o",
            str(outdir / "drc.txt"),
            str(pcb),
        ]
    )
    (outdir / "gerber").mkdir(exist_ok=True)
    rc3 = run(
        ["kicad-cli", "pcb", "export", "gerbers", "-o", str(outdir / "gerber") + "/", str(pcb)]
    )
    rc4 = run(["kicad-cli", "pcb", "export", "drill", "-o", str(outdir / "gerber") + "/", str(pcb)])
    print(f"coupon {pcb}; kicad-cli exits drc {rc}/{rc2}, gerbers {rc3}, drill {rc4}")
    return 0 if rc == rc2 == rc3 == rc4 == 0 else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
