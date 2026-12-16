# SPDX-License-Identifier: Apache-2.0
"""Schematic quality rules SQ-01 to SQ-10 (plan 12, S2) and SQ-19 (plan 22 S1).

Numbers: `thresholds.py`. Rule text: `docs/standards/hw-quality-rules.md`.
"""

from __future__ import annotations

import math
import re
from collections.abc import Callable
from dataclasses import dataclass

from hwq.findings import Finding, RuleNotRunError
from hwq.policy import Policy
from hwq.sch import Box, Field, Nets, Schematic, Symbol
from hwq.thresholds import Thresholds

PROTECTION_RE = re.compile(r"TVS|ESD|USBLC|ZENER", re.IGNORECASE)
ESD_RE = re.compile(r"TVS|ESD|USBLC", re.IGNORECASE)
PLACEHOLDER_RE = re.compile(r"tbd|todo|xxx|\?\?\?", re.IGNORECASE)
ID_RE = re.compile(r"\b(?:HW|SYS|ADR|RISK|DEV|NEED|SW|ARCH)-\d{3,4}\b")
VISIBLE_CLASSES = {"protection", "pull", "series", "dnp"}
TWO_PINS = 2
THREE_PINS = 3
SAMPLE_STEP_MM = 0.1
PIN_TOUCH_MM = 0.02
QUARTER_TURN = 90.0
HALF_TURN = 180.0
FULL_TURN = 360.0


def _parts(sch: Schematic) -> list[Symbol]:
    return [s for s in sch.symbols if not s.is_power]


def _is_resistor(s: Symbol) -> bool:
    return len(s.pins) == TWO_PINS and s.lib_id.split(":")[-1].startswith("R")


def _rail_names(policy: Policy) -> set[str]:
    return set(policy.rails) | set(policy.ground_nets)


def _net_label(nets: Nets, net: int | None) -> str:
    if net is None:
        return "?"
    name = nets.name_of(net)
    if name:
        return name
    ms = nets.members(net)
    first = min((m.ref, m.pin) for m in ms) if ms else ("?", "?")
    return "{}.{}".format(*first)


def classify(s: Symbol, nets: Nets, policy: Policy) -> set[str]:
    """Part classes of SQ-01: protection, pull, series, dnp."""
    classes: set[str] = set()
    if PROTECTION_RE.search(s.lib_id) or PROTECTION_RE.search(s.value):
        classes.add("protection")
    if s.dnp:
        classes.add("dnp")
    if _is_resistor(s):
        rails = _rail_names(policy)
        ends = [nets.net_of(s.ref, p.num) for p in s.pins]
        on_rail = [e is not None and nets.name_of(e) in rails for e in ends]
        classes.add("pull" if sum(on_rail) == 1 else "series" if not any(on_rail) else "rail")
    return classes


def sq01_function(sch: Schematic, nets: Nets, policy: Policy, th: Thresholds) -> list[Finding]:
    out: list[Finding] = []
    for s in _parts(sch):
        f = s.fields.get("Function")
        if f is None or not f.value.strip():
            out.append(Finding("SQ-01", s.ref, "no Function field"))
            continue
        text = f.value.strip()
        problems: list[str] = []
        if not th.function_min_len <= len(text) <= th.function_max_len:
            problems.append(
                f"length {len(text)} is outside {th.function_min_len} to {th.function_max_len}"
            )
        desc = s.fields.get("Description")
        if text in {s.value, s.ref, desc.value if desc else None}:
            problems.append("repeats Value, Description or Reference")
        if PLACEHOLDER_RE.search(text):
            problems.append("placeholder text")
        classes = classify(s, nets, policy)
        if classes & VISIBLE_CLASSES and f.hidden:
            problems.append(
                "Function is hidden on a {} part".format(
                    "/".join(sorted(classes & VISIBLE_CLASSES))
                )
            )
        if "protection" in classes and not ID_RE.search(text):
            problems.append("protection part cites no requirement, ADR, risk or deviation ID")
        out.extend(Finding("SQ-01", s.ref, p) for p in problems)
    return out


