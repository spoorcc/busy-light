# SPDX-License-Identifier: Apache-2.0
"""TC-390, TC-394, TC-396 (SYS-014 to SYS-016, SW-034; plan 39 section 6.2, P5 and P11): the web
interface in a browser, on the running simulation."""

from __future__ import annotations

import re
import shlex
import subprocess
import time
from collections.abc import Iterator

import pytest
from fake_jenkins import Certificates, Jenkins, TimeServer
from firmware import OTHER_KEY, firmware, hash_of
from playwright.sync_api import Page, expect, sync_playwright
from simulation import CHROMIUM, DARK, ROOT, ring, wait_for, wait_wifi

HOME = "https://127.0.0.1:8443/"
PASSWORD = "simulation"  # SIM_WIFI_WEB_PASSWORD
MEASURE = (ROOT / "scripts/design_measure.js").read_text(encoding="utf-8")
SCRIPT = (ROOT / "sw/app/web/web.js").read_text(encoding="utf-8")
REPEATS = 3
SCREENS = ("light", "jenkins", "push", "networks", "device", "update", "details")


@pytest.fixture
def page(sim) -> Iterator[Page]:
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(executable_path=CHROMIUM)
        context = browser.new_context(
            viewport={"width": 360, "height": 740},
            ignore_https_errors=True,
            permissions=["clipboard-read", "clipboard-write"],
        )
        page = context.new_page()
        errors: list[str] = []
        page.on("pageerror", lambda e: errors.append(str(e)))
        page.on("request", lambda r: None if r.url.startswith(HOME) else errors.append(r.url))
        page.goto(HOME)
        yield page
        assert not errors
        browser.close()


def login(page: Page, password: str = PASSWORD) -> None:
    page.locator("#login-password").fill(password)
    page.get_by_role("button", name="Log in").click()


@pytest.fixture
def inside(page) -> Page:
    login(page)
    expect(page.locator("#home")).to_be_visible()
    return page


def visit(page: Page, name: str) -> None:
    page.goto(f"{HOME}#{name}")
    expect(page.locator(f"#{name}")).to_be_visible()


def fits(page: Page) -> bool:
    findings = page.evaluate(MEASURE, page.viewport_size["width"] < 600)
    assert not findings, (page.url, findings)
    return True


def names(table: str) -> set[str]:
    text = re.search(rf"^const {table} = \{{(.*?)^\}};", SCRIPT, re.M | re.S)[1]
    return set(re.findall(r'^\s*"?([\w-]+)"?:', text, re.M))


def test_each_name_of_the_firmware_has_a_text() -> None:
    api = (ROOT / "sw/app/src/web/jenkins_api.c").read_text(encoding="utf-8")
    events = (ROOT / "sw/app/src/event_log.h").read_text(encoding="utf-8")
    assert names("FLOWS") == {f.stem for f in (ROOT / "sw/app/src/flow/presets").glob("*.json")}
    assert names("J_ERRORS") == set(re.findall(r'return "(\w+)";', api))
    assert names("POLL") == set(re.findall(r'\[POLL_\w+\] = "(\w+)"', api)) - {"never", "ok"}
    update = (ROOT / "sw/app/src/web/update_api.c").read_text(encoding="utf-8")
    assert names("U_ERRORS") == set(re.findall(r'\{-E\w+, "(\w+)"\}', update))
    states = set(re.findall(r'\[UPDATE_\w+\] = "(\w+)"', update))
    assert states == {"none", "light", "receive", "check", "restart"}
    assert names("STORES") == set(re.findall(r'\[CFG_\w+\] = "(\w+)"', api))
    texts = re.search(r"const EVENTS = \[(.*?)\];", SCRIPT, re.S)[1]
    assert len(re.findall(r'"[^"]+"', texts)) == len(re.findall(r"^\s*EV_\w+ =", events, re.M))


def test_the_login(page) -> None:
    assert fits(page)
    login(page, "wrong horse")
    error = page.locator("#login .error")
    expect(error).to_have_text("This password is not correct.")
    for _ in range(4):
        page.get_by_role("button", name="Log in").click()
        expect(error).to_have_text("This password is not correct.")
    page.get_by_role("button", name="Log in").click()
    expect(error).to_contain_text("Try again in 60 seconds")
    assert fits(page)


