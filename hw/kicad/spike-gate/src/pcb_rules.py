# SPDX-License-Identifier: Apache-2.0
"""Spike: PCB design-rule numbers that need no KiCad module (testable with any Python).

One source for the rule values of the spike (plan 06 G2): pcb_full (board settings, project file), pcb_stitch and the
.kicad_dru written by write_dru read them from here. Values are millimetres. They are not looser than FLOOR."""


def ipc2221_width_mm(current_a, rise_k=10.0, oz=1.0, internal=False):
    """Minimum trace width in mm from IPC-2221 (the curve fit, not a measurement): I = k * dT^0.44 * A^0.725,
    A in square mil, k = 0.048 for an external layer (0.024 internal). 1 oz copper is 1.378 mil thick."""
    k = 0.024 if internal else 0.048
    area_mil2 = (current_a / (k * rise_k ** 0.44)) ** (1.0 / 0.725)
    width_mil = area_mil2 / (1.378 * oz)
    return width_mil * 0.0254


# Highest current the TPS2553 limit may pass in the top step: 1577 mA (HW-010 / analysis-ilim-steps, E192 0.1 % set).
I_TOP_STEP_MAX_A = 1.577
# Net widths in mm used by the spike. IPC-2221 external layer, 1 oz, 10 K rise: 1.5 A -> 0.53 mm, 1.577 A -> 0.56 mm,
# 2.0 A -> 0.78 mm. The spike uses 0.6 mm (>= 0.56 mm for the highest allowed current limit); the earlier run used
# 0.8 mm (2.0 A) and left the VBUS_IC net unrouted.
NET_WIDTH = {"VBUS": 0.6, "VBUS_IC": 0.6, "+5V": 0.6, "+3V3": 0.3}   # VBUS: connector side of R22 (HW-017)      # +3V3: 0.3 mm = 1.0 A by IPC-2221 (the TLV757P rating); the ESP32-C3 needs about 0.35 A


# ---- rule values (moved here from pcb_full.py and pcb_stitch.py; the numbers are unchanged)
CLEARANCE = 0.15            # default net class clearance (the J1 pad gap is 0.15 mm)
TRACK = 0.15                # default signal width (0.2 made the router squeeze wires to 0.10 and 0.12 mm at tight pads)
MIN_TRACK = 0.15            # smallest track (the CC lines at the 0.4 mm pitch pads of U1)
VIA_DIA, VIA_DRILL = 0.6, 0.3
MIN_VIA_DIA = 0.5
MIN_THROUGH_HOLE = 0.3
ANNULAR = 0.1               # minimum via annular ring
HOLE_CLEARANCE = 0.25
HOLE_TO_HOLE = 0.4
EDGE_CLEARANCE = 0.3        # copper to board edge
NET_TRACK = {"/CC1": 0.15, "/CC2": 0.15}   # nets at the 0.4 mm pitch pads of U1 use the minimum width

import os as _os

PROFILE_NAMES = ("r58", "r58r8")     # keys of mech_outline.PROFILES (a test keeps the two equal; this module does not import it)
# EXPERIMENT (2026-11-08, not a decision; ADR draft pending the owner): SPIKE_PROFILE=fine uses 0.1 mm track and clearance and
# 0.5/0.2 mm vias. Basis: JLCPCB capability page, multilayer column, read 2026-11-08 (https://jlcpcb.com/capabilities/pcb-capabilities):
# track and space 0.09 mm (1 oz), via hole 0.15 mm and via diameter 0.25 mm minimum, annular ring recommended 0.20 and
# absolute minimum 0.15 mm (the ring here is (0.5 - 0.2) / 2 = 0.15, the absolute minimum), via hole to hole 0.2 mm, pad hole to
# pad hole 0.45 mm, pad to track 0.1 mm, SMD pad to pad 0.15 mm, copper to routed edge 0.2 mm. Hole clearance, hole to hole and
# edge keep their stricter spike values. 0.1 mm track is 11 % above the fab minimum, a thin margin. No other fabricator was checked.
# Below the FLOOR values on purpose; test_pcb_rules checks the default profile only.
FINE = _os.environ.get("SPIKE_PROFILE", "") == "fine"
if FINE:
    CLEARANCE = TRACK = MIN_TRACK = 0.1
    VIA_DIA, VIA_DRILL, MIN_VIA_DIA, MIN_THROUGH_HOLE, ANNULAR = 0.5, 0.2, 0.5, 0.2, 0.15
    NET_TRACK = {"/CC1": 0.1, "/CC2": 0.1}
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