def sq02_power_labels(sch: Schematic, nets: Nets, policy: Policy, th: Thresholds) -> list[Finding]:
    del nets, th
    out = []
    for s in sch.symbols:
        if s.is_power and not s.is_flag and s.value not in policy.ground_nets:
            value = s.fields.get("Value")
            if value is None or value.hidden:
                out.append(Finding("SQ-02", s.ref, f"name {s.value} is hidden"))
    return out


def sq03_power_flags(sch: Schematic, nets: Nets, policy: Policy, th: Thresholds) -> list[Finding]:
    del th
    out: list[Finding] = []
    by_ref = {s.ref: s for s in sch.symbols}
    for src in policy.rail_sources:
        sym = by_ref.get(src.ref)
        pin = next((p for p in sym.pins if p.num == src.pin), None) if sym else None
        if pin is None:
            out.append(
                Finding("SQ-03", f"{src.ref}.{src.pin}", f"source pin of {src.net} not found")
            )
        elif pin.etype != "power_out":
            out.append(
                Finding(
                    "SQ-03",
                    f"{src.ref}.{src.pin}",
                    f"source of {src.net} is typed {pin.etype}, not power_out; "
                    "a PWR_FLAG hides this",
                )
            )
    flags: dict[int, list[Symbol]] = {}
    for s in sch.symbols:
        if s.is_flag and s.pins:
            nid = nets.net_at(s.pins[0].x, s.pins[0].y)
            if nid is not None:
                flags.setdefault(nid, []).append(s)
    for nid, fl in sorted(flags.items()):
        name = _net_label(nets, nid)
        if len(fl) > 1:
            out.append(Finding("SQ-03", name, f"{len(fl)} PWR_FLAG symbols on one net"))
        if any(m.etype == "power_out" for m in nets.members(nid)):
            out.append(Finding("SQ-03", name, "PWR_FLAG on a net that already has a power_out pin"))
    return out


def sq04_net_names(sch: Schematic, nets: Nets, policy: Policy, th: Thresholds) -> list[Finding]:
    del sch, policy, th
    out = []
    for nid in nets.nets():
        ms = nets.members(nid)
        if len(ms) >= THREE_PINS and nets.name_of(nid) is None:
            first = min((m.ref, m.pin) for m in ms)
            out.append(Finding("SQ-04", "{}.{}".format(*first), f"unnamed net with {len(ms)} pins"))
    return out


def sq05_blocks(sch: Schematic, nets: Nets, policy: Policy, th: Thresholds) -> list[Finding]:
    del nets, policy
    out: list[Finding] = []
    counts = [0] * len(sch.frames)
    for s in _parts(sch):
        inside = [i for i, fr in enumerate(sch.frames) if fr.contains(s.x, s.y)]
        for i in inside:
            counts[i] += 1
        if not inside:
            out.append(Finding("SQ-05", s.ref, "part is outside every block frame"))
        elif len(inside) > 1:
            out.append(Finding("SQ-05", s.ref, f"part is inside {len(inside)} frames"))
    for i, fr in enumerate(sch.frames):
        where = f"frame@{fr.x0:g},{fr.y0:g}"
        if counts[i] > th.max_parts_per_block:
            out.append(
                Finding("SQ-05", where, f"{counts[i]} parts, at most {th.max_parts_per_block}")
            )
        inside_notes = [n for n in sch.notes if fr.contains(n.x, n.y)]
        if not any(
            n.y <= fr.y0 + th.title_band_mm and not n.text.startswith("Function:")
            for n in inside_notes
        ):
            out.append(Finding("SQ-05", where, "no title text in the top band"))
        if not any(n.text.startswith("Function:") for n in inside_notes):
            out.append(Finding("SQ-05", where, "no note that starts with 'Function:'"))
    return out


@dataclass(frozen=True)
class TextAt:
    """Where and how a text is drawn: anchor, font size, justification and angle (degrees)."""

    x: float
    y: float
    size: float
    justify: str = "left"
    angle: float = 0.0


