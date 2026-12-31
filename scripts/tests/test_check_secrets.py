# SPDX-License-Identifier: Apache-2.0
"""Tests of check_secrets.py. The false secrets are made here, so this file has none."""

import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts"))

import check_secrets as secrets  # noqa: E402

HEAD = "-----BEGIN " + "EC PRIVATE KEY-----"


@pytest.mark.parametrize(
    ("text", "name"),
    [
        (HEAD + "\n" + "Ab1+" * 16, "private key"),
        ('"' + HEAD + '\\n"\n    "' + "Ab1+" * 16, "private key"),
        ("ghp" + "_" + "a1" * 18, "GitHub token"),
        ("AKIA" + "ABCD1234" * 2, "AWS key"),
        ("xoxb" + "-" + "1234567890", "Slack token"),
        ("CONFIG_WIFI_" + 'PSK="abc"', "password in an option"),
    ],
)
def test_a_secret_in_any_file(text: str, name: str) -> None:
    for path in ("docs/a.md", "sw/app/tests/a/src/main.c"):
        assert secrets.scan(path, "first line\n" + text) == [f"{path}:2: {name}"]


def test_a_push_token() -> None:
    text = "Authorization: Bearer" + " " + "0a" * 16
    for path in ("docs/a.md", "sw/app/src/a.c", "sw/app/sim_tests/a.py"):
        assert secrets.scan(path, text) == [f"{path}:1: Bearer token"]
    assert secrets.scan("sw/app/tests/a/src/main.c", text) == []


def test_no_secret() -> None:
    text = HEAD + '\nAAAA\n"Bearer <your token>" Bearer $TOKEN CONFIG_WIFI_' + 'PSK=""'
    assert secrets.scan("docs/a.md", text) == []


def test_a_password_in_the_code() -> None:
    text = "static const char wifi_password[] = " + '"hunter22";'
    assert secrets.scan("sw/app/src/a.c", text) == ["sw/app/src/a.c:1: password in the code"]
    assert secrets.scan("sw/app/tests/a/src/main.c", text) == []
    assert secrets.scan("docs/a.md", text) == []


def test_the_result_does_not_show_the_secret(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    monkeypatch.setattr(secrets, "ROOT", tmp_path)
    token = "ghp" + "_" + "a1" * 18
    (tmp_path / "a.txt").write_text(token, encoding="utf-8")
    assert secrets.main(["a.txt", "deleted.txt"]) == 1
    out = capsys.readouterr().out
    assert "a.txt:1: GitHub token" in out
    assert token not in out


def test_the_repository_has_no_finding() -> None:
    assert secrets.main([]) == 0