# The values found in write_project and the stitcher at the start of G2 (the then current .kicad_pro). A value looser
# than its floor is a defect (test_pcb_rules). Guardrails section 3 (hole-to-hole 0.5, annular 0.25) is the stricter target.
FLOOR = {"clearance": 0.15, "track": 0.15, "via_diameter": 0.5, "through_hole": 0.3, "annular": 0.1,
         "hole_clearance": 0.25, "hole_to_hole": 0.4, "edge": 0.3}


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
    ("spike_via", "via_diameter", "MIN_VIA_DIA"),
    ("spike_annular", "annular_width", "ANNULAR"),
    ("spike_hole_to_hole", "hole_to_hole", "HOLE_TO_HOLE"),
    ("spike_edge", "edge_clearance", "EDGE_CLEARANCE"),
)


# Footprints whose silkscreen findings the DRC ignores (DEV-006, proposed; owner decides).
SILK_WAIVER_REFS = ("U9", "U2", "U4", "TVS2", "J1")     # r58; silk_waiver_refs(profile) drops U4 under r58r8 (plan 13 S4)


def silk_waiver_refs(profile=None):
    """The silk waiver parts of `profile` (None: the active P1_PROFILE): U4 goes with the gate under r58r8."""
    refs = SILK_WAIVER_REFS
    return tuple(r for r in refs if r != "U4") if _active(profile) == "r58r8" else refs


def write_dru(path, layers=4, silk_waiver=None, profile=None):
    """Write the KiCad custom rules file (`(version 1)` syntax): the same minimums as the project file, as named rules,
    so a violation names the rule. Deterministic: same input, same bytes. The silk waiver (DEV-006) is written only when
    `silk_waiver` is true or the environment variable SPIKE_SILK_WAIVER is 1; the owner did not approve it (2026-11-08),
    so the default is off and the silk findings show."""
    import os
    g = globals()
    if silk_waiver is None:
        silk_waiver = os.environ.get("SPIKE_SILK_WAIVER", "0") == "1"
    lines = ["(version 1)", "# written by pcb_rules.write_dru (spike, plan 06 G2); do not edit by hand; layers: %d" % layers]
    for name, constraint, const in _DRU_RULES:
        lines.append('(rule "%s"' % name)
        lines.append("\t(constraint %s (min %gmm)))" % (constraint, g[const]))
    cond = " || ".join("A.memberOfFootprint('%s')" % ref for ref in silk_waiver_refs(profile))
    if not silk_waiver:
        with open(path, "w", encoding="utf-8") as f:
            f.write("\n".join(lines) + "\n")
        return
    lines.append("# silk of the stand-in and crowded footprints (DEV-006, proposed): the outline of U9 crosses parts inside its courtyard,")
    lines.append("# J1 sits at the board edge; fabricators clip silk over pads; the rule ignores only these footprints")
    lines.append('(rule "spike_silk_waiver"\n\t(severity ignore)\n\t(condition "(A.Layer == \'F.Silkscreen\' || A.Layer == \'B.Silkscreen\') && (%s)")\n\t(constraint silk_clearance))' % cond)
    lines.append('(rule "spike_silk_edge_waiver"\n\t(severity ignore)\n\t(condition "A.Layer == \'F.Silkscreen\' && A.memberOfFootprint(\'J1\')")\n\t(constraint edge_clearance))')
    with open(path, "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")

