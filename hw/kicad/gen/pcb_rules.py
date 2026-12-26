# SPDX-License-Identifier: Apache-2.0
"""Spike: PCB design-rule numbers that need no KiCad module (testable with any Python).

One source for the rule values of the spike (plan 06 G2): pcb_full (board settings, project file), pcb_stitch and the
.kicad_dru written by write_dru read them from here. Values are millimetres. They are not looser than FLOOR."""
from part_pins import U7_IN, U7_OUT


def ipc2221_width_mm(current_a, rise_k=10.0, oz=1.0, internal=False):
    """Minimum trace width in mm from IPC-2221 (the curve fit, not a measurement): I = k * dT^0.44 * A^0.725,
    A in square mil, k = 0.048 for an external layer (0.024 internal). 1 oz copper is 1.378 mil thick."""
    k = 0.024 if internal else 0.048
    area_mil2 = (current_a / (k * rise_k ** 0.44)) ** (1.0 / 0.725)
    width_mil = area_mil2 / (1.378 * oz)
    return width_mil * 0.0254


# Highest current that U7 may pass: the maximum of the HW-020 limit bracket (plan 34).
I_TOP_STEP_MAX_A = 1.76
# Net widths in mm used by the spike. IPC-2221 external layer, 1 oz, 10 K rise: 1.5 A -> 0.53 mm, 1.76 A -> 0.655 mm,
# 2.0 A -> 0.78 mm. +5V: the whole current flows only from U7 to its five plane vias (0.65 mm, hand/fixed_tracks.py); the net class 0.6 mm serves U8
# (1 A, pad 0.6 mm wide). The input path uses 0.65 mm; an earlier run used 0.8 mm (2.0 A) and left the VBUS_IC net unrouted.
NET_WIDTH = {"VBUS": 0.65, "VBUS_IC": 0.65, "+5V": 0.6, "+3V3": 0.3}   # VBUS: connector side of R22 (HW-017)      # +3V3: 0.3 mm = 1.0 A by IPC-2221 (the TLV757P rating); the ESP32-C3 needs about 0.35 A


# The widths of the stored board (plan 22 S3 item 6 changed NET_WIDTH; the stored board keeps its 0.6 mm tracks until S5 replaces
# it). pcb_power_check uses these on a board that still has U6 (the stored board, as pcb_layout_check.rules_for does). S5 to-do:
# delete this table and `net_width_for`.
STORED_NET_WIDTH = {"VBUS": 0.6, "VBUS_IC": 0.6}


def net_width_for(net, stored):
    """Current-based width of `net`: that of the stored board when `stored`, else NET_WIDTH."""
    return STORED_NET_WIDTH.get(net, NET_WIDTH[net]) if stored else NET_WIDTH[net]


# ---- rule values (moved here from pcb_full.py and pcb_stitch.py; the numbers are unchanged)
CLEARANCE = 0.15            # default net class clearance (the J1 pad gap is 0.15 mm)
TRACK = 0.2                 # default signal width of the net class (plan 34 L6); MIN_TRACK is the neck at a fine pad
PREF_TRACK = 0.2               # RQ-08 (scripts/hwq/thresholds.py preferred_track_mm): signal tracks of the hand flow; TRACK only as a short neck at a pad
MIN_TRACK = 0.15            # smallest track (the CC lines at the 0.4 mm pitch pads of U1)
VIA_DIA, VIA_DRILL = 0.6, 0.2     # ring 0.20 mm (plan 34 L3)
MIN_VIA_DIA = 0.6           # DQ-02 floor (plan 22 S3 item 2)
MIN_THROUGH_HOLE = 0.2
ANNULAR = 0.15              # minimum via annular ring (DQ-02 floor; the 0.6/0.2 mm via has 0.20 mm, RQ-16 asks for 0.18 mm)
HOLE_CLEARANCE = 0.25
HOLE_TO_HOLE = 0.45         # DQ-02 floor
EDGE_CLEARANCE = 0.3        # copper to board edge
NET_TRACK = {"/CC1": 0.15, "/CC2": 0.15}   # nets at the 0.4 mm pitch pads of U1 use the minimum width

