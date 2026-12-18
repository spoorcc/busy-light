# SPDX-License-Identifier: Apache-2.0
"""Shared helpers of the hand-laid-out schematics (ADR-0012): the box symbols of the placeholder ICs and the
Sheet class that layout_full.py draws the full board with.

The old gate-fragment writer (PLACE, build, write) was retired with its netlist fixture (ADR-0025 removed the
hold-off set C27 to C31; the gate netlist fixture had no generator left). The full board is drawn by layout_full.py.
"""
import sys

from kiutils.items.common import Position, Stroke, TitleBlock
from kiutils.items.schitems import (Connection, Junction, LocalLabel, NoConnect, SchematicSymbol,
                                    SymbolProjectInstance, SymbolProjectPath, Text)
from kiutils.schematic import Schematic
from kiutils.symbol import Symbol
from kiutils.utils import sexpr

import write_sch as w

NS_LIB = "lumnal"
SIZE = 1.27
BUSX = 259.08   # x of the ILIM bus in the gate fragment frame


def box_symbol(name, pins, half_w=7.62, half_h=10.16, ref="U", hide_numbers=False):
    """Library symbol text: rectangle body and pins (number, name, side, offset, etype).

    side is top/bottom/left/right; offset (mm) is along the side; pins are 5.08 mm long and their
    outer end lies half_w + 5.08 (or half_h + 5.08) from the centre.
    """
    out = []
    for num, pname, side, off, etype in pins:
        x, y, ang = {"top": (off, -(half_h + 5.08), 270), "bottom": (off, half_h + 5.08, 90),
                     "left": (-(half_w + 5.08), off, 0), "right": (half_w + 5.08, off, 180)}[side]
        # lib coordinates are y up: top pins have positive y
        if side == "top":
            y, ang = half_h + 5.08, 270
        if side == "bottom":
            y, ang = -(half_h + 5.08), 90
        out.append(f'(pin {etype} line (at {x} {y} {ang}) (length 5.08) '
                   f'(name "{pname}" (effects (font (size {SIZE} {SIZE})))) '
                   f'(number "{num}" (effects (font (size {SIZE} {SIZE})))))')
    hn = " (pin_numbers hide)" if hide_numbers else ""
    txt = f'''(symbol "{name}"{hn} (pin_names (offset 1.016)) (exclude_from_sim no) (in_bom yes) (on_board yes)
 (property "Reference" "{ref}" (at 0 0 0) (effects (font (size {SIZE} {SIZE}))))
 (property "Value" "{name}" (at 0 0 0) (effects (font (size {SIZE} {SIZE}))))
 (property "Footprint" "" (at 0 0 0) (effects (font (size {SIZE} {SIZE})) hide))
 (property "Datasheet" "" (at 0 0 0) (effects (font (size {SIZE} {SIZE})) hide))
 (symbol "{name}_0_1" (rectangle (start {-half_w} {half_h}) (end {half_w} {-half_h})
   (stroke (width 0.254) (type default)) (fill (type background))))
 (symbol "{name}_1_1" {' '.join(out)}))'''
    sym = Symbol.from_sexpr(sexpr.parse_sexp(txt))
    sym.libraryNickname = NS_LIB
    sym.libId = f"{NS_LIB}:{name}"
    return sym


CC_IC = box_symbol("CC_DETECT_IC", [
    ("1", "VDD", "top", 0, "power_in"), ("2", "GND", "bottom", 0, "power_in"),
    ("3", "OUT1_N", "right", 5.08, "open_collector"), ("4", "OUT2_N", "right", 0, "open_collector"),
    ("5", "RES", "right", -5.08, "passive")])
SUPERVISOR = box_symbol("SUPERVISOR", [
    ("2", "VDD", "top", 0, "power_in"), ("3", "GND", "bottom", 0, "power_in"),
    ("1", "RESET", "right", 2.54, "open_collector"), ("5", "CT", "right", -5.08, "passive"),
    ("4", "MR", "left", 0, "passive")])
# TMUX1101DCK (SCDS410D tab. 5-1): 1 D, 2 S, 3 GND, 4 SEL, 5 VDD. SEL left, D right, VDD top, S and GND bottom.
TMUX1101 = box_symbol("TMUX1101", [
    ("5", "VDD", "top", 0, "power_in"), ("3", "GND", "bottom", -2.54, "power_in"),
    ("2", "S", "bottom", 2.54, "passive"), ("4", "SEL", "left", 0, "input"),
    ("1", "D", "right", 0, "passive")], half_w=5.08, half_h=7.62)
BOX = {"U1": CC_IC, "U5": SUPERVISOR, "U14": TMUX1101, "U15": TMUX1101}

# (x, y, rotation) of every part; pin ends are derived from the library symbols.
DEFAULT_TEXT = (2.54, -1.27, "left")


