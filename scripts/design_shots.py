#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Render the pages, measure the layout and store pictures to look at (DESIGN.md, SYS-054).

Each page is opened at a phone, a tablet and a desktop size, light and dark. The script measures
what a number can decide: sideways scroll, blocks outside their column, cut text, small text, small
controls and text contrast. A person or an agent then looks at the pictures for the rest.

Usage (with scripts/requirements-docs.txt installed, after scripts/build_site.sh):
  python3 scripts/design_shots.py [--out build/design] [page ...]
Without a page it does all pages of the site. A page is a path below build/site, for example
reference/parts.html. Exit: 0 clean, 1 findings.
"""

from __future__ import annotations

import argparse
import concurrent.futures
import functools
import http.server
import multiprocessing
import os
import sys
import threading
from pathlib import Path
from typing import Literal

from playwright.sync_api import Browser, sync_playwright

ROOT = Path(__file__).resolve().parent.parent
SITE = ROOT / "build/site"
# A page with states opens once for each state. All other pages of the site are found by themselves.
STATES = {
    "_static/web/index.html": (
        *("login", "status", "sources", "jenkins", "push", "teams", "appearance", "settings"),
    )
}
# Not pages of their own: parts of the circuit simulator, which has its own design.
NOT_OURS = ("_static/circuitjs", "_static/sim")
WORKERS = 4
TALLEST = 4000  # px of a page in a picture; the measures cover the whole page
SIZES = {"phone": (390, 844), "tablet": (700, 1000), "desktop": (1440, 1000)}

SCHEMES: tuple[Literal["light", "dark"], ...] = ("light", "dark")
MEASURE = (ROOT / "scripts/design_measure.js").read_text(encoding="utf-8")


class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, format: str, *args: object) -> None:
        pass


def measure(browser: Browser, origin: str, page: str, out: Path | None) -> list[str]:
    """The findings of one page over all sizes and both themes; the pictures go to `out`."""
    findings: dict[str, list[str]] = {}
    for size, (width, height) in SIZES.items():
        for scheme in SCHEMES:
            finger = size != "desktop"
            context = browser.new_context(
                viewport={"width": width, "height": height},
                color_scheme=scheme,
                has_touch=finger,
                is_mobile=finger,
                reduced_motion="reduce",
            )
            tab = context.new_page()
            tab.goto(f"{origin}/{page}")
            tab.wait_for_timeout(150)
            for text in tab.evaluate(MEASURE, finger):
                findings.setdefault(text, []).append(f"{size}/{scheme}")
            if out:
                stem = page.replace(".html", "").replace("/", "-").replace("#", "-")
                tall = tab.evaluate("document.documentElement.scrollHeight")
                tab.set_viewport_size({"width": width, "height": min(tall, TALLEST)})
                tab.screenshot(path=out / f"{stem}-{size}-{scheme}.png")
            context.close()
    return [f"{page}: {text} ({', '.join(where)})" for text, where in findings.items()]


def site_pages(site: Path) -> list[str]:
    """Every page of the built site, with one entry for each state of a page that has states."""
    pages = []
    for path in sorted(site.rglob("*.html")):
        name = path.relative_to(site).as_posix()
        if not name.startswith(NOT_OURS):
            pages += [f"{name}#{s}" for s in STATES[name]] if name in STATES else [name]
    return pages


def measure_all(pages: list[str], origin: str, out: Path) -> list[str]:
    """One worker: its own browser, a share of the pages."""
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=os.environ.get("LUMNAL_CHROMIUM") or None)
        findings = [x for p in pages for x in measure(browser, origin, p, out)]
        browser.close()
    return findings


def serve(folder: Path) -> tuple[http.server.ThreadingHTTPServer, str]:
    handler = functools.partial(Quiet, directory=str(folder))
    server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    return server, f"http://127.0.0.1:{server.server_address[1]}"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=(__doc__ or "").splitlines()[0])
    parser.add_argument("pages", nargs="*", default=[])
    parser.add_argument("--out", type=Path, default=ROOT / "build/design")
    args = parser.parse_args(argv)
    pages = args.pages or site_pages(SITE)
    missing = [p for p in pages if not (SITE / p.split("#")[0]).is_file()]
    if missing or not pages:
        print(
            f"not in {SITE}: {', '.join(missing) or 'any page'}. Run scripts/build_site.sh first."
        )
        return 2
    args.out.mkdir(parents=True, exist_ok=True)
    server, origin = serve(SITE)
    shares = [share for n in range(WORKERS) if (share := pages[n::WORKERS])]
    with concurrent.futures.ProcessPoolExecutor(
        len(shares), mp_context=multiprocessing.get_context("spawn")
    ) as pool:
        jobs = [pool.submit(measure_all, share, origin, args.out) for share in shares]
        findings = sorted(x for job in jobs for x in job.result())
    server.shutdown()
    print("\n".join(findings) or f"layout: no findings on {len(pages)} pages")
    print(f"Pictures to look at: {args.out}")
    return 1 if findings else 0


if __name__ == "__main__":
    sys.exit(main())
