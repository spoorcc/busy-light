# SPDX-License-Identifier: Apache-2.0
"""TC-007 by hand (plan 38 M18): the running simulation asks a real Jenkins server.

    SIM_EXE=.../zephyr.exe python3 sw/app/sim_tests/real_jenkins.py jenkins.war

Needs Java 21, openssl and the port 18443. It makes a Jenkins with its own home folder,
user, API token, certificate and jobs, without plug-ins, and removes all of them at the end. Jenkins
does not ask for updates. pytest does not run this file.
"""

from __future__ import annotations

import base64
import json
import os
import ssl
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.request
from collections.abc import Callable
from pathlib import Path

from fake_jenkins import Certificates, TimeServer
from simulation import DARK, ERROR, FLOW, HIGH_UA, Simulation, frame, post, ring, wait_for
from test_poll import GREEN, GREY, POLL_S, PURPLE, RED, YELLOW, save, until

PORT = 18443
SITE = f"https://localhost:{PORT}"
USER = "reader"
INTERVAL_S = 30  # of the flow jenkins-build
SETUP = """
import jenkins.model.*; import hudson.model.*; import hudson.security.*; import hudson.tasks.Shell
import jenkins.security.ApiTokenProperty
def j = Jenkins.get(); def realm = new HudsonPrivateSecurityRealm(false); j.securityRealm = realm
def user = realm.createAccount('reader', UUID.randomUUID().toString())
def rights = new FullControlOnceLoggedInAuthorizationStrategy(); rights.allowAnonymousRead = false
j.authorizationStrategy = rights; j.numExecutors = 4; j.save()
def token = user.getProperty(ApiTokenProperty).tokenStore.generateNewToken('lumnal'); user.save()
new File(System.getenv('JENKINS_HOME'), 'token.txt').text = token.plainValue
def job = { name, command ->
  def p = j.createProject(FreeStyleProject, name); def s = new Shell(command); s.unstableReturn = 3
  p.buildersList.add(s); p.save(); p }
job('ok app', 'true'); job('bad', 'false'); job('wobbly', 'exit 3'); job('never', 'true')
job('busy', 'sleep 600'); job('stopped', 'sleep 600')
job('changes', 'n=$((BUILD_NUMBER % 2)); sleep 8; exit $((1 - n))')
"""


class Server:
    def __init__(self, war: Path, folder: Path, certificates: Certificates) -> None:
        home = folder / "home"
        (home / "init.groovy.d").mkdir(parents=True)
        (home / "init.groovy.d/setup.groovy").write_text(SETUP)
        store = folder / "server.p12"
        pki = certificates.folder
        certificates.openssl(
            *("pkcs12", "-export", "-in", str(pki / "rsa_cert.pem")),
            *("-inkey", str(pki / "rsa_cert.key"), "-out", str(store), "-passout", "pass:changeit"),
        )
        self.log = folder / "jenkins.log"
        self.process = subprocess.Popen(
            [
                *("java", "-Djenkins.install.runSetupWizard=false"),
                *("-Dhudson.model.UpdateCenter.never=true", "-Xmx700m", "-jar", str(war)),
                *("--httpPort=-1", f"--httpsPort={PORT}", "--httpsListenAddress=127.0.0.1"),
                *(f"--httpsKeyStore={store}", "--httpsKeyStorePassword=changeit"),
            ],
            env={**os.environ, "JENKINS_HOME": str(home)},
            stdout=self.log.open("w"),
            stderr=subprocess.STDOUT,
        )
        self.context = ssl.create_default_context(cafile=str(pki / "rsa.pem"))
        # the certificates of these tests have no key identifiers
        self.context.verify_flags &= ~ssl.VERIFY_X509_STRICT
        end = time.monotonic() + 120
        while "Jenkins is fully up and running" not in self.log.read_text():
            assert self.process.poll() is None and time.monotonic() < end, self.log.read_text()
            time.sleep(0.5)
        self.token = (home / "token.txt").read_text()

    def call(self, path: str, method: str = "GET") -> bytes:
        login = base64.b64encode(f"{USER}:{self.token}".encode()).decode()
        ask = urllib.request.Request(
            SITE + path, method=method, headers={"Authorization": f"Basic {login}"}
        )
        with urllib.request.urlopen(ask, context=self.context, timeout=30) as answer:
            return answer.read()

    def result(self, job: str) -> dict:
        text = self.call(f"/job/{job}/api/json?tree=lastBuild%5Bnumber,building,result%5D")
        return json.loads(text)["lastBuild"] or {}

    def build(self, job: str, check: Callable[[dict], bool]) -> None:
        self.call(f"/job/{job}/build?delay=0sec", "POST")
        self.wait(job, check)

    def wait(self, job: str, check: Callable[[dict], bool]) -> None:
        end = time.monotonic() + 60
        while not check(self.result(job)):
            assert time.monotonic() < end, job
            time.sleep(0.2)


