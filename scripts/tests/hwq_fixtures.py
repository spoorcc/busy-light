# SPDX-License-Identifier: Apache-2.0
"""Synthetic KiCad text for the hwq tests (plan 12).

The builders write minimal `.kicad_sch` and `.kicad_pcb` text. They are the test inputs: every rule
test builds a board or schematic that must pass and one that must fail. Symbols are placed without
rotation, so a pin is at a fixed offset from the symbol origin (library y is up, sheet y is down).
"""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path

from hwq.policy import Policy, load_policy

EFFECTS = "(effects (font (size {size} {size})){hide})"


@dataclass(frozen=True)
class LibDef:
    pins: tuple[tuple[str, float, float, str, str], ...]  # number, x, y, type, name
    box: tuple[float, float, float, float] | None
    power: bool = False


# Library pin offsets (x, y with y up) of the synthetic symbols.
LIBS: dict[str, LibDef] = {
    "Device:R": LibDef(
        (("1", 0, 3.81, "passive", "~"), ("2", 0, -3.81, "passive", "~")),
        (-1.016, -2.54, 1.016, 2.54),
    ),
    "Device:D_TVS": LibDef(
        (("1", -3.81, 0, "passive", "A1"), ("2", 3.81, 0, "passive", "A2")),
        (-2.54, -1.27, 2.54, 1.27),
    ),
    "Device:D_Zener": LibDef(
        (("1", -3.81, 0, "passive", "K"), ("2", 3.81, 0, "passive", "A")),
        (-2.54, -1.27, 2.54, 1.27),
    ),
    "Power_Protection:USBLC6-2P6": LibDef(
        (
            ("1", -7.62, 2.54, "passive", "IO1"),
            ("2", -7.62, 0, "passive", "GND"),
            ("3", -7.62, -2.54, "passive", "IO2"),
            ("4", 7.62, -2.54, "passive", "IO2"),
            ("5", 7.62, 0, "passive", "VBUS"),
            ("6", 7.62, 2.54, "passive", "IO1"),
        ),
        (-5.08, -5.08, 5.08, 5.08),
    ),
    "Regulator:LDO": LibDef(
        (
            ("1", -7.62, 0, "power_in", "IN"),
            ("2", 0, -7.62, "power_in", "GND"),
            ("3", 7.62, 0, "passive", "OUT"),
        ),
        (-5.08, -5.08, 5.08, 5.08),
    ),
    "Regulator:LDO_OUT": LibDef(
        (
            ("1", -7.62, 0, "power_in", "IN"),
            ("2", 0, -7.62, "power_in", "GND"),
            ("3", 7.62, 0, "power_out", "OUT"),
        ),
        (-5.08, -5.08, 5.08, 5.08),
    ),
    "Connector:USB_C": LibDef(
        (
            ("A6", 7.62, 5.08, "passive", "D+"),
            ("A7", 7.62, 2.54, "passive", "D-"),
            ("A5", 7.62, 0, "passive", "CC1"),
            ("B5", 7.62, -2.54, "passive", "CC2"),
        ),
        (-5.08, -7.62, 5.08, 7.62),
    ),
    "MCU:Module": LibDef(
        (
            ("1", -7.62, 5.08, "bidirectional", "GPIO1"),
            ("2", -7.62, 2.54, "bidirectional", "GPIO4"),
            ("3", -7.62, 0, "bidirectional", "GPIO20 U0RXD"),
            ("4", -7.62, -2.54, "bidirectional", "GPIO21 U0TXD"),
            ("5", -7.62, -5.08, "bidirectional", "GPIO9"),
        ),
        (-5.08, -7.62, 5.08, 7.62),
    ),
    "Test:Wide": LibDef(
        (("1", -3.81, 0, "passive", "A"), ("2", 3.81, 0, "passive", "B")),
        (-5.0, -5.0, 5.0, 5.0),
    ),
    "power:+5V": LibDef((("1", 0, 0, "power_in", "+5V"),), None, power=True),
    "power:+3V3": LibDef((("1", 0, 0, "power_in", "+3V3"),), None, power=True),
    "power:GND": LibDef((("1", 0, 0, "power_in", "GND"),), None, power=True),
    "power:PWR_FLAG": LibDef((("1", 0, 0, "power_out", "pwr"),), None, power=True),
}
POWER_VALUES = {"+5V", "+3V3", "GND"}


