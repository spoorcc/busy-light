#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Circuits of the documentation site (plan 28, SYS-054): simulator text from the netlist.

A circuit is a list of elements on a grid. A terminal that stands for a board pin names it as
`REF.PIN`. `check_connectivity` joins terminals as CircuitJS does (shared points, wires, ground,
equal labels, switches in their first position) and compares the result with the netlist, so a
drawing that does not match the board fails. The behaviour of an IC is our own substitute; it is an
explanation, not verification.
"""

from __future__ import annotations

import importlib.util
import re
from collections.abc import Iterable
from dataclasses import dataclass, field
from pathlib import Path
from urllib.parse import quote

import docs_registers as registers
import yaml
from docs_circuits import NETLIST, OUT, ROOT, Netlist, read_netlist

Point = tuple[int, int]
CIRCUITS = {"usb-input": "960 / 760", "led-data": "900 / 500"}  # page key and frame aspect ratio
GROUND = "GND"
TWO_WAY = 2


@dataclass(frozen=True)
class Element:
    name: str  # unique in the circuit; tests and the reader text use it
    line: str  # the CircuitJS text
    terminals: tuple[tuple[Point, str], ...] = ()  # (point, "REF.PIN REF.PIN" or "")
    joins: tuple[tuple[Point, Point], ...] = ()  # points that this element connects
    label: str = ""
    ground: tuple[Point, ...] = ()


@dataclass
class Source:
    """One row of the source table of a circuit page."""

    what: str
    value: str
    origin: str
    status: str


@dataclass
class Circuit:
    key: str
    net: Netlist
    rails: tuple[str, ...]
    left_out: dict[str, str] = field(default_factory=dict)  # ref -> why it is not simulated
    mpns: dict[str, str] = field(default_factory=dict)  # ref -> part number the model was made for
    elements: list[Element] = field(default_factory=list)
    switches: list[tuple[str, str, tuple[tuple[str, int], ...]]] = field(default_factory=list)
    levels: list[tuple[str, str, float, float]] = field(default_factory=list)
    readouts: list[tuple[str, str, str]] = field(default_factory=list)
    sources: list[Source] = field(default_factory=list)

    # ---- values

    def value(self, ref: str) -> float:
        """The value of a passive part of the netlist, in ohm, farad or volt."""
        text = self.net.parts[ref].value
        number = parse_value(text)
        self.sources.append(Source(ref, text, "netlist", "stored schematic"))
        return number

    def claim(self, part: str, claim_id: str, what: str) -> dict[str, object]:
        """A claim of hw/evidence/parts, with its status."""
        data = yaml.safe_load(
            (ROOT / "hw" / "evidence" / "parts" / f"{part}.yaml").read_text("utf-8")
        )
        found = [c for c in data["claims"] if c["id"] == claim_id]
        if not found:
            raise KeyError(f"{claim_id}: no such claim in {part}.yaml")
        claim: dict[str, object] = found[0]
        status = str(claim.get("status", data["defaults"]["status"]))
        shown = " ".join(f"{k} {claim[k]}" for k in ("min", "typ", "max") if k in claim)
        self.sources.append(Source(what, shown, f"datasheet claim {claim_id}", f"claim {status}"))
        return claim

    def model(self, what: str, value: str, why: str) -> None:
        """A value of the substitute model that no repository source gives as a claim."""
        self.sources.append(Source(what, value, why, "model value"))

    def analysed(self, what: str, value: str, origin: str, requirement: str) -> None:
        self.sources.append(Source(what, value, origin, requirement_status(requirement)))

    # ---- elements

    def add(self, element: Element) -> None:
        if any(e.name == element.name for e in self.elements):
            raise ValueError(f"{self.key}: element name {element.name} used twice")
        self.elements.append(element)

    def wire(self, a: Point, b: Point) -> None:
        self.add(
            Element(f"w{len(self.elements)}", f"w {a[0]} {a[1]} {b[0]} {b[1]} 0", joins=((a, b),))
        )

    def path(self, *points: Point) -> None:
        for a, b in zip(points, points[1:], strict=False):
            self.wire(a, b)

    def resistor(
        self, name: str, a: Point, b: Point, ohm: float, pins: tuple[str, str] = ("", "")
    ) -> None:
        line = f"r {a[0]} {a[1]} {b[0]} {b[1]} 0 {ohm:g}"
        self.add(Element(name, line, ((a, pins[0]), (b, pins[1]))))

    def part(self, ref: str, a: Point, b: Point, pins: tuple[str, str] = ("1", "2")) -> None:
        """A resistor of the board with its netlist value; `pins` are the pin numbers at a and b."""
        self.resistor(ref, a, b, self.value(ref), (f"{ref}.{pins[0]}", f"{ref}.{pins[1]}"))

    def supply(self, name: str, minus: Point, plus: Point, volt: float, pin: str = "") -> None:
        line = f"v {minus[0]} {minus[1]} {plus[0]} {plus[1]} 0 0 40 {volt:g} 0 0 0.5"
        self.add(Element(name, line, ((plus, pin), (minus, ""))))

    def switch(self, name: str, a: Point, b: Point, *, closed: bool) -> None:
        line = f"s {a[0]} {a[1]} {b[0]} {b[1]} 0 {0 if closed else 1} false"
        self.add(Element(name, line, ((a, ""), (b, "")), joins=((a, b),) if closed else ()))

    def selector(
        self, name: str, common: Point, end: Point, throws: int, position: int
    ) -> tuple[Point, ...]:
        """A selector switch from `common` to `end`; returns the point of each position in order.

        CircuitJS puts position 0 below a line that runs left and above a line that runs right."""
        x, y = end
        side = 16 if end[0] < common[0] else -16
        offsets = (side, -side) if throws == TWO_WAY else (side, 0, -side)
        points = tuple((x, y + o) for o in offsets)
        line = f"S {common[0]} {common[1]} {x} {y} 0 {position} false 0 {throws}"
        terminals = ((common, ""), *((p, "") for p in points))
        self.add(Element(name, line, terminals, joins=((common, points[position]),)))
        return points

    def ground(self, at: Point) -> None:
        x, y = at
        self.add(Element(f"g{len(self.elements)}", f"g {x} {y} {x} {y + 32} 0 0", ground=(at,)))

    def node(self, label: str, at: Point, to: Point) -> None:
        """A named node: equal names are connected, and the tests read its voltage."""
        if "+" in label or " " in label:
            raise ValueError(f"the simulator changes this label: {label!r}")
        line = f"207 {at[0]} {at[1]} {to[0]} {to[1]} 4 {label}"
        self.add(Element(f"n{len(self.elements)}_{label}", line, ((at, ""),), label=label))

    def text(self, at: Point, words: str, size: int = 14) -> None:
        if "+" in words:
            raise ValueError(f"the simulator drops a plus sign: {words!r}")
        line = (
            f"x {at[0]} {at[1]} {at[0] + 16} {at[1]} 4 {size} {words.replace(' ', chr(92) + 's')}"
        )
        self.add(Element(f"t{len(self.elements)}", line))

    def block(  # noqa: PLR0913  (the fields of one CircuitJS element)
        self,
        name: str,
        origin: Point,
        inputs: int,
        expression: str,
        pins: dict[str, str],
        *,
        current: bool,
    ) -> tuple[list[Point], Point, Point]:
        """A controlled source: inputs A, B, ... on the left, the two outputs on the right.

        `pins` maps "A", "B", "+", "-" to board pins. With `current` the outputs are a current
        source
        (dump type 213), else a voltage source (212)."""
        x, y = origin
        left = [(x, y + 32 * i) for i in range(inputs)]
        plus, minus = (x + 96, y), (x + 96, y + 32)
        kind = 213 if current else 212
        line = f"{kind} {x} {y} {x + 64} {y} 0 {inputs} {expression.replace(' ', '')}"
        terminals = [(p, pins.get(chr(ord("A") + i), "")) for i, p in enumerate(left)]
        terminals += [(plus, pins.get("+", "")), (minus, pins.get("-", ""))]
        self.add(Element(name, line, tuple(terminals)))
        return left, plus, minus

    def pin(self, at: Point, pin: str) -> None:
        """A board pin that the model connects but does not simulate (a supply or an input)."""
        self.add(Element(f"p{len(self.elements)}_{pin.split(maxsplit=1)[0]}", "", ((at, pin),)))

    # ---- the control panel of the page

    def control(self, element: str, label: str, *options: tuple[str, int]) -> None:
        """Buttons that set a switch element to a position."""
        self.switches.append((element, label, options))

    def level(self, element: str, label: str, low: float, high: float) -> None:
        """A slider that sets the voltage of a supply element."""
        self.levels.append((element, label, low, high))

    def readout(self, label: str, kind: str, target: str) -> None:
        """A live value: kind "volt", "logic" or "reads" of a node label, "amp" of an element."""
        known = self.index() if kind == "amp" else {e.label for e in self.elements if e.label}
        if target not in known:
            raise KeyError(f"{self.key}: readout {label!r} names {target!r}, which is not drawn")
        self.readouts.append((label, kind, target))

    # ---- output

    def drawn(self) -> list[Element]:
        return [e for e in self.elements if e.line]

    def index(self) -> dict[str, int]:
        return {e.name: i for i, e in enumerate(self.drawn())}

    def emit(self) -> str:
        lines = ["$ 1 0.000005 10.2 50 5 43 5e-11", *(e.line for e in self.drawn())]
        return "\n".join(lines) + "\n"

    def url(self) -> str:
        return "cct=" + quote(self.emit(), safe="")


def parse_value(text: str) -> float:
    """ "330", "10k", "100n", "16.2k 0.1%", "5m 1% 1W" -> the number in base units."""
    match = re.match(r"^(\d+(?:\.\d+)?)([pnumkM]?)", text.strip())
    if not match:
        raise ValueError(f"no number in value {text!r}")
    scale = {"": 1.0, "p": 1e-12, "n": 1e-9, "u": 1e-6, "m": 1e-3, "k": 1e3, "M": 1e6}
    return float(match.group(1)) * scale[match.group(2)]


def requirement_status(ident: str, docs: Path = ROOT / "docs") -> str:
    """ "HW-020 Approved": the status word of a requirement or decision, read from its document."""
    if ident.startswith("ADR-"):
        files = list((docs / "decisions").glob(f"{ident}-*.md"))
        text = files[0].read_text("utf-8") if files else ""
    else:
        folder = {"HW": "hw", "SYS": "system", "SW": "sw", "MECH": "mech"}[
            ident.split("-", maxsplit=1)[0]
        ]
        whole = (docs / "requirements" / f"{folder}.md").read_text("utf-8")
        start = whole.index(f"### {ident} ")
        text = whole[start : whole.find("\n### ", start + 5) % (len(whole) + 1)]
    match = re.search(r"\*\*Status:\*\*\s*([A-Za-z ]+)", text)
    if not match:
        raise KeyError(f"{ident}: no status found")
    return f"{ident} {match.group(1).strip()}"


def _groups(circuit: Circuit) -> dict[Point, Point]:
    parent: dict[Point, Point] = {}

    def find(p: Point) -> Point:
        parent.setdefault(p, p)
        while parent[p] != p:
            parent[p] = parent[parent[p]]
            p = parent[p]
        return p

    def join(a: Point, b: Point) -> None:
        parent[find(a)] = find(b)

    labels: dict[str, Point] = {}
    grounds: list[Point] = []
    for element in circuit.elements:
        for point, _pin in element.terminals:
            find(point)
        for a, b in element.joins:
            join(a, b)
        grounds.extend(element.ground)
        if element.label:
            join(element.terminals[0][0], labels.setdefault(element.label, element.terminals[0][0]))
    for point in grounds[1:]:
        join(point, grounds[0])
    return {p: find(p) for p in list(parent)}


def check_connectivity(circuit: Circuit) -> list[str]:
    """Findings: the drawn connections against the netlist. An empty list means they agree."""
    net = circuit.net
    of_pin = {
        f"{n.ref}.{n.pin}": name.lstrip("/") for name, nodes in net.nets.items() for n in nodes
    }
    findings = [
        f"{ref}: part number {net.parts[ref].mpn!r}, the model is for {mpn!r}"
        for ref, mpn in circuit.mpns.items()
        if net.parts[ref].mpn != mpn
    ]
    root = _groups(circuit)
    drawn: dict[Point, set[str]] = {}
    for element in circuit.elements:
        for point, text in element.terminals:
            drawn.setdefault(root[point], set()).update(text.split())
        for point in element.ground:
            drawn.setdefault(root[point], set()).add(GROUND)
    seen: dict[str, Point] = {}
    for group, members in drawn.items():
        if not members:
            continue
        ground = GROUND in members
        pins = members - {GROUND}
        unknown = sorted(p for p in pins if p not in of_pin)
        nets = {of_pin[p] for p in pins if p in of_pin} | ({GROUND} if ground else set())
        if unknown or len(nets) != 1:
            findings.append(
                f"drawn node joins nets {sorted(nets)}, unknown pins {unknown}: {sorted(pins)}"
            )
            continue
        name = nets.pop()
        if name in seen:
            findings.append(f"net {name} is drawn as two separate nodes")
        seen[name] = group
        if name in circuit.rails or name == GROUND:
            continue
        expected = {
            p for p, n in of_pin.items() if n == name and p.split(".")[0] not in circuit.left_out
        }
        if pins != expected:
            findings.append(f"net {name}: drawn {sorted(pins)}, netlist {sorted(expected)}")
    return findings


def source_table(sources: Iterable[Source]) -> str:
    lines = ["| What | Value | Where it comes from | Status |", "|---|---|---|---|"]
    lines += list(
        dict.fromkeys(f"| {s.what} | {s.value} | {s.origin} | {s.status} |" for s in sources)
    )
    return "\n".join(lines) + "\n"


def folded(table: str) -> str:
    """The source table behind a heading that the reader opens."""
    opening = '<details class="values"><summary>Show every value and its source</summary>'
    return f"```{{raw}} html\n{opening}\n```\n\n{table}\n```{{raw}} html\n</details>\n```\n"


def panel(circuit: Circuit) -> str:
    """The controls and live values below a circuit; _static/lab.js makes them work."""
    index = circuit.index()
    controls = []
    for element, label, options in circuit.switches:
        buttons = "".join(
            f'<button type="button" data-position="{position}" disabled>{text}</button>'
            for text, position in options
        )
        controls.append(
            f'<div class="control" data-switch="{index[element]}"><span>{label}</span>'
            f'<div class="segmented" role="group" aria-label="{label}">{buttons}</div></div>'
        )
    for element, label, low, high in circuit.levels:
        controls.append(
            f'<label class="control"><span>{label} <output>{high:.2f} V</output></span>'
            f'<input type="range" data-level="{index[element]}" min="{low:g}" max="{high:g}" '
            f'step="0.01" value="{high:g}" disabled></label>'
        )
    values = [
        f'<div><dt>{label}</dt><dd data-kind="{kind}" '
        f'data-target="{index[target] if kind == "amp" else target}">…</dd></div>'
        for label, kind, target in circuit.readouts
    ]
    return (
        '<div class="lab-panel">\n<div class="lab-controls">\n'
        + "\n".join(controls)
        + '\n</div>\n<dl class="lab-readouts">\n'
        + "\n".join(values)
        + "\n</dl>\n</div>"
    )


def frame(circuit: Circuit, ratio: str) -> str:
    """The simulator, embedded in a page of the explanation folder."""
    query = circuit.url() + "&hideMenu=true&hideSidebar=true&editable=false&running=true"
    query += "&euroResistors=true&mouseWheelEdit=false"
    address = f"../sim/circuitjs.html?{query}".replace("&", "&amp;")
    return (
        "```{raw} html\n"
        f'<div class="lab" id="lab-{circuit.key}">\n'
        '<div class="lab-bar"><span class="lab-title">Live circuit</span>'
        '<span class="lab-hint">Point at a part to read it.</span>'
        '<span class="lab-hint narrow">On a small screen, open it large.</span>'
        '<button type="button" class="lab-reset">Reset</button>'
        f'<a class="circuit-page" href="{address}">Open large</a></div>\n'
        f'<iframe class="circuit" id="circuit-{circuit.key}" title="Circuit simulation" '
        f'data-src="{address}" style="aspect-ratio: {ratio}"></iframe>\n'
        + panel(circuit)
        + "\n<noscript><p>The simulation needs JavaScript. "
        "The experiments below say what you would see.</p></noscript>\n</div>\n```\n"
    )


def load(key: str, net: Netlist) -> Circuit:
    """The circuit of docs/site/circuits/<key>.py, checked against the netlist."""
    path = ROOT / "docs" / "site" / "circuits" / f"{key.replace('-', '_')}.py"
    spec = importlib.util.spec_from_file_location(path.stem, path)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    circuit: Circuit = module.build(net)
    findings = check_connectivity(circuit)
    if findings:
        raise ValueError(f"{key} does not match the netlist:\n" + "\n".join(findings))
    return circuit


def generate(out: Path = OUT, netlist: Path = NETLIST) -> None:
    net = read_netlist(netlist)
    out.mkdir(parents=True, exist_ok=True)
    for key, ratio in CIRCUITS.items():
        circuit = load(key, net)
        (out / f"sim-{key}.md").write_text(frame(circuit, ratio), encoding="utf-8")
        # the claims of the table link to the evidence register (the page includes this from
        # explanation/)
        (out / f"sources-{key}.md").write_text(
            folded(registers.link_all(source_table(circuit.sources), "../reference")),
            encoding="utf-8",
        )
