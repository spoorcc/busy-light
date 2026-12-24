#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""The compliance file on the documentation site (plan 33, SYS-054).

generate() writes the text of every page into docs/site/_generated/compliance/ at each build: the
controlled documents with their references as links, one sheet per part of the product, and the
drawings. The committed pages in docs/site/compliance/ only include that text; this program writes
them, and --check fails when one is missing or out of date.

Usage:
  python3 -I scripts/docs_compliance.py          write the stub pages
  python3 -I scripts/docs_compliance.py --check  exit 1 when a stub page is missing or out of date
"""

from __future__ import annotations

import argparse
import html
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import docs_compliance_art as draw  # noqa: E402
import docs_compliance_data as dc  # noqa: E402
import docs_registers as registers  # noqa: E402
import docs_requirement_refs as refs  # noqa: E402
import docs_requirements as reqpages  # noqa: E402

SITE = dc.ROOT / "docs" / "site"
PAGES = SITE / "compliance"
OUT = SITE / "_generated" / "compliance"
REPOSITORY = "https://github.com/spoorcc/busy-light"
PDF_NAME = "lumnal-compliance-file.pdf"
STATE_WORD = {"gap": "Gap", "planned": "Planned", "na": "Not applicable"}

# a plain list of the pages that exist as stubs only
FILE_DIR, PART_DIR = "file", "parts"


class SiteLinks:
    """URLs as the site needs them, seen from a page `base` below docs/site/compliance/."""

    def __init__(self, model: dc.Model, up: str) -> None:
        self.model = model
        self.up = up  # "" on the start page, "../" on a sheet or a document
        top = f"{up}../reference"
        self.ids = {
            rid: f"{top}/requirements/{page}#{anchor}"
            for rid, (_, page, anchor) in refs.requirements().items()
        }
        self.ids |= {
            tc: f"{top}/tests/{url.removeprefix('../tests/')}"
            for tc, url in reqpages.case_urls().items()
        }
        self.ids |= registers.risk_urls(top)
        for path in sorted((dc.ROOT / "docs" / "decisions").glob("ADR-*.md")):
            self.ids[path.name[:8]] = "repo:" + path.relative_to(dc.ROOT).as_posix()

    def __call__(self, kind: str, name: str, anchor: str) -> str | None:
        if kind == "id":
            return self.ids.get(name)
        if kind == "repo":
            return f"repo:{name}"
        if kind == "issue":
            return f"{REPOSITORY}/issues/{name}"
        page = f"{self.up}{FILE_DIR}/{self.model.docs[name].page}"
        if kind == "row":  # an anchor on a table line: the link check of Sphinx does not see it
            return f"evidence:{page}.html#{anchor}"
        return f"{page}.md" + (f"#{anchor}" if anchor else "")

    def html(self, kind: str, name: str, anchor: str = "") -> str:
        """The same target for plain HTML and for a drawing."""
        url = self(kind, name, anchor) or ""
        return url.removeprefix("evidence:").replace(".md", ".html")

    def line(self, lid: str) -> str:
        """The table line of a hazard, asset, entry point, threat or mechanism."""
        return self.html("row", dc.HOME[lid[0]], lid.lower())

    def part(self, part: dc.Part) -> str:
        return f"{self.up}{PART_DIR}/{part.page}.html"


def raw(body: str) -> str:
    return "```{raw} html\n" + body + "\n```\n"


def figure_html(name: str, model: dc.Model, href: SiteLinks) -> str:
    return (
        f'<figure class="sheet-figure">{draw.figure(name, model, href.line)}'
        f"<figcaption>{html.escape(draw.CAPTIONS[name])} "
        "Not part of the controlled text.</figcaption></figure>"
    )


# ---- a controlled document -------------------------------------------------------------------


def with_figures(doc: dc.Doc, text: str, figures: dict[str, str], model: dc.Model) -> str:
    """Each figure at the end of the section that it is drawn from."""
    for name, body in figures.items():
        spec = model.nav["figures"][name]
        if spec["doc"] != doc.key:
            continue
        title = dc.heading(doc, spec["after"])
        start = re.search(rf"(?m)^#+ +{re.escape(title)}$", text)
        if start is None:
            raise dc.NavigationError(f"{doc.key}: no heading {title!r}")
        nxt = re.search(r"(?m)^#{1,4} ", text[start.end() :])
        at = start.end() + nxt.start() if nxt else len(text)
        text = f"{text[:at].rstrip()}\n\n{body}\n\n{text[at:]}"
    return text


def controlled(doc: dc.Doc, model: dc.Model, to: dc.Target) -> str:
    """The words of the file with anchors and links; only a file name changes, to its title."""
    text = dc.row_anchors(doc, dc.link(doc.text, doc, to, model.docs))
    if doc.key == dc.ISSUE_DOC:
        text = re.sub(r"(</span>)#(\d+) \|", lambda m: _issue_cell(m, to), text)
    return re.sub(r"~~(.+?)~~", r"<s>\1</s>", text)


def _issue_cell(m: re.Match[str], to: dc.Target) -> str:
    return f"{m.group(1)}[#{m.group(2)}]({to('issue', m.group(2), '')}) |"


def parts_of(doc: dc.Doc, model: dc.Model) -> list[dc.Part]:
    return [p for p in model.parts if any(k == doc.key for k, _ in p.read)]


def document_page(doc: dc.Doc, model: dc.Model) -> str:
    to = SiteLinks(model, "../")
    figures = {n: raw(figure_html(n, model, to)) for n in model.nav["figures"]}
    text = with_figures(doc, controlled(doc, model, to), figures, model)
    head, rest = text.split("\n", 1)
    users = ", ".join(
        f"[{p.number} {p.title}](../{PART_DIR}/{p.page}.md)" for p in parts_of(doc, model)
    )
    strip = (
        ":::{container} doc-strip\n"
        f"Section {doc.section} · {doc.status} · copied from the controlled file "
        f"[{doc.path.name}](repo:{doc.rel})"
        + (f" · used by part {users}" if users else "")
        + "\n:::\n"
    )
    return f"{head}\n\n{strip}\n{rest}"


# ---- a part sheet ----------------------------------------------------------------------------


def _state(row: dc.Row) -> str:
    return f'<span class="state {row.state}">{STATE_WORD[row.state]}</span>'


def _cell(text: str) -> str:
    return text.replace("\n", " ")


def hazard_table(part: dc.Part, to: SiteLinks, link: dc.Doc, model: dc.Model) -> str:
    lines = ["| Risk | What can happen | What must stop it | Proof |", "|---|---|---|---|"]
    for h in part.hazards:
        goal = f"target {h.target[0] * h.target[1]}" if h.target else "no target yet"
        score = f"{h.initial[0] * h.initial[1]} {h.level.lower()}, {goal}"
        first = f"{draw.risk_mark(h)}[{h.hid}]({to('row', dc.RISK_DOC, h.hid.lower())})<br>{score}"
        cells = [dc.link(c, link, to, model.docs) for c in (h.text, h.controls, h.tests)]
        lines.append(f"| {first} | {_cell(cells[0])} | {_cell(cells[1])} | {_cell(cells[2])} |")
    return "\n".join(lines)


def threat_table(part: dc.Part, to: SiteLinks, model: dc.Model) -> str:
    doc = model.docs[dc.CYBER_DOC]
    lines = [
        "| Risk | What an attacker can do | From where | What must stop it |",
        "|---|---|---|---|",
    ]
    for t in part.threats:
        goal = f"target {t.target[0] * t.target[1]}" if t.target else "decision open"
        score = f"{t.initial[0] * t.initial[1]} {t.level.lower()}, {goal}"
        first = f"{draw.risk_mark(t)}[{t.hid}]({to('row', dc.CYBER_DOC, t.hid.lower())})<br>{score}"
        stops = "; ".join(
            f"[{model.security.mechanisms[m].text}]({to('row', dc.MECH_DOC, m.lower())})"
            for m in t.mechanisms
        )
        text = _cell(dc.link(t.text, doc, to, model.docs))
        lines.append(f"| {first} | {text} | {model.security.reach(t)} | {stops} |")
    return "\n".join(lines)


def law_table(part: dc.Part, to: SiteLinks, link: dc.Doc, model: dc.Model) -> str:
    lines = ["| The law asks | Carried by | Standard or article | State |", "|---|---|---|---|"]
    for r in part.rows:
        name = f"[{r.requirement}]({to('row', dc.CHECK_DOC, r.key)})"
        rest = re.sub(r"^(?:Gap|Planned|N/A)(?: today)?:? ?", "", r.status)
        cells = [dc.link(c, link, to, model.docs) for c in (r.carried, r.standard, rest)]
        lines.append(f"| {name} | {cells[0]} | {cells[1]} | {_state(r)} {cells[2]} |")
    return "\n".join(lines)


def issue_table(part: dc.Part, to: SiteLinks) -> str:
    lines = ["| Open point | Who | Needed before |", "|---|---|---|"]
    for i in part.issues:
        label = f"[#{i.number}]({to('row', dc.ISSUE_DOC, f'issue-{i.number}')}) {i.point}"
        lines.append(f"| {label} | {i.who} | {i.before} |")
    return "\n".join(lines)


def part_page(part: dc.Part, model: dc.Model) -> str:
    to = SiteLinks(model, "../")
    risk, check = model.docs[dc.RISK_DOC], model.docs[dc.CHECK_DOC]
    out = [
        f"# {part.number} {part.title}",
        "",
        part.lead,
        "",
        raw(f'<figure class="sheet-figure">{draw.exploded(model, to.part, part.key)}</figure>'),
    ]
    for name in part.figures:
        out += [raw(figure_html(name, model, to))]
    if part.hazards:
        out += ["## What can go wrong", "", hazard_table(part, to, risk, model), ""]
    if part.threats:
        out += ["## What an attacker can do", "", threat_table(part, to, model), ""]
    out += ["## What the law asks", "", law_table(part, to, check, model), ""]
    if part.issues:
        out += ["## What is still open", "", issue_table(part, to), ""]
    out += ["## Read the full text", ""]
    for key, title in part.read:
        doc = model.docs[key]
        out.append(f"- [{doc.title}: {dc.plain(title)}]({to('doc', key, dc.anchor(title))})")
    return "\n".join(out)


# ---- the start page and the assessor's page --------------------------------------------------


def questions(model: dc.Model, to: SiteLinks) -> str:
    items = []
    for q in model.nav["questions"]:
        if "hazard" in q:
            h = model.hazards[q["hazard"]]
            goal = (
                f"The target is {h.target[0] * h.target[1]}."
                if h.target
                else "It has no target yet."
            )
            text = f"Rated {h.level.lower()} today, {h.initial[0] * h.initial[1]} of 25. {goal}"
            url = to.line(h.hid)
        else:
            key, start = q["read"]
            text = dc.answer(q, model.docs)
            url = to.html("doc", key, dc.anchor(dc.heading(model.docs[key], start)))
        items.append(
            f'<li><a href="{url}"><strong>{html.escape(q["ask"])}</strong>'
            f"<span>{html.escape(text)}</span></a></li>"
        )
    return '<ul class="ask">' + "".join(items) + "</ul>"


def part_list(model: dc.Model, to: SiteLinks) -> str:
    """The balloons as a list, for a narrow screen where the drawing has no room for words."""
    items = "".join(
        f'<li><a href="{to.part(p)}"><b>{p.number}</b> <strong>{html.escape(p.title)}</strong>'
        f"<span>{html.escape(draw.tally(p))}</span></a></li>"
        for p in model.parts
    )
    return f'<ul class="narrow-list">{items}</ul>'


def section_list(model: dc.Model, to: SiteLinks) -> str:
    items = "".join(
        f'<li><a href="{section_url(s["nr"], model, to)}"><b>{s["nr"]}</b> '
        f"<strong>{html.escape(s['title'])}</strong></a></li>"
        for s in model.nav["sections"]
    )
    return f'<ul class="narrow-list">{items}</ul>'


def section_url(nr: str, model: dc.Model, to: SiteLinks) -> str:
    """The first document of a section; an empty section opens the index of the file."""
    key = next((d.key for d in model.docs.values() if d.section == nr), "INDEX")
    return to.html("doc", key)


def assessor(model: dc.Model, to: SiteLinks) -> str:
    """The two lists that a notified body works through, copied from the dossier."""
    doc = model.docs["notified-body-dossier"]
    text = dc.link(doc.text, doc, to, model.docs)
    out = []
    for number, title in (
        ("3", "The technical documentation, RED Annex V"),
        ("2", "The application, RED Annex III"),
    ):
        name = dc.heading(doc, number)
        body = text.split(f"## {name}\n", 1)[1].split("\n## ", 1)[0].strip()
        out += [f"## {title}", "", body, ""]
    return "\n".join(out)


def register(model: dc.Model, to: SiteLinks) -> str:
    lines = ["| Section | Document | Status |", "|---|---|---|"]
    names = {s["nr"]: s["title"] for s in model.nav["sections"]}
    for nr, title in names.items():
        inside = [d for d in model.docs.values() if d.section == nr]
        if not inside:
            lines.append(
                f"| {nr} {title} | none yet: see the [index]({to('doc', 'INDEX', '')}) | Open |"
            )
        for d in inside:
            lines.append(f"| {nr} {title} | [{d.title}]({to('doc', d.key, '')}) | {d.status} |")
    return "\n".join(lines)


def generate(out: Path = OUT) -> dc.Model:
    model = dc.load()
    out.mkdir(parents=True, exist_ok=True)
    here = SiteLinks(model, "")
    files = {f"file-{d.page}": document_page(d, model) for d in model.docs.values()}
    files |= {f"part-{p.page}": part_page(p, model) for p in model.parts}

    def fig(body: str, caption: str) -> str:
        return raw(
            f'<figure class="sheet-figure">{body}<figcaption>{caption}</figcaption></figure>'
        )

    files["exploded"] = fig(
        draw.exploded(model, here.part),
        "Exploded view, about to scale. The board and the housing come from the design files of the "
        "prototype. The label, the mount, the box and the manual are not designed yet.",
    )
    files["part-list"] = raw(part_list(model, here))
    files["stack"] = fig(
        draw.stack(model, lambda nr: section_url(nr, model, here)),
        "Each layer is as thick as its text is long.",
    ) + raw(section_list(model, here))
    files["timeline"] = fig(
        draw.timeline(model), "Filled dot: the date has passed. Open dot: ahead."
    )
    files["state"] = f"This is a draft. {model.says} No page states that Lumnal is compliant."
    files["questions"] = raw(questions(model, here))
    files["assessor"] = assessor(model, here)
    files["register"] = register(model, here)
    files["print"] = raw(f'<p><a href="{PDF_NAME}">Print file (PDF, A4)</a></p>')
    for name, text in files.items():
        (out / f"{name}.md").write_text(text.rstrip() + "\n", encoding="utf-8")
    return model


# ---- the committed stub pages ----------------------------------------------------------------


def stubs(model: dc.Model) -> dict[Path, str]:
    note = "% Written by scripts/docs_compliance.py. The text comes from the controlled file.\n\n"

    def stub(name: str) -> str:
        return f"{note}```{{include}} ../../_generated/compliance/{name}.md\n```\n"

    out = {PAGES / PART_DIR / f"{p.page}.md": stub(f"part-{p.page}") for p in model.parts}
    out |= {PAGES / FILE_DIR / f"{d.page}.md": stub(f"file-{d.page}") for d in model.docs.values()}
    return out


def run(check: bool) -> int:
    try:
        model = dc.load()
        want = stubs(model)
        for part in model.parts:
            draw.balloon(part, "", current=False)
    except dc.NavigationError as problem:
        print(f"The map does not fit the controlled files.\n  {problem}")
        print(f"Edit {dc.NAV.relative_to(dc.ROOT)}, then run this program again.")
        return 1
    have = {p for d in (FILE_DIR, PART_DIR) for p in (PAGES / d).glob("*.md")}
    stale = [p for p, text in want.items() if not p.is_file() or p.read_text("utf-8") != text]
    stale += sorted(have - set(want))
    if check:
        if stale:
            print("compliance pages out of date:", *(p.name for p in stale), sep="\n  ")
            return 1
        print("compliance pages: up to date")
        return 0
    for path in have - set(want):
        path.unlink()
    for path, text in want.items():
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
    print(f"compliance pages: {len(want)} written")
    return 0


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true")
    return run(ap.parse_args().check)


if __name__ == "__main__":
    sys.exit(main())