def _lib_text(lib_id: str, d: LibDef) -> str:
    short = lib_id.split(":")[1]
    parts = [f'(symbol "{lib_id}"']
    if d.power:
        parts.append("(power)")
    if d.box is not None:
        x0, y0, x1, y1 = d.box
        parts.append(f'(symbol "{short}_0_1" (rectangle (start {x0} {y0}) (end {x1} {y1})))')
    pins = " ".join(
        f'(pin {t} line (at {x} {y} 0) (length 1.27) (name "{n}") (number "{num}"))'
        for num, x, y, t, n in d.pins
    )
    parts.append(f'(symbol "{short}_1_1" {pins})')
    return " ".join(parts) + ")"


@dataclass
class Field:
    value: str
    hidden: bool = True
    size: float = 1.27
    dx: float = 3.0
    dy: float = -3.0


@dataclass
class SchBuilder:
    version: int = 20231120
    parts: list[str] = field(default_factory=list)
    used: set[str] = field(default_factory=set)
    pin_xy: dict[tuple[str, str], tuple[float, float]] = field(default_factory=dict)
    next_pwr: int = 1

    def symbol(
        self,
        lib_id: str,
        ref: str,
        value: str,
        x: float,
        y: float,
        fields: dict[str, Field] | None = None,
        dnp: bool = False,
        rot: float = 0,
        field_angle: float = 0,
        in_bom: bool = True,
    ) -> None:
        """Place a symbol. `rot` turns it. `in_bom=False` writes `(in_bom no)`.

        `field_angle` is the angle KiCad stores for the text fields (relative to `rot`).
        The pins of a turned symbol are not modelled: use `rot` for text tests."""
        self.used.add(lib_id)
        allf = {"Reference": Field(ref), "Value": Field(value, dx=3.0, dy=-1.0)}
        allf.update(fields or {})
        props = " ".join(
            f'(property "{name}" "{f.value}" (at {x + f.dx} {y + f.dy} {field_angle}) '
            + EFFECTS.format(size=f.size, hide=" hide" if f.hidden else "")
            + ")"
            for name, f in allf.items()
        )
        self.parts.append(
            f'(symbol (lib_id "{lib_id}") (at {x} {y} {rot}) (unit 1) '
            f"(in_bom {'yes' if in_bom else 'no'}) (dnp {'yes' if dnp else 'no'}) {props})"
        )
        for num, px, py, _t, _n in LIBS[lib_id].pins:
            self.pin_xy[(ref, num)] = (x + px, y - py)

    def tie(self, ref: str, pin: str, net: str, power_hidden: bool = False) -> None:
        """Connect a pin to a net: a power symbol for a power name, else a label on the pin."""
        x, y = self.pin_xy[(ref, pin)]
        if net in POWER_VALUES:
            self.symbol(
                f"power:{net}",
                f"#PWR{self.next_pwr:03d}",
                net,
                x,
                y,
                fields={"Value": Field(net, hidden=power_hidden)},
            )
            self.next_pwr += 1
        else:
            self.label(net, x, y)

    def flag(self, x: float, y: float) -> None:
        self.symbol("power:PWR_FLAG", f"#FLG{self.next_pwr:03d}", "PWR_FLAG", x, y)
        self.next_pwr += 1

    def label(self, text: str, x: float, y: float, size: float = 1.27) -> None:
        self.parts.append(
            f'(label "{text}" (at {x} {y} 0) ' + EFFECTS.format(size=size, hide="") + ")"
        )

    def note(self, text: str, x: float, y: float, size: float = 1.27) -> None:
        self.parts.append(
            f'(text "{text}" (at {x} {y} 0) ' + EFFECTS.format(size=size, hide="") + ")"
        )

    def frame(self, x0: float, y0: float, x1: float, y1: float) -> None:
        self.parts.append(f"(rectangle (start {x0} {y0}) (end {x1} {y1}))")

    def wire(self, x0: float, y0: float, x1: float, y1: float) -> None:
        self.parts.append(f"(wire (pts (xy {x0} {y0}) (xy {x1} {y1})))")

    def text(self) -> str:
        libs = " ".join(_lib_text(k, LIBS[k]) for k in sorted(self.used))
        return (
            f'(kicad_sch (version {self.version}) (generator "test") (lib_symbols {libs}) '
            + " ".join(self.parts)
            + ")\n"
        )


def write(path: Path, text: str) -> Path:
    path.write_text(text, encoding="utf-8")
    return path


GOOD_FUNCTION = "Pulls the enable pin low until firmware drives it"


