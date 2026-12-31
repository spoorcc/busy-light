# SPDX-License-Identifier: Apache-2.0
"""Servers for test_poll.py: a Jenkins over TLS (OpenSSL), a time server, and their certificates.

They are not the code of the firmware. The answers J1 to J6 are those of a real Jenkins 2.580.3
(plan 38 section 2). Each server records what it receives, so a test can show what Lumnal sent.
"""

from __future__ import annotations

import base64
import socket
import ssl
import struct
import subprocess
import threading
import time
from collections.abc import Callable
from pathlib import Path

HOST = "127.0.0.1"
NTP_1970 = 2208988800
DAY = 86400
Behaviour = Callable[[ssl.SSLSocket, "Jenkins"], None]


def body(result: str | None, building: bool = False) -> bytes:
    """J1 and J2, word for word."""
    kind = "hudson.model.FreeStyle"
    text = "null" if result is None else f'"{result}"'
    return (
        f'{{"_class":"{kind}Project","lastBuild":{{"_class":"{kind}Build",'
        f'"building":{str(building).lower()},"result":{text}}}}}'
    ).encode()


NO_BUILD = b'{"_class":"hudson.model.FreeStyleProject","lastBuild":null}'  # J3
START_PAGE = b'{"_class":"hudson.model.Hudson"}'  # J4


def answer(code: int, content: bytes = b"", *headers: str) -> bytes:
    lines = [f"HTTP/1.1 {code} X", *headers, f"Content-Length: {len(content)}", "", ""]
    return "\r\n".join(lines).encode() + content


GOOD = answer(200, body("SUCCESS"))


