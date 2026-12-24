#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""What the compliance view knows (plan 33, SYS-054): the controlled files, read and cross-checked.

The controlled text is in docs/regulatory/. docs/regulatory/navigation.yaml maps it to the parts of
the product. load() fails when the map names something that does not exist, when a hazard, a
checklist line or an open point is reachable from no part, or when a proof is not in its source.
"""

from __future__ import annotations

import functools
import math
import re
import sys
from collections.abc import Callable, Iterable
from dataclasses import dataclass
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parent))
import docs_compliance_tables as tab  # noqa: E402
import docs_requirement_refs as refs  # noqa: E402
import yaml  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
REG = ROOT / "docs" / "regulatory"
FILE = REG / "technical-file"
NAV = REG / "navigation.yaml"
# the documents of section 00, in reading order; the others are in the folders 01 to 09
FRONT = ("README", "technical-file/INDEX", "applicability", "open-issues", "compliance-matrix")
RISK_DOC = "product-safety-risk-assessment"
CHECK_DOC = "essential-requirements-checklist"
ISSUE_DOC = "open-issues"
CYBER_DOC = "cybersecurity-risk-assessment"  # assets A-nn, entry points E-nn, threats C-nn
MECH_DOC = "security-mechanisms"  # mechanisms M-nn and the selection of controls
LOG_DOC = "compliance-matrix"  # the old log of design checks


# figures of a document that no part sheet needs
ALWAYS = ("risk-matrix", "reach", "guards", "barriers")


class NavigationError(ValueError):
    """The map and the controlled files do not agree."""


@dataclass(frozen=True)
class Doc:
    key: str
    section: str  # 00 to 09
    path: Path
    title: str
    text: str
    status: str

    @property
    def rel(self) -> str:
        return self.path.relative_to(ROOT).as_posix()

    @property
    def page(self) -> str:
        """The file name of its page on the site, without the extension."""
        return f"{self.section}-{self.key.lower()}"

    @property
    def short(self) -> str:
        """Section and title without the explanation behind it."""
        return f"{self.section} " + re.split(r": | \(| -- | and record of ", self.title)[0]

    @property
    def words(self) -> int:
        return len(self.text.split())


@dataclass(frozen=True)
class Hazard:
    hid: str
    text: str
    causes: str
    initial: tuple[int, int]
    level: str
    controls: str
    tests: str
    target: tuple[int, int] | None  # None: the file gives no S x L target
    target_text: str


@dataclass(frozen=True)
class Asset:
    aid: str
    text: str
    kind: str
    objective: str

    @property
    def short(self) -> str:
        return re.split(r" of the |: | \(", self.text)[0]


@dataclass(frozen=True)
class Entry:
    eid: str
    text: str
    reach: str  # where an attacker must be


@dataclass(frozen=True)
class Threat:
    """One line of the threat list. The names of the shared fields are those of a hazard."""

    hid: str
    text: str
    assets: tuple[str, ...]
    entries: tuple[str, ...]
    initial: tuple[int, int]
    level: str
    treatment: str
    mechanisms: tuple[str, ...]
    target: tuple[int, int] | None


@dataclass(frozen=True)
class Mechanism:
    mid: str
    text: str
    assets: tuple[str, ...]
    state: str  # Approved, Draft or Open


@dataclass(frozen=True)
class Control:
    """One line of the control catalogue."""

    cid: str
    selected: bool
    mechanisms: tuple[str, ...]
    threats: tuple[str, ...]


@dataclass(frozen=True)
class Security:
    assets: dict[str, Asset]
    entries: dict[str, Entry]
    threats: dict[str, Threat]
    mechanisms: dict[str, Mechanism]
    controls: dict[str, Control]

    def reach(self, threat: Threat) -> str:
        """The farthest place from which the threat works. The entry table goes from far to near."""
        places = {self.entries[e].reach for e in threat.entries}
        return next(r for r in REACH if r in places)


REACH = (
    "Internet",
    "Home network",
    "Radio range",
    "In the hand",
    "Inside the case",
    "At the project",
)


@dataclass(frozen=True)
class Row:
    """One line of the checklist: an essential requirement or a duty."""

    key: str
    section: str
    requirement: str
    standard: str
    carried: str
    tests: str
    status: str

    @property
    def state(self) -> str:
        """gap, planned or na."""
        word = self.status.lower()
        if word.startswith("gap"):
            return "gap"
        return "planned" if word.startswith("planned") else "na"


@dataclass(frozen=True)
class Issue:
    number: int
    point: str
    who: str
    before: str
    state: str


@dataclass(frozen=True)
class Part:
    number: int
    key: str
    title: str
    lead: str
    hazards: tuple[Hazard, ...]
    threats: tuple[Threat, ...]
    rows: tuple[Row, ...]
    issues: tuple[Issue, ...]
    figures: tuple[str, ...]
    read: tuple[tuple[str, str], ...]  # (document key, heading)

    @property
    def page(self) -> str:
        return f"{self.number:02d}-{self.key}"


@dataclass(frozen=True)
class Model:
    docs: dict[str, Doc]
    parts: tuple[Part, ...]
    hazards: dict[str, Hazard]
    rows: tuple[Row, ...]
    issues: dict[int, Issue]
    security: Security
    lines: tab.Lines  # the tables of docs_compliance_tables, by letter
    nav: dict[str, Any]

    @property
    def assessed(self) -> str:
        return assessed_on(self.docs)

    @property
    def status(self) -> str:
        """Draft as long as one document is a draft."""
        words = {d.status.split()[0] for d in self.docs.values() if d.status != "Template"}
        return "Draft" if "Draft" in words or len(words) != 1 else words.pop()

    @property
    def says(self) -> str:
        return " ".join(s["says"] for s in self.nav["state"].values())


# ---- the controlled files --------------------------------------------------------------------

STATUS = re.compile(r"^- \*\*Status:\*\*\s*(.+?)(?:\s{2,}|$)", re.M)
CODE_BLOCK = re.compile(r"(?ms)^```.*?^```")


def headings(text: str) -> list[tuple[int, str]]:
    """The (level, title) of each heading; code blocks hold none."""
    plain = CODE_BLOCK.sub("", text)
    return [(len(a), b.strip()) for a, b in re.findall(r"(?m)^(#{1,4}) +(.+)$", plain)]


def heading(doc: Doc, start: str) -> str:
    """The one heading of a document that starts with a section number or with the given word."""
    if re.fullmatch(r"\d+[a-z]?(\.\d+)?", start):
        found = [t for _, t in headings(doc.text) if re.match(rf"{re.escape(start)}\.? ", t)]
    else:
        found = [t for _, t in headings(doc.text) if t.startswith(start)]
    if len(found) != 1:
        raise NavigationError(f"{doc.rel}: {len(found)} headings start with {start!r}")
    return found[0]


def _doc(path: Path, section: str) -> Doc:
    text = re.sub(r"\A(?:<!--.*?-->\s*)+", "", path.read_text(encoding="utf-8"), flags=re.S)
    titles = headings(text)
    if not titles or titles[0][0] != 1:
        raise NavigationError(f"{path.name}: no title")
    status = STATUS.search(text)
    word = (
        re.split(r"[.;:(]| --", status.group(1))[0].strip()
        if status
        else ("Template" if "TEMPLATE" in titles[0][1] else "No status line")
    )
    return Doc(path.stem, section, path, titles[0][1], text, word.replace("*", ""))


@functools.cache
def documents() -> dict[str, Doc]:
    """Every controlled Markdown file, in the order of the file."""
    found = [_doc(REG / f"{name}.md", "00") for name in FRONT]
    for path in sorted(FILE.glob("[0-9][0-9]-*/*.md")):
        found.append(_doc(path, path.parent.name[:2]))
    listed = {d.path for d in found}
    lost = [p for p in REG.rglob("*.md") if p not in listed]
    if lost:
        raise NavigationError(f"not in the view: {[p.name for p in lost]}")
    out = {d.key: d for d in found}
    if len(out) != len(found):
        raise NavigationError("two controlled files have the same name")
    return out


def tables(text: str) -> list[tuple[str, list[str], list[list[str]]]]:
    """Each table as (heading above it, column names, rows of cells)."""
    out = []
    head = ""
    lines = text.split("\n")
    i = 0
    while i < len(lines):
        if m := re.match(r"#{1,4} +(.+)", lines[i]):
            head = m.group(1).strip()
        if (
            lines[i].startswith("|")
            and i + 1 < len(lines)
            and re.match(r"\|[\s:|-]+$", lines[i + 1])
        ):
            names = cells(lines[i])
            i += 2
            rows = []
            while i < len(lines) and lines[i].startswith("|"):
                rows.append(cells(lines[i]))
                i += 1
            out.append((head, names, rows))
            continue
        i += 1
    return out


def cells(line: str) -> list[str]:
    return [c.strip() for c in re.split(r"(?<!\\)\|", line.strip().strip("|"))]


def table(doc: Doc, start: str) -> tuple[list[str], list[list[str]]]:
    """The first table under a heading."""
    wanted = heading(doc, start)
    for head, names, rows in tables(doc.text):
        if head == wanted:
            return names, rows
    raise NavigationError(f"{doc.rel}: no table under {wanted!r}")


def plain(text: str) -> str:
    """Without Markdown marks."""
    return re.sub(r"\*\*|`|~~|(?<!\w)\*(?=\()|(?<=\))\*", "", text)


SCORE = re.compile(r"(\d) x (\d) = \**(\d+)")


def _score(text: str) -> tuple[int, int] | None:
    m = SCORE.search(text)
    if not m:
        return None
    s, li, product = (int(g) for g in m.groups())
    if s * li != product:
        raise NavigationError(f"score {text!r} does not multiply")
    return s, li


def read_hazards(doc: Doc) -> dict[str, Hazard]:
    out = {}
    for r in table(doc, "3")[1]:
        first = _score(r[3])
        if first is None:
            raise NavigationError(f"{r[0]}: no initial score")
        out[r[0]] = Hazard(
            hid=r[0],
            text=r[1],
            causes=r[2],
            initial=first,
            level=plain(r[3]).split()[-1],
            controls=r[4],
            tests=r[5],
            target=_score(r[6]) or (first if r[6] == str(first[0] * first[1]) else None),
            target_text=r[6],
        )
    return out


def row_key(text: str) -> str:
    """The anchor of a checklist line."""
    return "er-" + re.sub(r"[^a-z0-9]+", "-", plain(text).lower())[:48].strip("-")


def read_rows(doc: Doc) -> tuple[Row, ...]:
    out = []
    for head, names, rows in tables(doc.text):
        for r in rows:
            if names[0] == "Requirement":
                out.append(Row(row_key(r[0]), head, r[0], r[3], r[2], r[4], r[5]))
            elif names[0] == "Duty":
                out.append(Row(row_key(r[0]), head, r[0], r[1], r[2], "--", r[3]))
    if len({r.key for r in out}) != len(out):
        raise NavigationError("checklist: two lines have the same anchor")
    return tuple(out)


def read_issues(doc: Doc) -> dict[int, Issue]:
    found = [
        Issue(int(r[0].lstrip("#")), *r[1:5])
        for _, names, rows in tables(doc.text)
        if names[0] == "Issue"
        for r in rows
    ]
    return {i.number: i for i in found}


def _ids(kind: str, text: str) -> tuple[str, ...]:
    """The IDs in a cell; "M-01 to M-04" names each one between."""
    found = []
    for a, b in re.findall(rf"\b{kind}-(\d\d)\b(?: to {kind}-(\d\d)\b)?", text):
        found += [f"{kind}-{n:02d}" for n in range(int(a), int(b or a) + 1)]
    return tuple(dict.fromkeys(found))


def _threat(r: list[str]) -> Threat:
    first = _score(r[5])
    if first is None:
        raise NavigationError(f"{r[0]}: no score")
    return Threat(
        hid=r[0],
        text=r[1],
        assets=_ids("A", r[3]),
        entries=_ids("E", r[4]),
        initial=first,
        level=plain(r[5]).split()[-1],
        treatment=r[6],
        mechanisms=_ids("M", r[7]),
        target=_score(r[8]),
    )


def read_security(cyber: Doc, mech: Doc) -> Security:
    """Assets, entry points, threats, mechanisms and controls, checked against each other."""
    found = Security(
        assets={r[0]: Asset(*r[:4]) for r in table(cyber, "4")[1]},
        entries={r[0]: Entry(*r[:3]) for r in table(cyber, "5")[1]},
        threats={r[0]: _threat(r) for r in table(cyber, "6")[1]},
        mechanisms={
            r[0]: Mechanism(r[0], r[1], _ids("A", r[2]), plain(r[6])) for r in table(mech, "1")[1]
        },
        controls={
            r[0]: Control(r[0], r[2] == "Selected", _ids("M", r[3]), _ids("C", r[4]))
            for r in table(mech, "4")[1]
        },
    )
    if faults := security_faults(found):
        raise NavigationError("security tables: " + "; ".join(faults))
    return found


def security_faults(s: Security) -> list[str]:
    """What an assessor would find: a name without a line, or a line that nothing uses."""
    out = []
    named: dict[str, set[str]] = {"asset": set(), "entry": set(), "mechanism": set()}
    for t in s.threats.values():
        out += [
            f"{t.hid} has no {k}" for k in ("assets", "entries", "mechanisms") if not getattr(t, k)
        ]
        named["asset"] |= set(t.assets)
        named["entry"] |= set(t.entries)
        named["mechanism"] |= set(t.mechanisms)
        if t.target and math.prod(t.target) > math.prod(t.initial):
            out.append(f"{t.hid}: the target is above the score of today")
        if t.target is None and "Open" not in t.treatment:
            out.append(f"{t.hid} has no target and no open decision")
    lines: dict[str, Iterable[str]] = {
        "asset": s.assets,
        "entry": s.entries,
        "mechanism": s.mechanisms,
    }
    for kind, table_ in lines.items():
        out += [f"{i} is not in the {kind} table" for i in sorted(named[kind] - set(table_))]
        out += [f"no threat names {i}" for i in table_ if i not in named[kind]]
    guarded = {a for m in s.mechanisms.values() for a in m.assets}
    out += [f"no mechanism protects {a}" for a in s.assets if a not in guarded]
    out += [f"{a} is not in the asset table" for a in sorted(guarded - set(s.assets))]
    out += [
        f"{e.eid}: unknown reach {e.reach!r}" for e in s.entries.values() if e.reach not in REACH
    ]
    for c in s.controls.values():
        if c.selected and not c.mechanisms:
            out.append(f"{c.cid} is selected without a mechanism")
        lost = (set(c.mechanisms) - set(s.mechanisms)) | (set(c.threats) - set(s.threats))
        if lost or not c.threats:
            out.append(f"{c.cid} names {sorted(lost) or 'no threat'}")
    return out


def read_lines(docs: dict[str, Doc], hazards: dict[str, Hazard], security: Security) -> tab.Lines:
    """The safety, radio, EMC, privacy and material tables, checked against each other."""
    lines = tab.by_letter({k: table(docs[d], sec) for k, (d, sec) in tab.TABLES.items()})
    records = [p.stem for p in sorted((ROOT / "sourcing" / "avl").glob("*.yaml"))]
    known = [*hazards, *security.assets, *security.entries, *security.threats]
    known += [*security.mechanisms, *(i for t in lines.values() for i in t)]
    texts = {d.path.name: d.text for d in docs.values() if d.key != LOG_DOC}
    found = tab.faults(lines, hazards, records) + tab.lost_ids(texts, known, "".join(HOME))
    if found:
        raise NavigationError("assessment tables: " + "; ".join(found))
    return lines


# ---- the map ---------------------------------------------------------------------------------


def _one_row(rows: tuple[Row, ...], start: str) -> Row:
    found = [r for r in rows if plain(r.requirement).startswith(start)]
    if len(found) != 1:
        raise NavigationError(f"checklist: {len(found)} lines start with {start!r}")
    return found[0]


def _named(kind: str, table_: dict[Any, Any], ids: Iterable[Any]) -> tuple[Any, ...]:
    ids = list(ids)
    if lost := [i for i in ids if i not in table_]:
        raise NavigationError(f"{kind} not in the controlled file: {lost}")
    return tuple(table_[i] for i in ids)


def _complete(gaps: dict[str, tuple[Iterable[Any], Iterable[Any]]]) -> None:
    """All gaps in one message, so that one edit can close them."""
    lost = {k: sorted(set(every) - set(used)) for k, (every, used) in gaps.items()}
    if text := "; ".join(f"{kind}: {ids}" for kind, ids in lost.items() if ids):
        raise NavigationError(f"reachable from no part, add them to a part: {text}")


def _proof(docs: dict[str, Doc], source: str, proof: str) -> None:
    if " ".join(proof.split()) not in " ".join(docs[source].text.split()):
        raise NavigationError(
            f"{source}: the text {proof!r} is gone; correct the entry in navigation.yaml"
        )


def points(doc: Doc, start: str) -> int:
    """How many table lines, or else numbered points, stand under a heading."""
    title = heading(doc, start)
    for head, _, rows in tables(doc.text):
        if head == title:
            return len(rows)
    body = re.split(r"(?m)^#{1,4} ", doc.text.split(f" {title}\n", 1)[1])[0]
    return len(re.findall(r"(?m)^\d+\. ", body))


WORDS = ("no", "one", "two", "three", "four", "five", "six", "seven", "eight", "nine", "ten")


def answer(q: dict[str, Any], docs: dict[str, Doc]) -> str:
    """The answer to a question, with its numbers counted in the controlled file."""
    counts = {k: points(docs[q["read"][0]], start) for k, start in q.get("count", {}).items()}
    words = {k: WORDS[n].capitalize() if n < len(WORDS) else str(n) for k, n in counts.items()}
    return str(q["answer"]).format(**words)


def assessed_on(docs: dict[str, Doc]) -> str:
    """The date of the assessment, as the applicability assessment states it."""
    m = re.search(r"\*\*Date of this assessment:\*\* (\d{4}-\d\d-\d\d)", docs["applicability"].text)
    if not m:
        raise NavigationError("applicability: no line with the date of the assessment")
    return m.group(1)


def _check_words(docs: dict[str, Doc], nav: dict[str, Any], hazards: dict[str, Hazard]) -> None:
    for q in nav["questions"]:
        if "hazard" in q:
            _named("question", hazards, [q["hazard"]])
            continue
        heading(docs[q["read"][0]], q["read"][1])
        _proof(docs, q["read"][0], q["proof"])
        answer(q, docs)
    for d in [*nav["dates"], *nav["state"].values()]:
        _proof(docs, d["source"], d["proof"])
    assessed_on(docs)
    for spec in nav["figures"].values():
        heading(docs[spec["doc"]], spec["after"])


def load(nav: dict[str, Any] | None = None, docs: dict[str, Doc] | None = None) -> Model:
    docs = docs or documents()
    nav = nav or yaml.safe_load(NAV.read_text(encoding="utf-8"))
    hazards = read_hazards(docs[RISK_DOC])
    rows = read_rows(docs[CHECK_DOC])
    issues = read_issues(docs[ISSUE_DOC])
    security = read_security(docs[CYBER_DOC], docs[MECH_DOC])
    lines = read_lines(docs, hazards, security)
    parts = tuple(
        Part(
            number=n,
            key=p["key"],
            title=p["title"],
            lead=p["lead"],
            hazards=_named("hazard", hazards, p["hazards"]),
            threats=_named("threat", security.threats, p.get("threats", [])),
            rows=tuple(_one_row(rows, start) for start in p["rows"]),
            issues=_named("issue", issues, p["issues"]),
            figures=tuple(p["figures"]),
            read=tuple((k, heading(docs[k], start)) for k, start in p["read"]),
        )
        for n, p in enumerate(nav["parts"], 1)
    )
    _complete(
        {
            "hazards": (hazards, (h.hid for p in parts for h in p.hazards)),
            "threats": (security.threats, (t.hid for p in parts for t in p.threats)),
            "rows": ((r.key for r in rows), (r.key for p in parts for r in p.rows)),
            "issues": (issues, (i.number for p in parts for i in p.issues)),
            "figures": (nav["figures"], [*ALWAYS, *(f for p in parts for f in p.figures)]),
        }
    )
    if {d.section for d in docs.values()} - {s["nr"] for s in nav["sections"]}:
        raise NavigationError("a section of the file has no title")
    _check_words(docs, nav, hazards)
    return Model(docs, parts, hazards, rows, issues, security, lines, nav)


# ---- links -----------------------------------------------------------------------------------

HOME = {
    "H": RISK_DOC,
    "A": CYBER_DOC,
    "E": CYBER_DOC,
    "C": CYBER_DOC,
    "M": MECH_DOC,
    **tab.HOME,
}
"""The document whose table defines the lines with this letter."""
LETTERS = "".join(HOME)

Target = Callable[[str, str, str], str | None]
"""(kind, name, anchor) -> URL. Kinds: doc, row (an anchor on a table line), id, repo."""

PATH = r"`(?P<path>(?:\.\./)*[\w./-]+\.(?:md|yaml))`"
TOKEN = re.compile(
    r"(?P<skip>\[[^\]\n]*\]\([^)\n]*\)|<[^>\n]*>|``[^`]*``)"
    rf"|{PATH}(?P<sec> sections? (?P<secno>\d+[a-z]?(?:\.\d+)?))?"
    r"|(?P<code>`[^`\n]*`)"
    r"|\bissue #(?P<issue>\d+)"
    r"|(?P<own>(?<=in )section (?P<ownno>\d+(?:\.\d+)?)|(?<=\()section (?P<ownno2>\d+(?:\.\d+)?)"
    r"|Section (?P<ownno3>\d+\.\d+))(?!\d)"
    rf"|(?<![\w-])(?P<line>[{LETTERS}]-\d\d)(?![\w-])"
    r"|\b(?P<id>(?:NEED|SYS|SW|HW|MECH|TC|RISK|ADR)-\d{3,4})\b"
)


def anchor(title: str) -> str:
    return refs.slug(plain(title))


def _find(doc: Doc, path: str) -> Path | None:
    for base in (doc.path.parent, REG, FILE, ROOT):
        target = (base / path).resolve()
        if target.is_file() and target.is_relative_to(ROOT):
            return target
    return None


def _section(doc: Doc, number: str) -> str:
    try:
        return anchor(heading(doc, number))
    except NavigationError:
        return ""


def _mark(label: str, url: str | None) -> str:
    return f"[{label}]({url})" if url else label


def _file_link(m: re.Match[str], doc: Doc, to: Target, docs: dict[str, Doc]) -> str:
    """A file name, with the section number that follows it."""
    path, section = m["path"], m["sec"] or ""
    target = _find(doc, path)
    if target is None:
        return m.group(0)
    there = next((d for d in docs.values() if d.path == target), None)
    if there is None:
        return _mark(f"`{path}`", to("repo", target.relative_to(ROOT).as_posix(), "")) + section
    found = _section(there, m["secno"]) if section else ""
    if found:
        section = " " + _mark(section.strip(), to("doc", there.key, found))
    return _mark(there.short, to("doc", there.key, "")) + section


def _own_section(m: re.Match[str], doc: Doc, to: Target) -> str:
    """ "section 4.1" of the same document. The old log means sections of other files."""
    number = m["ownno"] or m["ownno2"] or m["ownno3"]
    found = "" if doc.key == LOG_DOC else _section(doc, number)
    return _mark(m.group(0), to("doc", doc.key, found) if found else None)


def link(text: str, doc: Doc, to: Target, docs: dict[str, Doc]) -> str:
    """The controlled text with each reference made a link. A file name shows as section and title."""

    def repl(m: re.Match[str]) -> str:
        whole = m.group(0)
        line = m["line"]
        home = HOME[line[0]] if line else ""
        defines = doc.key == home and m.string.startswith(f"| {line} |") and m.start() == len("| ")
        url = None
        if m["path"]:
            return _file_link(m, doc, to, docs)
        if m["own"]:
            return _own_section(m, doc, to)
        if m["issue"]:
            url = to("row", ISSUE_DOC, f"issue-{m['issue']}")
        elif line and not defines:
            url = to("row", home, line.lower())
        elif m["id"]:
            url = to("id", m["id"], "")
        return _mark(whole, url)

    lines = []
    fenced = False
    for line in text.split("\n"):
        fenced ^= line.startswith("```")
        skip = fenced or line.startswith(("#", "```"))
        lines.append(line if skip else TOKEN.sub(repl, line))
    return "\n".join(lines)


FIRST_CELL = re.compile(rf"(?m)^\| ([{LETTERS}]-\d\d|#\d+|[^|\n]+?) \|")


def row_anchors(doc: Doc, text: str) -> str:
    """Put an anchor on each hazard, checklist line and open point, so that a link can name it."""
    keys: dict[str, str] = {}
    if doc.key == RISK_DOC:
        keys = {h: h.lower() for h in read_hazards(doc)}
    elif doc.key in HOME.values():
        letters = "".join(k for k, home in HOME.items() if home == doc.key)
        keys = {i: i.lower() for i in re.findall(rf"(?m)^\| ([{letters}]-\d\d) \|", doc.text)}
    elif doc.key == CHECK_DOC:
        keys = {r.requirement: r.key for r in read_rows(doc)}
    elif doc.key == ISSUE_DOC:
        keys = {f"#{n}": f"issue-{n}" for n in read_issues(doc)}
    done: set[str] = set()

    def repl(m: re.Match[str]) -> str:
        cell = m.group(1)
        if cell not in keys or cell in done:
            return m.group(0)
        done.add(cell)
        if re.fullmatch(r"[A-Z]-\d\d", cell):
            return f'| <span id="{keys[cell]}" class="line-id">{cell}</span> |'
        return f'| <span id="{keys[cell]}"></span>{cell} |'

    out = FIRST_CELL.sub(repl, text)
    if len(done) != len(keys):
        raise NavigationError(f"{doc.rel}: no line for {sorted(set(keys) - done)}")
    return out
