# SPDX-License-Identifier: Apache-2.0
"""scripts/board_update.py against a board that is not real (plan 40 section 6.4, TC-029)."""

from __future__ import annotations

import random
from pathlib import Path
from typing import Any

import board_update
import push_state
import pytest
from board_update import Failed, NoAnswer, Pushes, Updates, hash_of

STATE: dict[str, Any] = {
    "csrf": "c",
    "store": "saved",
    "name": "Lumnal",
    "max": 80,
    "flow": "one",
    "flows": ["one", "two"],
    "ssid": "net",
    "pin": "p",
    "fingerprint": "f",
    "jenkins": {"url": "u", "age_s": 1},
}


MAX = 1_000_000


def file(mark: int, size: int = 9000) -> bytes:
    head = bytes(12) + size.to_bytes(4, "little") + bytes(16)
    return head + bytes(size) + board_update.HASH_RECORD + bytes([mark]) * 32


class Board:
    """The requests of Lumnal. A clock without waiting: each request takes 0.1 s."""

    password = "x"

    def __init__(self, runs: bytes) -> None:
        self.time = 0.0
        self.state = {**STATE}
        self.running = self.old = hash_of(runs)
        self.phase, self.error, self.got = "none", "", b""
        self.size = 0
        self.confirmed, self.result = True, "none"
        self.goes_back = self.session = False
        self.refuse = ""
        self.lose: list[str] = []  # the answers to lose, by the start of the path
        self.gone_until = self.trial_since = self.restart_at = -1.0
        self.resets = 0
        self.keeps_settings = True

    def close(self) -> None: ...

    def wait(self, s: float) -> None:
        self.time += s
        self.settle()

    def reset(self) -> None:
        self.resets += 1
        self.start(5)

    def start(self, away: float) -> None:
        self.gone_until, self.session = self.time + away, False
        if self.phase == "restart":
            self.confirmed, self.running = False, hash_of(self.got)
            self.trial_since = self.gone_until
        elif not self.confirmed:
            self.back()
        self.phase, self.got = "none", b""

    def back(self) -> None:
        self.running, self.confirmed, self.result = self.old, True, "back"

    def step(self) -> None:
        self.wait(0.1)

    def settle(self) -> None:
        if self.phase == "restart" and self.time > self.restart_at:
            self.start(15)
            if not self.keeps_settings:
                self.state["name"] = "lost"
        on_trial = not self.confirmed and self.time > self.trial_since
        if on_trial and self.goes_back and self.time > self.trial_since + 25:
            self.back()
            self.gone_until, self.session = self.time + 15, False
        elif on_trial and not self.goes_back and self.time > self.trial_since + 20:
            self.old, self.confirmed, self.result = self.running, True, "ok"

    def login(self) -> dict[str, Any]:
        self.step()
        if self.time < self.gone_until:
            raise NoAnswer
        self.session = True
        return dict(self.state)

    def ask(self, path: str, body: Any = None) -> tuple[int, dict[str, Any]]:
        self.step()
        if self.time < self.gone_until:
            raise NoAnswer
        if not self.session:
            return 401, {}
        answer = self.answer(path, body)
        if self.lose and path.startswith(self.lose[0]):
            self.lose.pop(0)
            raise NoAnswer
        return answer

    def answer(self, path: str, body: Any) -> tuple[int, dict[str, Any]]:  # noqa: PLR0911
        if path == "update":
            return 200, self.info()
        if path == "state":
            return 200, dict(self.state)
        if path == "update/begin":
            if body["size"] > MAX:
                return 413, {"error": "size"}
            self.phase, self.size, self.got, self.error = "light", body["size"], b"", ""
            return 202, {}
        if path.startswith("update/data"):
            at = int(path.split("=")[1])
            if at != len(self.got):
                return 409, {}
            self.got += body
            return 200, {"next": len(self.got)}
        if path == "update/end":
            self.error = "same" if hash_of(self.got) == self.running else self.refuse
            self.phase = "none" if self.error else "restart"
            self.restart_at = self.time + 3
            return 202, {}
        self.state |= {"flow": body["name"]} if path == "flow" else body
        return 200, {}

    def info(self) -> dict[str, Any]:
        info = {
            "next": len(self.got),
            "state": self.phase,
            "error": self.error,
            "confirmed": self.confirmed,
            "running": {"hash": self.running},
            "last": {"result": self.result},
        }
        if self.phase == "light":
            self.phase = "receive"
        return info