def text_box(text: str, at: TextAt, factor: float) -> Box:
    """Estimated box of a text.

    Along-text length is `factor * size * longest line`; thickness is `size * lines`.

    Horizontal text honours `left` and `right` justification and is centred otherwise. Vertical
    text (90 or 270 degrees) is centred on its anchor along its axis: the justification of
    rotated text is not modelled.
    """
    x, y = at.x, at.y
    lines = text.split("\n")
    length = factor * at.size * max(len(line) for line in lines)
    thick = at.size * len(lines)
    if round(at.angle) % int(HALF_TURN) == int(QUARTER_TURN):
        return Box(x - thick / 2, y - length / 2, x + thick / 2, y + length / 2)
    if "right" in at.justify:
        return Box(x - length, y - thick / 2, x, y + thick / 2)
    if "left" in at.justify:
        return Box(x, y - thick / 2, x + length, y + thick / 2)
    return Box(x - length / 2, y - thick / 2, x + length / 2, y + thick / 2)


def _visible_texts(sch: Schematic, th: Thresholds) -> list[tuple[str, Box, float]]:
    texts: list[tuple[str, Box, float]] = []
    for s in sch.symbols:
        for f in s.fields.values():
            if f.hidden or not f.value:
                continue
            texts.append((f"{s.ref}.{f.name}", _field_box(f, th, s.rot), f.size))
    for lab in sch.labels:
        just = "right" if round(lab.rot) % 360 == int(HALF_TURN) else "left"
        texts.append(
            (
                f"label {lab.text}",
                text_box(
                    lab.text, TextAt(lab.x, lab.y, lab.size, just, lab.rot), th.char_width_factor
                ),
                lab.size,
            )
        )
    for n in sch.notes:
        texts.append(
            (
                f"note@{n.x:g},{n.y:g}",
                text_box(n.text, TextAt(n.x, n.y, n.size, "left", n.rot), th.char_width_factor),
                n.size,
            )
        )
    return texts


def _field_box(f: Field, th: Thresholds, symbol_rot: float = 0.0) -> Box:
    """Box of a field text. KiCad stores the field angle relative to the symbol, so a part
    turned by 90 degrees whose fields carry 270 draws its text horizontally."""
    at = TextAt(f.x, f.y, f.size, f.justify, (f.angle + symbol_rot) % FULL_TURN)
    return text_box(f.value, at, th.char_width_factor)


def _wire_hits_body(sch: Schematic, th: Thresholds) -> list[Finding]:
    out: list[Finding] = []
    for s in _parts(sch):
        if s.body is None:
            continue
        pins = [(p.x, p.y) for p in s.pins]
        for w in sch.wires:
            ends_on_pin = any(
                math.hypot(w.ax - px, w.ay - py) < PIN_TOUCH_MM
                or math.hypot(w.bx - px, w.by - py) < PIN_TOUCH_MM
                for px, py in pins
            )
            if ends_on_pin:
                continue
            length = math.hypot(w.bx - w.ax, w.by - w.ay)
            steps = max(1, int(length / SAMPLE_STEP_MM))
            if any(
                s.body.contains(
                    w.ax + (w.bx - w.ax) * i / steps,
                    w.ay + (w.by - w.ay) * i / steps,
                    th.wire_body_shrink_mm,
                )
                for i in range(steps + 1)
            ):
                out.append(
                    Finding(
                        "SQ-06",
                        f"{s.ref}@wire {w.ax:g},{w.ay:g}",
                        f"wire crosses the body of {s.ref}",
                    )
                )
    return out