class Certificates:
    """Made by openssl in each run. One RSA key for all RSA certificates: a new one is slow."""

    def __init__(self, folder: Path) -> None:
        self.folder = folder
        self.openssl("genrsa", "-out", "rsa.key", "4096")
        for bits in ("1024", "2048", "3072"):
            self.openssl("genrsa", "-out", f"rsa{bits}.key", bits)
        for curve in ("P-256", "P-384"):
            self.openssl(
                *("genpkey", "-algorithm", "EC", "-pkeyopt", f"ec_paramgen_curve:{curve}"),
                *("-out", f"{curve}.key"),
            )
        self.authority("ec", "P-256")
        self.authority("other", "P-256")
        self.authority("p384", "P-384", "-sha384")
        self.authority("rsa", "rsa")
        self.leaf("ec", "ec", "P-256")
        self.leaf("ip", "ec", "P-256", "IP:127.0.0.1")
        self.leaf("wrong_name", "ec", "P-256", "DNS:jenkins.example")
        self.leaf("p384", "p384", "P-384", more=("-sha384",))
        self.leaf("rsa", "rsa", "rsa")
        self.leaf("sha512", "rsa", "rsa3072", more=("-sha512",))
        self.leaf("rsa2048", "rsa", "rsa2048")
        self.leaf("rsa1024", "rsa", "rsa1024")
        self.leaf("self", None, "P-256")
        self.leaf_of("future", "20360101000000Z", "20370101000000Z")
        self.leaf_of("past", "20200101000000Z", "20210101000000Z", "DNS:jenkins.example")
        issuer = "rsa"
        for name in ("step1", "step2", "step3"):
            self.leaf(name, issuer, "rsa", authority=True)
            issuer = name
        self.leaf("chain", issuer, "rsa")
        steps = [self.pem(f"{n}_cert") for n in ("step3", "step2", "step1")]
        with (folder / "chain_cert.pem").open("ab") as to:
            to.write(b"".join(steps))
        (folder / "long_cert.key").symlink_to("rsa.key")
        (folder / "long_cert.pem").write_bytes(self.pem("chain_cert") + b"".join(steps[1:] * 2))

    def openssl(self, *args: str) -> None:
        subprocess.run(["openssl", *args], cwd=self.folder, check=True, capture_output=True)

    def pem(self, name: str) -> bytes:
        return (self.folder / f"{name}.pem").read_bytes()

    def der(self, name: str) -> str:
        """base64 of the DER form, as the panel wants it."""
        text = self.pem(name).split(b"-----")[2]
        return base64.b64encode(base64.b64decode(text)).decode()

    def authority(self, name: str, key: str, *more: str) -> None:
        self.openssl(
            *("req", "-x509", "-new", "-key", f"{key}.key", "-subj", f"/CN=Test {name}"),
            *("-days", "3650", "-addext", "keyUsage=critical,keyCertSign", *more),
            *("-out", f"{name}.pem"),
        )
        (self.folder / f"{name}.key").exists() or (self.folder / f"{name}.key").symlink_to(
            f"{key}.key"
        )

    def leaf(
        self,
        name: str,
        issuer: str | None,
        key: str,
        san: str = "DNS:localhost",
        more: tuple = (),
        authority: bool = False,
    ) -> None:
        """name_cert.pem and name_cert.key, for 90 days; issuer None: it signs itself."""
        text = "basicConstraints=critical,CA:TRUE" if authority else f"subjectAltName={san}"
        (self.folder / "ext").write_text(text + "\n")
        self.openssl("req", "-new", "-key", f"{key}.key", "-subj", f"/CN={name}", "-out", "csr")
        sign = ("-signkey", f"{key}.key")
        if issuer is not None:
            sign = ("-CA", f"{issuer}.pem", "-CAkey", f"{issuer}.key", "-CAcreateserial")
        self.openssl(
            *("x509", "-req", "-in", "csr", *sign, "-days", "90", "-extfile", "ext", *more),
            *("-out", f"{name}_cert.pem"),
        )
        if authority:
            (self.folder / f"{name}.pem").symlink_to(f"{name}_cert.pem")
        for link in (f"{name}_cert.key", f"{name}.key"):
            if not (self.folder / link).exists():
                (self.folder / link).symlink_to(f"{key}.key")

    def leaf_of(self, name: str, start: str, end: str, san: str = "DNS:localhost") -> None:
        """A leaf of "ec" for these dates, which only `openssl ca` can set."""
        (self.folder / "ext").write_text(f"subjectAltName={san}\n")
        (self.folder / "ca.cnf").write_text(
            "[ca]\ndefault_ca=a\n[a]\ndatabase=index.txt\nnew_certs_dir=.\ndefault_md=sha256\n"
            "policy=p\nrand_serial=yes\nunique_subject=no\n[p]\ncommonName=supplied\n"
        )
        (self.folder / "index.txt").touch()
        self.openssl("req", "-new", "-key", "P-256.key", "-subj", f"/CN={name}", "-out", "csr")
        self.openssl(
            *("ca", "-batch", "-notext", "-config", "ca.cnf", "-in", "csr", "-extfile", "ext"),
            *("-cert", "ec.pem", "-keyfile", "ec.key", "-startdate", start, "-enddate", end),
            *("-out", f"{name}_cert.pem"),
        )
        (self.folder / f"{name}_cert.key").symlink_to("P-256.key")


class Server:
    """Closes its socket at the end, so its thread stops."""

    def __init__(self, kind: socket.SocketKind) -> None:
        self.socket = socket.socket(socket.AF_INET, kind)
        self.socket.bind((HOST, 0))
        self.port: int = self.socket.getsockname()[1]
        self.open = True

    def start(self) -> None:
        threading.Thread(target=self.run, daemon=True).start()

    def run(self) -> None:
        raise NotImplementedError

    def close(self) -> None:
        self.open = False
        self.socket.close()


class TimeServer(Server):
    """kind: good, silent, one_lost, false (wrong answers without end), old, or late (+200 days)."""

    def __init__(self, kind: str = "good") -> None:
        super().__init__(socket.SOCK_DGRAM)
        self.kind, self.questions = kind, 0
        self.start()

    def run(self) -> None:
        while self.open:
            try:
                question, client = self.socket.recvfrom(100)
            except OSError:
                return
            self.questions += 1
            if self.kind == "silent" or (self.kind == "one_lost" and self.questions == 1):
                continue
            shift = {"late": 200 * DAY, "old": -400 * DAY}.get(self.kind, 0)
            now = struct.pack("!II", int(time.time()) + shift + NTP_1970, 0)
            head = bytes([0x24, 2, 0, 0]) + bytes(8) + b"TEST" + now
            if self.kind == "false":
                for _ in range(200):  # not the time stamp of the question
                    self.socket.sendto(head + b"12345678" + now + now, client)
            else:
                self.socket.sendto(head + question[40:48] + now + now, client)


