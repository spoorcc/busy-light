#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Install firmware files on a development board over the network, and look at the result
(SYS-029, TC-029; plan 40 section 6.4, tests B1, B2, B3 and B5). For tests only.

    LUMNAL_PASSWORD=<password> python3 board_update.py --url https://<address> \\
        --pin <fingerprint> --expect new --count 20 a.bin b.bin

The files are used in turn. --expect tells the good result of each:
  new    the new firmware runs and confirms itself
  back   the new firmware starts, and the old one is there again in 60 s
  name   Lumnal refuses the file with this error, for example: signature
--resets N resets the board N times over its serial port, at random times of an update. A reset is
not a power cut. --change writes other settings while a firmware is on trial.
With LUMNAL_TOKEN, a push goes to the board each 5 s.

After each update the settings must be the same. Ends with 0 only when each result was good.
"""

from __future__ import annotations

import argparse
import contextlib
import hmac
import http.client
import json
import os
import random
import select
import ssl
import sys
import threading
import time
from collections.abc import Callable
from dataclasses import dataclass, field
from http import HTTPStatus
from pathlib import Path
from typing import Any, Protocol
from urllib.parse import urlsplit

sys.path.insert(0, str(Path(__file__).resolve().parent))
import push_state  # noqa: E402

PIECE = 4096
HEADER = 32
HASH_RECORD = bytes.fromhex("10002000")  # SHA-256, 32 bytes
TIMEOUT_S = 10.0
CONNECT_S = 3.0  # a board that restarts gives no answer
REUSE_S = 1.5  # Lumnal ends a connection after 3 s, and after 0.3 s without a request
TRIES = 20
START_S = 120.0  # as the page: the swap, the start and the network
CONFIRM_S = 40.0
SWAP_S = 20.0  # the first swap, to the new firmware
BACK_S = 60.0  # SYS-029: from the start of the new firmware
PUSH_EACH_S = 5.0
PUSH_LIMIT_S = 10.0
AFTER_MARK_S = 45.0  # the swap and the first start, for the random resets
SETTINGS = ("name", "max", "flow", "ssid", "pin", "fingerprint")
JENKINS = ("url", "user", "token", "old", "time", "cert")


class Failed(Exception):
    """A result that is not good."""


class SessionOver(Failed):
    """The board has started again."""


class NoAnswer(Exception):
    """The board is not there, or it starts."""


def hash_of(file: bytes) -> str:
    """The first 8 digits of the hash of a signed file, as Lumnal shows them."""
    at = file.find(HASH_RECORD, HEADER + int.from_bytes(file[12:16], "little"))
    if at < 0:
        raise ValueError("this file has no hash")
    return file[at + 4 : at + 8].hex()


class Link:
    """One connection, and the login. Each new connection must show the key of the board."""

    def __init__(self, url: str, pin: bytes, password: str) -> None:
        parts = urlsplit(url)
        self.place = (parts.hostname or "", parts.port or 443)
        self.origin = url.rstrip("/")
        self.pin, self.password = pin, password
        self.extra: dict[str, str] = {}
        self.client: http.client.HTTPSConnection | None = None
        self.opened = 0.0

    def connect(self) -> http.client.HTTPSConnection:
        context = ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
        context.minimum_version = ssl.TLSVersion.TLSv1_2
        context.check_hostname = False  # the fingerprint takes the place of the name
        context.verify_mode = ssl.CERT_NONE
        client = http.client.HTTPSConnection(*self.place, timeout=CONNECT_S, context=context)
        client.connect()
        client.sock.settimeout(TIMEOUT_S)
        seen = push_state.pin_of(client.sock.getpeercert(binary_form=True) or b"")
        if not hmac.compare_digest(seen, self.pin):
            client.close()
            raise Failed("this is another device, or it has a new key")
        return client

    def close(self) -> None:
        if self.client:
            self.client.close()
            self.client = None

    def usable(self) -> http.client.HTTPSConnection:
        """The open connection, if it is young and the board did not end it. Else a new one."""
        if self.client and (
            time.monotonic() - self.opened > REUSE_S
            or select.select([self.client.sock], [], [], 0)[0]
        ):
            self.close()
        if not self.client:
            self.client = self.connect()
            self.opened = time.monotonic()
        return self.client

    def ask(self, path: str, body: Any = None) -> tuple[int, dict[str, Any]]:
        """The code and the JSON of one request. Bytes go as a piece of a file."""
        raw = isinstance(body, bytes)
        kind = "application/octet-stream" if raw else "application/json"
        headers = {"Origin": self.origin, **self.extra}
        data = body if raw else None if body is None else json.dumps(body).encode()
        if body is not None:
            headers["Content-Type"] = kind
        try:
            client = self.usable()
            method = "GET" if body is None else "POST"
            client.request(method, f"/api/v1/{path}", data, headers)
            answer = client.getresponse()
            text = answer.read()
        except (OSError, http.client.HTTPException) as error:
            self.close()
            raise NoAnswer(type(error).__name__) from error
        for cookie in answer.headers.get_all("Set-Cookie") or []:
            if cookie.startswith("__Host-s="):
                self.extra["Cookie"] = cookie.split(";")[0]
        if answer.will_close:
            self.close()
        return answer.status, json.loads(text) if text else {}

    def login(self) -> dict[str, Any]:
        """A new session; the state of the board. The check of a password is slow."""
        self.extra = {}
        self.close()
        code, _ = self.ask("login", {"password": self.password})
        if code != HTTPStatus.OK:
            raise Failed(f"login: HTTP {code}")
        code, state = self.ask("state")
        if code != HTTPStatus.OK:
            raise Failed(f"state: HTTP {code}")
        self.extra["X-Lumnal-Csrf"] = state["csrf"]
        return state


class Port(Protocol):
    def reset(self) -> None: ...


class Console:
    """The serial port of the board: its text goes to a file, and RTS resets the chip."""

    def __init__(self, port: str, log: Path) -> None:
        import serial  # noqa: PLC0415 - only for a board

        self.line = serial.Serial()
        self.line.port, self.line.baudrate, self.line.timeout = port, 115200, 0.5
        self.line.dtr = self.line.rts = False
        self.line.open()
        self.log = log
        threading.Thread(target=self.read, daemon=True).start()

    def read(self) -> None:
        with self.log.open("a", encoding="utf-8") as to:
            while True:
                line = self.line.readline()
                if line:
                    text = line.decode(errors="replace").rstrip()
                    to.write(f"{time.strftime('%H:%M:%S')} {text}\n")
                    to.flush()

    def reset(self) -> None:
        self.line.rts = True
        time.sleep(0.1)
        self.line.rts = False


@dataclass
class Pushes:
    """A push each 5 s. An answer that takes too long while the board is there is a fault."""

    url: str
    pin: bytes
    token: str
    send: Callable[..., None] = push_state.send
    good: int = 0
    missed: int = 0
    slowest: float = 0.0
    away: bool = False  # the board restarts
    faults: list[str] = field(default_factory=list)
    _stop: threading.Event = field(default_factory=threading.Event)

    def one(self) -> None:
        away, start = self.away, time.monotonic()
        try:
            self.send(f"{self.url}/api/v1/push", self.pin, self.token, {"state": "success"})
        except (push_state.Refused, push_state.Unavailable) as error:
            if away or self.away:
                self.missed += 1
            else:
                self.faults.append(f"{time.strftime('%H:%M:%S')} push: {error}")
            return
        took = time.monotonic() - start
        self.good += 1
        self.slowest = max(self.slowest, took)
        if took > PUSH_LIMIT_S:
            self.faults.append(f"{time.strftime('%H:%M:%S')} push: {took:.1f} s")

    def run(self) -> None:
        while not self._stop.wait(PUSH_EACH_S):
            self.one()

    def stop(self) -> None:
        self._stop.set()


def settings_of(state: dict[str, Any]) -> dict[str, Any]:
    """What an update must not change."""
    jenkins = {name: state.get("jenkins", {}).get(name) for name in JENKINS}
    return {name: state.get(name) for name in SETTINGS} | {"jenkins": jenkins}


class Updates:
    def __init__(self, link: Link, pushes: Pushes | None = None, port: Port | None = None) -> None:
        self.link, self.pushes, self.port = link, pushes, port
        self.wait: Callable[[float], None] = time.sleep
        self.now = time.monotonic

    def away(self, away: bool) -> None:
        if self.pushes:
            self.pushes.away = away

    def info(self) -> dict[str, Any]:
        """The state of the update. A lost answer: again."""
        for left in reversed(range(TRIES)):
            try:
                code, data = self.link.ask("update")
            except NoAnswer:
                if left == 0:
                    raise
                self.wait(1)
                continue
            if code == HTTPStatus.UNAUTHORIZED:
                raise SessionOver("the board started again")
            if code != HTTPStatus.OK:
                raise Failed(f"update: HTTP {code}")
            return data
        raise AssertionError

    def send_pieces(self, file: bytes, stop_at: int | None) -> dict[str, Any]:
        """All pieces, or those before stop_at. An answer can be lost: the board tells the place."""
        info = self.info()
        while info["state"] == "receive" and info["next"] < len(file):
            at = info["next"]
            if stop_at is not None and at >= stop_at:
                break
            try:
                code, data = self.link.ask(f"update/data?at={at}", file[at : at + PIECE])
            except NoAnswer:
                code, data = 0, {}
            if code == HTTPStatus.OK:
                info["next"] = data["next"]
            else:
                info = self.info()
        return info

    def while_state(self, name: str) -> dict[str, Any]:
        info = self.info()
        while info["state"] == name:
            self.wait(0.3)
            info = self.info()
        return info

    def upload(self, file: bytes, stop_at: int | None = None) -> str:
        """The error of a refused file; empty: the board restarts, or the upload is at stop_at."""
        body = {"password": self.link.password, "size": len(file)}
        self.link.close()  # the check of the password takes most of the time of a connection
        code, data = self.link.ask("update/begin", body)
        if code != HTTPStatus.ACCEPTED:
            return str(data.get("error") or f"HTTP {code}")
        self.while_state("light")
        info = self.send_pieces(file, stop_at)
        if stop_at is not None and info["next"] >= stop_at:
            return ""
        if info["state"] == "receive":
            with contextlib.suppress(NoAnswer):  # the state tells it
                self.link.ask("update/end", {})
            info = self.while_state("check")
        if info["state"] == "receive":
            raise Failed("the board did not get the end of the file")
        return str(info["error"]) if info["state"] == "none" else ""

    def back_online(self, limit_s: float) -> dict[str, Any]:
        """Wait for a start of the board. The old session ends with it."""
        end = self.now() + limit_s
        while self.now() < end:
            try:
                return self.link.login()
            except NoAnswer:
                self.wait(0.5)
        raise Failed(f"the board did not answer in {limit_s:.0f} s")

    def wait_gone(self) -> None:
        """The session of before the restart gives 401, or nobody answers."""
        end = self.now() + AFTER_MARK_S
        while self.now() < end:
            try:
                if self.link.ask("update")[0] == HTTPStatus.UNAUTHORIZED:
                    return
            except NoAnswer:
                return
            self.wait(0.3)
        raise Failed("the board did not restart")

    def confirmed(self, limit_s: float = CONFIRM_S) -> dict[str, Any]:
        end = self.now() + limit_s
        while self.now() < end:
            info = self.info()
            if info["confirmed"]:
                return info
            self.wait(0.5)
        raise Failed(f"not confirmed in {limit_s:.0f} s")

    def change_settings(self, state: dict[str, Any]) -> dict[str, Any]:
        """Other values for the settings that have no effect on the network, saved in the flash."""
        flow = next((f for f in state["flows"] if f != state["flow"]), state["flow"])
        new = {
            "name": "Trial" if state["name"] != "Trial" else "Trial 2",
            "max": 40 if state["max"] != 40 else 60,  # noqa: PLR2004
            "flow": flow,
        }
        self.write_settings(new)
        while (store := self.link.ask("state")[1].get("store")) != "saved":
            if store != "pending":
                raise Failed(f"the settings are {store}")
            self.wait(0.1)
        return new

    def write_settings(self, new: dict[str, Any]) -> None:
        for path, body in (
            ("device", {"name": new["name"]}),
            ("light", {"max": new["max"]}),
            ("flow", {"name": new["flow"]}),
        ):
            code, _ = self.link.ask(path, body)
            if code != HTTPStatus.OK:
                raise Failed(f"{path}: HTTP {code}")

    def expect_new(self, file: bytes) -> str:
        before = settings_of(self.link.login())
        start = self.now()
        error = self.upload(file)
        if error:
            raise Failed(f"refused: {error}")
        self.away(True)
        sent = self.now()
        self.wait_gone()
        state = self.back_online(START_S)
        there = self.now()
        self.away(False)
        running = self.info()["running"]["hash"]
        if running != hash_of(file):
            raise Failed(f"{running} runs, not {hash_of(file)}")
        info = self.confirmed()
        if settings_of(state) != before or info["last"]["result"] != "ok":
            raise Failed(f"settings {settings_of(state)}, before {before}; last {info['last']}")
        return (
            f"upload {sent - start:.1f} s, there again after {there - sent:.1f} s, "
            f"confirmed after {self.now() - sent:.1f} s"
        )

    def expect_back(self, file: bytes, change: bool = False) -> str:
        state = self.link.login()
        before, old = settings_of(state), self.info()["running"]["hash"]
        error = self.upload(file)
        if error:
            raise Failed(f"refused: {error}")
        self.away(True)
        self.wait_gone()
        gone = self.now()
        end = gone + SWAP_S + BACK_S
        tried, new = 0.0, before
        changed: dict[str, Any] = {}
        while self.now() < end:
            try:
                state = self.link.login()
                info = self.info()
                if info["running"]["hash"] == old:
                    break
                tried = tried or self.now()
                if change and not changed:
                    changed = self.change_settings(state)
                    new = before | changed
            except (NoAnswer, SessionOver):
                pass
            self.wait(0.3)
        else:
            raise Failed(f"the old firmware was not there in {SWAP_S + BACK_S:.0f} s")
        took = self.now() - gone
        if self.port:  # after a hang the light shows the default flow until the next start
            self.link.close()
            self.port.reset()
            self.wait(1)
        seen = settings_of(self.back_online(START_S))
        self.away(False)
        if seen != new or info["last"]["result"] != "back" or not info["confirmed"]:
            raise Failed(f"settings {seen}, expected {new}; last {info['last']}")
        if changed:
            self.write_settings(before)
        on = f"new one online after {tried - gone:.1f} s, " if tried else ""
        text = ", settings changed on trial are there" if changed else ""
        if change and tried and not changed:
            raise Failed("the firmware on trial ended before it saved the settings")
        return f"{on}old one there {took:.1f} s after the restart, {info['last']}{text}"

    def expect_error(self, file: bytes, name: str) -> str:
        before, old = settings_of(self.link.login()), self.info()["running"]
        error = self.upload(file)
        info = self.info()
        if error != name:
            raise Failed(f"expected {name}, got {error or 'no error'}")
        if info["running"] != old or settings_of(self.link.login()) != before:
            raise Failed("the firmware or the settings changed")
        return f"refused: {error}"

    def reset_once(self, file: bytes, others: set[str], chance: random.Random) -> str:
        """A reset in the upload, or up to 45 s after the mark: the swap and the first start."""
        before = settings_of(self.link.login())
        stop_at = chance.randrange(1, len(file)) if chance.random() < 1 / 3 else None
        error = self.upload(file, stop_at)
        if error:
            raise Failed(f"refused: {error}")
        self.away(True)
        if stop_at is None:
            self.wait_gone()
            after = chance.uniform(0, AFTER_MARK_S)
            self.wait(after)
            text = f"{after:.2f} s after the restart"
        else:
            text = f"at byte {stop_at} of the upload"
        self.link.close()
        assert self.port
        self.port.reset()
        self.wait(1)
        self.back_online(START_S)
        info = self.confirmed(START_S)
        state = self.link.login()
        self.away(False)
        running = info["running"]["hash"]
        if running not in others | {hash_of(file)}:
            raise Failed(f"{text}: {running} runs")
        if settings_of(state) != before:
            raise Failed(f"{text}: settings {settings_of(state)}, before {before}")
        return f"{text}: {running} runs, last {info['last']['result']}"


def arguments(argv: list[str] | None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Install firmware files on a board, for tests.")
    parser.add_argument("files", nargs="+", type=Path)
    parser.add_argument("--url", required=True)
    parser.add_argument("--pin", type=push_state.read_pin, required=True, help="the fingerprint")
    parser.add_argument("--expect", default="new", help="new, back or the name of an error")
    parser.add_argument("--count", type=int, default=0, help="updates; default: each file once")
    parser.add_argument("--change", action="store_true", help="change settings on trial")
    parser.add_argument("--resets", type=int, default=0, metavar="N")
    parser.add_argument("--seed", type=int, default=0, help="for --resets")
    parser.add_argument("--port", help="the serial port: its text goes to --log")
    parser.add_argument("--log", type=Path, default=Path("board.log"))
    args = parser.parse_args(argv)
    if urlsplit(args.url).scheme != "https" or not urlsplit(args.url).hostname:
        parser.error("the address must start with https://")
    if args.resets and not args.port:
        parser.error("--resets needs --port")
    return args


def other_file(updates: Updates, files: list[bytes], turn: int) -> bytes:
    """The next file that does not run already."""
    updates.link.login()
    running = updates.info()["running"]["hash"]
    for i in range(len(files)):
        file = files[(turn + i) % len(files)]
        if hash_of(file) != running:
            return file
    raise Failed("each file has the firmware that runs")


def run(args: argparse.Namespace, updates: Updates) -> int:
    files = [path.read_bytes() for path in args.files]
    chance = random.Random(args.seed)
    bad = 0
    updates.back_online(START_S)  # the board can restart when the serial port opens
    count = args.resets or args.count or len(files)
    for i in range(count):
        try:
            if args.resets:
                file = other_file(updates, files, i)
                text = updates.reset_once(file, {hash_of(f) for f in files}, chance)
            elif args.expect == "new":
                text = updates.expect_new(files[i % len(files)])
            elif args.expect == "back":
                text = updates.expect_back(files[i % len(files)], args.change)
            else:
                text = updates.expect_error(files[i % len(files)], args.expect)
        except (Failed, NoAnswer) as error:
            bad += 1
            text = f"BAD: {type(error).__name__} {error}"
            updates.link.close()
        print(f"{time.strftime('%H:%M:%S')} {i + 1} of {count}: {text}", flush=True)
    return bad


def main(argv: list[str] | None = None) -> int:
    args = arguments(argv)
    password, token = os.environ.get("LUMNAL_PASSWORD", ""), os.environ.get("LUMNAL_TOKEN", "")
    if not password:
        raise SystemExit("board_update: put the password in LUMNAL_PASSWORD")
    url = args.url.rstrip("/")
    console = Console(args.port, args.log) if args.port else None
    pushes = Pushes(url, args.pin, token) if token else None
    if pushes:
        threading.Thread(target=pushes.run, daemon=True).start()
    bad = run(args, Updates(Link(url, args.pin, password), pushes, console))
    if pushes:
        pushes.stop()
        print(
            f"pushes: {pushes.good} good, slowest {pushes.slowest:.1f} s, "
            f"{pushes.missed} missed in a restart, {len(pushes.faults)} faults"
        )
        print("\n".join(pushes.faults))
        bad += len(pushes.faults)
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