def _block_texts(sch: Schematic, th: Thresholds) -> list[tuple[str, Box]]:
    """Fields and notes: texts that stand free of a wire.

    A net label belongs to its wire and is left out."""
    out: list[tuple[str, Box]] = []
    for s in sch.symbols:
        if s.is_power or s.is_flag:
            continue
        for f in s.fields.values():
            if not f.hidden and f.value:
                out.append((f"{s.ref}.{f.name}", _field_box(f, th, s.rot)))
    for n in sch.notes:
        at = TextAt(n.x, n.y, n.size, "left", n.rot)
        out.append((f"note@{n.x:g},{n.y:g}", text_box(n.text, at, th.char_width_factor)))
    return out


def _segment_hits_box(seg: tuple[float, float, float, float], box: Box, shrink: float) -> bool:
    """True when the segment (ax, ay, bx, by) passes through the box shrunk by `shrink`.

    The segment is sampled along its length."""
    ax, ay, bx, by = seg
    length = math.hypot(bx - ax, by - ay)
    steps = max(1, int(length / SAMPLE_STEP_MM))
    return any(
        box.contains(ax + (bx - ax) * i / steps, ay + (by - ay) * i / steps, shrink)
        for i in range(steps + 1)
    )


def _text_hits(sch: Schematic, th: Thresholds) -> list[Finding]:
    """A free text that crosses a wire or runs into a symbol body is hard to read.

    The body may be another symbol's or the text's own."""
    out: list[Finding] = []
    parts = [p for p in _parts(sch) if p.body is not None]
    for name, box in _block_texts(sch, th):
        for w in sch.wires:
            if _segment_hits_box((w.ax, w.ay, w.bx, w.by), box, th.text_overlap_shrink_mm):
                where = f"{name}@wire {w.ax:g},{w.ay:g}"
                out.append(Finding("SQ-06", where, f"text of {name} crosses a wire"))
        for part in parts:
            own = name.startswith(f"{part.ref}.")
            shrink = th.text_overlap_shrink_mm
            if part.body is not None and not own and part.body.overlaps(box, shrink):
                what = f"text of {name} runs into the body of {part.ref}"
                out.append(Finding("SQ-06", f"{name}|{part.ref}", what))
    return out


def sq06_legibility(sch: Schematic, nets: Nets, policy: Policy, th: Thresholds) -> list[Finding]:
    del nets, policy
    out: list[Finding] = []
    texts = _visible_texts(sch, th)
    for name, _box, size in texts:
        if size < th.min_font_mm - 1e-9:
            out.append(
                Finding("SQ-06", name, f"text height {size:g} mm is below {th.min_font_mm:g} mm")
            )
    for i in range(len(texts)):
        for j in range(i + 1, len(texts)):
            if texts[i][1].overlaps(texts[j][1], th.text_overlap_shrink_mm):
                out.append(Finding("SQ-06", f"{texts[i][0]}|{texts[j][0]}", "texts overlap"))
    parts = [s for s in _parts(sch) if s.body is not None]
    for i in range(len(parts)):
        for j in range(i + 1, len(parts)):
            a, b = parts[i].body, parts[j].body
            if a is not None and b is not None and a.overlaps(b, th.body_overlap_shrink_mm):
                out.append(
                    Finding(
                        "SQ-06",
                        "{}|{}".format(*tuple(sorted((parts[i].ref, parts[j].ref)))),
                        "symbol bodies overlap",
                    )
                )
    out.extend(_wire_hits_body(sch, th))
    out.extend(_text_hits(sch, th))
    return out


def sq07_parallel_pulls(
    sch: Schematic, nets: Nets, policy: Policy, th: Thresholds
) -> list[Finding]:
    del th
    rails = _rail_names(policy)
    groups: dict[tuple[int, str], list[str]] = {}
    for s in _parts(sch):
        if not _is_resistor(s):
            continue
        ends = [nets.net_of(s.ref, p.num) for p in s.pins]
        names = [nets.name_of(e) if e is not None else None for e in ends]
        rail_idx = [i for i, n in enumerate(names) if n in rails]
        if len(rail_idx) != 1:
            continue
        sig = ends[1 - rail_idx[0]]
        if sig is not None:
            groups.setdefault((sig, str(names[rail_idx[0]])), []).append(s.ref)
    out = []
    for (sig, rail), refs in sorted(groups.items()):
        if len(refs) > 1:
            out.append(
                Finding(
                    "SQ-07",
                    f"{_net_label(nets, sig)}/{rail}",
                    f"{len(refs)} resistors to {rail}: {', '.join(sorted(refs))}",
                )
            )
    return out