class Jenkins(Server):
    """`reply` is the text of the answer, or a function that has the TLS connection."""

    def __init__(
        self,
        certificates: Certificates,
        name: str = "ec",
        reply: bytes | Behaviour = GOOD,
        ciphers: str | None = None,
        raw: Callable[[socket.socket], None] | None = None,
        wait_s: float = 0.0,
    ) -> None:
        super().__init__(socket.SOCK_STREAM)
        self.reply, self.raw = reply, raw
        self.wait_s = wait_s  # before the handshake
        self.connections = 0
        self.requests: list[bytes] = []
        self.context = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
        if ciphers:
            self.context.set_ciphers(ciphers)
        self.context.load_cert_chain(
            certificates.folder / f"{name}_cert.pem", certificates.folder / f"{name}_cert.key"
        )
        self.seen: list[tuple] = []  # version and suite of each handshake
        self.socket.listen(8)
        self.start()

    @property
    def url(self) -> str:
        return f"https://localhost:{self.port}/job/app"

    def run(self) -> None:
        while self.open:
            try:
                client, _ = self.socket.accept()
            except OSError:
                return
            self.connections += 1
            threading.Thread(target=self.serve, args=(client,), daemon=True).start()

    def serve(self, client: socket.socket) -> None:
        try:
            if self.raw is not None:
                self.raw(client)
                return
            time.sleep(self.wait_s)
            with self.context.wrap_socket(client, server_side=True) as tls:
                self.seen.append((tls.version(), tls.cipher()[0]))
                data = b""
                while b"\r\n\r\n" not in data:
                    part = tls.recv(4096)
                    if not part:
                        return
                    data += part
                self.requests.append(data)
                if callable(self.reply):
                    self.reply(tls, self)
                else:
                    tls.sendall(self.reply)
                    tls.unwrap()
        except (OSError, ssl.SSLError):
            pass
        finally:
            client.close()


# ---- servers that are slow or wrong ----


def silent(connection: socket.socket, server: Jenkins | None = None) -> None:
    """Accepts, and never says a word."""
    time.sleep(30)


def slow(tls: ssl.SSLSocket, server: Jenkins) -> None:
    for byte in GOOD:
        tls.sendall(bytes([byte]))
        time.sleep(0.2)


def endless(tls: ssl.SSLSocket, server: Jenkins) -> None:
    tls.sendall(b"HTTP/1.1 200 OK\r\n")
    while True:
        tls.sendall(b"A: b\r\n" * 100)


def trailers(tls: ssl.SSLSocket, server: Jenkins) -> None:
    """The body ends, and the lines behind it do not."""
    tls.sendall(b"HTTP/1.1 200 OK\r\nTransfer-Encoding: chunked\r\n\r\n0\r\n")
    while True:
        tls.sendall(b"A: b\r\n" * 100)


def cut(tls: ssl.SSLSocket, server: Jenkins) -> None:
    tls.sendall(GOOD[:-5])
    tls.unwrap()


def alerts(client: socket.socket) -> None:
    """Warning alerts without end, which Mbed TLS reads in a loop of its own (RV-050)."""
    client.recv(1000)
    while True:
        client.sendall(b"\x15\x03\x03\x00\x02\x01\x5a" * 200)


def after(seconds: float, reply: bytes) -> Behaviour:
    def wait(tls: ssl.SSLSocket, server: Jenkins) -> None:
        time.sleep(seconds)
        tls.sendall(reply)
        tls.unwrap()

    return wait


class FullPort(Server):
    """A port that does not answer the first packet of TCP: the queue of the listener is full."""

    def __init__(self) -> None:
        super().__init__(socket.SOCK_STREAM)
        self.socket.listen(0)
        self.waiting = [socket.socket() for _ in range(4)]
        for client in self.waiting:
            client.setblocking(False)
            client.connect_ex((HOST, self.port))

    @property
    def url(self) -> str:
        return f"https://localhost:{self.port}/job/app"

    def close(self) -> None:
        for client in self.waiting:
            client.close()
        super().close()
