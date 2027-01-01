# SPDX-License-Identifier: Apache-2.0
"""The running simulation, for the tests of this folder: start, stop and the HTTP of its panel."""

from __future__ import annotations

import http.client
import json
import os
import subprocess
import tempfile
import time
from collections.abc import Callable
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
EXE = Path(os.environ.get("SIM_EXE", ROOT / "build-sim-check/zephyr/zephyr.exe"))
CHROMIUM = os.environ.get("SIM_CHROMIUM")  # default: the browser of this Playwright release
PORT = 8081
URL = f"http://127.0.0.1:{PORT}/"
JSON_TYPE = {"Content-Type": "application/json"}
DEFAULT_UA, HIGH_UA = 46400, 396400  # docs/verification/power-budgets.json
DARK = "000000"
PENDING = 1  # enum cfg_service_state
PATTERN, FAULT, ERROR, STALE, FLOW, IDLE = 2, 3, 4, 5, 6, 7  # enum frame_mux_rank


def request(method: str, path: str, body: bytes = b"", headers: dict | None = None) -> tuple:
    client = http.client.HTTPConnection("127.0.0.1", PORT, timeout=5)
    try:
        client.request(method, path, body or None, headers or {})
        answer = client.getresponse()
        return answer.status, answer.read()
    finally:
        client.close()


def post(path: str, **values: object) -> dict:
    status, text = request("POST", path, json.dumps(values).encode(), JSON_TYPE)
    assert status == 200, text
    return json.loads(text)


def frame() -> dict:
    for _ in range(20):  # 409: the page polls the same address
        status, text = request("GET", "/frame")
        if status == 200:
            return json.loads(text)
        assert status == 409
        time.sleep(0.02)
    raise AssertionError("/frame is always busy")


def wait_for(check: Callable[[dict], bool], limit_s: float = 5) -> dict:
    end = time.monotonic() + limit_s
    while True:
        state = frame()
        if check(state):
            return state
        assert time.monotonic() < end, f"not reached in {limit_s} s: {state}"
        time.sleep(0.02)


def wifi() -> dict:
    status, text = request("GET", "/wifi")
    assert status == 200, text
    return json.loads(text)


def wait_wifi(state: str, limit_s: float = 5) -> dict:
    end = time.monotonic() + limit_s
    while (now := wifi())["state"] != state:
        assert time.monotonic() < end, f"not {state} in {limit_s} s: {now}"
        time.sleep(0.02)
    return now


def show(led: int, rgb: str) -> dict:
    seq = post("/test", led=led, rgb=rgb)["seq"]
    return wait_for(lambda s: s["seq"] == seq)


class Simulation:
    """Each simulation has its own flash file, so the settings of a test stay in that test."""

    def __init__(self, *args: str, env: dict | None = None) -> None:
        self.env = env or {}  # more names for the next start
        self.folder = tempfile.TemporaryDirectory()
        self.args = [EXE, f"--flash={self.folder.name}/flash.bin", *args]
        self.start()

    def start(self) -> None:
        """Also after stop or kill: a new start of the device with the same flash."""
        self.process = subprocess.Popen(
            self.args,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
            env=os.environ | self.env,
        )
        end = time.monotonic() + 10
        while True:
            assert self.process.poll() is None, self.process.communicate()[0]
            try:
                wait_for(lambda s: s["budget_ua"] > 0)  # the first pass of the main loop is done
                if "--new" not in self.args:
                    wait_wifi("online")
                    wait_for(lambda s: s["rank"] != PATTERN and s["store"] != PENDING)
                return
            except OSError:
                assert time.monotonic() < end, "the simulation does not answer"
                time.sleep(0.05)

    def kill(self) -> None:
        """As a loss of power."""
        self.process.kill()
        self.process.communicate()

    def stop(self) -> str:
        self.process.terminate()
        output = self.process.communicate(timeout=20)[0]
        assert "ERROR: AddressSanitizer" not in output, output
        assert "runtime error" not in output, output
        return output


def ring(rgb: str) -> Callable[[dict], bool]:
    return lambda s: s["f"] == [rgb] * 32 + [DARK] * 4