@pytest.mark.parametrize("width", [320, 360, 1100])
def test_each_screen(inside, width) -> None:
    inside.set_viewport_size({"width": width, "height": 800})
    assert fits(inside)
    for name in SCREENS:
        inside.locator(f"#home a[href='#{name}']").click()
        expect(inside.locator(f"#{name}")).to_be_visible()
        assert fits(inside)
        inside.get_by_role("link", name="Back").click()
        expect(inside.locator("#home")).to_be_visible()


def wait_saved(page: Page, check: str) -> None:
    """The device has the value and saved it. It saves in 0.2 s, so a slow PC does not always see
    the text "Not saved yet"."""
    end = time.monotonic() + 8
    while not page.evaluate(f"state.store === 'saved' && ({check})"):
        assert time.monotonic() < end, page.evaluate("JSON.stringify(state)")
        page.wait_for_timeout(50)
    expect(page.locator("#saved")).to_have_text("Saved")


def test_a_change_that_is_not_saved_yet(inside) -> None:
    def pending(route) -> None:
        answer = route.fetch()
        route.fulfill(response=answer, json=answer.json() | {"store": "pending"})

    visit(inside, "light")
    inside.route("**/api/v1/state", pending)
    inside.get_by_role("button", name="Shows a level").click()
    expect(inside.locator("#saved")).to_have_text("Not saved yet")
    inside.unroute("**/api/v1/state")
    expect(inside.locator("#saved")).to_have_text("Saved", timeout=8000)


def test_the_light_and_the_name(inside) -> None:
    visit(inside, "light")
    level = inside.get_by_role("button", name="Shows a level")
    level.click()
    expect(level).to_have_attribute("aria-pressed", "true")
    wait_saved(inside, "true")
    inside.get_by_label("The light is on").uncheck()
    wait_for(ring(DARK))
    most = inside.get_by_label("Maximum brightness")
    most.focus()
    for _ in range(5):
        inside.keyboard.press("ArrowLeft")
    expect(inside.locator("#max-now")).to_have_text("50 %")
    wait_saved(inside, "state.max === 50")
    inside.reload()
    expect(most).to_have_value("50")
    expect(inside.get_by_label("The light is on")).not_to_be_checked()
    inside.get_by_role("link", name="Back").click()
    expect(inside.locator("#home-light")).to_have_text("Off")
    visit(inside, "light")
    inside.get_by_label("The light is on").check()
    visit(inside, "device")
    name = inside.get_by_label("Name of this Lumnal")
    name.fill("<b>x</b>")
    inside.get_by_role("button", name="Save the name").click()
    expect(inside.locator("#device-form .error")).to_contain_text("letters")
    name.fill("Desk 2")
    inside.get_by_role("button", name="Save the name").click()
    expect(inside).to_have_title("Desk 2")
    inside.get_by_role("link", name="Back").click()
    expect(inside.locator("#home-name")).to_have_text("Desk 2")
    expect(inside.locator("#home-light")).to_have_text("Level")


def test_the_factory_reset(inside) -> None:
    visit(inside, "device")
    inside.get_by_role("link", name="Factory reset").click()
    assert fits(inside)
    inside.locator("#r-password").fill("wrong horse")
    inside.get_by_role("button", name="Reset Lumnal").click()
    expect(inside.locator("#reset .error")).to_have_text("The password is not correct.")
    assert fits(inside)
    inside.locator("#r-password").fill(PASSWORD)
    inside.get_by_role("button", name="Reset Lumnal").click()
    expect(inside.locator("#ended")).to_be_visible()
    assert fits(inside)


def test_a_new_token_and_its_command(inside) -> None:
    visit(inside, "push")
    inside.get_by_role("button", name="Make a new token").click()
    inside.get_by_role("button", name="Cancel").click()
    expect(inside.locator("#push-new")).to_be_hidden()
    inside.get_by_role("button", name="Make a new token").click()
    inside.locator("#sure-yes").click()
    expect(inside.locator("#command")).to_be_visible()
    assert fits(inside)
    inside.get_by_role("button", name="Copy the command").click()
    command = inside.evaluate("navigator.clipboard.readText()")
    done = subprocess.run(
        [*shlex.split(command), "--noproxy", "*", "-s", "-w", "%{http_code}"],
        capture_output=True,
        text=True,
        timeout=20,
        check=False,
    )
    assert done.stdout.endswith("200"), (done.stdout, done.stderr)
    inside.get_by_role("link", name="Back").click()
    expect(inside.locator("#now")).to_have_text("success", timeout=12000)
    expect(inside.locator("#sources")).to_contain_text("From a server")
    visit(inside, "push")
    expect(inside.locator("#command")).to_be_empty()