@dataclass
class PcbBuilder:
    version: int = 20260206
    layers: tuple[str, ...] = ("F.Cu", "In1.Cu", "In2.Cu", "B.Cu")
    parts: list[str] = field(default_factory=list)

    def footprint(
        self,
        ref: str,
        x: float,
        y: float,
        pads: list[tuple[str, float, float, str]],
        size: float = 0.6,
        rot: float = 0,
        through: bool = False,
        user_texts: tuple[tuple[str, str], ...] = (),
        value: str = "",
        back: bool = False,
    ) -> None:
        """Pads are (number, local x, local y, net); `user_texts` are (text, layer) user texts."""
        kind = "thru_hole" if through else "smd"
        side = "B.Cu" if back else "F.Cu"
        layers = '"*.Cu"' if through else f'"{side}"'
        pad_text = " ".join(
            f'(pad "{num}" {kind} rect (at {px} {py}) (size {size} {size}) (layers {layers}) '
            f'(net "{net}"))'
            for num, px, py, net in pads
        )
        texts = " ".join(
            f'(fp_text user "{t}" (at 0 0 0) (layer "{lay}") (effects (font (size 1 1))))'
            for t, lay in user_texts
        )
        self.parts.append(
            f'(footprint "Lib:{ref}" (layer "{side}") (at {x} {y} {rot}) '
            f'(property "Reference" "{ref}") (property "Value" "{value}") {texts} {pad_text})'
        )

    def segment(
        self,
        net: str,
        a: tuple[float, float],
        b: tuple[float, float],
        width: float = 0.2,
        layer: str = "F.Cu",
    ) -> None:
        self.parts.append(
            f"(segment (start {a[0]} {a[1]}) (end {b[0]} {b[1]}) (width {width}) "
            f'(layer "{layer}") (net "{net}"))'
        )

    def via(self, net: str, x: float, y: float) -> None:
        self.parts.append(
            f'(via (at {x} {y}) (size 0.6) (drill 0.3) (layers "F.Cu" "B.Cu") (net "{net}"))'
        )

    def text(self) -> str:
        lay = " ".join(f'({i} "{n}" signal)' for i, n in enumerate(self.layers))
        return (
            f'(kicad_pcb (version {self.version}) (generator "test") (layers {lay}) '
            + " ".join(self.parts)
            + ")\n"
        )


def policy_json(**over: object) -> dict[str, object]:
    """A policy that fits the synthetic fixtures; keyword arguments replace top-level keys."""
    base: dict[str, object] = {
        "schema": 1,
        "board": "test",
        "ground_nets": ["GND"],
        "rails": ["+5V", "+3V3"],
        "rail_sources": [],
        "connectors": ["J1"],
        "protection_refs": [],
        "exposed_nets": [],
        "mcu": {
            "ref": "U9",
            "debug_pins": ["GPIO20", "GPIO21"],
            "strap_pins": ["GPIO9"],
            "reserved_pins": {"GPIO1": "orientation sensor"},
        },
        "diff_pairs": [],
        "layers": {
            "count": 4,
            "adr": "ADR-0020",
            "board_file": "hw/kicad/board/busy_light.kicad_pcb",
            "two_layer_evidence": None,
        },
        "waivers": [],
    }
    base.update(over)
    return base


def make_policy(tmp: Path, **over: object) -> Policy:
    """Write `policy_json(**over)` into `tmp` and load it."""
    path = tmp / "policy.json"
    path.write_text(json.dumps(policy_json(**over)), encoding="utf-8")
    return load_policy(path)


# Identity content (plan 21 section 4.4; HW-024): the valid title block, board text and project
# variable.
IDENTITY_COMMENT = "Revision: the hw-x.y.z tag of the fab package (ADR-0034)"


def title_block(
    title: str = "busy-light",
    rev: str = "${HW_REV}",
    date: str | None = None,
    company: str = "busy-light",
    comments: dict[int, str] | None = None,
) -> str:
    """A `title_block` node; no date node unless `date` is given."""
    notes = {1: IDENTITY_COMMENT} if comments is None else comments
    parts = [f'(title "{title}")']
    if date is not None:
        parts.append(f'(date "{date}")')
    parts += [f'(rev "{rev}")', f'(company "{company}")']
    parts += [f'(comment {n} "{c}")' for n, c in sorted(notes.items())]
    return "(title_block " + " ".join(parts) + ")"


def board_text(
    text: str = "busy-light ${HW_REV}",
    layer: str = "B.SilkS",
    size: float = 1.0,
    thickness: float = 0.15,
    mirror: bool = True,
    kind: str = "gr_text",
) -> str:
    """A board-level text node (`gr_text` or `gr_text_box`)."""
    justify = " (justify mirror)" if mirror else ""
    return (
        f'({kind} "{text}" (at 10 10 0) (layer "{layer}") '
        f"(effects (font (size {size} {size}) (thickness {thickness})){justify}))"
    )


def identity_project(value: str | None = "unreleased") -> dict[str, object]:
    """The `text_variables` part of a project file; None leaves the variable out."""
    return {"text_variables": {} if value is None else {"HW_REV": value}}