def _esd_parts(sch: Schematic) -> list[Symbol]:
    return [s for s in _parts(sch) if ESD_RE.search(s.lib_id) or ESD_RE.search(s.value)]


def sq08_esd_consolidation(
    sch: Schematic, nets: Nets, policy: Policy, th: Thresholds
) -> list[Finding]:
    del th
    rails = _rail_names(policy)
    per_conn: dict[str, list[str]] = {}
    for s in _esd_parts(sch):
        if len(s.pins) != TWO_PINS:
            continue
        for p in s.pins:
            nid = nets.net_of(s.ref, p.num)
            if nid is None or nets.name_of(nid) in rails:
                continue
            for m in nets.members(nid):
                if m.ref in policy.connectors:
                    per_conn.setdefault(m.ref, []).append(f"{s.ref} on {_net_label(nets, nid)}")
    out = []
    for conn, items in sorted(per_conn.items()):
        if len(set(items)) > 1:
            out.append(
                Finding(
                    "SQ-08",
                    conn,
                    f"{len(set(items))} single-channel TVS on signal lines: "
                    + ", ".join(sorted(set(items))),
                )
            )
    return out


def sq09_protection_exposure(
    sch: Schematic, nets: Nets, policy: Policy, th: Thresholds
) -> list[Finding]:
    del th
    out: list[Finding] = []
    for s in _esd_parts(sch):
        if s.ref not in policy.protection_refs:
            out.append(
                Finding("SQ-09", s.ref, "ESD part is not in the policy list protection_refs")
            )
        exposed = False
        for p in s.pins:
            nid = nets.net_of(s.ref, p.num)
            if nid is None or nets.name_of(nid) in policy.ground_nets:
                continue
            if (
                any(m.ref in policy.connectors for m in nets.members(nid))
                or nets.name_of(nid) in policy.exposed_nets
            ):
                exposed = True
        if not exposed:
            names = sorted(
                {_net_label(nets, nets.net_of(s.ref, p.num)) for p in s.pins}
                - set(policy.ground_nets)
            )
            out.append(
                Finding(
                    "SQ-09",
                    s.ref,
                    f"no net of the part ({', '.join(names)}) reaches a listed connector "
                    "or is listed as exposed",
                )
            )
    return out


def sq10_pin_policy(sch: Schematic, nets: Nets, policy: Policy, th: Thresholds) -> list[Finding]:
    del th
    mcu = next((s for s in sch.symbols if s.ref == policy.mcu.ref), None)
    if mcu is None:
        raise RuleNotRunError(f"MCU {policy.mcu.ref} is not in the schematic")
    rails = _rail_names(policy)
    by_ref = {s.ref: s for s in sch.symbols}

    def allowed(ref: str, own_net: int, strap: bool) -> bool:
        if ref.startswith("TP") or ref in policy.connectors or (strap and ref.startswith("SW")):
            return True
        sym = by_ref.get(ref)
        if sym is not None and _is_resistor(sym):
            others = {nets.net_of(ref, p.num) for p in sym.pins} - {own_net}
            return len(others) == 1 and all(
                o is not None and nets.name_of(o) in rails for o in others
            )
        return False

    def beyond(ref: str, own_net: int) -> str:
        sym = by_ref.get(ref)
        if sym is not None and _is_resistor(sym):
            others = {nets.net_of(ref, p.num) for p in sym.pins} - {own_net}
            return "{}, which leads to {}".format(
                ref,
                ", ".join(sorted(_net_label(nets, o) for o in others)),
            )
        return ref

    unused = [
        f"{tok} (reserved: {policy.mcu.reserved_pins[tok]})"
        if tok in policy.mcu.reserved_pins
        else tok
        for tok in sorted(_unconnected_gpio(mcu, nets))
    ]
    out: list[Finding] = []
    for kind, wanted in (("debug", policy.mcu.debug_pins), ("strap", policy.mcu.strap_pins)):
        for p in mcu.pins:
            token = p.name.split()[0] if p.name.split() else ""
            nid = nets.net_of(mcu.ref, p.num)
            if token not in wanted or nid is None:
                continue
            for m in nets.members(nid):
                if m.ref != mcu.ref and not allowed(m.ref, nid, kind == "strap"):
                    out.append(
                        Finding(
                            "SQ-10",
                            f"{mcu.ref}.{token}",
                            "{} pin {} connects to {}; unconnected GPIO pins: {}".format(
                                kind, token, beyond(m.ref, nid), ", ".join(unused) or "none"
                            ),
                        )
                    )
    wrong = {f.where for f in out}
    out.extend(_debug_not_brought_out(mcu, nets, policy, wrong))
    return out