import os as _os
import sys as _sys

# Plan 22 S3 item 2: the experiment profile SPIKE_PROFILE=fine (0.1 mm tracks, 0.5 mm vias, below the DQ-02 floors) is gone.
# As with P1_PROFILE (mech_outline.py, plan 20) an old command line that sets it must not run silently on other rules.
if "SPIKE_PROFILE" in _os.environ:
    print("SPIKE_PROFILE is no longer read (plan 22 S3): there is one rule set; unset it", file=_sys.stderr)
    _sys.exit(2)
# Signals on In1 (the GND plane): off by default since 2026-11-08; SPIKE_IN1_SIGNALS=1 allows them again (experiment).
IN1_SIGNALS = _os.environ.get("SPIKE_IN1_SIGNALS", "0") == "1"

# Stitcher (pcb_stitch.py): margin added to the base clearance, margin to the board edge, width of the stitch track.
STITCH_MARGIN = 0.06
STITCH_EDGE_MARGIN = 0.6
STITCH_W = {"GND": 0.25}    # GND has no current rating in NET_WIDTH; +5V uses NET_WIDTH["+5V"]
STITCH_W_DEFAULT = 0.25
# Nets that the stitcher completes after routing (the router sees no pour); M1 does not count them.
PLANE_NET_ORDER = ("GND", "+5V")        # stitching order
PLANE_NETS = frozenset(PLANE_NET_ORDER)

def plane_net_order(layers):
    """Plane nets the stitcher completes on a board of `layers` copper layers: GND and +5V on four (two inner planes); GND only
    on two (pcb_full makes no +5V pour there; plan 22 S3 item 8)."""
    return PLANE_NET_ORDER if layers >= 4 else ("GND",)


# What the router sees as a pour (`planes` argument of pcb_dsn.py export and run_pcb.sh; plan 06 A-7, A-8).
PLANES_OUTER = ("B", "F", "FB")         # legacy: GND pour on the listed outer layers, inner zones kept
INNER_ROUTER_NETS = frozenset({"GND"})  # `inner`: only the inner GND plane is visible to the router


def router_keeps_zone(planes, layer, net):
    """True when the DSN export keeps the zone on `layer` ("F", "B", "In1", ...) with net `net` for setting `planes`.
    `none`: no zone. `inner`: inner-layer zones of INNER_ROUTER_NETS only (the +5V plane and outer zones are removed from
    the router's view; the stitcher completes what the router leaves). B, F, FB: the listed outer layers and all inner
    zones (the behaviour before A-8). Case-insensitive; any other value raises ValueError."""
    p = planes.upper()
    outer = layer in ("F", "B")
    if p == "NONE":
        return False
    if p == "INNER":
        return (not outer) and net in INNER_ROUTER_NETS
    if p not in PLANES_OUTER:
        raise ValueError("planes must be one of none, inner, B, F, FB: %r" % planes)
    return layer in p if outer else True

# The floors of the quality gate (scripts/hwq/thresholds._floors, DQ-02), as literals: the KiCad container does not import
# scripts/hwq. test_pcb_rules.test_floor_equals_thresholds keeps both equal (key map there). A value looser than its
# floor is a defect (test_pcb_rules).
FLOOR = {"clearance": 0.15, "track": 0.15, "via_diameter": 0.6, "through_hole": 0.2, "annular": 0.15,
         "hole_clearance": 0.25, "hole_to_hole": 0.45, "edge": 0.3}

# Project settings that DQ-02 checks and that are not minimums of the copper rules (plan 22 S3 item 2).
SILK_CLEARANCE = 0.15
TEXT_HEIGHT = 1.0
TEXT_THICKNESS = 0.15

