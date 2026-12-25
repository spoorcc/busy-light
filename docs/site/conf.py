# SPDX-License-Identifier: Apache-2.0
"""Sphinx configuration of the documentation site (plan 28, SYS-054)."""

import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / "scripts"))
import docs_art  # noqa: E402
import docs_bom  # noqa: E402
import docs_circuits  # noqa: E402
import docs_howto_panels  # noqa: E402
import docs_links  # noqa: E402
import docs_registers  # noqa: E402
import docs_requirements  # noqa: E402
import docs_setup_panels  # noqa: E402
import docs_sim  # noqa: E402
import docs_status_gifs  # noqa: E402
import docs_trace  # noqa: E402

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
    # `evidence:` names a row of the evidence register page. The link check does not follow plain
    # HTML anchors; the target is the built page, relative to the page that holds the link.
    "evidence": {"url": "{{path}}#{{fragment}}", "title": "{{path}}"},
}
html_theme = "furo"
html_title = "Lumnal"


def _palette(colours: str) -> dict[str, str]:
    """Furo variables: page, surface, text, muted, line, link, banner, banner text."""
    page, surface, text, muted, line, link, banner, banner_text = colours.split()
    return {
        "color-background-primary": page,
        "color-background-secondary": surface,
        "color-background-hover": line,
        "color-background-border": line,
        "color-foreground-primary": text,
        "color-foreground-secondary": muted,
        "color-foreground-muted": muted,
        "color-brand-primary": link,
        "color-brand-content": link,
        "color-brand-visited": link,
        "color-announcement-background": banner,
        "color-announcement-text": banner_text,
        "font-stack": '"Inter", system-ui, sans-serif',
    }


LIGHT = "#F7F6F2 #EFEDE7 #1B1E23 #55585E #E4E2DA #1E4E5A #FBEFD3 #5C3D00"
DARK = "#171A1F #1D2126 #F4F3EE #B4B7BC #333942 #5FBDB8 #33280F #F6D48B"
html_theme_options = {
    "announcement": BANNER,
    "top_of_page_buttons": [],  # only the light and dark switch
    "light_css_variables": _palette(LIGHT),
    "dark_css_variables": _palette(DARK),
}
html_logo = "_art/logo.svg"
html_favicon = "_art/logo.svg"
html_static_path = ["_static", "_art"]
html_css_files = ["custom.css"]
html_js_files = ["lab.js"]
html_show_sphinx = False


def _page_context(app, pagename, templatename, context, doctree):
    context["metatags"] = (
        f'<meta http-equiv="Content-Security-Policy" content="{CSP}">' + context.get("metatags", "")
    )


# before Sphinx reads its settings: the logo and the pages that include generated text must exist
docs_circuits.generate()
docs_sim.generate()
docs_art.generate()
docs_status_gifs.generate()
docs_setup_panels.generate()
docs_howto_panels.generate()
docs_requirements.generate()
docs_trace.generate()
LINES = docs_bom.load_lines()
docs_registers.generate(fitted=docs_bom.fitted(LINES))
docs_links.link_generated(docs_bom.part_index(LINES), docs_registers.OUT.parent)
docs_bom.generate(repo=f"{REPOSITORY}/blob/{COMMIT}/")


def setup(app):
    app.connect("html-page-context", _page_context)
