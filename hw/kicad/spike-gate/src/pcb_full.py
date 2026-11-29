# SPDX-License-Identifier: Apache-2.0
"""Spike: generate a placed (not routed) PCB of the full board from the schematic netlist.

Exploratory, not a product design (ADR-0012 is Proposed; mechanics, LED count and peg azimuth are open,
so the outline and the LED field are provisional). The board file is written only by this script
(KiCad pcbnew Python API); it is never edited by hand.

Usage: python3 pcb_full.py <netlist.net> <out dir> [name] [layers 2|4]
  writes <out dir>/<name>.kicad_pcb (default name busy_light_spike) and <name>.kicad_pro

The netlist comes from `kicad-cli sch export netlist` on the output of run_full.sh, so every ref, value
and net is the schematic's. Where the schematic names a footprint that the system KiCad libraries do not
have, or a pin name that is not a pad number, the tables below say what was substituted (all PROVISIONAL).
"""
import json
import math
import os
import re
import sys
import uuid
from pathlib import Path

import pcbnew

import custom_fp
import lib_tables
import sourcing

FP_ROOT = os.environ.get("KICAD_FOOTPRINT_DIR", "/usr/share/kicad/footprints/")
_IO = pcbnew.PCB_IO_KICAD_SEXPR()      # one plugin object for the whole run (a temporary one breaks pcbnew.FootprintLoad)
CUSTOM_DIR = ""                   # set by build(): the output directory that holds CUSTOM.pretty

# ----------------------------------------------------------------------------- board parameters
J1_MOUTH_R = 29.85                        # V1: receptacle mouth radius of the mech spike (mech_outline.USB_MOUTH_R)
J1_LED_GAP = 0.45                         # mm between the rear J1 pad edge and the nearest LED pad
J1_COURT_GAP = 0.05                       # mm between the J1 courtyard and the nearest LED courtyard
J1_TAB_BEHIND_MOUTH = 0.85                # mech: tab ends 0.85 mm before the mouth (29.0 vs 29.85)
from pcb_rules import CLEARANCE, TRACK, VIA_DIA, VIA_DRILL, EDGE_CLEARANCE   # noqa: E402  (rule values: pcb_rules.py)
# Net classes by net name: width in mm. IPC-2221 external layer, 1 oz (35 um), 10 K rise:
# 1.5 A -> 0.53 mm, 2.0 A -> 0.78 mm (see report). The power nets are routed at 0.8 mm where space allows.
import pcb_rules                  # noqa: E402
from pcb_rules import NET_WIDTH   # noqa: E402  (shared with the tests; values and basis in pcb_rules.py)
GND = "GND"
from pcb_rules import NET_TRACK   # noqa: E402  (signal nets at the 0.4 mm pitch pads of U1 use the minimum width)
import pcb_rules                  # noqa: E402
# Star nets: every pad is routed straight to the named pad, so the branch point is at that pad.
# ADR-0016 layout rule: the step 3 switch control pin (U15 SEL) is the tap point of R3, R19 and the readback R15 (U13 removed, ADR-0023).
STAR = {"/ILIM_STEP3_EN": ("U15", "4")}

# ----------------------------------------------------------------------------- provisional substitutions
# ref -> footprint (lib:name) used instead of the schematic's footprint field
FOOTPRINT_OVERRIDE = {
    "U1": "CUSTOM:X2QFN-12_RWB",                      # Package_X2QFN does not exist in the system libraries
}

# ----------------------------------------------------------------------------- netlist parsing
def parse_sexpr(text):
    toks = re.findall(r'\(|\)|"(?:[^"\\]|\\.)*"|[^\s()]+', text)
    stack = [[]]
    for t in toks:
        if t == "(":
            stack.append([])
        elif t == ")":
            x = stack.pop()
            stack[-1].append(x)
        else:
            stack[-1].append(t[1:-1].replace('\\"', '"') if t[0] == '"' else t)
    return stack[0][0]


def _find(node, key):
    return [x for x in node if isinstance(x, list) and x and x[0] == key]


def read_netlist(path):
    """Return (comps, nets): comps {ref: (value, footprint, symbol uuid)}, nets {name: [(ref, pin)]} in file order."""
    with open(path, encoding="utf-8") as f:
        root = parse_sexpr(f.read())
    comps = {}
    for c in _find(_find(root, "components")[0], "comp"):
        ref = _find(c, "ref")[0][1]
        value = _find(c, "value")[0][1] if _find(c, "value") else ""
        fp = _find(c, "footprint")[0][1] if _find(c, "footprint") else ""
        ts = _find(c, "tstamps")
        comps[ref] = (value, fp, ts[0][1] if ts else "")
    nets = {}
    for n in _find(_find(root, "nets")[0], "net"):
        name = _find(n, "name")[0][1]
        nets[name] = [(_find(nd, "ref")[0][1], _find(nd, "pin")[0][1]) for nd in _find(n, "node")]
    return comps, nets


def short_net(name):
    """Net name used on the board: the schematic's own name (root-sheet slash kept, so parity matches)."""
    return name


# ----------------------------------------------------------------------------- footprint helpers
def mm(v):
    """Millimetres to integer nanometres, rounded to the nearest. `pcbnew.FromMM` truncates (16.4885 mm gives 16488499 nm), while
    the Freerouting session import rounds (16488500 nm): a via made here then sat 1 nm off the end of the router's track, KiCad
    reported track_not_centered_on_via and the clean-up of pcb_fix.py removed the via with its locked ring stub (plan 08 S4,
    batch c1). The DSN resolution is 0.1 um, so a value on that grid must stay on it (tests/test_pcb_full.py)."""
    return int(round(float(v) * 1e6))


def vec(x, y):
    return pcbnew.VECTOR2I(mm(x), mm(y))


_SEEN = {}


def id_counter(ref, num):
    """Counter for pads that share a number (U9 pad 49, U8 pad 2)."""
    k = (ref, num)
    _SEEN[k] = _SEEN.get(k, -1) + 1
    return _SEEN[k]


U9_NAME = "ESP32-C3-MINI-1"


def derive_u9_footprint(outdir):
    """Write CUSTOM.pretty/ESP32-C3-MINI-1 from the stock RF_Module footprint ESP32-C6-MINI-1 without its own keep-out
    zone (the board has its own rule areas) and without its 3D model reference. KiCad has no C3-MINI-1 footprint. The
    land pattern of both modules is the one of datasheet figure 11-1 (ESP32-C3-MINI-1 datasheet v2.2: 48 pads 0.8 x 0.4,
    four 0.7 mm corner pads, 3 x 3 grid of 1.45 mm ground pads); tests/test_pcb_full.py compares the numbers. A named
    project footprint instead of a silent change of the stock one (no lib_footprint_mismatch). Under r58 the module body sits on
    the circle, so the silkscreen outline of the library footprint (0.15 mm outside the body) would cross the board edge: its lines
    are cut to the disc R_PCB - SILK_EDGE_INSET (`trim_u9_silk`)."""
    fp = _IO.FootprintLoad(FP_ROOT + "RF_Module.pretty", "ESP32-C6-MINI-1")
    for z in list(fp.Zones()):
        fp.Remove(z)
    if MO.P1_PROFILE == "r58":
        trim_u9_silk(fp)
    fp.SetFPID(pcbnew.LIB_ID("", U9_NAME))
    fp.SetLibDescription("ESP32-C3-MINI-1 module, land pattern of datasheet v2.2 figure 11-1 (derived from the KiCad ESP32-C6-MINI-1 footprint, same pads)")
    fp.Models().clear()
    pretty = os.path.join(outdir, custom_fp.NICK + ".pretty")
    os.makedirs(pretty, exist_ok=True)
    _IO.FootprintSave(pretty, fp)
    mod = os.path.join(pretty, U9_NAME + ".kicad_mod")
    normalise_uuids(mod)


def u9_pose_r58(fp):
    """Pose of U9 on the r58 board: the F.Fab body (line centres) on `module_rect`, antenna end towards -X (plan 08 section S)."""
    fp.SetPosition(vec(0, 0))
    orient(fp, MODULE_ROT, "F")
    mx0, my0, mx1, my1 = MO.module_rect()
    bx0, by0, bx1, by1 = fab_bbox_mm(fp)
    tx, ty = K((mx0 + mx1) / 2, (my0 + my1) / 2)
    fp.SetPosition(vec(tx - (bx0 + bx1) / 2, ty - (by0 + by1) / 2))