# DRC severity keys that DQ-01 requires (scripts/hwq/rules/drc_severity_keys.txt, same literal list for the same reason as
# FLOOR; test_pcb_rules.test_severity_keys_equal_the_gate_file). pcb_full.write_project states every one as `error`.
DRC_SEVERITY_KEYS = (
    "annular_width",
    "clearance",
    "connection_width",
    "copper_edge_clearance",
    "copper_sliver",
    "courtyards_overlap",
    "creepage",
    "diff_pair_gap_out_of_range",
    "diff_pair_uncoupled_length_too_long",
    "drill_out_of_range",
    "duplicate_footprints",
    "extra_footprint",
    "footprint",
    "footprint_filters_mismatch",
    "footprint_symbol_field_mismatch",
    "footprint_symbol_mismatch",
    "footprint_type_mismatch",
    "hole_clearance",
    "hole_to_hole",
    "holes_co_located",
    "invalid_outline",
    "isolated_copper",
    "item_on_disabled_layer",
    "items_not_allowed",
    "length_out_of_range",
    "lib_footprint_issues",
    "lib_footprint_mismatch",
    "malformed_courtyard",
    "microvia_drill_out_of_range",
    "mirrored_text_on_front_layer",
    "missing_courtyard",
    "missing_footprint",
    "missing_tuning_profile",
    "net_conflict",
    "nonmirrored_text_on_back_layer",
    "npth_inside_courtyard",
    "padstack",
    "pth_inside_courtyard",
    "shorting_items",
    "silk_edge_clearance",
    "silk_over_copper",
    "silk_overlap",
    "skew_out_of_range",
    "solder_mask_bridge",
    "starved_thermal",
    "text_height",
    "text_on_edge_cuts",
    "text_thickness",
    "through_hole_pad_without_hole",
    "too_many_vias",
    "track_angle",
    "track_dangling",
    "track_not_centered_on_via",
    "track_on_post_machined_layer",
    "track_segment_length",
    "track_width",
    "tracks_crossing",
    "tuning_profile_track_geometries",
    "unconnected_items",
    "unresolved_variable",
    "via_dangling",
    "zones_intersect",
)


def minimums():
    """The minimum values as used in the project file and the .kicad_dru, keyed like FLOOR."""
    return {"clearance": CLEARANCE, "track": MIN_TRACK, "via_diameter": MIN_VIA_DIA, "through_hole": MIN_THROUGH_HOLE,
            "annular": ANNULAR, "hole_clearance": HOLE_CLEARANCE, "hole_to_hole": HOLE_TO_HOLE, "edge": EDGE_CLEARANCE}


def stitch_width(net):
    """Width of the stitch track of a plane net: the net's current-based width when it has one, else STITCH_W."""
    if net in NET_WIDTH:
        return NET_WIDTH[net]
    return STITCH_W.get(net, STITCH_W_DEFAULT)


def net_class_name(net):
    return "PWR_" + net.strip("+")


def net_class_widths():
    """Track width per net class of the project file: the default class and one PWR_* class per NET_WIDTH net."""
    out = {"Default": TRACK}
    for n in sorted(NET_WIDTH):
        out[net_class_name(n)] = NET_WIDTH[n]
    return out


_DRU_RULES = (
    ("spike_clearance", "clearance", "CLEARANCE"),
    ("spike_track", "track_width", "MIN_TRACK"),
    ("board_via", "via_diameter", "MIN_VIA_DIA"),
    ("board_annular", "annular_width", "ANNULAR"),
    ("board_hole_to_hole", "hole_to_hole", "HOLE_TO_HOLE"),
    ("spike_edge", "edge_clearance", "EDGE_CLEARANCE"),
)


def write_dru(path, layers=4):
    """Write the KiCad custom rules file (`(version 1)` syntax): the same minimums as the project file, as named rules,
    so a violation names the rule. Deterministic: same input, same bytes. No rule has `severity ignore` (plan 22 S3 item 2;
    DEV-006, the silk waiver, was withdrawn)."""
    g = globals()
    lines = ["(version 1)", "# written by pcb_rules.write_dru (plan 06 G2, plan 22 S3); do not edit by hand; layers: %d" % layers]
    for name, constraint, const in _DRU_RULES:
        lines.append('(rule "%s"' % name)
        lines.append("\t(constraint %s (min %gmm)))" % (constraint, g[const]))
    with open(path, "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")