# Placement weights of the simulated-annealing placer (pcb_place.py): the half-perimeter wire length of the named
# nets counts this many times, so the ADR-0016 gate parts and the hold-off capacitors stay together. Without them the
# annealer minimises total wire length only and the layout rules of the tests hold by chance.
NET_WEIGHT = {"VBUS": 3.0, "VBUS_IC": 3.0, "/ILIM_STEP2_EN": 4.0, "/ILIM_STEP3_EN": 4.0, "/SUP_CT": 3.0, "/ILIM": 2.0}
# Pin ties: a bypass capacitor sits at the supply pin of its part. Added to the annealer as two-pin pseudo-nets
# (not on the board): name -> ((ref, pad), (ref, pad), weight). Owner decision 2026-11-05 (a): 0.1 uF on the TMUX1101 VDD pin.
_PIN_TIES_R58 = {"tie:C24-U14": (("C24", "1"), ("U14", "5"), 4.0),
            "tie:C25-U15": (("C25", "1"), ("U15", "5"), 4.0),
            # Current paths (power check, pcb_power_check.py): the 1.5 A VBUS_IC path and the 0.5 A +3V3 path stay short.
            # Soft ties only: the annealer pulls the ends together, no seed is rejected. Added 2026-11-08 after the ring4
            # batch (+3V3 drop 56.6 mV against the 50 mV analyst target).
            "tie:J1A4-U7": (("J1", "A4"), ("U7", "1"), 1.5),
            "tie:J1B9-U7": (("J1", "B9"), ("U7", "1"), 1.5),
            "tie:C2-U7": (("C2", "1"), ("U7", "1"), 1.5),
            "tie:U8-U9": (("U8", "5"), ("U9", "3"), 3.0),
            # Regulator bypass (layout experiment 2026-11-08, ring11): input capacitor C5 at the +5V pin and output capacitor C6
            # at the +3V3 pin of the TLV757P (U8 pins 1 and 5; the datasheet asks for the input capacitor close to the part).
            "tie:C5-U8": (("C5", "1"), ("U8", "1"), 4.0),
            "tie:C6-U8": (("C6", "1"), ("U8", "5"), 4.0),
            # HW-016 (Approved, [10] mm): the spare footprints at the TPS2553 output pin. Without these ties batch p1b3 put C4
            # 24.8 mm from U7 pin 6 (it sat in the regulator block).
            "tie:C4-U7": (("C4", "1"), ("U7", "6"), 4.0),
            "tie:C32-U7": (("C32", "1"), ("U7", "6"), 4.0)}

# P1 panel tabs (plan 08 sections 4.5 and S; scripts/fab_p1.sh TAB_AZIMUTHS, scripts/panel_tabs.py): mechanical azimuths on the
# board edge. The same four serve both boards. r46 (R 23, 16 LEDs): in gaps between two ring LEDs whose capacitors both face away
# from the tab, clear of the J1 tab, the notch, the hooks and the button; 105 deg is the only such gap on the top rail side.
# r58 (R 29.25, split ring): the gaps to the nearest feature on the edge are 4.2 mm (285 deg to the hook at 300 deg of the
# housing generator; 15 deg away), 4.7 mm (105 deg to the notch), 8.5 mm (330 deg to the J1 receptacle) and 15.6 mm (217.5 deg
# to the hook at 180 deg), all at least panel_tabs.EDGE_CLEARANCE_MM (tested in scripts/tests/test_panel_tabs.py). Computed at
# plan time and not yet read on a placed r58 board: the inside LED capacitors at least 4.4 mm from a cut (rule P1_TAB_CAP_MM) and
# the nearest LED pad about 2.3 mm (panel_tabs --min-pad-mm 1.0 checks it on the board). The P1 placer keeps every LED
# capacitor courtyard out of a box around each tab cut (P1_TAB_CAP_MM plus a margin), so the 3 mm MLCC-to-tab rule holds
# (r46 batch p1b3: best 2.42 mm without this).
P1_TAB_AZIMUTHS = (105.0, 217.5, 285.0, 330.0)
P1_TAB_WIDTH = 3.0
P1_TAB_CAP_MM = 3.0
P1_TAB_KEEPOUT_MARGIN = 0.3