def trim_u9_silk(fp):
    """Cut every F.Silkscreen line of the footprint to the disc R_PCB - SILK_EDGE_INSET around the board centre, as the
    module sits on the r58 board; a line that lies wholly outside is removed. The footprint is moved to its board pose for
    the cut and back to the origin afterwards, so the saved library footprint is in its own frame."""
    u9_pose_r58(fp)
    r = MO.R_PCB - SILK_EDGE_INSET
    gone = []
    for g in list(fp.GraphicalItems()):
        if g.GetClass() != "PCB_SHAPE" or g.GetLayer() != pcbnew.F_SilkS or g.GetShape() != pcbnew.SHAPE_T_SEGMENT:
            continue
        a, b = g.GetStart(), g.GetEnd()
        p0, p1 = (pcbnew.ToMM(a.x), pcbnew.ToMM(a.y)), (pcbnew.ToMM(b.x), pcbnew.ToMM(b.y))
        cut = MO.clip_segment_to_disc(p0, p1, (CX, CY), r)
        if cut is None:
            fp.Remove(g)
            gone.append(g)                  # a removed item stays referenced (the Python wrapper would free it twice)
        elif cut != (p0, p1):
            g.SetStart(vec(*cut[0]))
            g.SetEnd(vec(*cut[1]))
    _SILK_KEEP.extend(gone)
    fp.SetOrientationDegrees(0)
    fp.SetPosition(vec(0, 0))


_SILK_KEEP = []


def load_fp(spec):
    lib, name = spec.split(":", 1)
    if lib == custom_fp.NICK:       # generated library in the project directory (custom_fp.write_library)
        fp = _IO.FootprintLoad(CUSTOM_DIR + "/" + lib + ".pretty", name)
    else:
        fp = _IO.FootprintLoad(FP_ROOT + lib + ".pretty", name)
    if fp is None:
        raise FileNotFoundError(spec)
    return fp


def bbox_mm(fp):
    b = fp.GetBoundingBox(False)
    return pcbnew.ToMM(b.GetX()), pcbnew.ToMM(b.GetY()), pcbnew.ToMM(b.GetRight()), pcbnew.ToMM(b.GetBottom())


def pad_bbox_mm(fp):
    xs0, ys0, xs1, ys1 = [], [], [], []
    for p in fp.Pads():
        b = p.GetBoundingBox()
        xs0.append(b.GetX())
        ys0.append(b.GetY())
        xs1.append(b.GetRight())
        ys1.append(b.GetBottom())
    return tuple(pcbnew.ToMM(v) for v in (min(xs0), min(ys0), max(xs1), max(ys1)))


# ----------------------------------------------------------------------------- placement (mechanical frame)
# Origin of the housing axis on the board sheet. KiCad y points down, the mechanical frame has y up (seen from
# above), so KiCad (x, y) = (CX + mx, CY - my). All numbers of the envelope are in mech_outline.py with sources.
CX, CY = 40.0, 40.0
BOARD_W, BOARD_H = 2 * CX, 2 * CY       # sheet extent only (the router grid and the checks use it)
import led_cells as LC      # noqa: E402
import mech_outline as MO   # noqa: E402
import pcb_place            # noqa: E402
from led_cells import LED_CAP_GAP   # noqa: E402,F401  (courtyard gap that counts as clear; defined in led_cells.py since plan 08 S1)

SW1_POS = (13.0, 240.0)       # (radius, azimuth): inside the LED ring; a side-actuated switch would sit at the edge
SW1_POS_R58 = (0.0, 0.0)      # r58: SW1 at the centre of the board (its pose is plan 09 revision 10)
MODULE_ROT = 90               # antenna end towards -X (footprint antenna is at the top, rotation 90 turns it left)
SILK_EDGE_INSET = 0.3         # r58: silkscreen of the module on the rim stays this far inside the board outline (DRC silk_edge_clearance, plan 08 S4)
MARGIN_EXT = 0.25             # extent = pads + this margin (stands in for the courtyard)
# ADR-0016 proximity rules (centre distance, mm); the placer rejects a seed that breaks one, the test checks the board
LAYOUT_RULES = (("R3", "U15", 6.0), ("R2", "U14", 6.0), ("R18", "U14", 6.0), ("R19", "U15", 6.0),
                ("C24", "U14", 6.0), ("C25", "U15", 6.0),         # bypass capacitor at the switch supply pin
                ("R_ILIM1", "U7", 15.0), ("R_ILIM2", "U7", 15.0), ("R_ILIM3", "U7", 15.0),
                ("C1", "U5", 8.0),                                  # CT capacitor (ADR-0025: one 68 nF replaces the six 100 nF)
                ("R26", "U5", 10.0), ("R27", "U5", 10.0),           # SENSE divider next to the supervisor (ADR-0025)
                ("C33", "U5", 6.0), ("C34", "U5", 8.0),             # TPS3808 bypass: 100 nF close to VDD, 1 nF on SENSE (SBVS050N)
                # HW-016 (Approved): spare pad centres within [10] mm of U7 pin 6. Part centres: 7.0 + 1.48 (U7 pad 6 from the
                # SOT-23-6 origin) + 1.475 (1206 centre to pad centre) = 9.955 mm (plan 08 section 4.2; RV-016 row 19: 7.5 mm
                # allowed 10.455 mm). Batch p1b3 without a rule: C4 at 24.8 mm.
                ("C4", "U7", 7.0), ("C32", "U7", 7.0))
# Plan 08 section 4.2 input path (HW-003, HW-017): the protection parts near the connector, the damping link between J1 and
# U7. "J1:VBUS" is the nearest J1 pad centre on net VBUS (J1 is fixed). Measured on every board by pcb_layout_check.py
# (RV-016 row 12: not implemented in the placer for board-p1, all four missed).
INPUT_PATH_RULES = (("TVS1", "J1:VBUS", 6.0), ("U6", "J1:VBUS", 8.0), ("R22", "J1:VBUS", 8.0), ("R22", "U7", 6.0),
                    # ADR-0024 (owner decision 4, P3): the CC ESD diodes at the connector pads of CC1 and CC2
                    ("TVS3", "J1:/CC1", 6.0), ("TVS4", "J1:/CC2", 6.0))   # net names as in the netlist (RV-019 G1)
PLACE_MARGIN = 0.27           # extents already include the courtyard; this only keeps rounding off the DRC line
R_MOVE = 17.3                 # movable parts stay inside this radius (the LED ring pads start at about 17.8; was 16.6, loosened 2026-11-07 by owner choice)
# Plan 08 section 4.2 (P1, HW-008): the LED bypass capacitors move beside their LED on the top side, which frees the ring
# annulus; the LED courtyards start at about r 18.75, so movable parts may go out to 18.4 mm.
R_MOVE_P1 = 18.4
DNP_REFS_P1 = ("C4", "C32")   # HW-016 spare footprints: not assembled, not in the BOM (plan 08 RV-014 readiness B1)
LED_CAP_STEP = 0.05           # mm: step of the tangential offset search of an LED capacitor (P1)
SA_ITERS = 160000
STRICT_ICS = os.environ.get("PLACE_STRICT", "0") == "1"      # ring13: ICs of one kind match in rotation and side (no gain, off)
_SEED0 = int(os.environ.get("PLACE_SEED_START", "1"))    # run_best.sh gives every run its own placement seeds
SA_SEEDS = tuple(range(_SEED0, _SEED0 + 16))


def rule_misses(state, rules):
    """[a, b, limit, distance] for each (a, b, limit mm) rule whose part centres in `state` ({ref: (x, y, ...)}) are farther
    apart than the limit. b may be a tuple of fixed points ((x, y), ...): the nearest one counts, reported as "fixed".
    Rules with a part not in `state` are left out (pcb_layout_check.py measures every rule on the board)."""
    out = []
    for a, b, lim in rules:
        if a not in state:
            continue
        if isinstance(b, tuple):
            d, name = min(math.hypot(state[a][0] - x, state[a][1] - y) for x, y in b), "fixed"
        elif b in state:
            d, name = math.hypot(state[a][0] - state[b][0], state[a][1] - state[b][1]), b
        else:
            continue
        if d > lim:
            out.append([a, name, lim, round(d, 2)])
    return out