# Placement weights of the simulated-annealing placer (pcb_place.py): the half-perimeter wire length of the named
# nets counts this many times, so the supply and hold-off parts stay together. Without them the annealer minimises total
# wire length only and the layout rules of the tests hold by chance. The gate nets went with the gate (plan 13 S4).
NET_WEIGHT = {"VBUS": 3.0, "VBUS_IC": 3.0, "/SUP_CT": 3.0, "/ILIM": 2.0}
# Pin ties: a bypass capacitor sits at the supply pin of its part. Added to the annealer as two-pin pseudo-nets
# (not on the board): name -> ((ref, pad), (ref, pad), weight). The order is the placer's input order: keep it.
_PIN_TIES = {
    # Current paths (power check, pcb_power_check.py): the 1.5 A VBUS_IC path and the 0.5 A +3V3 path stay short.
    # Soft ties only: the annealer pulls the ends together, no seed is rejected. Added 2026-11-08 after the ring4
    # batch (+3V3 drop 56.6 mV against the 50 mV analyst target).
    "tie:J1A4-U7": (("J1", "A4"), ("U7", U7_IN), 1.5),
    "tie:J1B9-U7": (("J1", "B9"), ("U7", U7_IN), 1.5),
    "tie:C2-U7": (("C2", "1"), ("U7", U7_IN), 1.5),
    "tie:C61-U7": (("C61", "1"), ("U7", U7_IN), 4.0),
    "tie:U8-U9": (("U8", "5"), ("U9", "3"), 3.0),
    # Regulator bypass (layout experiment 2026-11-08, ring11): input capacitor C5 at the +5V pin and output capacitor C6
    # at the +3V3 pin of the TLV757P (U8 pins 1 and 5; the datasheet asks for the input capacitor close to the part).
    "tie:C5-U8": (("C5", "1"), ("U8", "1"), 4.0),
    "tie:C6-U8": (("C6", "1"), ("U8", "5"), 4.0),
    # HW-016 (Approved, [10] mm): the spare footprints at the output pad of U7. Without these ties batch p1b3 put C4
    # 24.8 mm from that pad (it sat in the regulator block).
    "tie:C4-U7": (("C4", "1"), ("U7", U7_OUT), 4.0),
    "tie:C32-U7": (("C32", "1"), ("U7", U7_OUT), 4.0),
    # Plan 11 S2 = plan 13 S4: bypass tie at the module (C55, pad 3 of U9), weight
    # 4.0 as the other bypass ties (plan 11 C2).
    "tie:C55-U9": (("C55", "1"), ("U9", "3"), 4.0),
}

# Panel tabs (plan 08 sections 4.5 and S; scripts/fab.sh TAB_AZIMUTHS, scripts/panel_tabs.py): mechanical azimuths on the
# board edge. The same four served the 46 mm board (R 23, 16 LEDs): in gaps between two ring LEDs whose capacitors both face away
# from the tab, clear of the J1 tab, the notch, the hooks and the button; 105 deg is the only such gap on the top rail side.
# The board (R 29.25, split ring): the gaps to the nearest feature on the edge are 3.2 mm (285 deg to the hook at 300 deg of the
# housing generator; 15 deg away), 3.7 mm (105 deg to the notch), 7.5 mm (330 deg to the J1 receptacle) and 14.6 mm (217.5 deg
# to the hook at 180 deg), all at least panel_tabs.EDGE_CLEARANCE_MM (tested in scripts/tests/test_panel_tabs.py). Computed at
# plan time and not yet read on a placed board: the inside LED capacitors at least 4.4 mm from a cut (rule TAB_CAP_MM) and
# the nearest LED pad about 2.3 mm (panel_tabs --min-pad-mm 1.0 checks it on the board). The one-sided placer keeps every LED
# capacitor courtyard out of a box around each tab cut (TAB_CAP_MM plus a margin), so the 3 mm MLCC-to-tab rule holds
# (46 mm board, batch p1b3: best 2.42 mm without this).
TAB_AZIMUTHS = (105.0, 217.5, 285.0, 330.0)
TAB_WIDTH = 5.0           # plan 34 L7 (scripts/panel_tabs.MIN_TAB_WIDTH_MM)
TAB_CAP_MM = 3.0
TAB_KEEPOUT_MARGIN = 0.3