def updates(board: Board, port: bool = False) -> Updates:
    u = Updates(board, None, board if port else None)  # type: ignore[arg-type]
    u.wait, u.now = board.wait, lambda: board.time
    return u


OLD, NEW = file(1), file(2)


def test_the_hash_of_a_file() -> None:
    assert hash_of(NEW) == "02020202"
    with pytest.raises(ValueError, match="no hash"):
        hash_of(bytes(100))


def test_a_new_firmware_with_lost_answers() -> None:
    board = Board(OLD)
    board.lose = ["update/data", "update/data", "update/end"]
    assert "confirmed after" in updates(board).expect_new(NEW)
    assert board.running == hash_of(NEW)


@pytest.mark.parametrize("fault", ["settings", "back", "refused"])
def test_a_new_firmware_that_is_not_good(fault: str) -> None:
    board = Board(OLD)
    board.keeps_settings = fault != "settings"
    board.goes_back = fault == "back"
    board.refuse = "signature" if fault == "refused" else ""
    with pytest.raises(Failed):
        updates(board).expect_new(NEW)


@pytest.mark.parametrize("port", [True, False])
def test_the_way_back(port: bool) -> None:
    board = Board(OLD)
    board.goes_back = True
    text = updates(board, port).expect_back(NEW, change=True)
    assert "settings changed on trial are there" in text
    assert board.running == hash_of(OLD)
    assert board.resets == (1 if port else 0)
    assert (board.state["name"], board.state["max"], board.state["flow"]) == ("Lumnal", 80, "one")


def test_no_way_back() -> None:
    with pytest.raises(Failed):
        updates(Board(OLD)).expect_back(NEW)


def test_a_refused_file() -> None:
    board = Board(OLD)
    board.refuse = "signature"
    u = updates(board)
    assert u.expect_error(NEW, "signature") == "refused: signature"
    assert u.expect_error(file(3, MAX), "size") == "refused: size"
    with pytest.raises(Failed, match="expected damaged, got signature"):
        u.expect_error(NEW, "damaged")
    board.refuse = ""
    with pytest.raises(Failed, match="no error"):
        u.expect_error(NEW, "damaged")


def test_resets_at_random_times() -> None:
    board = Board(OLD)
    u, chance = updates(board, True), random.Random(3)
    both = {hash_of(OLD), hash_of(NEW)}
    texts = []
    for _ in range(40):
        new = NEW if board.running == hash_of(OLD) else OLD
        texts.append(u.reset_once(new, both, chance))
    assert board.resets == len(texts)
    for part in ("of the upload", "after the restart", "last ok", "last back"):
        assert any(part in t for t in texts), part


def test_a_reset_that_loses_the_settings() -> None:
    board = Board(OLD)
    board.keeps_settings = False
    u, chance = updates(board, True), random.Random(3)
    with pytest.raises(Failed, match="settings"):
        for _ in range(10):
            u.reset_once(NEW if board.running == hash_of(OLD) else OLD, {hash_of(OLD)}, chance)


def test_the_pushes() -> None:
    answers: list[Exception | None] = [None, push_state.Unavailable("x"), push_state.Refused("y")]

    def send(*_: Any) -> None:
        error = answers.pop(0)
        if error:
            raise error

    pushes = Pushes("https://x", b"", "t", send)
    pushes.one()
    pushes.away = True
    pushes.one()
    pushes.away = False
    pushes.one()
    assert (pushes.good, pushes.missed, len(pushes.faults)) == (1, 1, 1)


def test_the_command(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    pin = "A" * 43 + "="
    path = tmp_path / "new.bin"
    path.write_bytes(NEW)
    good = [str(path), "--url", "https://x", "--pin", pin]
    monkeypatch.delenv("LUMNAL_PASSWORD", raising=False)
    with pytest.raises(SystemExit, match="LUMNAL_PASSWORD"):
        board_update.main(good)
    for wrong in ([*good, "--resets", "2"], [*good, "--url", "http://x"]):
        with pytest.raises(SystemExit):
            board_update.arguments(wrong)
    board = Board(OLD)
    u = updates(board)
    args = board_update.arguments([*good, "--count", "2"])
    assert board_update.run(args, u) == 1  # the same file again is no way to a new firmware
