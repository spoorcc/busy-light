#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""The compliance file as one A4 document (plan 33, SYS-054).

It holds the controlled text of docs/regulatory/ in the order of the technical file, with a cover, a
finding guide, contents with page numbers, one divider sheet per section, and annexes with every
requirement, risk and test case that the file names. Chromium prints it. Chromium cannot put page
numbers in a contents list, so each chunk is printed once to count its pages, and the whole is
printed after that. The program fails when the total is not the sum.

Needs scripts/requirements-docs.txt (markdown-it-py, playwright). Usage:
  python3 scripts/build_compliance_pdf.py [--out build/lumnal-compliance-file.pdf]
"""

from __future__ import annotations

import argparse
import hashlib
import html
import os
import re
import subprocess
import sys
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import docs_compliance as view  # noqa: E402
import docs_compliance_art as draw  # noqa: E402
import docs_compliance_data as dc  # noqa: E402
import docs_requirement_refs as refs  # noqa: E402
from markdown_it import MarkdownIt  # noqa: E402
from playwright.sync_api import sync_playwright  # noqa: E402

DEFAULT = dc.ROOT / "build" / view.PDF_NAME
STATIC = view.SITE / "_static"
ANNEXES = (
    ("A", "Requirements named in this file", r"NEED|SYS|SW|HW|MECH", "docs/requirements", "*.md"),
    ("B", "Risks named in this file", "RISK", "docs/risk", "risk-register.md"),
    ("C", "Test cases named in this file", "TC", "docs/verification", "test-cases-*.md"),
)
ID = re.compile(r"\b((?:NEED|SYS|SW|HW|MECH|TC|RISK)-\d{3})\b")
MD = MarkdownIt("commonmark", {"html": True}).enable("table")
esc = html.escape


@dataclass(frozen=True)
class Chunk:
    """A piece that starts on a new sheet."""

    key: str
    head: str  # the running header
    tab: str  # the thumb tab: a section number, an annex letter or nothing
    body: Callable[[dict[str, int]], str]  # page numbers -> HTML
    cls: str = ""


def git(*args: str) -> str:
    run = subprocess.run(
        ["git", "-C", str(dc.ROOT), *args], capture_output=True, text=True, check=False
    )
    return run.stdout.strip()


# ---- text ------------------------------------------------------------------------------------


def entries(folder: str, pattern: str) -> dict[str, str]:
    """ID -> its entry, for a register whose entries are headings with an ID."""
    out: dict[str, str] = {}
    for path in sorted((dc.ROOT / folder).glob(pattern)):
        parts = re.split(r"(?m)^(?=#{1,4} )", path.read_text(encoding="utf-8"))
        for part in parts:
            m = re.match(rf"#+ +{ID.pattern}", part)
            if m:
                out[m.group(1)] = part
    return out


def named(model: dc.Model) -> dict[str, list[str]]:
    """Annex letter -> the IDs that the controlled files name and a register defines."""
    text = "\n".join(d.text for d in model.docs.values())
    found = set(ID.findall(text))
    for a, b in re.findall(rf"{ID.pattern} to {ID.pattern}", text):  # MECH-007 to MECH-011
        kind, first = a.rsplit("-", 1)
        found |= {f"{kind}-{n:03d}" for n in range(int(first), int(b.rsplit("-", 1)[1]) + 1)}
    out = {}
    for letter, _, _, folder, pattern in ANNEXES:
        out[letter] = [i for i in entries(folder, pattern) if i in found]
    return out


class PrintLinks:
    """Links inside the document; a file outside it links to the repository at this commit."""

    def __init__(self, inside: set[str], commit: str) -> None:
        self.inside = inside
        self.commit = commit

    def __call__(self, kind: str, name: str, anchor: str) -> str | None:
        if kind == "id":
            return f"#{name.lower()}" if name in self.inside else None
        if kind == "row":
            return f"#{anchor}"
        if kind == "repo":
            return f"{view.REPOSITORY}/blob/{self.commit}/{name}"
        if kind == "issue":
            return f"{view.REPOSITORY}/issues/{name}"
        return f"#{name}--{anchor}" if anchor else f"#{name}"


def render(text: str, prefix: str) -> str:
    """Markdown to HTML with an anchor on each heading."""
    tokens = MD.parse(text)
    for i, t in enumerate(tokens):
        if t.type == "heading_open":
            t.attrSet("id", f"{prefix}--{refs.slug(dc.plain(tokens[i + 1].content))}")
    return str(MD.renderer.render(tokens, MD.options, {}))


def document(doc: dc.Doc, model: dc.Model, to: PrintLinks) -> str:
    text = view.controlled(doc, model, to)
    figures = {
        name: f'\n<figure class="sheet-figure">{draw.figure(name, model, lambda h: "#" + h.lower())}'
        f"<figcaption>{esc(draw.CAPTIONS[name])} Not part of the controlled text.</figcaption>"
        "</figure>\n"
        for name in model.nav["figures"]
    }
    return render(view.with_figures(doc, text, figures, model), doc.key)


def annex(letter: str, title: str, ids: list[str], source: dict[str, str], inside: set[str]) -> str:
    out = [f"<h1>Annex {letter}. {esc(title)}</h1>"]
    out.append(f"<p>{len(ids)} entries, copied from the registers of the project.</p>")
    urls = {i: f"#{i.lower()}" for i in inside}
    for i in ids:
        head, _, body = source[i].partition("\n")
        name = head.lstrip("# ").strip()
        text = refs.link_text(body.strip(), urls, ID)
        text = re.sub(r"\]\((?!#|https?:)[^)]*\)", "](#top)", text)  # links between source files
        out.append(f'<h3 id="{i.lower()}">{esc(name)}</h3>{MD.render(text)}')
    return "\n".join(out)


# ---- front matter ----------------------------------------------------------------------------


def cover(model: dc.Model, commit: str, dirty: bool) -> str:
    state = {k: s["value"] for k, s in model.nav["state"].items()}
    baseline = f"{commit[:12]}, {git('show', '-s', '--format=%cs', 'HEAD')}"
    rows = [
        ("Product", "Lumnal, type not defined"),
        ("Manufacturer", state["manufacturer"]),
        ("Status", model.status),
        ("Test evidence", state["evidence"]),
        ("Independent review", state["review"]),
        ("Assessed on", model.assessed),
        ("Baseline", baseline + (" with changes that are not committed" if dirty else "")),
        ("Source", f"docs/regulatory, {len(model.docs)} controlled documents"),
    ]
    body = "".join(f"<tr><th>{a}</th><td>{esc(b)}</td></tr>" for a, b in rows)
    return (
        '<h1 id="top">Compliance file</h1><p class="lead">Technical documentation of Lumnal for the '
        "European Union, in the order of the technical file</p>"
        '<div class="warn"><b>This is a draft, not a statement of conformity.</b>'
        f"{esc(model.says)} "
        "The electronic files in the repository are the controlled version. A print is a copy: compare "
        "the baseline before you use it.</div>"
        f"<table>{body}</table>"
    )


def guide(model: dc.Model, pages: dict[str, int], inside: set[str]) -> str:
    """The drawing and one line per part: where on paper its subjects stand."""

    def page(key: str) -> str:
        return f'<a href="#{key}">{pages.get(key, 0)}</a>'

    rows = []
    for p in model.parts:
        hazards = ", ".join(f'<a href="#{h.hid.lower()}">{h.hid}</a>' for h in p.hazards) or "--"
        issues = ", ".join(f'<a href="#issue-{i.number}">#{i.number}</a>' for i in p.issues) or "--"
        keys = dict.fromkeys(k for k, _ in p.read)
        read = "; ".join(f"{esc(model.docs[k].short)}, p. {page(k)}" for k in keys)
        rows.append(
            f'<tr id="part-{p.key}"><td><b>{p.number}</b></td><td><b>{esc(p.title)}</b></td>'
            f"<td>{hazards}</td><td>{issues}</td><td style='text-align:left;white-space:normal'>{read}</td></tr>"
        )
    return (
        "<h1>Find it by part</h1><p>Find the part in the drawing. The table gives its hazards, its open "
        f"points and the pages to read. Hazards are on page {page(dc.RISK_DOC)}, open points on page "
        f"{page(dc.ISSUE_DOC)}.</p>"
        f'<figure class="sheet-figure">{draw.exploded(model, lambda p: f"#part-{p.key}")}</figure>'
        "<table><thead><tr><th></th><th>Part</th><th>Hazards</th><th>Open points (issue)</th>"
        f"<th style='text-align:left'>Read</th></tr></thead><tbody>{''.join(rows)}</tbody></table>"
    )


def contents(model: dc.Model, pages: dict[str, int]) -> str:
    rows = []
    for s in model.nav["sections"]:
        rows.append(
            f'<tr class="section"><td>{s["nr"]}</td><td colspan="3"><a href="#section-{s["nr"]}">'
            f"{esc(s['title'])}</a></td><td>{pages.get('section-' + s['nr'], 0)}</td></tr>"
        )
        for d in (d for d in model.docs.values() if d.section == s["nr"]):
            digest = hashlib.sha256(d.path.read_bytes()).hexdigest()[:12]
            rows.append(
                f'<tr><td></td><td><a href="#{d.key}">{esc(d.title)}</a></td><td>{esc(d.status)}</td>'
                f'<td class="hash">{digest}</td><td>{pages.get(d.key, 0)}</td></tr>'
            )
    for letter, title, *_ in ANNEXES:
        rows.append(
            f'<tr class="section"><td>{letter}</td><td colspan="3"><a href="#annex-{letter}">'
            f"{esc(title)}</a></td><td>{pages.get('annex-' + letter, 0)}</td></tr>"
        )
    return (
        "<h1>Contents and document register</h1><table><thead><tr><th></th><th>Document</th>"
        "<th>Status</th><th>SHA-256, first 12</th><th>Page</th></tr></thead>"
        f"<tbody>{''.join(rows)}</tbody></table>"
        "<p>The SHA-256 value belongs to the source file. It shows whether a print and a file are equal.</p>"
    )


def divider(section: dict[str, str], model: dc.Model, to: PrintLinks) -> str:
    index = model.docs["INDEX"]
    rows = [r for r in dc.table(index, "Technical File")[1] if r[0] == section["nr"]]
    out = [f'<div class="big">{section["nr"]}</div><h1>{esc(section["title"])}</h1>']
    if rows:
        text = "| Required content | Source | Status |\n|---|---|---|\n" + "\n".join(
            "| " + " | ".join(r[1:4]) + " |" for r in rows
        )
        out.append(MD.render(dc.link(text, index, to, model.docs)))
    if not any(d.section == section["nr"] for d in model.docs.values()):
        out.append("<p><b>No document exists for this section yet.</b></p>")
    return "".join(out)


def _same(body: str) -> Callable[[dict[str, int]], str]:
    return lambda _: body


# ---- the document ----------------------------------------------------------------------------


def chunks(model: dc.Model, commit: str, dirty: bool) -> list[Chunk]:
    ids = named(model)
    inside = {i for group in ids.values() for i in group}
    to = PrintLinks(inside, commit)
    out = [
        Chunk("cover", "", "", lambda _: cover(model, commit, dirty), "cover"),
        Chunk("guide", "Find it by part", "", lambda n: guide(model, n, inside), "guide"),
        Chunk(
            "contents",
            "Contents and document register",
            "",
            lambda n: contents(model, n),
            "contents",
        ),
    ]
    for s in model.nav["sections"]:
        nr = s["nr"]
        page = divider(s, model, to)
        out.append(Chunk(f"section-{nr}", s["title"], nr, _same(page), "divider"))
        for d in (d for d in model.docs.values() if d.section == nr):
            text = document(d, model, to)
            out.append(Chunk(d.key, d.title, nr, _same(text), "doc"))
    for letter, title, _, folder, pattern in ANNEXES:
        text = annex(letter, title, ids[letter], entries(folder, pattern), inside)
        out.append(
            Chunk(f"annex-{letter}", f"Annex {letter}. {title}", letter, _same(text), "annex")
        )
    return out


def page_rules(parts: list[Chunk], commit: str) -> str:
    """One named page per chunk: its header, the page number and the thumb tab of its section."""
    tabs = list(dict.fromkeys(c.tab for c in parts if c.tab))
    out = ["@page { size: A4; margin: 22mm 20mm 18mm 22mm; }"]
    small = "font: 7.5pt Inter, sans-serif; color: #55585e;"
    for i, c in enumerate(parts):
        if c.key == "cover":
            out.append(f"@page p{i} {{ margin: 22mm; }}")
            continue
        head = c.head.replace("\\", "").replace('"', "'")
        rule = (
            f'@page p{i} {{ @top-left {{ content: "{head}"; {small} }}'
            f'@top-right {{ content: "Lumnal compliance file · Draft"; {small} }}'
            f'@bottom-left {{ content: "Baseline {commit[:12]}"; {small} }}'
            f'@bottom-right {{ content: counter(page) " / " counter(pages); {small} }}'
        )
        if c.tab:
            top = 4 + tabs.index(c.tab) * 19
            rule += (
                f'@right-top {{ content: "{c.tab}"; width: 10mm; height: 17mm; margin: {top}mm 0 0 10mm; '
                "background: #1b1e23; color: #fff; font: 700 10pt Inter, sans-serif; text-align: center; "
                "vertical-align: middle; }"
            )
        out.append(rule + "}")
    out += [f"#c{i} {{ page: p{i}; }}" for i in range(len(parts))]
    return "\n".join(out)


def page_html(parts: list[Chunk], pages: dict[str, int], commit: str) -> str:
    body = "\n".join(
        f'<section class="chunk {c.cls}" id="c{i}"><a id="{c.key}"></a>{c.body(pages)}</section>'
        for i, c in enumerate(parts)
    )
    base = STATIC.as_uri()
    return (
        '<!doctype html><html lang="en"><head><meta charset="utf-8"><title>Lumnal compliance file '
        f'(draft)</title><link rel="stylesheet" href="{base}/compliance.css">'
        f'<link rel="stylesheet" href="{base}/compliance-print.css">'
        f'<style>{page_rules(parts, commit)}</style></head><body data-theme="light">{body}</body></html>'
    )


def count_pages(pdf: bytes) -> int:
    return len(re.findall(rb"/Type\s*/Page\b(?!s)", pdf))


def build(out: Path) -> tuple[int, dict[str, int]]:
    model = dc.load()
    commit = git("rev-parse", "HEAD") or "unknown"
    dirty = bool(git("status", "--porcelain", "--", "docs"))
    parts = chunks(model, commit, dirty)
    out.parent.mkdir(parents=True, exist_ok=True)
    source = out.with_suffix(".html")
    with sync_playwright() as p:
        browser = p.chromium.launch(executable_path=os.environ.get("LUMNAL_CHROMIUM") or None)
        page = browser.new_page()

        def show(pages: dict[str, int]) -> None:
            source.write_text(page_html(parts, pages, commit), encoding="utf-8")
            page.goto(source.as_uri())
            page.evaluate("document.fonts.ready")

        show({c.key: 100 for c in parts})
        starts: dict[str, int] = {}
        total = 0
        for i, c in enumerate(parts):
            page.evaluate(
                "n => document.querySelectorAll('.chunk').forEach((e, i) => "
                "{ e.style.display = i === n ? '' : 'none'; e.style.breakBefore = 'auto'; })",
                i,
            )
            starts[c.key] = total + 1
            total += count_pages(page.pdf(prefer_css_page_size=True, print_background=True))
        show(starts)
        pdf = page.pdf(outline=True, tagged=True, prefer_css_page_size=True, print_background=True)
        browser.close()
    real = count_pages(pdf)
    if real != total:
        raise RuntimeError(f"the contents list counts {total} pages, the print has {real}")
    out.write_bytes(pdf)
    source.unlink()
    return total, starts


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--out", type=Path, default=DEFAULT)
    out = ap.parse_args().out.resolve()
    total, _ = build(out)
    print(f"compliance file: {total} pages, {out.stat().st_size // 1024} kB -> {out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