def resolve_rules(rules, nets, fixed_pins, comps):
    """Placer form of rules: a partner "REF:NET" becomes the tuple of the SA-frame points of REF's pads on NET (fixed
    parts only, from fixed_pins); rules with a part that is not on the board are left out."""
    out = []
    for a, b, lim in rules:
        if ":" in b:
            ref, net = b.split(":", 1)
            pts = tuple(fixed_pins[(r, pad)] for r, pad in nets.get(net, ()) if r == ref and (r, pad) in fixed_pins)
            if a in comps and pts:
                out.append((a, pts, lim))
        elif a in comps and b in comps:
            out.append((a, b, lim))
    return out


def p1_enabled(env=None):
    """Plan 08 switch P1 (environment, read at build time): one-sided assembly, every assembled part on F.Cu."""
    return (os.environ if env is None else env).get("P1", "0") == "1"


def part_sides(ref, p1):
    """Sides a movable part may take: test points on the bottom; with P1 the do-not-populate spares of HW-016 on the bottom
    too (not assembled, so the assembly stays one-sided; the top around U7 has no room within [10] mm, batch p1b3 and
    the placement check of 2026-11-18) and every other part on the top; without P1 both sides."""
    if ref.startswith("TP") or (p1 and ref in DNP_REFS_P1):
        return "B"
    return "F" if p1 else "FB"


def convex_clear(a, b, gap=0.0):
    """True when the convex polygons a and b (lists of (x, y)) are at least `gap` apart along one of their edge normals
    (separating axis test; a separation found this way is a true lower bound of the distance)."""
    for poly in (a, b):
        n = len(poly)
        for i in range(n):
            x0, y0 = poly[i]
            x1, y1 = poly[(i + 1) % n]
            nx, ny = y0 - y1, x1 - x0
            ln = math.hypot(nx, ny)
            if ln == 0.0:
                continue
            nx, ny = nx / ln, ny / ln
            pa = [x * nx + y * ny for x, y in a]
            pb = [x * nx + y * ny for x, y in b]
            if max(pa) + gap <= min(pb) or max(pb) + gap <= min(pa):
                return True
    return False


def rect_poly(x0, y0, x1, y1):
    return [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]


def part_families(comps, fixed=()):
    """Movable parts of one kind (same reference letters and footprint) that should share one orientation (ring12).
    comps: {ref: (value, footprint, ...)}. Returns a sorted list of ref tuples with two or more members."""
    kinds = {}
    for ref, c in comps.items():
        if ref in fixed or ref.startswith("TP"):
            continue
        kinds.setdefault((re.match("[A-Z]+", ref).group(0), c[1]), []).append(ref)
    return sorted(tuple(sorted(v)) for v in kinds.values() if len(v) >= 2)


def ic_families(comps, fixed=()):
    """Families of ICs (reference letter U) that share a footprint: they must point the same way (ring13)."""
    return [f for f in part_families(comps, fixed) if f[0].startswith("U")]


def orientation_families(comps, fixed=(), strict_ics=False):
    """(soft families, strict families). ICs are strict only when strict_ics (env PLACE_STRICT=1, ring13: no gain, off)."""
    fams = part_families(comps, fixed)
    if not strict_ics:
        return fams, []
    return [f for f in fams if not f[0].startswith("U")], ic_families(comps, fixed)


def test_point_row(comps, fixed=()):
    """The movable test points (TP...) as one row to line up (ring13); empty when there are fewer than two."""
    tps = tuple(sorted(r for r in comps if r.startswith("TP") and r not in fixed))
    return [tps] if len(tps) >= 2 else []


def K(mx, my):
    x, y = MO.kicad_xy(mx, my, CX, CY)
    return x, y


def mech_of(x_mm, y_mm):
    return x_mm - CX, CY - y_mm


def court_bbox_mm(fp):
    """Bounding box of the footprint courtyard on its own side, or None when the footprint has none."""
    layer = pcbnew.B_CrtYd if fp.GetLayer() == pcbnew.B_Cu else pcbnew.F_CrtYd
    cy = fp.GetCourtyard(layer)
    if cy.OutlineCount() == 0:
        return None
    b = cy.BBox()
    return pcbnew.ToMM(b.GetX()), pcbnew.ToMM(b.GetY()), pcbnew.ToMM(b.GetRight()), pcbnew.ToMM(b.GetBottom())


def court_poly_mm(fp):
    """Outline points (KiCad mm) of the courtyard on the footprint's own side; the bounding box when it is not a
    4-point outline (the separating axis test needs a convex polygon)."""
    layer = pcbnew.B_CrtYd if fp.GetLayer() == pcbnew.B_Cu else pcbnew.F_CrtYd
    fp.BuildCourtyardCaches()
    cy = fp.GetCourtyard(layer)
    if cy.OutlineCount() == 1 and cy.Outline(0).PointCount() == 4:
        o = cy.Outline(0)
        return [(pcbnew.ToMM(o.CPoint(i).x), pcbnew.ToMM(o.CPoint(i).y)) for i in range(4)]
    b = court_bbox_mm(fp) or pad_extent_mm(fp)
    return rect_poly(*b)


def pad_extent_mm(fp, margin=0.0):
    """Pads plus margin, widened to the courtyard (plan 06 G1: DRC counts courtyard overlaps). U9 is excluded:
    its library courtyard is the antenna keep-out, which the board treats as rule areas."""
    x0, y0, x1, y1 = pad_bbox_mm(fp)
    c = None if fp.GetReference() == "U9" else court_bbox_mm(fp)
    if c:
        x0, y0, x1, y1 = min(x0, c[0] + margin), min(y0, c[1] + margin), max(x1, c[2] - margin), max(y1, c[3] - margin)
    return x0 - margin, y0 - margin, x1 + margin, y1 + margin


def centre_at(fp, cx, cy, margin=MARGIN_EXT):
    """Move fp so the centre of its pad extent is at (cx, cy) mm."""
    x0, y0, x1, y1 = pad_extent_mm(fp, margin)
    p = fp.GetPosition()
    fp.SetPosition(pcbnew.VECTOR2I(p.x + mm(cx - (x0 + x1) / 2), p.y + mm(cy - (y0 + y1) / 2)))


def quantise_deg(angle):
    """`angle` in degrees rounded to 0.001 and taken modulo 360. KiCad keeps the angle of a footprint with full precision in memory
    and writes about eight decimals: a footprint placed at an angle with more digits (the 8.7333 degree ring step of r58) is rotated
    by a slightly different angle after saving and loading, its pads then differ by 1 nm from the library copy and the DRC reports
    lib_footprint_mismatch (clean-room test of 2026-11-28: 54 of 400 footprints at random angles, none after this rounding).
    The error of at most 0.0005 degree moves a pad 1 mm from the footprint centre by 9 nm. Multiples of 3.75 degrees (r46) are exact."""
    return round(angle, 3) % 360.0


def orient(fp, rot, side):
    """Set side and rotation (the rotation as seen on the board sheet, counter-clockwise, quantised by `quantise_deg`)."""
    if side == "B":
        fp.Flip(fp.GetPosition(), pcbnew.FLIP_DIRECTION_LEFT_RIGHT)
    fp.SetOrientationDegrees(quantise_deg(rot))


def cell_pose(cell):
    """(x, y, azimuth) in mechanical mm of the LED of `cell` (a led_cells.Cell): on the ring, or one of the centre LEDs."""
    if cell.kind == "centre":
        return MO.centre_positions()[cell.pos]
    az = MO.ring_azimuths()[cell.pos]
    return (*MO.polar(MO.R_RING, az), az)


def leds_nearest_j1():
    """References of the two ring LEDs on either side of azimuth 0, where J1 sits (r46: the LEDs whose pads and courtyards set the
    mouth radius): the two ring LEDs with the smallest azimuth distance to 0 degrees, from led_cells.cell_refs."""
    cells = [c for c in LC.cell_refs() if c.kind == "arc"]
    dist = lambda c: abs((MO.ring_azimuths()[c.pos] + 180.0) % 360.0 - 180.0)      # noqa: E731
    return [c.led for c in sorted(cells, key=dist)[:2]]


