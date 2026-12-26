#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Sends many wrong requests over TLS to the simulation, by hand (SYS-005; plan 36 N13).

Usage: many_requests.py [NUMBER [FIRST_SEED]]. It starts its own simulation (see simulation.py) and
prints how often each kind of request got each code. -1: the simulation ended the connection
without an answer, four times. It takes about 2 minutes for 3000 requests, so CI does not run it.
"""

import collections
import random
import sys
from concurrent.futures import ThreadPoolExecutor

import test_push as push
from simulation import Simulation, frame, post, ring, wait_for

KINDS = ("no token", "body without token", "changed head", "changed body", "too long", "noise")
END = b"\r\n\r\n"


def changed(rng: random.Random, data: bytes, first: int, last: int) -> bytes:
    out = bytearray(data)
    for _ in range(rng.randrange(1, 4)):
        out[rng.randrange(first, last)] = rng.randrange(256)
    return bytes(out)


def request(seed: int, token: str) -> tuple[str, bytes]:
    rng = random.Random(seed)
    kind = KINDS[seed % len(KINDS)]
    good = push.text_of(b'{"state":"nosuchstate"}', token)  # so that no change can make it valid
    body = good.index(END) + len(END)
    if kind == "no token":
        head = b"POST /api/v1/push HTTP/1.1\r\nAuthorization: Bearer "
        return kind, head + rng.randbytes(rng.randrange(1, 60)) + END
    if kind == "body without token":
        return kind, push.text_of(rng.randbytes(rng.randrange(1200)), None)
    if kind == "changed head":
        return kind, changed(rng, good, 0, body) + END
    if kind == "changed body":
        return kind, changed(rng, good, body, len(good))
    if kind == "too long":
        return kind, push.text_of(rng.randbytes(rng.randrange(1025, 3000)), token)
    return kind, rng.randbytes(rng.randrange(1, 800)) + END


def code_for(data: bytes) -> int:
    for _ in range(4):
        try:
            with push.tls(timeout=20) as client:
                client.sendall(data)
                got = b""
                while END not in got and (piece := client.recv(4096)):
                    got += piece
                return push.code_of(got)
        except OSError:  # the queue of the port was full, or the time was over
            continue
    return -1


def main() -> int:
    number = int(sys.argv[1]) if len(sys.argv) > 1 else 3000
    first = int(sys.argv[2]) if len(sys.argv) > 2 else 0  # noqa: PLR2004
    simulation = Simulation()
    post("/inputs", cc_ok_1a5=True)
    before = wait_for(ring("333333"))
    token = push.info()["token"]

    def one(seed: int) -> tuple[str, int]:
        kind, data = request(seed, token)
        return kind, code_for(data)

    with ThreadPoolExecutor(6) as pool:
        count = collections.Counter(pool.map(one, range(first, first + number)))
    for (kind, code), times in sorted(count.items()):
        print(f"{kind:20} {code:4} {times:6}")
    same = frame()["f"] == before["f"]
    after = push.send_later(token, state="success")
    wait_for(ring(push.GREEN))
    simulation.stop()  # fails on a report of a sanitizer
    print(f"LEDs unchanged: {same}. A correct message after it: {after}")
    return 0 if same and after == 200 else 1  # noqa: PLR2004


if __name__ == "__main__":
    sys.exit(main())