def turning(state: dict) -> bool:
    return "0000c3" in state["f"][:32] and DARK in state["f"][:32]


def main() -> None:
    war = Path(sys.argv[1]).resolve()
    with tempfile.TemporaryDirectory() as name:
        folder = Path(name)
        (folder / "pki").mkdir()
        certificates, clock = Certificates(folder / "pki"), TimeServer()
        server = Server(war, folder, certificates)
        sim = Simulation()
        try:
            trial(server, certificates, clock)
        finally:
            log = sim.stop()
            server.process.terminate()
            server.process.wait(30)
            clock.close()
        assert server.token not in log
        print("the token is not in the log of the simulation")


def trial(server: Server, certificates: Certificates, clock: TimeServer) -> None:
    def ask(path: str, user: str = USER, token: str | None = None, authority: str = "rsa") -> dict:
        token = server.token if token is None else token
        fields = {"url": SITE + path, "user": user, "token": token}
        fields |= {"time": f"localhost:{clock.port}", "cert": certificates.der(authority)}
        code, text = save(**fields)
        assert code == 200, text
        return until(lambda s: s["reason"] != "never")

    for job in ("ok%20app", "bad", "wobbly"):
        server.build(job, lambda b: bool(b.get("result")))
    for job in ("busy", "stopped"):
        server.build(job, lambda b: b.get("building", False))
    server.call("/job/stopped/lastBuild/stop", "POST")
    server.wait("stopped", lambda b: bool(b.get("result")))

    post("/inputs", cc_ok_1a5=True)
    wait_for(lambda s: s["budget_ua"] == HIGH_UA)
    post("/flow", preset="jenkins-build")
    wait_for(lambda s: s["preset"] == "jenkins-build")
    states: list[tuple[str, str, Callable[[dict], bool]]] = [
        ("ok%20app", "success", ring(GREEN)),
        ("bad", "failure", ring(RED)),
        ("wobbly", "unstable", ring(YELLOW)),
        ("stopped", "aborted", ring(PURPLE)),
        ("never", "unknown", ring(GREY)),
        ("busy", "building", turning),
    ]
    for job, state, light in states:
        now = ask(f"/job/{job}")
        assert (now["reason"], now["http"], now["state"]) == ("ok", 200, state), now
        wait_for(light)
        print(f"job {job}: {state}, and its light")
    start_page = {"url": f"{SITE}/", "user": USER, "token": server.token, "time": "localhost"}
    refused = save(**start_page, cert=certificates.der("rsa"))
    assert refused == (400, {"error": "url"})
    print("start page: refused at the save")
    cases: list[tuple[str, dict, str, int]] = [
        ("a list of jobs", {"path": "/view/all"}, "not_a_job", 200),
        ("one build", {"path": "/job/bad/1"}, "not_a_job", 200),
        ("no such job", {"path": "/job/none"}, "not_found", 404),
        ("no login", {"path": "/job/bad", "user": "", "token": ""}, "permission", 403),
        ("wrong authority", {"path": "/job/bad", "authority": "other"}, "authority", 0),
        ("wrong token", {"path": "/job/bad", "token": "wrong"}, "login", 401),
    ]
    for what, fields, reason, code in cases:
        now = ask(**fields)
        assert (now["reason"], now["http"]) == (reason, code), (what, now)
        print(f"{what}: {reason}, code {code}")

    ask("/job/changes")
    wait_for(ring(GREY))
    for light, name in ((ring(GREEN), "success"), (ring(RED), "failure")):
        server.call("/job/changes/build?delay=0sec", "POST")
        server.wait("changes", lambda b: b.get("building", False))
        server.wait("changes", lambda b: not b["building"])
        start = time.monotonic()
        wait_for(light, INTERVAL_S + POLL_S)
        assert frame()["rank"] == FLOW
        print(f"end of a build, {name}: on the light after {time.monotonic() - start:.1f} s")

    server.process.terminate()
    server.process.wait(30)
    start = time.monotonic()
    wait_for(lambda s: s["rank"] == ERROR, 3 * (INTERVAL_S + POLL_S))
    print(f"Jenkins stopped: source error on the light after {time.monotonic() - start:.0f} s")


if __name__ == "__main__":
    try:
        main()
    except urllib.error.URLError as error:
        sys.exit(f"Jenkins does not answer: {error}")