def check_cells(comps, profile):
    """Raise ValueError unless the LEDs of the netlist (references D<number>) are exactly the LEDs of led_cells.cell_refs(profile)
    and every capacitor of a cell is in the netlist: a netlist of another profile or a lost cell must not give a board."""
    want = {c.led for c in LC.cell_refs(profile)}
    have = {r for r in comps if re.fullmatch(r"D\d+", r)}
    lost, extra = sorted(want - have, key=lambda r: int(r[1:])), sorted(have - want, key=lambda r: int(r[1:]))
    caps = sorted((c.cap for c in LC.cell_refs(profile) if c.cap not in comps), key=lambda r: int(r[1:]))
    if lost or extra or caps:
        raise ValueError("netlist and profile %s disagree: LEDs missing %s, LEDs not in the profile %s, capacitors missing %s"
                         % (profile, lost, extra, caps))


def fab_bbox_mm(fp):
    """Bounding box (x0, y0, x1, y1, KiCad mm) of the F.Fab lines of a placed footprint: the line centres, not the stroke edges."""
    pts = []
    for g in fp.GraphicalItems():
        if g.GetClass() == "PCB_SHAPE" and g.GetLayer() == pcbnew.F_Fab:
            pts += [(pcbnew.ToMM(q.x), pcbnew.ToMM(q.y)) for q in (g.GetStart(), g.GetEnd())]
    xs, ys = [q[0] for q in pts], [q[1] for q in pts]
    return min(xs), min(ys), max(xs), max(ys)


def fab_front_mm(fp):
    """KiCad x (mm) of the F.Fab front of a footprint whose mating face points to +X: the receptacle mouth (plan 08 section S:
    the F.Fab front, 8.61 mm from the footprint origin in the footprint frame, not the courtyard front 0.5 mm further out)."""
    return fab_bbox_mm(fp)[2]


def polar_rect_to_bbox(az, r0, r1, half_w, cx, cy):
    """Bounding box (KiCad mm) of a polar rectangle: radial r0..r1, tangential +-half_w at azimuth az."""
    pts = []
    for r in (r0, r1):
        for t in (-half_w, half_w):
            a = math.radians(az)
            mx = r * math.cos(a) - t * math.sin(a)
            my = r * math.sin(a) + t * math.cos(a)
            pts.append((cx + mx, cy - my))
    xs, ys = [p[0] for p in pts], [p[1] for p in pts]
    return min(xs), min(ys), max(xs), max(ys), pts


def corner_points(az, r0, r1, half_w):
    out = []
    for r, t in ((r0, -half_w), (r1, -half_w), (r1, half_w), (r0, half_w)):
        a = math.radians(az)
        out.append(K(r * math.cos(a) - t * math.sin(a), r * math.sin(a) + t * math.cos(a)))
    return out


def tab_keepouts():
    """P1 (plan 08 section 4.5): one box per panel tab of pcb_rules.P1_TAB_AZIMUTHS, around the tab cut on the board edge:
    tangential half width = half the tab width + P1_TAB_CAP_MM + margin, radial from R_PCB - (P1_TAB_CAP_MM + margin) to
    R_PCB + 1 mm. An LED capacitor whose courtyard meets a box takes the other side of its LED. (name, polygon KiCad mm)."""
    m = pcb_rules.P1_TAB_KEEPOUT_MARGIN
    hw_ = pcb_rules.P1_TAB_WIDTH / 2 + pcb_rules.P1_TAB_CAP_MM + m
    r0 = MO.R_PCB - (pcb_rules.P1_TAB_CAP_MM + m)
    return [("tab_%g" % az, corner_points(az, r0, MO.R_PCB + 1.0, hw_)) for az in pcb_rules.P1_TAB_AZIMUTHS]


def place_led_cap_top(d, c, az, obstacles):
    """Plan 08 section 4.2 (P1, HW-008; r46 only, the r58 rule is place_led_cap_pose): put the bypass capacitor c of the ring LED d
    (azimuth az) on F.Cu in the gap beside the LED, long axis radial, at the smallest tangential offset whose courtyard clears
    the LED courtyard. Both tangential
    sides and the four rotations are tried (the rotations whose pad axis is not radial drop out); a candidate whose
    courtyard meets an obstacle (name, convex polygon in KiCad mm) is rejected; the rest are ranked by the distance of the
    equal-net pads (+5V: capacitor pad 1 to LED pad 4, GND: capacitor pad 2 to LED pad 2). Leaves c at the choice and
    returns (cost mm, rotation, side +1 = counter-clockwise, offset mm); raises ValueError when every candidate is rejected."""
    rot = MO.led_rotation_deg(az)
    a = math.radians(az)
    radial = (math.cos(a), -math.sin(a))              # KiCad axes (y down)
    tang = (-math.sin(a), -math.cos(a))               # counter-clockwise tangent seen from above, KiCad axes
    lx, ly = K(*MO.polar(MO.R_RING, az))
    led_poly = court_poly_mm(d)
    lpad = {q.GetNumber(): (pcbnew.ToMM(q.GetPosition().x), pcbnew.ToMM(q.GetPosition().y)) for q in d.Pads()}
    n_max = int(round(4.0 / LED_CAP_STEP))           # r46: the gap between two LED courtyards is about 4.6 mm
    cands, rejected = [], []
    for idx, tr in enumerate((rot, (rot + 180) % 360, (rot + 90) % 360, (rot + 270) % 360)):
        c.SetPosition(vec(0, 0))
        c.SetOrientationDegrees(tr)
        pp = {q.GetNumber(): q.GetPosition() for q in c.Pads()}
        vx, vy = pcbnew.ToMM(pp["1"].x - pp["2"].x), pcbnew.ToMM(pp["1"].y - pp["2"].y)
        if abs(vx * radial[0] + vy * radial[1]) / (math.hypot(vx, vy) or 1.0) < 0.9:      # pad axis not radial
            continue
        for sgn in (1, -1):
            for k in range(n_max + 1):
                t = k * LED_CAP_STEP
                centre_at(c, lx + sgn * t * tang[0], ly + sgn * t * tang[1], 0.0)
                if convex_clear(court_poly_mm(c), led_poly, LED_CAP_GAP):
                    break
            else:
                continue
            poly = court_poly_mm(c)
            hits = [name for name, ob in obstacles if not convex_clear(poly, ob, LED_CAP_GAP)]
            cp = {q.GetNumber(): (pcbnew.ToMM(q.GetPosition().x), pcbnew.ToMM(q.GetPosition().y)) for q in c.Pads()}
            cost = math.dist(cp["1"], lpad["4"]) + math.dist(cp["2"], lpad["2"])
            # ranked on 0.01 mm: the mirror candidates tie in exact geometry, and float noise must not pick the side
            (rejected if hits else cands).append((round(cost, 2), 2 * idx + (sgn < 0), tr, sgn, round(t, 3), hits, cost))
    if not cands:
        raise ValueError("no free place for %s beside %s: %s" % (c.GetReference(), d.GetReference(), rejected))
    _, _, tr, sgn, t, _, cost = min(cands)
    c.SetPosition(vec(0, 0))
    c.SetOrientationDegrees(tr)
    centre_at(c, lx + sgn * t * tang[0], ly + sgn * t * tang[1], 0.0)
    return cost, tr, sgn, t


def place_led_cap_pose(d, c, cell, pose):
    """Plan 08 section S (r58): put the capacitor c of the LED d at `pose` (led_cells.CapPose, found by led_cells.cap_assignment
    from led_cap_candidates: inside or outside the LED, tangential slide, inward shift), long axis tangential. Of the
    rotations whose pad axis is tangential the one with the shortest equal-net pad distance wins (+5V: capacitor pad 1 to
    LED pad 4, GND: capacitor pad 2 to LED pad 2). Leaves c at the pose and returns (cost mm, rotation)."""
    _, _, az = cell_pose(cell)
    idx = LC.cell_refs().index(cell)
    cx, cy = K(*LC.cap_centre_mm(None, idx, pose))
    radial = (math.cos(math.radians(az)), -math.sin(math.radians(az)))      # KiCad axes (y down)
    rot = MO.led_rotation_deg(az)
    lpad = {q.GetNumber(): (pcbnew.ToMM(q.GetPosition().x), pcbnew.ToMM(q.GetPosition().y)) for q in d.Pads()}
    best = None
    for tr in (quantise_deg(rot + k) for k in (0, 180, 90, 270)):
        c.SetPosition(vec(0, 0))
        c.SetOrientationDegrees(tr)
        pp = {q.GetNumber(): q.GetPosition() for q in c.Pads()}
        vx, vy = pcbnew.ToMM(pp["1"].x - pp["2"].x), pcbnew.ToMM(pp["1"].y - pp["2"].y)
        if abs(vx * radial[0] + vy * radial[1]) / (math.hypot(vx, vy) or 1.0) >= 0.3:      # pad axis not tangential
            continue
        centre_at(c, cx, cy, 0.0)
        cp = {q.GetNumber(): (pcbnew.ToMM(q.GetPosition().x), pcbnew.ToMM(q.GetPosition().y)) for q in c.Pads()}
        cost = math.dist(cp["1"], lpad["4"]) + math.dist(cp["2"], lpad["2"])
        if best is None or round(cost, 2) < round(best[0], 2):
            best = (cost, tr)
    if best is None:
        raise ValueError("no tangential rotation for %s beside %s" % (c.GetReference(), d.GetReference()))
    c.SetPosition(vec(0, 0))
    c.SetOrientationDegrees(best[1])
    centre_at(c, cx, cy, 0.0)
    return best