class Sheet:
    def __init__(self, comps):
        self.comps = {c["ref"]: c for c in comps}
        self.sch = Schematic.create_new()
        self.sch.version = 20231120
        self.sch.generator = "lumnal-layout_sch"
        self.sch.uuid = w.uid("layout-root")
        self.sch.paper.paperSize = "A3"
        self.root = "/" + self.sch.uuid
        self.sch.sheetInstances = []
        self.syms, self.wires, self.labels, self.ncs, self.juncs, self.texts = [], [], [], [], [], []
        self.libs = {}
        self.pins = {}
        self.n = 0

    def lib(self, lib, part):
        if (lib, part) not in self.libs:
            sym = w.load_symbol(lib, part)
            if lib == "power":
                sym.hidePinNumbers = True   # the number of a power symbol pin only clutters the part pin
            self.libs[(lib, part)] = sym
        return self.libs[(lib, part)]

    def uid(self, *k):
        self.n += 1
        return w.uid(f"layout.{self.n}." + ".".join(map(str, k)))

    def place(self, ref, x, y, rot, text=DEFAULT_TEXT):
        c = self.comps[ref]
        if ref in BOX:
            sym = BOX[ref]
            lib, part = NS_LIB, sym.entryName
            self.libs[(lib, part)] = sym
        else:
            lib, part = c["lib"], c["part"]
            sym = self.lib(lib, part)
        pins = w.sym_pins(sym)
        for number, lx, ly, _a, _t in pins:
            ox, oy = w.transform(lx, ly, rot)
            self.pins[(ref, number)] = (w.r(x + ox), w.r(y + oy))
        dx, dy, just = text
        self.syms.append(SchematicSymbol(
            libraryNickname=lib, entryName=part, position=Position(x, y, rot), unit=1,
            inBom=True, onBoard=True, uuid=w.uid("lsym" + ref),
            properties=[w.prop("Reference", ref, x + dx, y + dy, 0, False, just),
                        w.prop("Value", c["value"], x + dx, y + dy + 2.54, 1, False, just),
                        w.prop("Footprint", c["footprint"], x, y, 2, True),
                        w.prop("Datasheet", "", x, y, 3, True)],
            pins={p[0]: w.uid(f"lpin{ref}.{p[0]}") for p in pins},
            instances=[SymbolProjectInstance(w.PROJECT, [SymbolProjectPath(self.root, ref, 1)])]))

    def pin(self, ref, number):
        return self.pins[(ref, str(number))]

    def wire(self, *pts):
        for a, b in zip(pts, pts[1:]):
            self.wires.append(Connection(type="wire", points=[Position(*a), Position(*b)],
                                         stroke=Stroke(0, "default"), uuid=self.uid("w")))

    def junction(self, x, y):
        self.juncs.append(Junction(position=Position(x, y), diameter=0, uuid=self.uid("j")))

    def label(self, net, x, y, ang=0):
        just = w.Justify(horizontally="right" if ang == 180 else "left")
        self.labels.append(LocalLabel(net, Position(x, y, ang), w.eff(just), self.uid("l", net)))

    def nc(self, x, y):
        self.ncs.append(NoConnect(Position(x, y), self.uid("nc")))

    def power(self, net, x, y):
        """Power symbol whose pin is at (x, y)."""
        part = w.RAIL_SYMBOLS.get(net, w.DEFAULT_RAIL_SYMBOL)
        self.lib("power", part)
        ref = f"#PWR{self.n + 1:03d}"
        self.syms.append(SchematicSymbol(
            libraryNickname="power", entryName=part, position=Position(x, y, 0), unit=1,
            inBom=False, onBoard=False, uuid=self.uid("pwr", net), mirror=None,
            properties=[w.prop("Reference", ref, x, y - 2.54, 0, hide=True),
                        w.prop("Value", net, x + 1.27, y + (3.81 if part == "GND" else -3.81), 1,
                               False, "left")],
            pins={"1": self.uid("pwrpin")},
            instances=[SymbolProjectInstance(w.PROJECT, [SymbolProjectPath(self.root, ref, 1)])]))

    def flag(self, x, y, k):
        self.lib("power", "PWR_FLAG")
        ref = f"#FLG{k:02d}"
        self.syms.append(SchematicSymbol(
            libraryNickname="power", entryName="PWR_FLAG", position=Position(x, y, 0), unit=1,
            inBom=False, onBoard=False, uuid=self.uid("flag", k), mirror=None,
            properties=[w.prop("Reference", ref, x, y - 2.54, 0, hide=True),
                        w.prop("Value", "PWR_FLAG", x, y - 5.08, 1, hide=True),
                        w.prop("Footprint", "", x, y, 2, True)],
            pins={"1": self.uid("flagpin")},
            instances=[SymbolProjectInstance(w.PROJECT, [SymbolProjectPath(self.root, ref, 1)])]))

    def text(self, msg, x, y, size=1.8):
        self.texts.append(Text(msg, Position(x, y, 0),
                               w.Effects(font=w.Font(height=size, width=size),
                                         justify=w.Justify(horizontally="left")), self.uid("t")))

    def finish(self):
        for (lib, part), s in sorted(self.libs.items()):
            s.libId = f"{lib}:{part}"
            self.sch.libSymbols.append(s)
        self.sch.schematicSymbols = self.syms
        self.sch.labels = self.labels
        self.sch.noConnects = self.ncs
        self.sch.junctions = self.juncs
        self.sch.graphicalItems = self.wires
        self.sch.texts = self.texts
        self.sch.titleBlock = TitleBlock(
            title="ADR-0016 gate fragment (spike, version 3b)", date="2026-11-04", revision="spike",
            company="lumnal", comments={1: "Exploratory, not a product schematic (ADR-0012 Proposed)",
                                            2: "Generated by layout_sch.py; placeholders: U1, U5"})
        return self.sch