def test_jenkins(inside, tmp_path) -> None:
    made = Certificates(tmp_path)
    visit(inside, "jenkins")
    save = inside.get_by_role("button", name="Save")
    error = inside.locator("#jenkins .error")
    inside.get_by_label("Address of the job").fill("https://localhost:1/job/<b>app</b>")
    save.click()
    expect(error).to_have_text("Choose the certificate file of the authority.")
    file = inside.locator("#j-cert")
    file.set_input_files({"name": "a.pem", "mimeType": "", "buffer": b"-----BEGIN PRIVATE KEY"})
    save.click()
    expect(error).to_contain_text("private key")
    pem = made.pem("ec")
    file.set_input_files({"name": "a.pem", "mimeType": "", "buffer": pem})
    inside.get_by_label("User").fill("u")
    save.click()
    expect(error).to_contain_text("Enter a user and a token")
    expect(inside.locator("#j-user:focus, #j-token:focus")).to_have_count(1)
    inside.locator("#j-token").fill("secret")
    inside.get_by_label("Time server").fill("localhost:1")
    save.click()
    expect(inside.locator("#j-remove")).to_be_visible()
    assert inside.locator("#j-token").input_value() == ""
    expect(inside.locator("#j-token-label")).to_contain_text("keep the stored one")
    expect(inside.locator("#jenkins-now")).to_contain_text("The light does not use Jenkins")
    visit(inside, "light")
    inside.get_by_role("button", name="Shows one Jenkins job").click()
    inside.get_by_role("link", name="Back").click()
    expect(inside.locator("#problem")).to_contain_text("No time of day", timeout=25000)
    assert fits(inside)
    visit(inside, "jenkins")
    assert fits(inside)
    inside.locator("#j-remove").click()
    inside.locator("#sure-yes").click()
    expect(inside.locator("#j-remove")).to_be_hidden()
    expect(inside.locator("#jenkins-problem")).to_contain_text("is removed", timeout=8000)


def test_old_encryption(inside, tmp_path) -> None:
    """TC-400: the page says why, the user permits it for this server, and the page shows it."""
    made = Certificates(tmp_path)
    server, clock = Jenkins(made, "rsa2048"), TimeServer()
    visit(inside, "light")
    inside.get_by_role("button", name="Shows one Jenkins job").click()
    visit(inside, "jenkins")
    box, on = inside.locator("#j-old"), inside.locator("#j-old-on")
    expect(box).to_be_hidden()  # not before there is a server
    inside.get_by_label("Address of the job").fill(server.url)
    inside.get_by_label("Time server").fill(f"localhost:{clock.port}")
    pem = {"name": "a.pem", "mimeType": "", "buffer": made.pem("rsa")}
    inside.locator("#j-cert").set_input_files(pem)
    save = inside.get_by_role("button", name="Save")
    save.click()
    problem = inside.locator("#jenkins-problem")
    expect(problem).to_contain_text("This server uses old encryption", timeout=25000)
    expect(box).not_to_be_checked()
    expect(on).to_be_hidden()
    assert fits(inside)
    box.check()
    save.click()
    expect(on).to_be_visible()
    expect(inside.locator("#jenkins-now")).to_contain_text("Last answer", timeout=25000)
    assert fits(inside)
    visit(inside, "details")
    expect(inside.locator("#events")).to_contain_text("Old encryption permitted")
    visit(inside, "home")
    expect(inside.locator("#home-jenkins")).to_contain_text("Old encryption permitted")
    assert fits(inside)
    visit(inside, "jenkins")
    inside.get_by_label("Address of the job").fill("https://127.0.0.1:1/job/app")
    save.click()  # another server: the permission ends, also with the box ticked
    expect(on).to_be_hidden()
    expect(box).not_to_be_checked()
    server.close()
    clock.close()


def test_a_new_password(inside) -> None:
    visit(inside, "device")
    old, new = inside.get_by_label("Current password"), inside.locator("#d-new")
    change = inside.get_by_role("button", name="Change the password")
    error = inside.locator("#password-form .error")
    for first, second, text in [
        ("wrong", "another horse", "The current password is not correct."),
        (PASSWORD, "short", "The new password is too short or too long."),
    ]:
        old.fill(first)
        new.fill(second)
        change.click()
        expect(error).to_have_text(text)
    new.fill("another horse")
    change.click()
    expect(inside.locator("#login-why")).to_contain_text("The password is changed")
    assert old.input_value() + new.input_value() == ""
    login(inside, "another horse")
    expect(inside.locator("#device")).to_be_visible()  # the place in the address of the page
    visit(inside, "details")
    expect(inside.locator("#events")).to_contain_text("Password changed")


