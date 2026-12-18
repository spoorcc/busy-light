#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Requirement hierarchy and test cases on the documentation site (plan 28, SYS-054).

The sources are docs/requirements/ and docs/verification/test-cases-*.md. Nothing is typed twice:
this module reads the `Parent:`, `Verified by:` and `Verifies:` fields and writes

* requirements/overview-*.md  the layers (need, system, software / hardware / mechanics, test case),
                              the coverage numbers, the tree from each need down to its test cases
                              and the gaps in the chain;
* tests/<file>.md             a copy of each test case file, with chips and links to requirements;
* tests/summary.md, tiles.md, matrix.md   the counts, the tiles and the requirement -> test table.

The output is HTML that is generated here (a diagram as code, never edited by hand). It holds no
blank line inside a block, so the Markdown parser keeps each block whole. Links in HTML are built
pages (`name.html#anchor`), because the site does not resolve a link inside raw HTML.

Usage: python3 -I scripts/docs_trace.py        (writes the generated files)
"""

from __future__ import annotations

import html
import re
import sys
from collections.abc import Callable, Sequence
from dataclasses import dataclass, field
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import docs_requirement_refs as refs  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
REQ_SRC = ROOT / "docs" / "requirements"
TC_SRC = ROOT / "docs" / "verification"
GEN = ROOT / "docs" / "site" / "_generated"

REQ_FILES = {
    "needs.md": ("needs", "NEED"),
    "system.md": ("system", "SYS"),
    "sw.md": ("software", "SW"),
    "hw.md": ("hardware", "HW"),
    "mech.md": ("mechanics", "MECH"),
}
# file name -> (page slug, title, one line)
TC_FILES = {
    "test-cases-system.md": (
        "system",
        "System tests",
        "Tests of the whole product. Each one verifies a system requirement.",
    ),
    "test-cases-sw.md": (
        "software",
        "Software tests",
        "Tests of the firmware. Each one verifies a software requirement.",
    ),
    "test-cases-hw-mech.md": (
        "hardware-mechanics",
        "Hardware and mechanical tests",
        "Tests of the circuit, the board and the housing.",
    ),
}
KINDS = ["NEED", "SYS", "SW", "HW", "MECH"]
KIND_NAME = {
    "NEED": "Need",
    "SYS": "System",
    "SW": "Software",
    "HW": "Hardware",
    "MECH": "Mechanics",
    "TC": "Test case",
}
KIND_PAGE = {
    "NEED": "needs",
    "SYS": "system",
    "SW": "software",
    "HW": "hardware",
    "MECH": "mechanics",
}

REQ_ID = re.compile(r"\b((?:NEED|SYS|SW|HW|MECH)-\d{3})\b")
TC_ID = re.compile(r"\b(TC-\d{3})\b")
REQ_HEAD = re.compile(r"^#{2,4} +((?:NEED|SYS|SW|HW|MECH)-\d{3})\b(.*)$", re.M)
TC_HEAD = re.compile(r"^### +(TC-\d{3})\b(.*)$", re.M)
FIELD = re.compile(r"^- \*\*([A-Za-z /]+?):\*\* ?(.*)$")


def _key(rid: str) -> tuple[int, int]:
    kind, num = rid.rsplit("-", 1)
    order = KINDS.index(kind) if kind in KINDS else len(KINDS)
    return (order, int(num))


def esc(text: str) -> str:
    return html.escape(text, quote=True)


@dataclass
class Req:
    id: str
    title: str
    page: str  # page slug on the requirement pages
    anchor: str
    parents: list[str] = field(default_factory=list)
    tests: list[str] = field(default_factory=list)
    status: str = "?"
    priority: str = ""

    @property
    def kind(self) -> str:
        return self.id.split("-")[0]

    @property
    def href(self) -> str:
        return f"{self.page}.html#{self.anchor}"


@dataclass
class Case:
    id: str
    title: str
    file: str
    page: str
    anchor: str
    verifies: list[str] = field(default_factory=list)
    level: str = ""
    procedure: str = ""
    automated: str = ""
    evidence: str = ""

    @property
    def procedure_state(self) -> str:
        return "tbd" if self.procedure.strip().lower().startswith("tbd") else "written"

    @property
    def automated_state(self) -> str:
        word = self.automated.strip().lower()
        if word.startswith("tbd") or not word:
            return "tbd"
        return "no" if word.startswith("no") else "yes"

    @property
    def evidence_state(self) -> str:
        """pass: a recorded result; open: nothing recorded yet or not run."""
        word = self.evidence.strip().lower()
        if word.startswith(("pass", "unit tests pass")):
            return "pass"
        if word.startswith("see "):
            return "report"
        return "open"


def _parts(text: str, pattern: re.Pattern[str]) -> list[tuple[re.Match[str], str]]:
    matches = list(pattern.finditer(text))
    out = []
    for i, m in enumerate(matches):
        end = matches[i + 1].start() if i + 1 < len(matches) else len(text)
        out.append((m, text[m.end() : end]))
    return out


def _fields(block: str) -> dict[str, str]:
    found: dict[str, str] = {}
    for line in block.split("\n"):
        m = FIELD.match(line)
        if m and m.group(1).strip() not in found:
            found[m.group(1).strip()] = m.group(2).strip()
    return found


def _word(value: str) -> str:
    return value.split(" ", 1)[0].strip("()").lower() if value else ""


def requirements(src: Path = REQ_SRC) -> dict[str, Req]:
    out: dict[str, Req] = {}
    for name, (page, _) in REQ_FILES.items():
        text = (src / name).read_text(encoding="utf-8")
        for m, block in _parts(text, REQ_HEAD):
            rid, rest = m.group(1), m.group(2).strip()
            fields = _fields(block)
            out[rid] = Req(
                id=rid,
                title=rest,
                page=page,
                anchor=refs.slug(f"{rid} {rest}"),
                parents=sorted(set(REQ_ID.findall(fields.get("Parent", ""))), key=_key),
                tests=sorted(set(TC_ID.findall(fields.get("Verified by", "")))),
                status=_word(fields.get("Status", "")) or "?",
                priority=_word(fields.get("Priority", "")),
            )
    return out


def cases(src: Path = TC_SRC) -> dict[str, Case]:
    out: dict[str, Case] = {}
    for name, (page, _, _) in TC_FILES.items():
        text = (src / name).read_text(encoding="utf-8")
        for m, block in _parts(text, TC_HEAD):
            tid, rest = m.group(1), m.group(2).strip()
            fields = _fields(block)
            out[tid] = Case(
                id=tid,
                title=rest,
                file=name,
                page=page,
                anchor=refs.slug(f"{tid} {rest}"),
                verifies=sorted(set(REQ_ID.findall(fields.get("Verifies", ""))), key=_key),
                level=fields.get("Level", ""),
                procedure=fields.get("Procedure", ""),
                automated=fields.get("Automated", ""),
                evidence=fields.get("Evidence", ""),
            )
    return out


def tests_of(reqs: dict[str, Req], tcs: dict[str, Case]) -> dict[str, list[str]]:
    """Requirement -> test cases, from both directions (`Verified by` and `Verifies`)."""
    found: dict[str, set[str]] = {rid: set(r.tests) for rid, r in reqs.items()}
    for tid, case in tcs.items():
        for rid in case.verifies:
            if rid in found:
                found[rid].add(tid)
    return {rid: sorted(t) for rid, t in found.items()}


def children(reqs: dict[str, Req]) -> dict[str, list[str]]:
    kids: dict[str, list[str]] = {rid: [] for rid in reqs}
    for rid, r in reqs.items():
        for parent in r.parents:
            if parent in kids:
                kids[parent].append(rid)
    for ids in kids.values():
        ids.sort(key=_key)
    return kids


# ---------------------------------------------------------------- pieces of HTML


def _chip(label: str, value: str, kind: str) -> str:
    return (
        f'<span class="req-chip {esc(kind)}"><span class="req-chip-label">{esc(label)}</span> '
        f"{esc(value)}</span>"
    )


def _link(base: str, req: Req) -> str:
    return f'<a href="{esc(base)}{esc(req.href)}">{esc(req.id)}</a>'


def _tc_link(base: str, case: Case) -> str:
    return (
        f'<a class="tc-badge tc-{case.procedure_state}" href="{esc(base)}tests/'
        f'{esc(case.page)}.html#{esc(case.anchor)}" title="{esc(case.title)}">{esc(case.id)}</a>'
    )


def _tile(n: int | str, label: str) -> str:
    return f'<div class="req-tile"><b>{esc(str(n))}</b><span>{esc(label)}</span></div>'


def _bar(parts: list[tuple[str, int, str]]) -> str:
    """parts: (css class, count, label). Zero counts are left out."""
    spans = "".join(
        f'<span class="{esc(css)}" style="flex:{n}" title="{esc(label)}: {n}"></span>'
        for css, n, label in parts
        if n
    )
    text = ", ".join(f"{label} {n}" for _, n, label in parts if n)
    return f'<div class="req-bar" role="img" aria-label="{esc(text)}">{spans}</div>'


def status_parts(items: list[Req]) -> list[tuple[str, int, str]]:
    count = {"approved": 0, "draft": 0, "superseded": 0}
    other = 0
    for r in items:
        if r.status in count:
            count[r.status] += 1
        else:
            other += 1
    return [(f"req-status-{k}", n, k.capitalize()) for k, n in count.items()] + [
        ("req-status-superseded", other, "Other")
    ]


# ---------------------------------------------------------------- overview page


FLOW_W = 1000
FLOW_CELL = 30
FLOW_ROWS = {"NEED": 34, "SYS": 196, "DOM": 358, "TC": 520}
FLOW_H = FLOW_ROWS["TC"] + FLOW_CELL + 8
FLOW_GROUP_GAP = 24
FLOW_LABEL = {
    "NEED": "Needs",
    "SYS": "System requirements",
    "SW": "Software",
    "HW": "Hardware",
    "MECH": "Mechanics",
    "TC": "Test cases",
}


def _spread(count: int, gap: float, groups: int = 1) -> float:
    """Width of one cell when `count` cells fill the row, `groups` groups apart."""
    free = FLOW_W - (groups - 1) * FLOW_GROUP_GAP - (count - groups) * gap
    return free / count


@dataclass
class Layout:
    needs: list[Req]
    sys_reqs: list[Req]
    domain: list[list[Req]]
    cases: list[Case]
    pos: dict[str, tuple[float, float]]  # id -> (x, width)
    group_x: list[float]


def _layout(reqs: dict[str, Req], tcs: dict[str, Case]) -> Layout:
    """Order the cells so that the lines run mostly straight down, and give each its x and width."""
    needs = sorted((r for r in reqs.values() if r.kind == "NEED"), key=lambda r: _key(r.id))
    need_x = {r.id: i for i, r in enumerate(needs)}

    def first(r: Req, order: dict[str, int]) -> int:
        return min((order[p] for p in r.parents if p in order), default=len(order))

    sys_reqs = sorted(
        (r for r in reqs.values() if r.kind == "SYS"), key=lambda r: (first(r, need_x), _key(r.id))
    )
    sys_x = {r.id: i for i, r in enumerate(sys_reqs)}
    domain = [
        sorted(
            (r for r in reqs.values() if r.kind == kind),
            key=lambda r: (first(r, sys_x), _key(r.id)),
        )
        for kind in ("SW", "HW", "MECH")
    ]
    order = {r.id: i for i, r in enumerate(sys_reqs + [r for g in domain for r in g])}
    cases_sorted = sorted(
        tcs.values(),
        key=lambda c: (min((order.get(v, 10**6) for v in c.verifies), default=10**6), c.id),
    )
    pos: dict[str, tuple[float, float]] = {}

    def place(items: Sequence[Req | Case], x0: float, width: float, gap: float) -> float:
        for r in items:
            pos[r.id] = (x0, width)
            x0 += width + gap
        return x0

    place(needs, 0, _spread(len(needs), 3), 3)
    place(sys_reqs, 0, _spread(len(sys_reqs), 3), 3)
    w = _spread(sum(len(g) for g in domain), 3, groups=3)
    x = 0.0
    group_x = []
    for group in domain:
        group_x.append(x)
        x = place(group, x, w, 3) - 3 + FLOW_GROUP_GAP
    place(cases_sorted, 0, _spread(len(cases_sorted), 2), 2)
    return Layout(needs, sys_reqs, domain, cases_sorted, pos, group_x)


def _row_of(rid: str) -> str:
    if rid.startswith("TC-"):
        return "TC"
    kind = rid.split("-", maxsplit=1)[0]
    return kind if kind in ("NEED", "SYS") else "DOM"


def _flow_edges(
    reqs: dict[str, Req], tcs: dict[str, Case], links: dict[str, list[str]], lay: Layout
) -> str:
    pairs = [(p, r.id) for r in reqs.values() for p in r.parents if p in reqs]
    pairs += [(rid, t) for rid, ids in links.items() for t in ids if t in tcs]
    out = []
    for p, c in pairs:
        if p not in lay.pos or c not in lay.pos or _row_of(p) == _row_of(c):
            continue
        px, pw = lay.pos[p]
        cx, cw = lay.pos[c]
        y1 = FLOW_ROWS[_row_of(p)] + FLOW_CELL
        y2 = FLOW_ROWS[_row_of(c)]
        x1, x2, ym = px + pw / 2, cx + cw / 2, (y1 + y2) / 2
        skip = " e-skip" if _row_of(c) == "TC" and _row_of(p) == "SYS" else ""
        out.append(
            f'<path class="e{skip}" data-p="{esc(p)}" data-c="{esc(c)}" '
            f'd="M{x1:.1f},{y1} C{x1:.1f},{ym:.1f} {x2:.1f},{ym:.1f} {x2:.1f},{y2}"/>'
        )
    return "".join(out)


def _flow_cells(lay: Layout) -> str:
    out = []

    def cell(rid: str, title: str, href: str, css: str) -> None:
        # the label is shown by lab.js (data-title); the link keeps an aria-label for readers
        x, w = lay.pos[rid]
        y = FLOW_ROWS[_row_of(rid)]
        out.append(
            f'<a class="n {esc(css)}" data-id="{esc(rid)}" data-title="{esc(title)}" '
            f'href="{esc(href)}" aria-label="{esc(rid)} {esc(title)}">'
            f'<rect x="{x:.1f}" y="{y}" width="{w:.1f}" height="{FLOW_CELL}" rx="3"/></a>'
        )

    for r in lay.needs + lay.sys_reqs + [r for g in lay.domain for r in g]:
        word = r.status if r.status in ("approved", "draft") else "other"
        cell(r.id, f"{r.title}|{r.status.capitalize()}", r.href, f"s-{word} k-{r.kind.lower()}")
    said = {"pass": "evidence recorded", "written": "procedure written", "tbd": "procedure to do"}
    for c in lay.cases:
        state = "pass" if c.evidence_state == "pass" else c.procedure_state
        cell(
            c.id,
            f"{c.title}|{said[state].capitalize()}",
            f"../tests/{c.page}.html#{c.anchor}",
            f"t-{state}",
        )
    return "".join(out)


def _flow_labels(lay: Layout) -> str:
    def text(name: str, count: int, x: float, row: str) -> str:
        return (
            f'<text class="fl" x="{x:.1f}" y="{FLOW_ROWS[row] - 12}">'
            f'<tspan class="fl-n">{count}</tspan> {esc(name)}</text>'
        )

    out = [
        text(FLOW_LABEL["NEED"], len(lay.needs), 0, "NEED"),
        text(FLOW_LABEL["SYS"], len(lay.sys_reqs), 0, "SYS"),
        text(FLOW_LABEL["TC"], len(lay.cases), 0, "TC"),
    ]
    for kind, group, gx in zip(("SW", "HW", "MECH"), lay.domain, lay.group_x, strict=True):
        out.append(text(FLOW_LABEL[kind], len(group), gx, "DOM"))
    relation = {"NEED": "is met by", "SYS": "is built by", "DOM": "is verified by"}
    out += [
        f'<text class="fl-rel" x="{FLOW_W}" y="{FLOW_ROWS[k] + FLOW_CELL + 22}" '
        f'text-anchor="end">{esc(t)}</text>'
        for k, t in relation.items()
    ]
    return "".join(out)


def flow(reqs: dict[str, Req], tcs: dict[str, Case], links: dict[str, list[str]]) -> str:
    """Every requirement and test case as one cell, in rows by level, with a line for each link.

    Pointing at a cell lights its ancestors and its descendants (lab.js)."""
    lay = _layout(reqs, tcs)
    svg = (
        f'<svg viewBox="0 0 {FLOW_W} {FLOW_H}" role="group" '
        'aria-label="Every requirement and test case as one cell, joined to its parent">'
        f'<g class="edges">{_flow_edges(reqs, tcs, links, lay)}</g>'
        f'<g class="cells">{_flow_cells(lay)}</g><g class="labels">{_flow_labels(lay)}</g></svg>'
    )
    legend = (
        '<p class="flow-legend">'
        '<span><i class="s-approved"></i>Approved</span>'
        '<span><i class="s-draft"></i>Draft</span>'
        '<span><i class="s-other"></i>Other</span>'
        '<span class="sep"></span>'
        '<span><i class="t-pass"></i>Test with evidence</span>'
        '<span><i class="t-written"></i>Procedure written</span>'
        '<span><i class="t-tbd"></i>Procedure to do</span></p>'
    )
    return f'<div class="flow">{legend}{svg}</div>'


def coverage(reqs: dict[str, Req], tcs: dict[str, Case], links: dict[str, list[str]]) -> str:
    kids = children(reqs)
    needs = [r for r in reqs.values() if r.kind == "NEED"]
    sys_reqs = [r for r in reqs.values() if r.kind == "SYS"]
    domain = [r for r in reqs.values() if r.kind in ("SW", "HW", "MECH")]
    need_free = [r for r in needs if not any(c.startswith("SYS-") for c in kids[r.id])]
    sys_free = [r for r in sys_reqs if not any(c[:2] in ("SW", "HW", "ME") for c in kids[r.id])]
    no_test = [r for r in sys_reqs + domain if not links[r.id]]
    case_list = list(tcs.values())
    written = [c for c in case_list if c.procedure_state == "written"]
    automated = [c for c in case_list if c.automated_state == "yes"]
    passed = [c for c in case_list if c.evidence_state == "pass"]
    tiles = [
        _tile(len(reqs), "requirements and needs"),
        _tile(len(needs) - len(need_free), "needs with a system requirement"),
        _tile(len(need_free), "needs without one yet"),
        _tile(len(sys_reqs) - len(sys_free), "system requirements with a domain requirement"),
        _tile(len(sys_reqs) + len(domain) - len(no_test), "requirements with a test case"),
        _tile(len(no_test), "requirements without a test case"),
        _tile(len(case_list), "test cases"),
        _tile(len(written), "test cases with a written procedure"),
        _tile(len(automated), "test cases that run automatically"),
        _tile(len(passed), "test cases with a recorded pass"),
    ]
    return '<div class="req-tiles">' + "".join(tiles) + "</div>"


def tree(reqs: dict[str, Req], tcs: dict[str, Case], links: dict[str, list[str]]) -> str:
    """Each need with its system requirements, their domain requirements and the test cases."""
    kids = children(reqs)

    def chips(r: Req) -> str:
        out = [_chip("Status", r.status.capitalize(), f"req-status-{r.status}")]
        if r.priority:
            out.append(_chip("Priority", r.priority.capitalize(), f"req-priority-{r.priority}"))
        return "".join(out)

    def tc_row(r: Req) -> str:
        if r.kind == "NEED":
            return ""
        ids = links.get(r.id, [])
        if not ids:
            return '<span class="hier-no-test">no test case</span>'
        return "".join(_tc_link("../", tcs[t]) for t in ids if t in tcs)

    opened: set[str] = set()

    def node(r: Req, via: str, seen: tuple[str, ...]) -> str:
        # a requirement opens its children once; under a second parent it is a plain row
        sub = [c for c in kids[r.id] if c not in seen] if r.id not in opened else []
        opened.add(r.id)
        head = (
            f'<span class="hier-id">{_link("", r)}</span>'
            f'<span class="hier-title">{esc(r.title)}</span>'
            f'<span class="hier-chips">{chips(r)}</span>'
            f'<span class="hier-tests">{tc_row(r)}</span>'
        )
        other = [p for p in r.parents if p != via and p in reqs]
        if other:
            head += (
                '<span class="hier-also">also under '
                + ", ".join(_link("", reqs[p]) for p in other)
                + "</span>"
            )
        cls = f"hier-node hier-{r.kind.lower()}"
        if not sub:
            return f'<li class="{cls}"><div class="hier-row">{head}</div></li>'
        inner = "".join(node(reqs[c], r.id, seen + (r.id,)) for c in sub)
        return (
            f'<li class="{cls}"><details open><summary class="hier-row">{head}'
            f'<span class="hier-n">{len(sub)}</span></summary><ul>{inner}</ul></details></li>'
        )

    roots = [r for r in sorted(reqs.values(), key=lambda r: _key(r.id)) if r.kind == "NEED"]
    items = "".join(node(r, "", ()) for r in roots)
    return f'<ul class="hier-tree">{items}</ul>'


def unreached(reqs: dict[str, Req]) -> list[str]:
    """Requirements that no chain of parents leads back to a need."""
    kids = children(reqs)
    todo = [r.id for r in reqs.values() if r.kind == "NEED"]
    seen = set(todo)
    while todo:
        for c in kids[todo.pop()]:
            if c not in seen:
                seen.add(c)
                todo.append(c)
    return sorted((i for i in reqs if i not in seen), key=_key)


def orphans(reqs: dict[str, Req], tcs: dict[str, Case], links: dict[str, list[str]]) -> str:
    rows = ["| Gap | Entries |", "|---|---|"]

    def row(label: str, items: list[str]) -> None:
        shown = ", ".join(items) if items else "none"
        rows.append(f"| {label} | {shown} |")

    kids = children(reqs)

    def link(i: str) -> str:
        return f"[{i}]({reqs[i].page}.md#{reqs[i].anchor})"

    row(
        "Need without a system requirement",
        [link(r.id) for r in reqs.values() if r.kind == "NEED" and not kids[r.id]],
    )
    row(
        "System requirement without a domain requirement",
        [
            link(r.id)
            for r in reqs.values()
            if r.kind == "SYS" and not any(c[:2] in ("SW", "HW", "ME") for c in kids[r.id])
        ],
    )
    row(
        "Requirement without a test case",
        [link(r.id) for r in reqs.values() if r.kind != "NEED" and not links[r.id]],
    )
    row("Requirement that no need leads to", [link(i) for i in unreached(reqs)])
    row(
        "Test case that verifies no requirement",
        [f"`{c.id}`" for c in tcs.values() if not c.verifies],
    )
    return "\n".join(rows) + "\n"


def overview(reqs: dict[str, Req], tcs: dict[str, Case]) -> str:
    links = tests_of(reqs, tcs)
    return (
        flow(reqs, tcs, links)
        + "\n\n<!--split-->\n"
        + coverage(reqs, tcs, links)
        + "\n\n<!--split-->\n"
        + tree(reqs, tcs, links)
        + "\n\n<!--split-->\n"
        + orphans(reqs, tcs, links)
    )


# ---------------------------------------------------------------- test pages

CASE_CHIPS = ("Level", "Procedure", "Automated", "Evidence")
SHORT_VALUE = 3  # words; a longer value stays on the page as text


def case_chips(case: Case) -> str:
    level = case.level.split(",")[0].split(" (")[0].strip() or "?"
    chips = [
        _chip("Level", level, "tc-chip-level"),
        _chip(
            "Procedure",
            "Written" if case.procedure_state == "written" else "To do",
            f"tc-procedure-{case.procedure_state}",
        ),
        _chip(
            "Automated",
            {"yes": "Yes", "no": "No", "tbd": "To do"}[case.automated_state],
            f"tc-automated-{case.automated_state}",
        ),
        _chip(
            "Evidence",
            {"pass": "Pass", "report": "Report", "open": "None yet"}[case.evidence_state],
            f"tc-evidence-{case.evidence_state}",
        ),
    ]
    return '<p class="req-chips">' + " ".join(chips) + "</p>"


def _drop_chip_fields(block: str) -> str:
    """The chips show Level, Procedure, Automated and Evidence. A short value is not repeated as a
    bullet; a long one (a procedure, a report name) stays on the page."""
    kept = []
    for line in block.split("\n"):
        m = FIELD.match(line)
        short = m is not None and len(m.group(2).split()) <= SHORT_VALUE
        if m and m.group(1) in CASE_CHIPS and short:
            continue
        kept.append(line)
    return "\n".join(kept)


INCIDENT = re.compile(r"\b(incident|intervention)", re.I)
BOUNDARY = "it is not a safety-rated alarm"


def boundary_note(section: str) -> str:
    """SYS-049: a site section that names incident or intervention use states the claim boundary.

    A test case may describe such a check; the copy then carries the sentence, as every other
    page of the site does."""
    flat = " ".join(section.split()).lower()
    if INCIDENT.search(section) and BOUNDARY not in flat:
        return "\n\n*Lumnal is an indicator. It is not a safety-rated alarm (SYS-049).*\n"
    return ""


def arrange_cases(text: str, tcs: dict[str, Case], reqs: dict[str, Req]) -> str:
    """The test case file without its top heading, one level up, chips under each heading, links
    from a requirement ID to its entry (relative to the tests folder of the site)."""
    lines = text.split("\n")
    if lines and lines[0].startswith("# "):
        lines = lines[1:]
    text = "\n".join(lines).lstrip("\n")
    text = re.sub(r"(?m)^(#{2,6}) ", lambda m: "#" * max(2, len(m.group(1)) - 1) + " ", text)
    parts = re.split(r"(?m)^(?=## +TC-\d{3}\b)", text)
    out = [parts[0]]
    for part in parts[1:]:
        head, _, rest = part.partition("\n")
        tid = TC_ID.search(head)
        case = tcs.get(tid.group(1)) if tid else None
        chip = case_chips(case) if case else ""
        if case:
            rest = _drop_chip_fields(rest)
        section = head + "\n\n" + chip + "\n\n" + rest.lstrip("\n")
        out.append(section + boundary_note(section))
    joined = "".join(out)
    urls = {rid: f"../requirements/{r.page}.md#{r.anchor}" for rid, r in reqs.items()}
    tc_urls = {tid: f"{c.page}.md#{c.anchor}" for tid, c in tcs.items()}
    joined = refs.link_text(joined, urls, REQ_ID)
    return refs.link_text(joined, tc_urls, TC_ID)


def case_tiles(tcs: dict[str, Case]) -> str:
    case_list = list(tcs.values())

    def n(pred: Callable[[Case], bool]) -> int:
        return sum(1 for c in case_list if pred(c))

    written = n(lambda c: c.procedure_state == "written")
    automated = n(lambda c: c.automated_state == "yes")
    passed = n(lambda c: c.evidence_state == "pass")
    tiles = [
        _tile(len(case_list), "test cases"),
        _tile(written, "with a written procedure"),
        _tile(len(case_list) - written, "with the procedure still to do"),
        _tile(automated, "that run automatically"),
        _tile(passed, "with a recorded pass"),
        _tile(n(lambda c: c.evidence_state == "open"), "with no evidence yet"),
    ]
    bar = _bar(
        [
            ("tc-bar-pass", passed, "Pass recorded"),
            ("tc-bar-written", written - passed, "Procedure written, no pass yet"),
            ("tc-bar-tbd", len(case_list) - written, "Procedure to do"),
        ]
    )
    return '<div class="req-tiles">' + "".join(tiles) + "</div>\n\n" + bar + "\n"


def case_summary(tcs: dict[str, Case]) -> str:
    rows = [
        "| Page | Test cases | Procedure written | Run automatically | Recorded pass |",
        "|---|---|---|---|---|",
    ]
    for name, (page, title, _) in TC_FILES.items():
        group = [c for c in tcs.values() if c.file == name]
        written = sum(1 for c in group if c.procedure_state == "written")
        auto = sum(1 for c in group if c.automated_state == "yes")
        passed = sum(1 for c in group if c.evidence_state == "pass")
        rows.append(f"| [{title}]({page}.md) | {len(group)} | {written} | {auto} | {passed} |")
    return "\n".join(rows) + "\n"


def case_matrix(reqs: dict[str, Req], tcs: dict[str, Case]) -> str:
    """Every requirement that has a verification, with its test cases and their state."""
    links = tests_of(reqs, tcs)
    rows = ["| Requirement | Title | Test cases |", "|---|---|---|"]
    for rid in sorted(reqs, key=_key):
        r = reqs[rid]
        if r.kind == "NEED":
            continue
        cells = []
        for t in links[rid]:
            c = tcs.get(t)
            if c is None:
                continue
            mark = "" if c.procedure_state == "written" else " (to do)"
            cells.append(f"[{t}]({c.page}.md#{c.anchor}){mark}")
        rows.append(
            f"| [{rid}](../requirements/{r.page}.md#{r.anchor}) | {r.title} | "
            + (", ".join(cells) if cells else "none")
            + " |"
        )
    return "\n".join(rows) + "\n"


# ---------------------------------------------------------------- the requirement pages


def case_urls(tcs: dict[str, Case]) -> dict[str, str]:
    """TC ID -> its entry on the test pages, relative to the requirement pages."""
    return {tid: f"../tests/{c.page}.md#{c.anchor}" for tid, c in tcs.items()}


def generate(
    out: Path = GEN,
    req_src: Path = REQ_SRC,
    tc_src: Path = TC_SRC,
) -> None:
    reqs = requirements(req_src)
    tcs = cases(tc_src)
    req_out = out / "requirements"
    tc_out = out / "tests"
    req_out.mkdir(parents=True, exist_ok=True)
    tc_out.mkdir(parents=True, exist_ok=True)
    pieces = overview(reqs, tcs).split("<!--split-->\n")
    (req_out / "overview-layers.md").write_text(pieces[0], encoding="utf-8")
    (req_out / "overview-coverage.md").write_text(pieces[1], encoding="utf-8")
    (req_out / "overview-tree.md").write_text(pieces[2], encoding="utf-8")
    (req_out / "overview-gaps.md").write_text(pieces[3], encoding="utf-8")
    for name in TC_FILES:
        text = (tc_src / name).read_text(encoding="utf-8")
        (tc_out / name).write_text(arrange_cases(text, tcs, reqs), encoding="utf-8")
    (tc_out / "tiles.md").write_text(case_tiles(tcs), encoding="utf-8")
    (tc_out / "summary.md").write_text(case_summary(tcs), encoding="utf-8")
    (tc_out / "matrix.md").write_text(case_matrix(reqs, tcs), encoding="utf-8")


if __name__ == "__main__":
    generate()
    r, t = requirements(), cases()
    print(f"trace: {len(r)} requirements, {len(t)} test cases -> {GEN}")
    sys.exit(0)