# ----------------------------------------------------------------------------- build
def add_rule_area(board, name, layers, pts, tracks=True, vias=True, pours=True, footprints=False):
    z = pcbnew.ZONE(board)
    z.SetIsRuleArea(True)
    z.SetZoneName(name)
    ls = pcbnew.LSET()
    for l in layers:
        ls.AddLayer(l)
    z.SetLayerSet(ls)
    z.SetDoNotAllowTracks(tracks)
    z.SetDoNotAllowVias(vias)
    z.SetDoNotAllowZoneFills(pours)
    z.SetDoNotAllowPads(False)
    z.SetDoNotAllowFootprints(footprints)
    z.SetUuid(det_uuid("rule:" + name))
    ol = z.Outline()
    ol.NewOutline()
    for x, y in pts:
        ol.Append(mm(x), mm(y))
    board.Add(z)
    return z


class CourtyardMask:
    """Raster (step mm) of a footprint's front courtyard in the SA frame (origin at CX, CY, KiCad axes). Owner decision
    2026-11-18 (ADR-0023): with P1 the full U9 library courtyard, antenna keep-out included, is an obstacle for movable parts."""

    def __init__(self, poly, step=0.25):
        self.step = step
        bb = poly.BBox()
        self.x0, self.y0 = pcbnew.ToMM(bb.GetX()) - CX, pcbnew.ToMM(bb.GetY()) - CY
        nx, ny = int(pcbnew.ToMM(bb.GetWidth()) / step) + 2, int(pcbnew.ToMM(bb.GetHeight()) / step) + 2
        self.cells = {(i, j) for i in range(nx) for j in range(ny)
                      if poly.Contains(pcbnew.VECTOR2I(pcbnew.FromMM(CX + self.x0 + i * step), pcbnew.FromMM(CY + self.y0 + j * step)))}

    def hits(self, x, y):
        return (int(round((x - self.x0) / self.step)), int(round((y - self.y0) / self.step))) in self.cells

    def hits_rect(self, x0, y0, x1, y1, pitch=0.5):
        n = max(2, int(max(x1 - x0, y1 - y0) / pitch) + 1)
        return any(self.hits(x0 + (x1 - x0) * a / (n - 1), y0 + (y1 - y0) * c / (n - 1)) for a in range(n) for c in range(n))


def u9_courtyard_mask(fp):
    return CourtyardMask(fp.GetCourtyard(pcbnew.F_CrtYd))


