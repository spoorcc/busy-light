# SPDX-License-Identifier: Apache-2.0
"""scripts/push_state.py against a small TLS server (plan 36 N14, SYS-040, SYS-034)."""

from __future__ import annotations

import base64
import hashlib
import json
import ssl
import subprocess
import sys
import threading
import time
from collections.abc import Iterator
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any

import push_state
import pytest

SCRIPT = Path(__file__).resolve().parents[1] / "push_state.py"

TOKEN = "0123456789abcdef0123456789abcdef"


class Server(ThreadingHTTPServer):
    daemon_threads = True

    def __init__(self, folder: Path) -> None:
        self.codes: list[int | None] = []  # the next answers; None: no answer; empty: 200
        self.raw: list[bytes] = []
        self.seen: list[tuple[str, str | None, dict[str, Any]]] = []
        super().__init__(("127.0.0.1", 0), Handler)
        context = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
        context.load_cert_chain(folder / "cert.pem", folder / "key.pem")
        self.socket = context.wrap_socket(self.socket, server_side=True)
        self.url = f"https://127.0.0.1:{self.server_address[1]}/api/v1/push"

    def handle_error(
        self, request: Any, client_address: Any
    ) -> None:  # a client that leaves is normal
        pass


class Handler(BaseHTTPRequestHandler):
    server: Server

    def do_POST(self) -> None:  # noqa: N802 - the name of http.server
        raw = self.rfile.read(int(self.headers["Content-Length"]))
        self.server.raw.append(raw)
        body = json.loads(raw)
        self.server.seen.append((self.path, self.headers["Authorization"], body))
        code = self.server.codes.pop(0) if self.server.codes else 200
        if code is None:
            self.connection.close()
            return
        self.send_response(code)
        self.send_header("Content-Length", "0")
        self.end_headers()

    def log_message(self, *args: Any) -> None:
        pass


@pytest.fixture(scope="module")
def folder(tmp_path_factory: pytest.TempPathFactory) -> Path:
    path: Path = tmp_path_factory.mktemp("cert")
    command = (
        "openssl req -x509 -newkey ec -pkeyopt ec_paramgen_curve:P-256 -nodes -days 2 "
        "-subj /CN=test -keyout key.pem -out cert.pem"
    )
    subprocess.run(command.split(), cwd=path, check=True, capture_output=True)
    return path


@pytest.fixture(scope="module")
def pin(folder: Path) -> str:
    """By openssl, not by the code under test."""
    key = subprocess.run(
        ["openssl", "x509", "-in", folder / "cert.pem", "-pubkey", "-noout"],
        check=True,
        capture_output=True,
    ).stdout
    der = subprocess.run(
        ["openssl", "pkey", "-pubin", "-outform", "DER"],
        input=key,
        check=True,
        capture_output=True,
    ).stdout
    return base64.b64encode(hashlib.sha256(der).digest()).decode()


@pytest.fixture
def server(folder: Path, monkeypatch: pytest.MonkeyPatch) -> Iterator[Server]:
    monkeypatch.setenv("LUMNAL_TOKEN", TOKEN)
    monkeypatch.setattr(push_state, "WAIT_S", 0.01)
    server = Server(folder)
    thread = threading.Thread(target=server.serve_forever, args=(0.02,), daemon=True)
    thread.start()
    yield server
    server.shutdown()
    server.server_close()
    thread.join()


def run(server: Server, pin: str, *args: str) -> int:
    return push_state.main([*args, "--url", server.url, "--pin", pin])


@pytest.mark.parametrize(
    ("args", "body"),
    [
        (["success"], {"state": "success"}),
        (["--level", "40"], {"level": 40}),
        (["--level", "0"], {"level": 0}),
        (["--heartbeat"], {"heartbeat": True}),
    ],
)
def test_a_message(server: Server, pin: str, args: list[str], body: dict[str, Any]) -> None:
    assert run(server, pin, *args) == 0
    assert server.seen == [("/api/v1/push", f"Bearer {TOKEN}", body)]


def test_letters_outside_ascii_go_without_backslashes(server: Server, pin: str) -> None:
    """The receiver refuses each backslash in the body (push_body.c)."""
    assert run(server, pin, "café") == 0
    assert server.raw == ['{"state": "café"}'.encode()]


def test_the_pin_with_its_prefix(server: Server, pin: str) -> None:
    assert run(server, f"sha256//{pin}", "success") == 0