def test_another_network(inside) -> None:
    visit(inside, "networks")
    inside.get_by_role("button", name="Upstairs").click()
    assert fits(inside)
    for password, text in [
        ("short", None),
        ("wrong horse", "The network refused the password"),
        ("another horse", ""),
    ]:
        inside.locator("#password").fill(password)
        inside.get_by_role("button", name="Change the network").click()
        if text is None:
            expect(inside.locator("#wifi .error")).to_contain_text("8 to 63 characters")
            continue
        expect(inside.locator("#moving-host")).to_have_text("https://lumnal-514d01.local")
        assert fits(inside)
        wait_wifi("change")
        expect(inside.locator("#networks")).to_be_visible(timeout=45000)
        assert fits(inside)
        if text:
            expect(inside.locator("#wifi-problem")).to_contain_text(text)
            expect(inside.locator("#wifi-now")).to_contain_text("Home")
            inside.get_by_role("button", name="Upstairs").click()
    expect(inside.locator("#wifi-now")).to_contain_text("Upstairs")
    expect(inside.locator("#wifi-problem")).to_be_hidden()


def test_markup_is_text(inside) -> None:
    visit(inside, "networks")
    expect(inside.locator("#list b", has_text="<b>Cafe</b>")).to_be_visible()


def test_the_end_of_the_session(sim, inside) -> None:
    inside.get_by_role("button", name="Log out").click()
    expect(inside.locator("#login")).to_be_visible()
    expect(inside.locator("#login-why")).to_be_hidden()
    login(inside)
    visit(inside, "details")
    sim.stop()
    expect(inside.locator("#gone")).to_contain_text("no connection", timeout=15000)
    assert fits(inside)
    sim.start()
    expect(inside.locator("#login-why")).to_have_text("The session is over.", timeout=15000)
    expect(inside.locator("#gone")).to_be_hidden()


def test_a_logout_without_an_answer(sim, inside) -> None:
    """The session is still there, so the page must not say that it is over."""
    inside.route("**/api/v1/logout", lambda route: route.abort())
    inside.get_by_role("button", name="Log out").click()
    expect(inside.locator("#gone")).to_have_text("You are not logged out. Try again.")
    expect(inside.locator("#home")).to_be_visible()
    inside.unroute("**/api/v1/logout")
    inside.get_by_role("button", name="Log out").click()
    expect(inside.locator("#login")).to_be_visible()


def test_a_search_does_not_keep_the_session(inside) -> None:
    """Only the question of the person counts as use, and not the repeats of the page."""
    seen: list[str | None] = []

    def answer(route) -> None:
        seen.append(route.request.headers.get("x-lumnal-auto"))
        route.fulfill(json={"scanning": len(seen) < REPEATS, "networks": []})

    inside.route("**/api/v1/networks*", answer)
    visit(inside, "networks")
    expect(inside.locator("#searching")).to_contain_text("No networks found")
    assert seen == [None, "1", "1"]


def test_only_our_script_runs(inside) -> None:
    ran = inside.evaluate(
        """() => { const s = document.createElement("script"); s.textContent = "window.bad = 1";
        document.body.appendChild(s); document.body.setAttribute("onclick", "window.bad = 2");
        document.body.click(); return window.bad; }"""
    )
    assert ran is None


def choose_firmware(page: Page, file: bytes, password: str = PASSWORD) -> None:
    content = {"name": "lumnal.bin", "mimeType": "", "buffer": file}
    page.locator("#u-file").set_input_files(content)
    page.locator("#u-password").fill(password)
    page.get_by_role("button", name="Install the firmware").click()


def test_a_firmware_update(inside) -> None:
    """TC-029, TC-405: from the file to the result, with the login after the restart."""
    file = firmware(100000)
    visit(inside, "update")
    expect(inside.locator("#u-now")).to_contain_text("Version 0.1.0, 00000000")
    expect(inside.locator("#u-test")).to_be_visible()
    choose_firmware(inside, file)
    expect(inside.locator("#u-work")).to_be_visible()
    expect(inside.locator("#update-form")).to_be_hidden()
    expect(inside.locator("#back")).to_be_hidden()
    assert fits(inside)
    expect(inside.locator("#u-step")).to_contain_text("starts the new", timeout=20000)
    expect(inside.locator("#u-cancel")).to_be_hidden()
    expect(inside.locator("#login-why")).to_contain_text("started again", timeout=40000)
    login(inside)
    expect(inside.locator("#u-last")).to_contain_text("Lumnal tries this firmware")
    expect(inside.locator("#u-now")).to_contain_text(hash_of(file))
    expect(inside.locator("#update-form")).to_be_hidden()
    assert fits(inside)
    expect(inside.locator("#u-last")).to_be_hidden(timeout=35000)
    expect(inside.locator("#update-form")).to_be_visible()
    visit(inside, "details")
    expect(inside.locator("#events")).to_contain_text("New firmware installed")