def _debug_not_brought_out(
    mcu: Symbol, nets: Nets, policy: Policy, skip: set[str]
) -> list[Finding]:
    """Debug pins that reach no test point and no connector (RV-037)."""
    out = []
    for p in mcu.pins:
        token = p.name.split()[0] if p.name.split() else ""
        where = f"{mcu.ref}.{token}"
        if token not in policy.mcu.debug_pins or where in skip:
            continue
        nid = nets.net_of(mcu.ref, p.num)
        members = [] if nid is None else nets.members(nid)
        if not any(m.ref.startswith("TP") or m.ref in policy.connectors for m in members):
            out.append(
                Finding("SQ-10", where, f"debug pin {token} reaches no test point or connector")
            )
    return out


def _unconnected_gpio(mcu: Symbol, nets: Nets) -> list[str]:
    tokens = []
    for p in mcu.pins:
        token = p.name.split()[0] if p.name.split() else ""
        nid = nets.net_of(mcu.ref, p.num)
        if token.startswith("GPIO") and (nid is None or len(nets.members(nid)) == 1):
            tokens.append(token)
    return tokens


def sq20_orientation(sch: Schematic, nets: Nets, policy: Policy, th: Thresholds) -> list[Finding]:
    """Ground symbols point down, supply symbols up, and labels are horizontal."""
    del nets, policy, th
    out = [
        Finding("SQ-20", s.ref, f"{s.value} symbol is turned {s.rot:g} degrees")
        for s in sch.symbols
        if s.is_power and not s.is_flag and s.rot % 360 != 0
    ]
    out.extend(
        Finding("SQ-20", lab.text, "label is vertical") for lab in sch.labels if lab.rot % 180 != 0
    )
    return out


SOURCING_FIELDS = ("MPN", "Manufacturer")


def sq19_sourcing(sch: Schematic, nets: Nets, policy: Policy, th: Thresholds) -> list[Finding]:
    """Every symbol that goes to the BOM has non-empty MPN and Manufacturer fields."""
    out = []
    for s in sch.symbols:
        if s.is_power or s.is_flag or not s.in_bom or s.ref.startswith("#"):
            continue
        for name in SOURCING_FIELDS:
            f = s.fields.get(name)
            if f is None or not f.value.strip():
                out.append(Finding("SQ-19", s.ref, f"no {name}"))
    return out


RULES: dict[str, Callable[[Schematic, Nets, Policy, Thresholds], list[Finding]]] = {
    "SQ-01": sq01_function,
    "SQ-02": sq02_power_labels,
    "SQ-03": sq03_power_flags,
    "SQ-04": sq04_net_names,
    "SQ-05": sq05_blocks,
    "SQ-06": sq06_legibility,
    "SQ-07": sq07_parallel_pulls,
    "SQ-08": sq08_esd_consolidation,
    "SQ-09": sq09_protection_exposure,
    "SQ-10": sq10_pin_policy,
    "SQ-19": sq19_sourcing,
    "SQ-20": sq20_orientation,
}
