# SPDX-License-Identifier: Apache-2.0
"""Sphinx configuration of the documentation site (plan 28, SYS-054)."""

import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / "scripts"))
import docs_circuits  # noqa: E402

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
html_theme_options = {"announcement": BANNER}
html_static_path = ["_static"]
html_css_files = ["custom.css"]
html_show_sphinx = False


def _page_context(app, pagename, templatename, context, doctree):
    context["metatags"] = (
        f'<meta http-equiv="Content-Security-Policy" content="{CSP}">' + context.get("metatags", "")
    )


def setup(app):
    app.connect("builder-inited", lambda _app: docs_circuits.generate())
    app.connect("html-page-context", _page_context)