def build(netlist, outdir, name="busy_light_spike", sa_iters=None, layers=2):
    global CUSTOM_DIR
    os.makedirs(outdir, exist_ok=True)
    CUSTOM_DIR = os.path.abspath(outdir)
    custom_fp.write_library(outdir)
    derive_u9_footprint(outdir)
    comps, nets = read_netlist(netlist)
    p1 = p1_enabled()
    profile = MO.P1_PROFILE
    r58 = bool(MO.prof().n_arc)
    if r58 and not p1:
        raise ValueError("P1_PROFILE=r58 is a one-sided board only: build it with P1=1 (the two-sided path has no r58 geometry)")
    check_cells(comps, profile)
    r_move = MO.r_move() if r58 else (R_MOVE_P1 if p1 else R_MOVE)
    board = pcbnew.BOARD()
    board.SetCopperLayerCount(layers)
    ds = board.GetDesignSettings()
    ds.m_MinClearance = mm(CLEARANCE)
    ds.m_CopperEdgeClearance = mm(EDGE_CLEARANCE)

    netitems = {}
    for n in nets:
        ni = pcbnew.NETINFO_ITEM(board, short_net(n))
        board.Add(ni)
        netitems[n] = ni

    pad_net = {}
    for n, nodes in nets.items():
        for ref, pin in nodes:          # schematic pin numbers are the pad numbers (layout_full.PAD)
            pad_net[(ref, pin)] = n

    # ---- load all footprints
    fps = {}
    for ref in sorted(comps):
        value, fpname, sym_uuid = comps[ref]
        spec = FOOTPRINT_OVERRIDE.get(ref, fpname)
        if not spec:
            raise ValueError("no footprint for " + ref)
        fp = load_fp(spec)
        fp.SetFPID(pcbnew.LIB_ID(*spec.split(":", 1)))
        fp.SetReference(ref)
        fp.SetValue(value)
        if sym_uuid:
            fp.SetPath(pcbnew.KIID_PATH("/" + sym_uuid))
        fp.Reference().SetLayer(pcbnew.F_Fab)
        fp.Value().SetLayer(pcbnew.F_Fab)
        fp.SetUuid(det_uuid("fp:" + ref))
        for p in fp.Pads():
            p.SetUuid(det_uuid("pad:%s:%s:%d" % (ref, p.GetNumber(), id_counter(ref, p.GetNumber()))))
            key = (ref, p.GetNumber())
            if key in pad_net:
                p.SetNet(netitems[pad_net[key]])
        board.Add(fp)                       # Flip() needs the footprint on a board
        fps[ref] = fp

    # the module's own keep-out zone (43 x 20 mm) is replaced by the board-level rule areas below (the footprint
    # of U9 is the library one without that zone, written to CUSTOM.pretty by derive_u9_footprint)
    assert not list(fps["U9"].Zones())

    fixed = set()
    fixed_pins = {}          # (ref, pad) -> (x, y) in the SA frame (KiCad axes, origin at the housing axis)
    fixed_rects = []         # (side, x0, y0, x1, y1) in the SA frame

    def note_fixed(ref, side, margin=MARGIN_EXT):
        fixed.add(ref)
        fp = fps[ref]
        x0, y0, x1, y1 = pad_extent_mm(fp, margin)
        fixed_rects.append((side, x0 - CX, y0 - CY, x1 - CX, y1 - CY))
        for p in fp.Pads():
            fixed_pins[(ref, p.GetNumber())] = (pcbnew.ToMM(p.GetPosition().x) - CX, pcbnew.ToMM(p.GetPosition().y) - CY)

    # ---- LED ring (top) and bypass caps (bottom), mech ring radius and phase
    for cell in LC.cell_refs():
        dref, cref, i = cell.led, cell.cap, cell.pos
        mx_, my_, az = cell_pose(cell)
        x, y = K(mx_, my_)
        rot = MO.led_rotation_deg(az)
        d = fps[dref]
        d.SetPosition(vec(0, 0))
        orient(d, rot, "F")
        centre_at(d, x, y, 0.0)
        # centre on the LED body centre rather than the pad extent: pads are symmetric, so they coincide
        note_fixed(dref, "F")
        if p1:                  # the capacitors go on the top side beside their LED once J1 is placed (below)
            continue
        shift = MO.led_cap_shift_mm(i, az)
        r_cap = MO.R_RING
        a2 = az + math.degrees(shift / r_cap)
        cx_, cy_ = K(*MO.polar(r_cap, a2))
        c = fps[cref]
        c.SetPosition(vec(0, 0))
        orient(c, rot, "B")
        # the cap pad axis stays tangential and the +5V pad of the cap sits under the +5V pad of the LED (same for GND):
        # the four rotations are tried, the tangential ones are ranked by the distance of the equal-net pads
        tang = (math.cos(math.radians(az)), -math.sin(math.radians(az)))   # radial in KiCad axes
        best = None
        for tr in (rot, (rot + 180) % 360, (rot + 90) % 360, (rot + 270) % 360):
            c.SetOrientationDegrees(tr)
            c.SetPosition(vec(0, 0))
            pp = {q.GetNumber(): q.GetPosition() for q in c.Pads()}
            vx, vy = pcbnew.ToMM(pp["1"].x - pp["2"].x), pcbnew.ToMM(pp["1"].y - pp["2"].y)
            n = math.hypot(vx, vy) or 1.0
            if abs((vx * tang[0] + vy * tang[1]) / n) >= 0.3:          # pad axis not tangential
                continue
            # LED pads in the same frame: pad 4 is +5V and pad 2 is GND (KiCad symbol LED:WS2812B-2020); the LED sits at the origin here
            lp = {q.GetNumber(): q.GetPosition() for q in d.Pads()}
            lx = {k: (pcbnew.ToMM(v.x - d.GetPosition().x), pcbnew.ToMM(v.y - d.GetPosition().y)) for k, v in lp.items()}
            cx = {k: (pcbnew.ToMM(v.x), pcbnew.ToMM(v.y)) for k, v in pp.items()}
            cost = math.hypot(lx["4"][0] - cx["1"][0], lx["4"][1] - cx["1"][1]) + math.hypot(lx["2"][0] - cx["2"][0], lx["2"][1] - cx["2"][1])
            if best is None or cost < best[0] - 1e-9:
                best = (cost, tr)
        c.SetOrientationDegrees(best[1] if best else rot)
        centre_at(c, cx_, cy_, 0.0)
        note_fixed(cref, "B")

    # ---- USB-C receptacle (variant V1: on the tab, mating face towards +X, outside the LED ring)
    j1 = fps["J1"]
    j1.SetPosition(vec(0, 0))
    for rot in (90, 270):
        j1.SetOrientationDegrees(rot)
        shell = [p for p in j1.Pads() if p.GetNumber() == "SH"]
        a1 = [p for p in j1.Pads() if p.GetNumber() == "A1"][0]
        if min(s.GetPosition().x for s in shell) > a1.GetPosition().x:     # shell (front) is right of the pad grid
            break
    x0, y0, x1, y1 = bbox_mm(j1)
    px0, py0, px1, py1 = pad_bbox_mm(j1)
    if r58:
        # r58: the mouth is the F.Fab front at R j1_mouth_r (31.65, 0.5 mm into the housing window), set by the stored
        # footprint offsets and not by the LED pads: the rear pad edge then lies at about R 22.7 (ADR-0027)
        j1.SetPosition(vec(CX + MO.j1_mouth_r() - fab_front_mm(j1), CY - (py0 + py1) / 2))
        mouth_r = fab_front_mm(j1) - CX                  # measured on the placed footprint (the largest dimension is computed from it)
        tab_r = None
        note_fixed("J1", "F", 0.3)
        fixed_rects.append(("B",) + tuple(v - c for v, c in zip(pad_extent_mm(j1, 0.3), (CX, CY, CX, CY))))
    else:
        # The mech spike places the mouth at R 29.85 (receptacle body R 22.5..29.85, placeholder LEDs 2 mm). The real
        # LED pads (WS2812B-2020 stand-in) reach R 22.3 and the footprint pads start 9.5 mm behind the mouth, so the mouth is
        # moved out until the rear pad edge clears the nearest LED pads by J1_LED_GAP. Both numbers go in the report.
        near_j1 = leds_nearest_j1()
        led_pad_x = max(pcbnew.ToMM(p.GetBoundingBox().GetRight()) for r in near_j1 for p in fps[r].Pads()) - CX
        rear = (x1 - px0)                                   # mouth to rear pad edge, mm
        mouth_r = max(J1_MOUTH_R, led_pad_x + J1_LED_GAP + rear)
        # the courtyards of J1 and the nearest LEDs must not overlap either (plan 06 G1)
        jc, lc = court_bbox_mm(j1), [court_bbox_mm(fps[r]) for r in near_j1]
        if jc and all(lc):
            mouth_r = max(mouth_r, max(c[2] for c in lc) - CX + J1_COURT_GAP + (x1 - jc[0]))
        tab_r = mouth_r - J1_TAB_BEHIND_MOUTH
        j1.SetPosition(vec(CX + mouth_r - x1, CY - (py0 + py1) / 2))
        note_fixed("J1", "F", 0.3)
        # through-hole shell pins also occupy the bottom side
        fixed_rects.append(("B",) + tuple(v - c for v, c in zip(pad_extent_mm(j1, 0.3), (CX, CY, CX, CY))))

    # ---- P1 (plan 08 section 4.2): LED bypass capacitors on the top side beside their LED; obstacles are every LED
    # courtyard, J1 (courtyard and its fixed extent), the hook keep-outs and the capacitors placed before
    led_caps = {}
    if p1 and r58:
        # r58: every cap at its pose of led_cells.cap_assignment (obstacles that do not depend on the board are in
        # led_cap_candidates; the placed J1 is the one obstacle that is checked here)
        poses = LC.cap_assignment()
        j1_court = court_poly_mm(j1)
        for cell in LC.cell_refs():
            c = fps[cell.cap]
            orient(c, MO.led_rotation_deg(cell_pose(cell)[2]), "F")
            cost, tr = place_led_cap_pose(fps[cell.led], c, cell, poses[cell.led])
            if not convex_clear(court_poly_mm(c), j1_court, LED_CAP_GAP):
                raise ValueError("%s meets the J1 courtyard" % cell.cap)
            note_fixed(cell.cap, "F")
            pose = poses[cell.led]
            led_caps[cell.cap] = {"rot": round(tr, 2), "side": pose.side, "slide_mm": round(pose.slide_mm, 3),
                                  "inward_mm": round(pose.inward_mm, 3), "pad_cost_mm": round(cost, 3)}
    elif p1:
        obstacles = [(c.led, court_poly_mm(fps[c.led])) for c in LC.cell_refs()]
        obstacles += [("J1", court_poly_mm(j1)), ("J1 extent", rect_poly(*pad_extent_mm(j1, 0.3)))]
        obstacles += [("hook_%d" % az, corner_points(az, r0, r1, hw_)) for az, r0, r1, hw_ in MO.hook_keepouts()]
        obstacles += tab_keepouts()
        for cell in LC.cell_refs():
            dref, cref, i = cell.led, cell.cap, cell.pos
            c = fps[cref]
            orient(c, MO.led_rotation_deg(MO.led_azimuths()[i]), "F")
            cost, tr, sgn, t = place_led_cap_top(fps[dref], c, MO.led_azimuths()[i],
                                                 [o for o in obstacles if o[0] != dref])
            note_fixed(cref, "F")
            obstacles.append((cref, court_poly_mm(c)))
            led_caps[cref] = {"rot": round(tr, 2), "side": "ccw" if sgn > 0 else "cw", "offset_mm": t,
                              "pad_cost_mm": round(cost, 3)}

    # ---- module (top, centre of the PCB, antenna end towards -X)
    u9 = fps["U9"]
    u9.SetPosition(vec(0, 0))
    orient(u9, MODULE_ROT, "F")
    mx0, my0, mx1, my1 = MO.module_rect()
    ax0, ay0, ax1, ay1 = MO.antenna_strip()
    # the pad area starts at the end of the antenna strip (datasheet fig 11-1: antenna area beyond the pad rows);
    # the pad area is not centred in the module body, so the pads are centred on the strip end plus half their length
    if r58:
        # r58: the datum is the F.Fab body (16.6 x 13.2, line centres) on module_rect, so the two outer corners touch the circle;
        # the pad area then starts 1.1 mm beyond the end of the strip (the r46 pad-area datum stays until S6b)
        u9_pose_r58(u9)
    else:
        ex0, _, ex1, _ = pad_extent_mm(u9, 0.0)
        mcx, mcy = K(ax1 + (ex1 - ex0) / 2, (my0 + my1) / 2)
        centre_at(u9, mcx, mcy, 0.0)
    note_fixed("U9", "F", 0.0)
    # module body as a top-side obstacle
    kx0, ky0 = K(mx0, my1)
    kx1, ky1 = K(mx1, my0)
    fixed_rects.append(("F", kx0 - CX - 0.3, ky0 - CY - 0.3, kx1 - CX + 0.3, ky1 - CY + 0.3))
    if os.environ.get("PLACE_ANT_KEEPOUT", "0") == "1":
        # vendor antenna keep-out (MO.vendor_keepout_rect, 15 mm beyond the module end): no movable part on either side
        vx0, vy0, vx1, vy1 = MO.vendor_keepout_rect()
        ax0_, ay0_ = K(vx0, vy1)
        ax1_, ay1_ = K(vx1, vy0)
        for side in ("F", "B"):
            fixed_rects.append((side, ax0_ - CX, ay0_ - CY, ax1_ - CX, ay1_ - CY))

    # ---- button
    sw = fps["SW1"]
    sw.SetPosition(vec(0, 0))
    orient(sw, 0, "F")
    sx, sy = K(*MO.polar(*(SW1_POS_R58 if r58 else SW1_POS)))
    centre_at(sw, sx, sy)
    note_fixed("SW1", "F")

    # ---- keep-out rectangles from the base posts (bottom) and hook lugs (top)
    for az, r0, r1, hw in MO.post_keepouts():
        bx0, by0, bx1, by1, _ = polar_rect_to_bbox(az, r0, r1, hw, CX, CY)
        fixed_rects.append(("B", bx0 - CX, by0 - CY, bx1 - CX, by1 - CY))

    # ---- movable parts: simulated annealing
    parts = {}
    for ref, fp in fps.items():
        if ref in fixed:
            continue
        fp.SetPosition(vec(0, 0))
        orient(fp, 0, "F")
        x0, y0, x1, y1 = pad_extent_mm(fp, MARGIN_EXT)
        ox, oy = (x0 + x1) / 2, (y0 + y1) / 2
        pads = {}
        for p in fp.Pads():
            pads.setdefault(p.GetNumber(), (pcbnew.ToMM(p.GetPosition().x) - ox, pcbnew.ToMM(p.GetPosition().y) - oy))
        parts[ref] = {"w": x1 - x0 - 2 * MARGIN_EXT, "h": y1 - y0 - 2 * MARGIN_EXT, "pads": pads}
        if part_sides(ref, p1) != "FB":
            parts[ref]["sides"] = part_sides(ref, p1)
    sa_nets = {}
    for n, nodes in nets.items():
        if n == GND or n.startswith("unconnected-"):
            continue
        lst = list(nodes)
        if len(lst) >= 2:
            sa_nets[n] = lst

    weights = {n: w for n, w in pcb_rules.NET_WEIGHT.items() if n in sa_nets}
    for tie, (a, b, w) in pcb_rules.PIN_TIES.items():      # bypass capacitor at the supply pin (pseudo-net, not on the board)
        if a[0] in comps and b[0] in comps:
            sa_nets[tie] = [a, b]
            weights[tie] = w

    u9_mask = u9_courtyard_mask(fps["U9"]) if p1 else None

    def region_ok(side, x0, y0, x1, y1):       # SA frame (y down) -> mechanical frame (y up)
        if u9_mask is not None and side == "F" and u9_mask.hits_rect(x0, y0, x1, y1):
            return False
        if r58:
            return MO.movable_region_ok(x0, -y1, x1, -y0, side)
        return MO.region_rect_ok(side, x0, -y1, x1, -y0, r_move, tab_r, top_tab=p1)

    # ADR-0016 proximity rules, and with P1 the plan 08 input-path rules (RV-016 row 12: they were not in the placer; the
    # two-sided default build keeps its old rule set, so its seeds and test times stay as they were)
    rules = resolve_rules(tuple(LAYOUT_RULES) + (tuple(INPUT_PATH_RULES) if p1 else ()), nets, fixed_pins, comps)

    def layout_rules_ok(st):
        return not rule_misses(st, rules)

    state, seed, wl, ov = pcb_place.place(parts, sa_nets, fixed_pins, fixed_rects, region_ok,
                                          seeds=SA_SEEDS, iters=sa_iters or SA_ITERS, margin=PLACE_MARGIN,
                                          accept=layout_rules_ok, misses=lambda st: len(rule_misses(st, rules)), weights=weights, rules=rules,
                                          blocks=[b for b in pcb_rules.BLOCKS if b[0] in comps and b[1] in comps],
                                          families=orientation_families(comps, fixed, STRICT_ICS)[0],
                                          strict_families=orientation_families(comps, fixed, STRICT_ICS)[1],
                                          rows=test_point_row(comps, fixed),
                                          twins=[t for t in pcb_rules.TWINS if t[0] in comps and t[1] in comps])
    for ref, (x, y, rot, side) in sorted(state.items()):
        fp = fps[ref]
        fp.SetPosition(vec(0, 0))
        orient(fp, rot, side)
        centre_at(fp, CX + x, CY + y)
    placement_info = {"seed": seed, "hpwl_mm": round(wl, 1), "overlap_mm2": round(ov, 3), "p1": p1, "r_move": round(r_move, 3),
                      "layout_rule_misses": rule_misses(state, rules), "rules_resolved": len(rules),
                      "profile": profile, "r_pcb": MO.R_PCB,
                      "n_led": len(LC.cell_refs()), "n_cap": len({c.cap for c in LC.cell_refs()})}
    for a, b, lim, d in placement_info["layout_rule_misses"]:      # RV-016 row 11: the placer keeps its best seed anyway
        print("PLACEMENT RULE MISSED: %s to %s %.2f mm (rule %.1f mm)" % (a, b, d, lim), file=sys.stderr)
    if p1:
        placement_info["led_caps"] = led_caps
        set_p1_fields(fps, comps)

    # ---- outline (mechanical V1 envelope)
    for i, seg in enumerate(MO.outline_segments(tab_r)):
        if seg[0] == "arc":
            s = pcbnew.PCB_SHAPE(board)
            s.SetShape(pcbnew.SHAPE_T_ARC)
            s.SetArcGeometry(vec(*K(*seg[1])), vec(*K(*seg[2])), vec(*K(*seg[3])))
        else:
            s = pcbnew.PCB_SHAPE(board)
            s.SetShape(pcbnew.SHAPE_T_SEGMENT)
            s.SetStart(vec(*K(*seg[1])))
            s.SetEnd(vec(*K(*seg[2])))
        s.SetLayer(pcbnew.Edge_Cuts)
        s.SetWidth(mm(0.1))
        s.SetUuid(det_uuid("edge:%d" % i))
        board.Add(s)

    # ---- slot between the antenna end and the LED ring (Edge.Cuts)
    for i, seg in enumerate([] if r58 else MO.slot_segments()):
        s = pcbnew.PCB_SHAPE(board)
        s.SetShape(pcbnew.SHAPE_T_SEGMENT)
        s.SetStart(vec(*K(*seg[1])))
        s.SetEnd(vec(*K(*seg[2])))
        s.SetLayer(pcbnew.Edge_Cuts)
        s.SetWidth(mm(0.1))
        s.SetUuid(det_uuid("edge:slot:%d" % i))
        board.Add(s)

    # ---- GND pours on both layers (the outline polygon; the fill keeps its own edge clearance)
    poly = []
    if r58:                  # the circle (the fill keeps its own edge clearance, so the notch needs no cut here); sagitta 0.001 mm
        poly = [K(*MO.polar(MO.R_PCB - 0.01, 360.0 * k / 360)) for k in range(360)]
    else:
        hw, xj = MO.tab_half_intersection()
        b = math.degrees(math.asin(hw / MO.R_PCB))
        n_arc = 120
        for k in range(n_arc + 1):
            a = b + (360.0 - 2 * b) * k / n_arc
            poly.append(K(*MO.polar(MO.R_PCB - 0.01, a)))
        poly.append(K(tab_r - 0.01, -hw + 0.01))
        poly.append(K(tab_r - 0.01, hw - 0.01))
    if layers == 2:
        pours = ((pcbnew.B_Cu, "B", GND), (pcbnew.F_Cu, "F", GND))
    else:       # 4 layers: In1 = GND plane, In2 = +5V plane, +3V3 and signals routed on the outer layers
        pours = ((pcbnew.In1_Cu, "In1", GND), (pcbnew.In2_Cu, "In2", "+5V"))
    for k, (layer, lname, pnet) in enumerate(pours):
        z = pcbnew.ZONE(board)
        z.SetLayer(layer)
        z.SetUuid(det_uuid("zone:%s:%s" % (pnet, lname)))
        z.SetNet(netitems[pnet])
        z.SetMinThickness(mm(0.2))
        z.SetPadConnection(pcbnew.ZONE_CONNECTION_THERMAL)
        z.SetThermalReliefGap(mm(0.3))
        z.SetThermalReliefSpokeWidth(mm(0.3))
        z.SetAssignedPriority(len(pours) - k)
        ol = z.Outline()
        ol.NewOutline()
        for x, y in poly:
            ol.Append(mm(x), mm(y))
        board.Add(z)

    # ---- rule areas: antenna strip (no copper on either layer), hooks (top) and posts (bottom)
    ap = [K(ax0, ay0), K(ax1, ay0), K(ax1, ay1), K(ax0, ay1)]
    add_rule_area(board, "antenna_strip", (pcbnew.F_Cu, pcbnew.B_Cu) + ((pcbnew.In1_Cu, pcbnew.In2_Cu) if layers == 4 else ()), ap, footprints=False)   # U9 itself sits here
    # keep-out around the slot: copper at least EDGE_CLEARANCE plus 0.2 mm from its edge (the router does not see Edge.Cuts slots)
    if not r58:                                       # r58 has no slot
        sx0, sy0, sx1, sy1 = MO.slot_rect()
        g = pcb_rules.EDGE_CLEARANCE + 0.2
        add_rule_area(board, "slot_keepout", (pcbnew.F_Cu, pcbnew.B_Cu) + ((pcbnew.In1_Cu, pcbnew.In2_Cu) if layers == 4 else ()),
                      [K(sx0 - g, sy0 - g), K(sx1 + g, sy0 - g), K(sx1 + g, sy1 + g), K(sx0 - g, sy1 + g)], footprints=False)
    for az, r0, r1, hw_ in MO.hook_keepouts():
        add_rule_area(board, "hook_%d" % az, (pcbnew.F_Cu,), corner_points(az, r0, r1, hw_),
                      tracks=False, vias=False, pours=False, footprints=True)
    for az, r0, r1, hw_ in MO.post_keepouts():
        add_rule_area(board, "post_%d" % az, (pcbnew.B_Cu,), corner_points(az, r0, r1, hw_),
                      tracks=False, vias=False, pours=False, footprints=True)

    os.makedirs(outdir, exist_ok=True)
    pcb = os.path.join(outdir, name + ".kicad_pcb")
    pcbnew.SaveBoard(pcb, board)
    normalise_uuids(pcb)
    write_project(os.path.join(outdir, name + ".kicad_pro"), name)
    used = sorted({str(fp.GetFPID().GetLibNickname()) for fp in board.GetFootprints()})
    lib_tables.write_text(Path(outdir) / "fp-lib-table", lib_tables.fp_lib_table(used))
    pcb_rules.write_dru(os.path.join(outdir, name + ".kicad_dru"), layers)
    with open(os.path.join(outdir, name + ".placement.json"), "w", encoding="utf-8") as f:
        json.dump(dict(placement_info, sa_iters=sa_iters or SA_ITERS, cx=CX, cy=CY, j1_mouth_r=round(mouth_r, 2), tab_r=None if tab_r is None else round(tab_r, 2), largest_dim_mm=round(MO.check_largest_dim(mouth_r), 2)), f, indent=1, sort_keys=True)
        f.write("\n")
    return pcb