def test_another_device_gets_no_token(server: Server, capsys: pytest.CaptureFixture[str]) -> None:
    other = base64.b64encode(bytes(32)).decode()
    assert run(server, other, "success") == 1
    assert server.seen == []
    assert "token was not sent" in capsys.readouterr().err


@pytest.mark.parametrize("bad", ["", "abc", "sha256//" + "A" * 40, "not base64 !"])
def test_a_wrong_fingerprint_text(server: Server, bad: str) -> None:
    with pytest.raises(SystemExit) as stop:
        run(server, bad, "success")
    assert stop.value.code == 2
    assert server.seen == []


def test_no_fingerprint(server: Server, capsys: pytest.CaptureFixture[str]) -> None:
    with pytest.raises(SystemExit) as stop:
        push_state.main(["success", "--url", server.url])
    assert stop.value.code == 2
    assert "--pin" in capsys.readouterr().err
    assert server.seen == []


def test_http_without_tls_is_refused(pin: str) -> None:
    with pytest.raises(SystemExit) as stop:
        push_state.main(["success", "--url", "http://127.0.0.1:1/", "--pin", pin])
    assert stop.value.code == 2


@pytest.mark.parametrize("first", [429, 503, None])
def test_tries_again(server: Server, pin: str, first: int | None) -> None:
    server.codes = [first, first]
    assert run(server, pin, "success") == 0
    assert len(server.seen) == 3


def test_stops_after_three_tries(
    server: Server, pin: str, capsys: pytest.CaptureFixture[str]
) -> None:
    server.codes = [503] * 9
    assert run(server, pin, "success") == 1
    assert len(server.seen) == 3
    assert "503" in capsys.readouterr().err


def test_no_server(server: Server, pin: str, capsys: pytest.CaptureFixture[str]) -> None:
    arguments = ["success", "--url", "https://127.0.0.1:1/", "--pin", pin]
    assert push_state.main(arguments) == 1
    assert "no answer" in capsys.readouterr().err


@pytest.mark.parametrize("code", [400, 401, 404, 409, 413])
def test_a_refusal_is_not_tried_again(
    server: Server, pin: str, code: int, capsys: pytest.CaptureFixture[str]
) -> None:
    server.codes = [code]
    assert run(server, pin, "success") == 1
    assert len(server.seen) == 1
    text = capsys.readouterr().err
    assert str(code) in text
    assert TOKEN not in text


def test_the_token_from_a_file(
    server: Server, pin: str, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.delenv("LUMNAL_TOKEN")
    file = tmp_path / "token"
    file.write_text(TOKEN + "\n", encoding="ascii")
    assert run(server, pin, "success", "--token-file", str(file)) == 0
    assert server.seen[0][1] == f"Bearer {TOKEN}"


def test_no_token(server: Server, pin: str, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("LUMNAL_TOKEN")
    with pytest.raises(SystemExit) as stop:
        run(server, pin, "success")
    assert "LUMNAL_TOKEN" in str(stop.value.code)
    assert server.seen == []


def test_every_repeats_and_survives_a_busy_time(
    server: Server, pin: str, monkeypatch: pytest.MonkeyPatch
) -> None:
    waits: list[float] = []

    def sleep(seconds: float) -> None:
        if seconds == 120:
            waits.append(seconds)
        if len(waits) == 3:
            raise KeyboardInterrupt

    monkeypatch.setattr(time, "sleep", sleep)
    server.codes = [200, 503, 503, 503, 200]
    with pytest.raises(KeyboardInterrupt):
        run(server, pin, "success", "--every", "120")
    assert len(server.seen) == 5


def test_every_stops_at_a_refusal(server: Server, pin: str) -> None:
    server.codes = [200, 401]
    assert run(server, pin, "success", "--every", "0.01") == 1
    assert len(server.seen) == 2


@pytest.mark.parametrize("size", [0, 1, 2, 5, 60, 200])
def test_a_certificate_that_is_cut_off(folder: Path, size: int) -> None:
    der = ssl.PEM_cert_to_DER_cert((folder / "cert.pem").read_text(encoding="ascii"))
    with pytest.raises(ValueError):
        push_state.public_key_info(der[:size])


def test_as_a_command(server: Server, pin: str) -> None:
    done = subprocess.run(
        [sys.executable, "-I", SCRIPT, "success", "--url", server.url, "--pin", pin],
        env={"LUMNAL_TOKEN": TOKEN},
        capture_output=True,
        text=True,
        timeout=20,
        check=False,
    )
    assert (done.returncode, done.stdout, done.stderr) == (0, "", "")