# Functional blocks (layout experiment 2026-11-08, ring12): (anchor, member, radius mm). A member sits within the radius of the
# anchor part, so each circuit reads as one group. The weight is PLACE_BLOCKS in pcb_place.py (0 = off). The radii are a first
# guess from the part sizes, not a derived value. The order is the placer's input order: keep it.
_BLOCKS = tuple((anchor, m, rad) for anchor, rad, members in (
    ("U8", 6.0, ("C3", "C5", "C6")),                                              # 5 V to 3.3 V regulator (C4 moved: HW-016)
    ("U5", 10.0, ("C1", "R6", "R26", "R27", "C33", "C34")),                       # supervisor, CT capacitor, HOLD_OK pull-up, SENSE divider (ADR-0024, ADR-0025)
    ("U1", 7.0, ("R_SU1", "C26", "R21", "R1", "R24", "R25")),             # USB-C CC detect, CC series resistors (ADR-0024)
    ("U7", 9.0, ("C2", "C61", "R30", "TVS1", "U16", "R_ILIM1", "R22", "C4", "C32", "R8")),       # VBUS switch, protection, ILIM, HW-016 spares, FAULT_N pull-up (ADR-0024)
    ("U9", 12.0, ("R9", "C7", "R12", "R16", "R17", "TVS2", "R11", "R23", "R28", "R31", "R32")),  # module support parts (with the series resistors of GPIO0, 6 and 10)
) for m in members)


def pin_ties():
    """Pin ties of the board, a copy."""
    return dict(_PIN_TIES)


def blocks():
    """Functional blocks of the board."""
    return _BLOCKS


# Pads that the stitcher gives N distinct vias, also when they are connected already (plan 11 S3, C7: the +5V output
# of the load switch).
MULTI_VIA = {("U7", U7_OUT): 5}      # plan 34 step 1: at least 5 vias with the hole of 0.2 mm


def multi_via():
    """{(ref, pad): number of distinct vias} of the board."""
    return dict(MULTI_VIA)


def twins():
    """Twin pairs of the board: none (the two switch circuits went with the gate, plan 13 S4)."""
    return ()


def net_weight():
    """Placement net weights of the board, a copy."""
    return dict(NET_WEIGHT)


def star():
    """Star nets of the board: none (the ILIM_STEP3_EN star went with the gate)."""
    return {}


# ---- post-route clean-up helpers (pure functions; used by pcb_dsn.py import and pcb_stitch.py; tested in test_pcb_rules)
import math as _math
import re as _re


# ---- 45 degree geometry (plan 22 S3 item 3; RQ-02 and RQ-03 of scripts/hwq)
def octilinear(a, b, bend_first):
    """Points of a path from `a` to `b` that uses only the eight 45 degree directions: one diagonal and one axis-parallel
    segment (one segment when `a` and `b` are on a line of those directions). `bend_first` True: the diagonal is first.
    The corner of the two segments is 135 degrees, never below 90. Returns [a, b] or [a, corner, b]."""
    dx, dy = b[0] - a[0], b[1] - a[1]
    ax, ay = abs(dx), abs(dy)
    if ax < 1e-9 or ay < 1e-9 or abs(ax - ay) < 1e-9:
        return [tuple(a), tuple(b)]
    sx, sy = (1.0 if dx > 0 else -1.0), (1.0 if dy > 0 else -1.0)
    d = min(ax, ay)
    if bend_first:
        corner = (a[0] + sx * d, a[1] + sy * d)
    elif ax > ay:
        corner = (a[0] + sx * (ax - d), a[1])
    else:
        corner = (a[0], a[1] + sy * (ay - d))
    return [tuple(a), corner, tuple(b)]