def set_p1_fields(fps, comps):
    """Plan 08 RV-014 readiness B1 (HW-008, HW-016): the sourcing fields MPN, Manufacturer and LCSC of every part
    (sourcing.sourcing_fields of its value, the same table the schematic generator uses) on its footprint, hidden on the
    Fab layer of its side; C4 and C32 are do-not-populate and excluded from the BOM, and they get no solder paste, so the
    bottom paste layer stays empty and the order stays one-sided (HW-008; RV-016 row 17). The paste is removed by the
    footprint-level paste override (ratio -100 %: paste aperture of size zero), not by taking the paste layer off the pads:
    KiCad 10.0.8 reports lib_footprint_mismatch for a changed pad layer set and ignores a paste override, so the strict DRC
    needs no waiver and no derived footprint (plan 08 section S, C4/C32 decision)."""
    for ref, fp in fps.items():
        for k, v in sourcing.sourcing_fields(comps[ref][0], comps[ref][1]).items():
            fp.SetField(k, v)
            fld = fp.GetField(k)
            fld.SetVisible(False)                   # a new field is visible on the silkscreen by default
            fld.SetLayer(pcbnew.B_Fab if fp.IsFlipped() else pcbnew.F_Fab)
    for ref in DNP_REFS_P1:
        if ref in fps:
            fps[ref].SetDNP(True)
            fps[ref].SetExcludedFromBOM(True)
            fps[ref].SetLocalSolderPasteMarginRatio(-1.0)


