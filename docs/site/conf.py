# SPDX-License-Identifier: Apache-2.0
"""Sphinx configuration of the documentation site (plan 28, SYS-054)."""

import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / "scripts"))
import docs_circuits  # noqa: E402
import docs_sim  # noqa: E402

REPOSITORY = "https://github.com/spoorcc/busy-light"


def _commit() -> str:
    try:
        run = subprocess.run(
            ["git", "-C", str(HERE), "rev-parse", "HEAD"],
            capture_output=True,
            text=True,
            check=True,
        )
    except (OSError, subprocess.CalledProcessError):
        return "main"
    return run.stdout.strip()


COMMIT = _commit()
BANNER = (
    "Design phase. Not an order candidate. Not certified. Do not build or change hardware from "
    "these pages: the limits are paper analysis and no bench test has run."
)
CSP = (
    "default-src 'self'; script-src 'self' 'unsafe-inline'; style-src 'self' 'unsafe-inline'; "
    "img-src 'self' data:"
)

project = "Lumnal"
author = "Lumnal project"
copyright = f"2026, CC BY-NC-SA 4.0, built from commit {COMMIT[:12]}"
extensions = ["myst_parser"]
exclude_patterns = ["_generated", "circuits", "browser_tests"]
myst_enable_extensions = ["colon_fence"]
myst_heading_anchors = 3
# `repo:path` in a page is a permalink to the file at the built commit.
myst_url_schemes = {
    "http": None,
    "https": None,
    "mailto": None,
    "repo": {
        "url": f"{REPOSITORY}/blob/{COMMIT}/{{{{path}}}}#{{{{fragment}}}}",
        "title": "{{path}}",
    },
}
html_theme = "furo"
html_title = "Lumnal"


def _palette(colours: str) -> dict[str, str]:
    """Furo variables: background, surface, text, muted, line, link (docs/design.md)."""
    bg, surface, text, muted, line, link = colours.split()
    return {
        "color-background-primary": bg,
        "color-background-secondary": surface,
        "color-background-hover": line,
        "color-background-border": line,
        "color-foreground-primary": text,
        "color-foreground-secondary": muted,
        "color-foreground-muted": muted,
        "color-brand-primary": link,
        "color-brand-content": link,
        "color-brand-visited": link,
        "color-announcement-background": "#E6A01C",  # amber, a caution; dark text reads 7.3:1
        "color-announcement-text": "#1B1E23",
    }


LIGHT = "#F4F3EE #FFFFFF #1B1E23 #55585E #DAD8D0 #1E4E5A"
DARK = "#1B1E23 #25292F #F4F3EE #B4B7BC #3A3F46 #5FBDB8"
html_theme_options = {
    "announcement": BANNER,
    "light_css_variables": _palette(LIGHT),
    "dark_css_variables": _palette(DARK),
}
html_static_path = ["_static"]
html_css_files = ["custom.css"]
html_js_files = ["mode.js"]
html_show_sphinx = False


def _page_context(app, pagename, templatename, context, doctree):
    context["metatags"] = (
        f'<meta http-equiv="Content-Security-Policy" content="{CSP}">' + context.get("metatags", "")
    )


def _generate(_app):
    docs_circuits.generate()
    docs_sim.generate()


def setup(app):
    app.connect("builder-inited", _generate)
    app.connect("html-page-context", _page_context)