def _heading(p, q):
    return _math.atan2(q[1] - p[1], q[0] - p[0])


def corners_ok(points, min_deg=90.0):
    """True when no corner of the polyline `points` has an interior angle below `min_deg` (RQ-03)."""
    for i in range(1, len(points) - 1):
        u = (points[i - 1][0] - points[i][0], points[i - 1][1] - points[i][1])
        v = (points[i + 1][0] - points[i][0], points[i + 1][1] - points[i][1])
        nu, nv = _math.hypot(*u), _math.hypot(*v)
        if nu == 0 or nv == 0:
            continue
        c = max(-1.0, min(1.0, (u[0] * v[0] + u[1] * v[1]) / (nu * nv)))
        if _math.degrees(_math.acos(c)) < min_deg - 0.5:
            return False
    return True


def anchor_ends(vertices, start, end):
    """The corner points of a grid path (`vertices`: first and last point plus every direction change, all directions
    multiples of 45 degrees) moved so that the path starts at the exact point `start` and ends at `end`, which are off the
    grid by up to half a grid step. Each run keeps its direction; the first run passes through `start`, the last through
    `end`, and each corner is where two neighbouring run lines meet. Returns the new point list (all segments still on the
    45 degree grid), or None when the ends are too close for that (a run would turn round): the caller then keeps the old
    path. Two points: `octilinear(start, end)`."""
    v = [tuple(p) for p in vertices]
    if len(v) < 2:
        return None
    if len(v) == 2:
        return octilinear(start, end, True)
    runs = []                                   # (point on the line, unit direction)
    for i in range(len(v) - 1):
        n = _math.hypot(v[i + 1][0] - v[i][0], v[i + 1][1] - v[i][1])
        if n == 0:
            return None
        runs.append((v[i], ((v[i + 1][0] - v[i][0]) / n, (v[i + 1][1] - v[i][1]) / n)))
    runs[0] = (tuple(start), runs[0][1])
    runs[-1] = (tuple(end), runs[-1][1])
    out = [tuple(start)]
    for (p, u), (q, w) in zip(runs, runs[1:]):
        det = u[0] * w[1] - u[1] * w[0]
        if abs(det) < 1e-9:
            return None
        t = ((q[0] - p[0]) * w[1] - (q[1] - p[1]) * w[0]) / det
        out.append((p[0] + t * u[0], p[1] + t * u[1]))
    out.append(tuple(end))
    for (p, q), (_, u) in zip(zip(out, out[1:]), runs):          # no run may turn round or vanish
        if (q[0] - p[0]) * u[0] + (q[1] - p[1]) * u[1] < 1e-6:
            return None
    return out


def clamp_track_width(width_mm):
    """The router may write a narrower wire at a tight spot (Freerouting 2.5 wrote 0.10 and 0.12 mm); the board never
    keeps a track below MIN_TRACK."""
    return max(width_mm, MIN_TRACK)


def hole_gap_ok(x, y, vias, drill=VIA_DRILL, gap=HOLE_TO_HOLE):
    """True when a drill of diameter `drill` at (x, y) has at least `gap` between its edge and every via in `vias`
    ((x, y, ...) tuples with the via drill VIA_DRILL), whatever the net (the hole-to-hole rule knows no nets)."""
    return all(_math.hypot(x - v[0], y - v[1]) >= (drill + VIA_DRILL) / 2 + gap for v in vias)


_SEG_BLOCK = _re.compile(r"\(segment\s+(.*?)\(uuid ", _re.S)
_SEG_FIELDS = {"start": r"\(start ([-\d.]+) ([-\d.]+)\)", "end": r"\(end ([-\d.]+) ([-\d.]+)\)", "width": r"\(width ([\d.]+)\)",
               "layer": r'\(layer "([^"]*)"\)', "net": r'\(net "([^"]*)"\)'}


