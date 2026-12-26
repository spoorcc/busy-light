#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Send a state to Lumnal over HTTPS (SYS-040, SYS-034; plan 36 section 4.7).

    LUMNAL_TOKEN=<token> python3 push_state.py success --pin <fingerprint> --every 120

Lumnal has a certificate that it made itself, so no authority can confirm it. The fingerprint does:
the script compares the public key with it on the open connection, before it sends the token.

After 5 minutes without a message, Lumnal shows that the state is old (SYS-033). So repeat the state
(--every), and not only a heartbeat: a repeated state also corrects a message that was lost.

Ends with 0 only when Lumnal accepted the message.
"""

from __future__ import annotations

import argparse
import base64
import hashlib
import hmac
import http.client
import json
import os
import ssl
import sys
import time
from http import HTTPStatus
from pathlib import Path
from typing import Any
from urllib.parse import urlsplit

URL = "https://127.0.0.1:8443/api/v1/push"  # the simulation (scripts/sim_run.sh)
TRIES = 3
WAIT_S = 1.0
TIMEOUT_S = 5.0
SEQUENCE = 0x30
CONTEXT_0 = 0xA0


class Refused(Exception):
    """Another try does not help."""


class Unavailable(Exception):
    """No answer, or Lumnal is busy."""


def element(data: bytes, at: int) -> tuple[int, int, int]:
    """One DER element: its tag, the start of its content and its end."""
    if at + 2 > len(data):
        raise ValueError("the certificate stops too early")
    tag, size, start = data[at], data[at + 1], at + 2
    if size & 0x80:
        count = size & 0x7F
        size = int.from_bytes(data[start : start + count], "big")
        start += count
    if start + size > len(data):
        raise ValueError("the certificate stops too early")
    return tag, start, start + size


def public_key_info(certificate: bytes) -> bytes:
    """The SubjectPublicKeyInfo of a DER certificate (RFC 5280 section 4.1)."""
    _, at, _ = element(certificate, 0)
    _, at, _ = element(certificate, at)
    if element(certificate, at)[0] == CONTEXT_0:  # the version
        at = element(certificate, at)[2]
    for _ in range(5):  # serial number, algorithm, issuer, validity, subject
        at = element(certificate, at)[2]
    tag, _, end = element(certificate, at)
    if tag != SEQUENCE:
        raise ValueError("the certificate has no public key where it must be")
    return certificate[at:end]


def pin_of(certificate: bytes) -> bytes:
    return hashlib.sha256(public_key_info(certificate)).digest()


def read_pin(text: str) -> bytes:
    try:
        pin = base64.b64decode(text.removeprefix("sha256//"), validate=True)
    except ValueError:
        pin = b""
    if len(pin) != hashlib.sha256().digest_size:
        raise argparse.ArgumentTypeError("the fingerprint is not the base64 text of a SHA-256")
    return pin


def send(url: str, pin: bytes, token: str, message: dict[str, Any]) -> None:
    """One try. Raises Refused or Unavailable."""
    parts = urlsplit(url)
    context = ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
    context.minimum_version = ssl.TLSVersion.TLSv1_2
    context.check_hostname = False  # the fingerprint takes the place of the name and the authority
    context.verify_mode = ssl.CERT_NONE
    client = http.client.HTTPSConnection(
        parts.hostname or "", parts.port or 443, timeout=TIMEOUT_S, context=context
    )
    try:
        client.connect()
        try:
            same = hmac.compare_digest(
                pin_of(client.sock.getpeercert(binary_form=True) or b""), pin
            )
        except ValueError as error:
            raise Refused(str(error)) from error
        if not same:
            raise Refused("this is another device, or it has a new key. The token was not sent")
        client.request(
            "POST",
            parts.path,
            # Lumnal refuses backslash escapes, so other letters go as UTF-8 (SYS-040)
            json.dumps(message, ensure_ascii=False).encode(),
            {"Authorization": f"Bearer {token}", "Content-Type": "application/json"},
        )
        code = client.getresponse().status
    except (OSError, http.client.HTTPException) as error:
        raise Unavailable(f"no answer ({type(error).__name__})") from error
    finally:
        client.close()
    if code in (429, 503):
        raise Unavailable(f"busy (HTTP {code})")
    if code != HTTPStatus.OK:
        reason = {
            400: "no flow knows this state, or the message is wrong",
            401: "the token is wrong",
            409: "the flow has no push input",
        }.get(code, "not accepted")
        raise Refused(f"{reason} (HTTP {code})")


def deliver(url: str, pin: bytes, token: str, message: dict[str, Any]) -> None:
    for left in reversed(range(TRIES)):
        try:
            return send(url, pin, token, message)
        except Unavailable:
            if left == 0:
                raise
            time.sleep(WAIT_S)
    return None


def read_token(file: Path | None) -> str:
    """Not from the command line: other users of the computer can see that."""
    token = file.read_text(encoding="ascii") if file else os.environ.get("LUMNAL_TOKEN", "")
    token = token.strip()
    if not token or not token.isalnum():
        raise SystemExit("push_state: put the token in LUMNAL_TOKEN or in a file (--token-file)")
    return token


def arguments(argv: list[str] | None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Send a state to Lumnal over HTTPS.")
    what = parser.add_mutually_exclusive_group(required=True)
    what.add_argument("state", nargs="?", help="for example: building, success, failure")
    what.add_argument("--level", type=int, metavar="N", help="a level, for example 50")
    what.add_argument("--heartbeat", action="store_true", help="only a sign of life")
    parser.add_argument("--url", default=URL)
    parser.add_argument("--pin", type=read_pin, required=True, help="the fingerprint of Lumnal")
    parser.add_argument("--token-file", type=Path, help="default: the variable LUMNAL_TOKEN")
    parser.add_argument("--every", type=float, metavar="SECONDS", help="repeat until Ctrl+C")
    args = parser.parse_args(argv)
    if urlsplit(args.url).scheme != "https" or not urlsplit(args.url).hostname:
        parser.error("the address must start with https://")
    if args.every is not None and args.every <= 0:
        parser.error("--every needs a time above 0")
    return args


def main(argv: list[str] | None = None) -> int:
    args = arguments(argv)
    token = read_token(args.token_file)
    if args.heartbeat:
        message: dict[str, Any] = {"heartbeat": True}
    elif args.level is not None:
        message = {"level": args.level}
    else:
        message = {"state": args.state}
    while True:
        try:
            deliver(args.url, args.pin, token, message)
        except Refused as error:
            print(f"push_state: {error}", file=sys.stderr)
            return 1
        except Unavailable as error:
            print(f"push_state: {error}", file=sys.stderr)
            if args.every is None:
                return 1
        if args.every is None:
            return 0
        time.sleep(args.every)


if __name__ == "__main__":
    try:
        sys.exit(main())
    except KeyboardInterrupt:
        sys.exit(130)