def test_the_state_after_a_trial(inside) -> None:
    """TC-405: a trial can end between the two requests of the page: ask for the state again."""
    log: list[str] = []

    def update(route) -> None:
        answer = route.fetch()
        confirmed = log.count("trial") >= 2
        log.append("confirmed" if confirmed else "trial")
        route.fulfill(response=answer, json=answer.json() | {"confirmed": confirmed})

    def state(route) -> None:
        log.append("state")
        route.continue_()

    inside.route("**/api/v1/update", update)
    inside.route("**/api/v1/state", state)
    visit(inside, "update")
    expect(inside.locator("#u-last")).to_contain_text("Lumnal tries this firmware")
    expect(inside.locator("#u-last")).to_be_hidden(timeout=15000)
    inside.wait_for_timeout(4000)  # less than the 10 s between two requests of the clock
    assert "state" in log[log.index("confirmed") :], log


def test_firmware_files_that_are_refused(inside) -> None:
    visit(inside, "update")
    error = inside.locator("#update .error")
    inside.get_by_role("button", name="Install the firmware").click()
    expect(error).to_have_text("Choose a firmware file.")
    choose_firmware(inside, b"a picture" * 100)
    expect(error).to_contain_text("not a firmware file")
    choose_firmware(inside, firmware(), "wrong horse")
    expect(error).to_have_text("The password is not correct.")
    choose_firmware(inside, firmware(key=OTHER_KEY))
    expect(error).to_have_text("The file has no valid signature.", timeout=20000)
    expect(inside.locator("#update-form")).to_be_visible()
    assert inside.locator("#u-password").input_value() == ""
    assert fits(inside)
    choose_firmware(inside, firmware(400000))
    expect(error).to_have_text("This file is too large for Lumnal.")
    choose_firmware(inside, firmware(version="0.0.9"))
    expect(inside.locator("#sure-text")).to_contain_text("older than the one that runs")
    inside.locator("#sure-no").click()
    expect(inside.locator("#u-work")).to_be_hidden()


def test_an_update_with_lost_answers(inside) -> None:
    """Each fifth request of a piece gets no answer: the page goes on, and then it can cancel."""
    count = {"all": 0}

    def lose(route) -> None:
        count["all"] += 1
        if count["all"] % 5 == 0:
            route.fetch()  # Lumnal has the piece
            route.abort()
        elif count["all"] % 5 == 2:
            route.abort()
        else:
            route.continue_()

    inside.route("**/api/v1/update/data*", lose)
    visit(inside, "update")
    choose_firmware(inside, firmware(30000, "9.9.9"))
    expect(inside.locator("#u-step")).to_contain_text("starts the new", timeout=40000)


def test_a_cancelled_update(inside) -> None:
    visit(inside, "update")
    inside.route("**/api/v1/update/data*", lambda route: route.abort())
    choose_firmware(inside, firmware())
    bar = inside.locator("#u-bar")
    expect(bar).to_have_attribute("value", "0", timeout=10000)
    inside.reload()  # the page forgets the file, Lumnal waits for it
    expect(inside.locator("#u-step")).to_contain_text("An update runs")
    inside.get_by_role("button", name="Cancel the update").click()
    expect(inside.locator("#update-form")).to_be_visible(timeout=10000)
    choose_firmware(inside, firmware())
    inside.get_by_role("button", name="Cancel the update").click()
    expect(inside.locator("#update .error")).to_have_text("The update is cancelled.", timeout=15000)


def test_firmware_that_went_back(inside) -> None:
    def back(route) -> None:
        answer = route.fetch()
        last = {"result": "back", "reason": "health", "hash": "1a2b3c4d"}
        route.fulfill(response=answer, json=answer.json() | {"last": last})

    inside.route("**/api/v1/update", back)
    visit(inside, "update")
    expect(inside.locator("#u-last")).to_contain_text("The new firmware 1a2b3c4d does not run")
    expect(inside.locator("#u-last")).to_contain_text("did not work correctly")
    assert fits(inside)