def read_segments(text):
    """(x0, y0, x1, y1, width, layer, net) of every track segment in KiCad board text, whatever the order of the fields and
    whether `(locked yes)` stands among them (KiCad 10 writes it between width and layer). The SWIG track iterator does not
    work with this Python, so the stitcher and pcb_check read the text. Batch p1b5 2026-11-18: a reader with a fixed field
    order skipped the locked LED ring tracks and the pre-route stitch put a GND via on one."""
    out = []
    for m in _SEG_BLOCK.finditer(text):
        f = {k: _re.search(rx, m.group(1)) for k, rx in _SEG_FIELDS.items()}
        if any(v is None for v in f.values()):
            continue
        out.append((float(f["start"].group(1)), float(f["start"].group(2)), float(f["end"].group(1)), float(f["end"].group(2)),
                    float(f["width"].group(1)), f["layer"].group(1), f["net"].group(1)))
    return out


def dangling_via_positions(drc):
    """Positions (mm) of the vias that a KiCad DRC report calls dangling (`via_dangling`)."""
    return [(i["pos"]["x"], i["pos"]["y"]) for v in drc.get("violations", []) if v["type"] == "via_dangling"
            for i in v["items"] if i["description"].startswith("Via")]


def reuse_targets(x, y, vias, net, max_dist):
    """Vias of net `net` within `max_dist` of (x, y), nearest first: a pad can join a via that exists already instead of
    getting a new one. `vias` holds (x, y, size, net) tuples."""
    c = [(_math.hypot(v[0] - x, v[1] - y), v) for v in vias if v[3] == net]
    return [v for d, v in sorted(c, key=lambda t: (t[0], t[1][0], t[1][1])) if d <= max_dist]


# Nets the router lays first, on their own, before the other nets (run_pcb.sh stage 1). Their tracks are locked for stage 2.
# Chosen from the nets that the single-pass run left open: the 1.5 A USB power path VBUS_IC (the only net still open after the
# placement change). Plane nets (GND, +5V) are left to the planes and the stitcher. Default off (KEYFIRST=0): see the report.
ROUTE_FIRST = ("VBUS", "VBUS_IC",       # HW-017 (plan 08): the main path crosses R22 from VBUS to VBUS_IC
               # plan 22 S3 item 5 (RQ-05): the two-pad nets whose routed length was over 1.5 times the pad distance (netlist spellings)
               "/CC1_IC", "/CC2_IC", "Net-(U9-GPIO8_(strap))")

# The USB data pair (plan 22 S3 item 5; policy `diff_pairs`): net names of the KiCad board, the J1 pads that carry each line, and the
# copper layer of the tie between the two J1 pads of a line. The ties cannot both lie on one layer: the pad rows A6, A7 and B7, B6 of the
# GCT USB4085 make A6-B6 and A7-B7 cross (see docs/verification/reports/plan-22-s3.md), so each line ties on its own layer.
USB_PAIR = ("/USB_DP", "/USB_DN")
USB_J1_PADS = {"/USB_DP": ("A6", "B6"), "/USB_DN": ("A7", "B7")}
USB_TIE_LAYER = {"/USB_DP": "F.Cu", "/USB_DN": "B.Cu"}


def is_key_net(name):
    """True for the nets of ROUTE_FIRST (exact names, as in the KiCad board)."""
    return name in ROUTE_FIRST


# VBUS_IC carries the full switch current (up to I_TOP_STEP_MAX_A) only between the connector, the input of U7, its input
# capacitor and the clamp; every other pin of the net (supervisor, ESD part, dividers, supply-pin resistors, enable) draws
# microamps. Stage 1 routes the main path alone at NET_WIDTH; stage 2 routes the branches at BRANCH_WIDTH and joins them to the
# locked main path. Pins: ref -> pins, None means every pin of the ref.
# HW-017 (plan 08, 2026-11-17): the path is split by the 0 ohm link R22; each side has its own main-path pads.
MAIN_PATH_PADS = {"VBUS": {"J1": None, "TVS1": ("1",), "R22": ("1",)},
                  "VBUS_IC": {"R22": ("2",), "U7": (U7_IN,), "C2": ("1",), "C61": ("1",)}}
