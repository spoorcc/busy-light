# SPDX-License-Identifier: Apache-2.0
"""TC-029, TC-401, TC-402, TC-404, TC-405 (SYS-029, SW-039, SW-040, SW-042, SW-043; plan 40 section
6.3, S1 to S3): an update over HTTPS on the running simulation. A start of it with a mark in slot 1
only changes the name of the firmware, see update_flash_sim.c."""

from __future__ import annotations

import http.client
import json
import random
import time
from pathlib import Path

import pytest
from firmware import BLOCK, MAX, OTHER_KEY, firmware, hash_of, next_start
from simulation import DARK, DEFAULT_UA, FLOW, Simulation, frame
from test_web import (
    HOST,
    PASSWORD,
    PORT,
    UNKNOWN,
    Browser,
    first_token,
    kinds,
    push,
    wait_saved,
)

BYTES = "application/octet-stream"
SEED = 40
CHANGED, PARTS = 200, 4
SMALL = 20000
STEPS = 14  # of the slot for this file: 2 erases, an erase and a write for 5 blocks, 2 marks
STOPPED = 9  # the exit code
CONFIRM_S = 20


class Uploader(Browser):
    """What the page does."""

    def piece(self, at: int | str, data: bytes, **more: str | None) -> tuple[int, dict]:
        headers = self.headers() | {"Content-Type": BYTES} | more
        connection = http.client.HTTPSConnection(HOST, PORT, timeout=12, context=UNKNOWN)
        path = f"/api/v1/update/data?at={at}"
        kept = {k: v for k, v in headers.items() if v is not None}
        connection.request("POST", path, data, kept)
        answer = connection.getresponse()
        text = answer.read()
        connection.close()
        return answer.status, json.loads(text) if text else {}

    def update(self) -> dict:
        status, data = self.ask("GET", "update")
        assert status == 200
        return data

    def wait(self, *states: str, limit_s: float = 15) -> dict:
        end = time.monotonic() + limit_s
        while (now := self.update())["state"] not in states:
            assert time.monotonic() < end, now
            time.sleep(0.02)
        return now

    def begin(self, size: int) -> None:
        assert self.change("update/begin", password=PASSWORD, size=size)[0] == 202
        self.wait("receive")

    def upload(self, file: bytes) -> dict:
        self.begin(len(file))
        for at in range(0, len(file), BLOCK):
            status, data = self.piece(at, file[at : at + BLOCK])
            if status != 200:
                return self.update()
            assert data["next"] == min(at + BLOCK, len(file))
        assert self.change("update/end")[0] == 202
        return self.wait("none", "restart")


@pytest.fixture
def up(sim) -> Uploader:
    uploader = Uploader()
    assert uploader.login() == 200
    return uploader


def log_in_again(limit_s: float = 30) -> Uploader:
    """After the restart of the program."""
    end = time.monotonic() + limit_s
    while True:
        try:
            uploader = Uploader()
            assert uploader.login() == 200
            return uploader
        except (OSError, http.client.HTTPException):
            assert time.monotonic() < end, "no start"
            time.sleep(0.1)


def wait_restart(up: Uploader, limit_s: float = 15) -> None:
    """The old program is gone: its sessions also."""
    end = time.monotonic() + limit_s
    while True:
        try:
            if up.ask("GET", "update")[0] == 401:
                return
        except (OSError, http.client.HTTPException):
            pass
        assert time.monotonic() < end, "no restart"
        time.sleep(0.1)


def test_an_update_that_stays(up) -> None:
    file = firmware(100000)
    before = up.update()
    assert before["confirmed"] and before["test"] and before["last"]["result"] == "none"
    assert up.change("device", name="Desk 2")[0] == 200
    wait_saved(up)
    token = first_token()
    up.begin(len(file))
    lit = frame()
    assert lit["budget_ua"] == DEFAULT_UA
    assert sum(led != DARK for led in lit["f"]) == 8
    for at in range(0, len(file), BLOCK):
        assert up.piece(at, file[at : at + BLOCK])[0] == 200
        if at == 5 * BLOCK:  # a server can still send its state
            assert push(token) == 200
    assert up.change("reset", password=PASSWORD)[0] == 409
    assert up.change("update/end")[0] == 202
    assert up.wait("none", "restart")["state"] == "restart"
    wait_restart(up)
    start = time.monotonic()
    up = log_in_again()
    now = up.update()
    assert not now["confirmed"]
    assert (now["running"]["hash"], now["last"]["result"]) == (hash_of(file), "tried")
    assert up.change("reset", password=PASSWORD)[0] == 409  # SW-042
    assert up.change("update/begin", password=PASSWORD, size=9999)[0] == 409
    assert frame()["budget_ua"] == DEFAULT_UA
    while not (now := up.update())["confirmed"]:
        assert time.monotonic() < start + 30
        time.sleep(0.2)
    assert time.monotonic() > start + CONFIRM_S - 5
    assert now["last"] == {"reason": "", "result": "ok", "hash": hash_of(file)}
    state = up.state()
    assert state["name"] == "Desk 2"
    assert "UPDATE_OK" in kinds(state)
    assert up.upload(file)["error"] == "same"


