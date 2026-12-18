#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""The requirements on the documentation site (plan 28, SYS-054).

The requirement files in docs/requirements/ are the only source. At each build they are copied
into docs/site/_generated/requirements/ with the top heading removed (the site page gives the
heading), so a requirement is never typed twice. A relative link in a requirement file is an
error: the site needs a `repo:` link, and the build stops with the file name instead of guessing.

Usage: python3 -I scripts/docs_requirements.py            (writes the generated files)
"""

from __future__ import annotations

import html
import re
import sys
from dataclasses import dataclass
from pathlib import Path

# With -I the script folder is not on the path; the reference module lives beside this file.
sys.path.insert(0, str(Path(__file__).resolve().parent))
import docs_registers as registers  # noqa: E402
import docs_requirement_refs as refs  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "docs" / "requirements"
OUT = ROOT / "docs" / "site" / "_generated" / "requirements"

# file name -> (page slug, title on the site, one line on what the file holds)
FILES = {
    "needs.md": (
        "needs",
        "Needs",
        "What the owner and the users need. Source of every system requirement.",
    ),
    "system.md": (
        "system",
        "System",
        "What the whole product shall do. Each one traces to a need.",
    ),
    "sw.md": (
        "software",
        "Software",
        "Firmware requirements. Each one traces to a system requirement.",
    ),
    "hw.md": (
        "hardware",
        "Hardware",
        "Circuit and board requirements. Each one traces to a system requirement.",
    ),
    "mech.md": ("mechanics", "Mechanics", "Housing, button and mounting requirements."),
}

ID_HEADING = re.compile(r"^#{2,4} +((?:NEED|SYS|SW|HW|MECH)-\d+)\b", re.M)
RELATIVE_LINK = re.compile(r"\]\((?!https?:|#|repo:|mailto:)([^)\s]+)\)")


@dataclass(frozen=True)
class Entry:
    file: str
    count: int
    first: str
    last: str


def entries() -> list[Entry]:
    out = []
    for name in FILES:
        ids = ID_HEADING.findall((SRC / name).read_text(encoding="utf-8"))
        ids.sort(key=lambda i: int(i.rsplit("-", 1)[1]))
        out.append(Entry(name, len(ids), ids[0] if ids else "", ids[-1] if ids else ""))
    return out


def body(text: str) -> str:
    """The file without its top heading (the site page has the heading)."""
    lines = text.split("\n")
    if lines and lines[0].startswith("# "):
        lines = lines[1:]
    text = "\n".join(lines).lstrip("\n")
    # one level up under the page heading (the H1 of the page is the only H1): ### ID becomes ##
    return re.sub(r"(?m)^(#{2,6}) ", lambda m: "#" * max(2, len(m.group(1)) - 1) + " ", text)


# Notes that follow an entry's fields: amendment history, reviews and sources. They are not the
# requirement itself, so the site folds them into one block per entry (the text stays in the file).
HISTORY = re.compile(
    r"^- \*\*(?:Approved amendment|Amendment|Proposed change|Clarified|Consequence|Open points"
    r"|Review|Source|Approval|Fold|Change)",
    re.I,
)
# Fields shown as chips under the heading instead of bullets; label and value stay on the page.
CHIPS = ("Status", "Priority", "Category", "Verification method", "Regulatory")
CHIP = re.compile(r"^- \*\*(" + "|".join(re.escape(c) for c in CHIPS) + r"):\*\* (.+)$")


def _attr(text: str) -> str:
    return html.escape(text, quote=True)


def chip_row(values: dict[str, str]) -> str:
    """Chips for one entry: each value is one word in its colour; the label is always shown."""
    chips = []
    for label in CHIPS:
        if label not in values:
            continue
        value = values[label]
        word = value.split(" ", 1)[0].strip("()").lower()
        kind = f"{label.split()[0].lower()}-{word}"
        chips.append(
            f'<span class="req-chip req-{_attr(kind)}">'
            f'<span class="req-chip-label">{_attr(label)}</span> {_attr(word.capitalize())}</span>'
        )
    return '<p class="req-chips">' + " ".join(chips) + "</p>" if chips else ""


ENTRY = re.compile(r"(?m)^(?=#{2,4} +(?:NEED|SYS|SW|HW|MECH)-\d+\b)")


def arrange(text: str) -> str:
    """Site layout of each entry: the statement leads, the notes fold into one block."""
    parts = ENTRY.split(text)
    out = [parts[0]]
    for part in parts[1:]:
        keep: list[str] = []
        notes: list[str] = []
        chips: dict[str, str] = {}
        lines = part.split("\n")
        i = 0
        while i < len(lines):
            line = lines[i]
            chip = CHIP.match(line)
            if chip and chip.group(1) not in chips:
                value = chip.group(2).strip()
                chips[chip.group(1)] = value
                if len(value.split()) > 1:
                    # a longer value (owner, date, journal reference) stays on the page as text
                    keep.append(line)
                i += 1
                continue
            if HISTORY.match(line):
                block = [line]
                i += 1
                while i < len(lines) and lines[i].strip() and not lines[i].startswith(("- ", "#")):
                    block.append(lines[i])
                    i += 1
                notes.append("\n".join(block))
                continue
            if line.startswith("- **Statement:** "):
                # the statement leads the entry as a quote; the fields follow after a blank line
                keep.append("> " + line[len("- **Statement:** ") :])
                keep.append("")
            else:
                keep.append(line)
            i += 1
        head = "\n".join(keep).rstrip()
        # chips sit between the heading and the statement, so the entry opens with its summary
        head_lines = head.split("\n", 1)
        row = chip_row(chips)
        if row:
            extra = ("\n\n" + head_lines[1].lstrip("\n")) if len(head_lines) > 1 else ""
            head = head_lines[0] + "\n\n" + row + extra
        if notes:
            head += (
                f"\n\n<details>\n<summary>Amendments and notes ({len(notes)})</summary>\n\n"
                + "\n".join(notes)
                + "\n\n</details>"
            )
        out.append(head + "\n\n")
    return "".join(out)


def check_links(name: str, text: str) -> None:
    for m in RELATIVE_LINK.finditer(text):
        raise ValueError(
            f"{name}: relative link {m.group(1)!r}; use a repo: link on the site first"
        )


TC_FILES = ["test-cases-system.md", "test-cases-sw.md", "test-cases-hw-mech.md"]
TC_HEADING = re.compile(r"^### +(TC-\d{3})\b(.*)$", re.M)
TC_ID = re.compile(r"\b(TC-\d{3})\b")


def case_urls() -> dict[str, str]:
    """TC ID -> repo link to its heading in docs/verification/ (not a site page)."""
    urls: dict[str, str] = {}
    for name in TC_FILES:
        for m in TC_HEADING.finditer(
            (ROOT / "docs" / "verification" / name).read_text(encoding="utf-8")
        ):
            tc, rest = m.group(1), m.group(2).strip()
            urls[tc] = f"repo:docs/verification/{name}#{refs.slug(f'{tc} {rest}')}"
    return urls


def tiles(src: Path = SRC) -> str:
    """Summary strip of the index: counts as tiles and a status bar."""
    status: dict[str, int] = {}
    priority: dict[str, int] = {}
    total = 0
    for name in FILES:
        for part in ENTRY.split((src / name).read_text(encoding="utf-8"))[1:]:
            total += 1
            found = {}
            for line in part.split("\n"):
                m = CHIP.match(line)
                if m and m.group(1) not in found:
                    found[m.group(1)] = m.group(2).split(" ", 1)[0].strip("()")
            status[found.get("Status", "?")] = status.get(found.get("Status", "?"), 0) + 1
            priority[found.get("Priority", "?")] = priority.get(found.get("Priority", "?"), 0) + 1
    bar = "".join(
        f'<span class="req-status-{_attr(k.lower())}" style="flex:{n}" '
        f'title="{_attr(k)}: {n}"></span>'
        for k, n in sorted(status.items(), key=lambda kv: -kv[1])
    )

    def tile(n: int, label: str) -> str:
        return f'<div class="req-tile"><b>{n}</b><span>{_attr(label)}</span></div>'

    tiles_html = [tile(total, "entries")]
    tiles_html += [tile(n, k) for k, n in sorted(status.items(), key=lambda kv: -kv[1])]
    tiles_html += [
        tile(n, "no priority set" if k == "?" else f"{k} priority")
        for k, n in sorted(priority.items(), key=lambda kv: -kv[1])
    ]
    return (
        '<div class="req-tiles">'
        + "".join(tiles_html)
        + "</div>\n\n"
        + '<div class="req-bar" role="img" '
        + f'aria-label="Status: {_attr(", ".join(f"{k} {n}" for k, n in status.items()))}">'
        + bar
        + "</div>\n"
    )


def generate(out: Path = OUT, src: Path = SRC) -> None:
    out.mkdir(parents=True, exist_ok=True)
    reqs = refs.requirements(src)
    tcs = case_urls()
    for name in FILES:
        text = (src / name).read_text(encoding="utf-8")
        check_links(name, text)
        # the copy is included by the requirement pages, which sit beside the other requirement
        # pages: an ID in the text links to its entry there (Parent, rationale, verification)
        linked = refs.link_text(refs.linkify_in(arrange(body(text)), ".", reqs), tcs, TC_ID)
        # a risk and an evidence claim named in the text link to the register pages, one folder up
        linked = registers.link_all(linked, "..")
        (out / name).write_text(linked, encoding="utf-8")
    rows = ["| File | Entries | First | Last |", "|---|---|---|---|"]
    for e in entries():
        slug = FILES[e.file][0]
        title = FILES[e.file][1]
        rows.append(f"| [{title}]({slug}.md) | {e.count} | {e.first} | {e.last} |")
    (out / "summary.md").write_text("\n".join(rows) + "\n", encoding="utf-8")
    (out / "all.md").write_text(refs.all_table(refs.requirements()), encoding="utf-8")
    (out / "tiles.md").write_text(tiles(src), encoding="utf-8")


if __name__ == "__main__":
    generate()
    print(f"requirements: {sum(e.count for e in entries())} entries in {len(FILES)} files -> {OUT}")
    sys.exit(0)