# Functional blocks (layout experiment 2026-11-08, ring12): (anchor, member, radius mm). A member sits within the radius of the
# anchor part, so each circuit reads as one group. The weight is PLACE_BLOCKS in pcb_place.py (0 = off). The radii are a first
# guess from the part sizes, not a derived value.
_BLOCKS_R58 = tuple((anchor, m, rad) for anchor, rad, members in (
    ("U8", 6.0, ("C3", "C5", "C6")),                                              # 5 V to 3.3 V regulator (C4 moved: HW-016)
    ("U5", 10.0, ("C1", "R6", "R26", "R27", "C33", "C34")),                                     # supervisor, CT capacitor, HOLD_OK pull-up, SENSE divider (ADR-0024, ADR-0025)
    ("U14", 7.0, ("C24", "DZ14", "R_SU14", "R2", "R18", "R14")),                  # current-limit step 2 switch
    ("U15", 7.0, ("C25", "DZ15", "R_SU15", "R3", "R19", "R15")),                  # current-limit step 3 switch                  # current-limit step 3 switch
    ("U1", 7.0, ("R_SU1", "C26", "DZ1", "R21", "R1", "R24", "R25")),             # USB-C CC detect, CC series resistors (ADR-0024)
    ("U7", 9.0, ("C2", "TVS1", "U6", "R_ILIM1", "R_ILIM2", "R_ILIM3", "R22", "C4", "C32", "R8")),   # VBUS switch, protection, ILIM, HW-016 spares, FAULT_N pull-up (ADR-0024)
    ("U9", 12.0, ("R9", "C7", "R12", "R16", "R17", "TVS2", "R4", "R5", "R11", "R23", "U10")),   # module support parts (R13 removed, ADR-0023; GPIO0 resistor and GATE_OK_RB AND gate, ADR-0024)
) for m in members)


def _check_profile(profile):
    if profile not in PROFILE_NAMES:
        raise ValueError("%r is not a profile: use one of %s" % (profile, ", ".join(PROFILE_NAMES)))
    return profile


def _active(profile):
    """`profile` or, for None, the P1_PROFILE of this run (default r58r8 since plan 11 S6), checked."""
    return _check_profile(_os.environ.get("P1_PROFILE", "r58r8") if profile is None else profile)


# Plan 11 S2 = plan 13 S4, profile r58r8: the two switch bypass ties go with the gate; new bypass ties at the module (C55, pad 3 of
# U9), U2 (C56, pin 5) and U10 (C59, pin 5), weight 4.0 as the other bypass ties (plan 11 C2, C3).
_PIN_TIES_R58R8 = {k: v for k, v in _PIN_TIES_R58.items() if k not in ("tie:C24-U14", "tie:C25-U15")}
_PIN_TIES_R58R8.update({"tie:C55-U9": (("C55", "1"), ("U9", "3"), 4.0), "tie:C56-U2": (("C56", "1"), ("U2", "5"), 4.0),
                        "tie:C59-U10": (("C59", "1"), ("U10", "5"), 4.0)})
_GATE_BLOCK_ANCHORS = ("U14", "U15")
_GATE_BLOCK_MEMBERS = ("R_ILIM2", "R_ILIM3", "R4", "R5")
_BLOCKS_R58R8 = tuple((a, m, r) for a, m, r in _BLOCKS_R58 if a not in _GATE_BLOCK_ANCHORS and m not in _GATE_BLOCK_MEMBERS) + (
    ("U1", "R28", 7.0),)       # R28 joins the U1 block (plan 11 C1)


def pin_ties(profile=None):
    """Pin ties of `profile` (None: the active P1_PROFILE), a copy."""
    return dict(_PIN_TIES_R58R8 if _active(profile) == "r58r8" else _PIN_TIES_R58)


def blocks(profile=None):
    """Functional blocks of `profile` (None: the active P1_PROFILE)."""
    return _BLOCKS_R58R8 if _active(profile) == "r58r8" else _BLOCKS_R58


# Pads that the stitcher gives N distinct vias, also when they are connected already (plan 11 S3, C7: U7 pad 6 is the +5V output
# of the load switch; the stored r58 board keeps its single via).
MULTI_VIA_R58R8 = {("U7", "6"): 2}


def multi_via(profile=None):
    """{(ref, pad): number of distinct vias} of `profile` (None: the active P1_PROFILE); empty under r58."""
    return dict(MULTI_VIA_R58R8) if _active(profile) == "r58r8" else {}


# Twins: the parts of the two identical switch circuits. They take the same rotation and side, so the circuits look alike.
# There are none under r58r8 (the switches are gone).
TWINS = (("U14", "U15"), ("C24", "C25"), ("DZ14", "DZ15"), ("R_SU14", "R_SU15"), ("R2", "R3"), ("R18", "R19"))