def test_the_way_back(sim) -> None:
    """A second start without a confirmation: the bootloader puts the old firmware back."""
    up = log_in_again()
    file = firmware()
    assert up.upload(file)["state"] == "restart"
    wait_restart(up)
    up = log_in_again()
    assert not up.update()["confirmed"]
    sim.kill()
    # the names that the program had: it is on trial
    sim.env = {"LUMNAL_IMAGE_TRIAL": "1", "LUMNAL_IMAGE_OLD": "", "LUMNAL_IMAGE_HASH": "ab" * 32}
    sim.start()
    up = log_in_again()
    now = up.update()
    assert now["confirmed"]
    assert now["last"] == {"reason": "", "result": "back", "hash": hash_of(file)}
    assert "UPDATE_BACK" in kinds(up.state())
    up.change("logout")


def test_wrong_requests(up) -> None:
    file = firmware()
    other = Uploader()
    assert other.login() == 200
    assert up.change("update/begin", password="wrong horse", size=9999) == (
        400,
        {"error": "password"},
    )
    assert up.change("update/begin", password=PASSWORD, size=MAX + 1)[0] == 413
    assert up.update()["error"] == "size"
    assert up.piece(0, file[:BLOCK])[0] == 409  # before the begin
    assert up.change("update/end")[0] == 409
    up.begin(len(file))
    assert up.change("update/begin", password=PASSWORD, size=9999)[0] == 409
    assert other.piece(0, file[:BLOCK])[0] == 403
    assert other.change("update/cancel")[0] == 403
    assert up.piece(0, file[:BLOCK], Origin="https://evil.example")[0] == 403
    assert up.piece(0, file[:BLOCK], **{"X-Lumnal-Csrf": None})[0] == 403
    assert up.piece(0, file[:BLOCK], **{"Content-Type": "application/json"})[0] == 415
    assert up.piece(0, file[:BLOCK], Cookie=None)[0] == 401
    assert up.piece(BLOCK, file[:BLOCK]) == (409, {"next": 0})
    assert up.piece(0, file[: BLOCK + 1])[0] == 413
    assert up.piece("x", file[:BLOCK])[0] == 400
    assert up.piece(0, file[:BLOCK]) == (200, {"next": BLOCK})
    assert up.piece(0, file[:BLOCK]) == (200, {"next": BLOCK})  # its answer was lost
    assert up.change("update/end")[0] == 409
    assert up.change("update/cancel")[0] == 200
    assert up.wait("none")["error"] == "cancelled"
    up.begin(len(file))
    assert up.piece(0, b"no firmware".ljust(BLOCK, b" "))[0] == 400
    assert up.update()["error"] == "file"
    # the end of the session ends the upload
    up.begin(len(file))
    assert up.change("logout")[0] == 200
    assert other.wait("none")["error"] == "session"
    names = kinds(other.state())
    assert {"UPDATE_STARTED", "UPDATE_REFUSED", "UPDATE_CANCELLED"} <= set(names)


@pytest.mark.parametrize(
    ("more", "error"),
    [
        ({"key": None}, "signature"),
        ({"key": OTHER_KEY}, "signature"),
        ({"hardware": 1}, "hardware"),
    ],
    ids=["no key", "another key", "other hardware"],
)
def test_a_file_that_is_not_for_us(sim, up, more, error) -> None:
    file = firmware(**more)
    assert up.upload(file)["error"] == error
    assert next_start(Path(sim.folder.name) / "flash.bin", file) == "old"
    assert up.update()["last"]["result"] == "none"


def test_the_largest_file(sim, up) -> None:
    file = firmware(MAX - 300)
    assert MAX - 200 < len(file) <= MAX
    assert up.upload(file)["state"] == "restart"
    assert next_start(Path(sim.folder.name) / "flash.bin", file) == "new"


@pytest.mark.parametrize("part", range(PARTS))
def test_changed_bytes(sim, up, part) -> None:
    """S2: each file with one changed byte is refused, and the firmware goes on."""
    good = firmware(9000)
    end = len(good) - 200  # the records are few bytes, but each one matters
    places = random.Random(SEED)
    all_changes = [
        (
            places.randrange(end, len(good)) if i % 2 else places.randrange(len(good)),
            places.randrange(1, 256),
        )
        for i in range(CHANGED)
    ]
    for at, change in all_changes[part::PARTS]:
        file = bytearray(good)
        file[at] ^= change
        now = up.upload(bytes(file))
        assert (now["state"], now["error"] != "") == ("none", True), (SEED, at, change)
    assert next_start(Path(sim.folder.name) / "flash.bin", good) == "old"
    assert frame()["rank"] == FLOW


@pytest.mark.parametrize("step", range(1, STEPS + 1))
def test_a_stop_at_each_step(step) -> None:
    """S3: the program stops before a step of the slot. The settings stay, the old firmware runs
    without the complete mark, and the next update works."""
    file = firmware(SMALL)
    assert 2 + 2 * -(-len(file) // BLOCK) + 2 == STEPS
    sim = Simulation(env={"LUMNAL_STOP_AT": str(step)})
    flash = Path(sim.folder.name) / "flash.bin"
    try:
        up = log_in_again()
        assert up.change("device", name="Desk 2")[0] == 200
        wait_saved(up)
        with pytest.raises((OSError, http.client.HTTPException, AssertionError)):
            up.upload(file)
            wait_restart(up, 3)
        assert sim.process.wait(timeout=10) == STOPPED
        assert next_start(flash, file) == "old"
        sim.env = {}
        sim.start()
        up = log_in_again()
        state = up.state()
        assert (state["name"], state["store"]) == ("Desk 2", "saved")
        now = up.update()
        assert now["confirmed"]
        # the record is stored before the first mark: then the page says that it did not start
        assert now["last"]["result"] == ("back" if step > STEPS - 2 else "none")
        assert up.upload(file)["state"] == "restart"
        assert next_start(flash, file) == "new"
    finally:
        sim.kill()
