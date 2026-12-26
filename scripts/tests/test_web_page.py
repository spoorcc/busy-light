# SPDX-License-Identifier: Apache-2.0
"""scripts/web_page.py: one file with its security policy (SW-034; TC-394)."""

from __future__ import annotations

import base64
import gzip
import hashlib
import re
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
SCRIPT = ROOT / "scripts/web_page.py"
FAILED = 2
HTML = (
    '<html><head><link rel="stylesheet" href="a.css">\n<link rel="stylesheet" href="b.css">\n'
    '</head><body><!-- note --><img src="x.svg" alt=""><script src="a.js"></script>\n'
    '<script src="b.js"></script></body></html>'
)


@pytest.fixture
def page(tmp_path: Path) -> Path:
    (tmp_path / "a.css").write_text("/* note */\nb { top: 0; }\n")
    (tmp_path / "b.css").write_text("i { top: 1px; }\n")
    (tmp_path / "a.js").write_text('// note\nconst u = "a//b";\n')
    (tmp_path / "b.js").write_text("run(u);\n")
    (tmp_path / "x.svg").write_text("<svg/>")
    (tmp_path / "p.html").write_text(HTML)
    return tmp_path / "p.html"


def run(page: Path) -> tuple[subprocess.CompletedProcess[str], Path]:
    out = page.parent / "out.c"
    done = subprocess.run(
        [sys.executable, "-I", SCRIPT, out, f"p={page}"],
        capture_output=True,
        text=True,
        check=False,
    )
    return done, out


def read(out: Path) -> tuple[str, str]:
    text = out.read_text()
    data = bytes(int(b, 16) for b in re.findall(r"0x(..),", text))
    lines = re.search(r'^\t"(.*)",$', text, re.M)
    assert lines is not None
    return lines[1].replace("\\r\\n", "\n"), gzip.decompress(data).decode()


def digest(text: str) -> str:
    return "'sha256-" + base64.b64encode(hashlib.sha256(text.encode()).digest()).decode() + "'"


def check_policy(lines: str, html: str) -> None:
    """What a browser does: the hash of the text between the tags must be in the policy."""
    (style,) = re.findall(r"<style>(.*?)</style>", html, re.S)
    (script,) = re.findall(r"<script>(.*?)</script>", html, re.S)
    assert f"script-src {digest(script)};" in lines
    assert f"style-src {digest(style)};" in lines
    assert "default-src 'none'" in lines
    assert "unsafe" not in lines


def test_one_file(page: Path) -> None:
    done, out = run(page)
    assert done.returncode == 0, done.stderr
    lines, html = read(out)
    check_policy(lines, html)
    assert "note" not in html
    assert 'const u = "a//b";\nrun(u);' in html  # one script, in the order of the files
    assert "b { top: 0; }\ni { top: 1px; }" in html  # the order of the files
    assert "data:image/svg+xml;base64," in html
    assert not re.search(r'(?:src|href)="(?!data:)', html)
    first = out.read_bytes()
    run(page)
    assert out.read_bytes() == first


@pytest.mark.parametrize(
    ("file", "text", "reason"),
    [
        ("p.html", HTML.replace("<body>", '<body onload="x()">'), "event handler"),
        ("p.html", HTML.replace("<body>", '<body style="top: 0">'), "a style"),
        ("p.html", HTML.replace("a.js", "https://cdn.example/a.js"), "another server"),
        ("p.html", re.sub("<script.*script>", "", HTML, flags=re.S), "script files"),
        ("p.html", HTML + "<script>1</script>", "script files"),
        ("a.css", "@import 'x.css';", "another server"),
        ("a.css", "b { background: url(//x.example/a.png); }", "another server"),
        ("a.js", "document.body.innerHTML = name;", "innerHTML"),
        ("a.js", None, "No such file"),
    ],
)
def test_a_wrong_page(page: Path, file: str, text: str | None, reason: str) -> None:
    if text is None:
        (page.parent / file).unlink()
    else:
        (page.parent / file).write_text(text)
    done, out = run(page)
    assert done.returncode == FAILED
    assert reason in done.stderr
    assert not out.exists()


def test_the_limit(page: Path) -> None:
    noise = "".join(hashlib.sha256(str(i).encode()).hexdigest() for i in range(700))
    (page.parent / "a.js").write_text(f'const x = "{noise}";')
    done, _ = run(page)
    assert done.returncode == FAILED
    assert "the limit is 20480" in done.stderr


def test_usage() -> None:
    done = subprocess.run([sys.executable, "-I", SCRIPT, "x"], capture_output=True, check=False)
    assert done.returncode == FAILED


@pytest.mark.parametrize("name", ["setup", "web"])
def test_the_pages_of_the_device(tmp_path: Path, name: str) -> None:
    out = tmp_path / "out.c"
    done = subprocess.run(
        [sys.executable, "-I", SCRIPT, out, f"{name}={ROOT}/sw/app/web/{name}.html"], check=False
    )
    assert done.returncode == 0
    lines, html = read(out)
    check_policy(lines, html)
    logo = (ROOT / "docs/site/_art/logo.svg").read_bytes()
    assert (ROOT / "sw/app/web/logo.svg").read_bytes() == logo
    assert html.isascii()