MAIN_PATH_NETS = tuple(MAIN_PATH_PADS)
BRANCH_WIDTH = 0.2


def is_main_path_pad(net, ref, pin):
    """True when the pad takes part in stage 1 of the split routing: any pad of a net other than MAIN_PATH_NETS, and
    the MAIN_PATH_PADS pads of each main-path net."""
    if net not in MAIN_PATH_PADS:
        return True
    pins = MAIN_PATH_PADS[net].get(ref, ())
    return pins is None or pin in pins



def joins_nothing(x, y, track_ends, pad_boxes, tol=0.01):
    """True when removing a via at (x, y) cannot split a net: no pad is there, and every track end there is on one layer
    (such tracks touch each other at that point without the via; an end on a second layer would need it).
    track_ends: (x, y, layer) points; pad_boxes: (x0, y0, x1, y1)."""
    layers = {lay for ex, ey, lay in track_ends if _math.hypot(ex - x, ey - y) < tol}
    on_pad = any(x0 <= x <= x1 and y0 <= y <= y1 for x0, y0, x1, y1 in pad_boxes)
    return len(layers) <= 1 and not on_pad


# No via-in-pad (plan 08 section 4.3, HW-008, owner answer 9 of 2026-11-17): no via may touch the copper of an SMD pad, of
# any net. The pad box is grown by VIA_IN_PAD_GROW, which covers the default solder-mask expansion of zero. Every via producer
# of the spike (pcb_stitch.py, the grid router of pcb_fix.py and so pcb_ring.py) asks via_hits_smd_pad before it places a via;
# pcb_fabcheck.py counts the vias of a finished board (`via_in_smd_pad`). Freerouting's own vias are not filtered here; the
# count finds them.
VIA_IN_PAD_GROW = 0.05


def via_hits_smd_pad(x, y, via_dia, pads, grow=VIA_IN_PAD_GROW):
    """True when a via disc (centre (x, y), diameter `via_dia`, mm) overlaps an SMD pad box grown by `grow` on every side,
    whatever the net (a same-net pad counts). pads: (x0, y0, x1, y1, is_smd) bounding boxes in mm; a box with is_smd false
    (a pad with a hole, which the hole rules cover) is skipped. A box is the pad's axis-aligned bounding box, so a rotated or
    rounded pad is covered with margin. Touching (distance equal to the radius) is not an overlap."""
    r = via_dia / 2.0
    for x0, y0, x1, y1, smd in pads:
        if not smd:
            continue
        dx = max(x0 - grow - x, 0.0, x - x1 - grow)
        dy = max(y0 - grow - y, 0.0, y - y1 - grow)
        if _math.hypot(dx, dy) < r:
            return True
    return False


# Layer use (2026-11-07/08): In1 is the GND plane and In2 the +5V plane. VBUS_IC and +3V3 stay on the outer layers; every
# other net except GND keeps off In1, so that signal tracks do not cut the ground plane into islands (a ground via on an
# island is not connected; seen on run 5 of 2026-11-08). The router gets a `use_layer` rule per class; the clean-up router
# obeys the same function.
OUTER_ONLY = ("VBUS", "VBUS_IC", "+3V3")
OUTER_LAYERS = ("F.Cu", "B.Cu")
NOT_IN1_LAYERS = ("F.Cu", "In2.Cu", "B.Cu")
GROUND_NET = "GND"


def layers_allowed(net: str, layers):
    """The layers a track of `net` may use: all for GND, the outer ones for OUTER_ONLY, all but In1 for the rest."""
    if net in OUTER_ONLY:
        return [L for L in layers if L in OUTER_LAYERS]
    if net == GROUND_NET:
        return list(layers)
    return list(layers) if IN1_SIGNALS else [L for L in layers if L in NOT_IN1_LAYERS]


# ---- the placement record that pcb_full writes next to the board (pcb_quality reads the board centre from it)
PLACEMENT_JSON = "lumnal.placement.json"