def twins(profile=None):
    """Twin pairs of `profile` (None: the active P1_PROFILE)."""
    return () if _active(profile) == "r58r8" else TWINS


# Gate nets (r58 only): the weights and the star net of the ADR-0016 gate. Under r58r8 only the supply, hold-off and ILIM nets stay.
_GATE_NETS = ("/ILIM_STEP2_EN", "/ILIM_STEP3_EN")


def net_weight(profile=None):
    """Placement net weights of `profile` (None: the active P1_PROFILE), a copy."""
    if _active(profile) == "r58r8":
        return {k: v for k, v in NET_WEIGHT.items() if k not in _GATE_NETS}
    return dict(NET_WEIGHT)


def star(profile=None):
    """Star nets of `profile` (None: the active P1_PROFILE): none under r58r8."""
    return {} if _active(profile) == "r58r8" else {"/ILIM_STEP3_EN": ("U15", "4")}


# ---- post-route clean-up helpers (pure functions; used by pcb_dsn.py import and pcb_stitch.py; tested in test_pcb_rules)
import math as _math
import re as _re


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
ROUTE_FIRST = ("VBUS", "VBUS_IC")   # HW-017 (plan 08): the main path crosses R22 from VBUS to VBUS_IC


def is_key_net(name):
    """True for the nets of ROUTE_FIRST (exact names, as in the KiCad board)."""
    return name in ROUTE_FIRST


# VBUS_IC carries the full switch current (up to I_TOP_STEP_MAX_A) only between the connector, the TPS2553 input, its input
# capacitor and the clamp; every other pin of the net (supervisor, ESD part, dividers, supply-pin resistors, enable) draws
# microamps. Stage 1 routes the main path alone at NET_WIDTH; stage 2 routes the branches at BRANCH_WIDTH and joins them to the
# locked main path. Pins: ref -> pins, None means every pin of the ref.
# HW-017 (plan 08, 2026-11-17): the path is split by the 0 ohm link R22; each side has its own main-path pads.
MAIN_PATH_PADS = {"VBUS": {"J1": None, "TVS1": ("1",), "R22": ("1",)},
                  "VBUS_IC": {"R22": ("2",), "U7": ("1",), "C2": ("1",)}}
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


# ---- board profile (plan 08 section S): pcb_full writes it into busy_light_spike.placement.json, every later tool reads it
PLACEMENT_JSON = "busy_light_spike.placement.json"
DEFAULT_PROFILE = "r46"          # a board without the key is a 46 mm board of before S6a (no longer a profile: every tool refuses it); the stored board has the key


def placement_profile(board_path):
    """Profile name ("r46", "r58") of the board at `board_path`, read from the placement.json in the directory of the board
    (the fixed name that pcb_ring, pcb_fix and pcb_stitch read; run_pcb.sh and run_finish.sh copy it next to final.kicad_pcb).
    A missing file or a missing "profile" key reads as DEFAULT_PROFILE; a file that is not a JSON object or a profile that is
    not a non-empty string raises ValueError."""
    import json as _json
    import os as _os2
    path = _os2.path.join(_os2.path.dirname(_os2.path.abspath(board_path)), PLACEMENT_JSON)
    if not _os2.path.exists(path):
        return DEFAULT_PROFILE
    with open(path, encoding="utf-8") as fh:
        doc = _json.load(fh)
    if not isinstance(doc, dict):
        raise ValueError("%s is not a JSON object" % path)
    if "profile" not in doc:
        return DEFAULT_PROFILE
    name = doc["profile"]
    if not isinstance(name, str) or not name:
        raise ValueError("%s: profile must be a non-empty string, got %r" % (path, name))
    return name


def require_profile(board_path, active):
    """Exit (non-zero, message with both names) when the board was built for another profile than `active` (P1_PROFILE of
    the running tool): a tool must not read the geometry of one board with the constants of the other."""
    found = placement_profile(board_path)
    if found != active:
        raise SystemExit("profile mismatch: %s was built for profile %s, this run is P1_PROFILE=%s" % (board_path, found, active))


if __name__ == "__main__":
    import sys as _sys
    if len(_sys.argv) == 3 and _sys.argv[1] == "profile":
        print(placement_profile(_sys.argv[2]))
    else:
        _sys.exit("usage: pcb_rules.py profile <board.kicad_pcb>")