_NS = uuid.UUID("5b0c2f0e-0000-4000-8000-00000000b051")


def det_uuid(key):
    """Deterministic KIID from a key, so KiCad's uuid-ordered containers are written in a fixed order."""
    return pcbnew.KIID(str(uuid.uuid5(_NS, key)))


def normalise_uuids(path):
    """KiCad gives every item a random uuid; replace them in file order so two builds are identical."""
    with open(path, encoding="utf-8") as f:
        text = f.read()
    ns = _NS
    seen = {}

    def sub(m):
        old = m.group(2)
        if old not in seen:
            seen[old] = str(uuid.uuid5(ns, str(len(seen))))
        return m.group(1) + seen[old] + '"'

    text = re.sub(r'((?:uuid|tstamp) ")([0-9a-fA-F-]{36})"', sub, text)
    with open(path, "w", encoding="utf-8") as f:
        f.write(text)


DRC_ON = ("missing_courtyard", "track_not_centered_on_via", "tuning_profile_track_geometries",
          "footprint_filters_mismatch", "footprint_type_mismatch")


def write_project(path, name):
    """Design rules and net classes (spike values, provisional; numbers from pcb_rules.py). Written by script, never
    by hand. The .kicad_dru of the same stem is written next to it by pcb_rules.write_dru (see build)."""
    R = pcb_rules
    power = sorted(NET_WIDTH)
    widths = R.net_class_widths()
    classes = [
        {"name": "Default", "clearance": R.CLEARANCE, "track_width": widths["Default"], "via_diameter": R.VIA_DIA,
         "via_drill": R.VIA_DRILL, "priority": 2147483647, "pcb_color": "rgba(0, 0, 0, 0.000)",
         "schematic_color": "rgba(0, 0, 0, 0.000)", "wire_width": 6, "bus_width": 12,
         "diff_pair_width": 0.2, "diff_pair_gap": 0.25, "diff_pair_via_gap": 0.25, "line_style": 0,
         "microvia_diameter": 0.3, "microvia_drill": 0.1},
    ]
    for i, n in enumerate(power):
        c = dict(classes[0])
        c.update({"name": R.net_class_name(n), "track_width": widths[R.net_class_name(n)], "priority": i})
        classes.append(c)
    patterns = [{"netclass": R.net_class_name(n), "pattern": n} for n in power]
    pro = {
        "board": {"design_settings": {"rules": {
            "min_clearance": R.CLEARANCE, "min_track_width": R.MIN_TRACK, "min_via_diameter": R.MIN_VIA_DIA,
            "min_through_hole_diameter": R.MIN_THROUGH_HOLE, "min_via_annular_width": R.ANNULAR,
            "min_copper_edge_clearance": R.EDGE_CLEARANCE,
            "min_hole_clearance": R.HOLE_CLEARANCE, "min_hole_to_hole": R.HOLE_TO_HOLE, "min_connection": 0.1,
            "min_silk_clearance": 0.0,
            "min_text_height": 0.8, "min_text_thickness": 0.08, "min_resolved_spokes": 2},
            # checks KiCad ignores by default; the strict gate counts ignored checks, so they are on (2026-11-07)
            "rule_severities": {k: "warning" for k in DRC_ON}}},
        "meta": {"filename": name + ".kicad_pro", "version": 3},
        "erc": {"rule_severities": {k: "warning" for k in lib_tables.ERC_ON}},
        "net_settings": {"classes": classes, "meta": {"version": 3}, "net_colors": None,
                         "netclass_assignments": None, "netclass_patterns": patterns},
    }
    with open(path, "w", encoding="utf-8") as f:
        json.dump(pro, f, indent=2, sort_keys=True)
        f.write("\n")


if __name__ == "__main__":
    if len(sys.argv) < 3:
        sys.exit(__doc__)
    out = build(sys.argv[1], sys.argv[2], *(sys.argv[3:4] or ["busy_light_spike"]), layers=int(sys.argv[4]) if len(sys.argv) > 4 else 2)
    print("wrote", out)
