// SPDX-License-Identifier: Apache-2.0
// The web interface of the device (SYS-014 to SYS-016, SW-034; plan 39 section 4.9). It uses common.js.
// The names of the texts are those of jenkins_api.c, update_api.c, event_log.h and the files in src/flow/presets.
const FLOWS = {
  "default-status": ["Build state", "Shows the state that a server sends", ["push"]],
  "blink-on-failure": ["Blink on failure", "A failure blinks for 10 seconds, then stays red", ["push"]],
  "level-gauge": ["Level", "Shows a level from 0 to 100 as a bar", ["push"]],
  "jenkins-build": ["Jenkins build", "Shows one Jenkins job", ["jenkins"]],
  "meeting-and-build": ["Meeting and build", "Red in a meeting, green when free. A failed build pulses orange", ["push", "jenkins"]]
};
const EVENTS = ["Login", "Wrong password", "Too many wrong passwords", "Password changed", "New token", "Network changed",
  "Jenkins changed", "Reset", "Joined the network", "Lost the network",
  "Old encryption permitted", "Old encryption not permitted",
  "Firmware update started", "New firmware installed", "Went back to the old firmware", "Firmware file refused",
  "Firmware update cancelled", "Wi-Fi stopped and starts again"];
const RESTART = "Remove the power from Lumnal and connect it again. ";
const POLL = {
  time: "No time of day. Lumnal needs the time to check the certificate. Check the time server.",
  name: "Server name not found. Check the address of the job.",
  address: "Lumnal does not connect to this kind of network address.",
  connect: "No connection. Check that Jenkins runs and that Lumnal can reach it.",
  authority: "The server has a certificate from another authority. Choose the certificate of the authority that signed it.",
  cert_name: "The certificate is for another name. Use the server name that is in the certificate.",
  cert_date: "The certificate is not valid today. The server needs a new one, or the time server gives a wrong time.",
  weak: "The key of the server is too short. Lumnal never permits an RSA key below 2048 bits. The server needs a new certificate.",
  old: "This server uses old encryption: an RSA key below 3000 bits, or TLS 1.2 without Extended Master Secret. Give the server a new certificate or an update. If you cannot, permit old encryption for this server.",
  tls: "No secure connection. The server must support TLS 1.3 or TLS 1.2.",
  login: "Jenkins refused the login. Check the user and the token.",
  permission: "No permission. Give the user permission to read this job.",
  not_found: "Job not found. Check the address. Jenkins also gives this answer when the user cannot see the job.",
  redirect: "Jenkins sent Lumnal to another address. Enter the final address of the job.",
  http: "Error from the server. Check Jenkins.",
  not_a_job: "This is not a job. Enter the address of a job, not that of a folder, a build or the start page.",
  answer: "Lumnal did not understand the answer. Check that the address is that of a Jenkins job.",
  timeout: "The answer came too late. Lumnal tries again."
};
const J_ERRORS = { // the field and its text
  url: ["url", "The address must start with https:// and have a path. It cannot have ? or #."],
  user: ["user", "Enter a user and a token, or leave both empty. The user cannot have a colon or a quotation mark."],
  token: ["token", "Enter a user and a token, or leave both empty. The token cannot have a space or a quotation mark."],
  token_again: ["token", "Enter the token again. It is stored only for the last server, user and certificate."],
  cert: ["cert", "Choose the certificate of an authority, or a server certificate that signed itself."],
  cert_text: ["cert", "Lumnal cannot store this certificate. Choose another one."],
  time: ["time", "Enter the name of a time server, for example pool.ntp.org, or leave it empty."],
  full: ["", "The storage is full. " + RESTART + "Then save again."],
  wiped: ["", RESTART + "Then save again."],
  locked: ["", "The memory cannot be read. Nothing was changed."],
  body: ["", "Lumnal did not understand the page. Load the page again."]
};
const STORES = {
  saved: ["Saved", ""],
  pending: ["Not saved yet", ""],
  failed: ["Not saved", "Lumnal could not save the last change. The settings of before come back at the next start."],
  full: ["Saved", "The storage is full. " + RESTART + "Then you can make the next change."],
  wiped: ["Removed", "The connection to Jenkins is removed. " + RESTART + "Then you can enter a new one."],
  unclean: ["Removed", "The last connection can still be in the memory. " + RESTART],
  locked: ["Not saved", "The memory cannot be read, so you cannot save a change."]
};
const U_ERRORS = {
  size: "This file is too large for Lumnal.",
  file: "This is not a firmware file, or it is damaged.",
  product: "This firmware is not for Lumnal.",
  hardware: "This firmware is for other hardware.",
  older: "This firmware is too old. It cannot read your settings.",
  same: "Lumnal already has this firmware.",
  damaged: "The file is damaged. Get it again.",
  signature: "The file has no valid signature.",
  flash: "Lumnal could not write the firmware. Try again.",
  store: "Lumnal could not save its settings. " + RESTART + "Then try again.",
  light: "The light did not answer. Try again.",
  time: "The update took too long. Try again near your router.",
  session: "The session ended during the update.",
  cancelled: "The update is cancelled."
};
const U_STEPS = { light: "Lumnal prepares the update.", check: "Lumnal checks the file.", restart: "Lumnal starts the new firmware. This takes about a minute." };
const PIECE = 4096;
const U_TRIES = 20; // for a request without an answer, one each second
const U_START_S = 120;
const LOST = NO_ANSWER;
const CERT_MAX = 1480;
const POLL_MS = 10000;
let state = null;
let changed = false; // since the login: then "Saved" has a meaning
let clock = 0;
let next = null; // the network to join
let filled = null; // the connection that the form shows
let firmware = null; // the answer of "update"
let work = null; // the upload of this page

function text(id, value) {
  if ($(id).textContent !== value) { $(id).textContent = value; }
  $(id).hidden = value === "";
}
function ago(s) {
  const [n, unit] = s < 60 ? [s, "second"] : s < 3600 ? [s / 60, "minute"] : s < 86400 ? [s / 3600, "hour"] : [s / 86400, "day"];
  return Math.floor(n) + " " + unit + (Math.floor(n) === 1 ? "" : "s") + " ago";
}

// ---- the state of the device ----

const uses = (source) => (FLOWS[state.flow] || ["", "", ["push"]])[2].includes(source);

function received(source) { // [the state, its age]
  if (source === "push") {
    const push = state.push;
    return push ? [push.level === undefined ? push.state : "Level " + push.level, ago(push.age_s)] : ["", ""];
  }
  const { reason, url, age_s } = state.jenkins;
  if (!url || reason === "never") { return ["", ""]; }
  return reason === "ok" ? [state.jenkins.state, ago(age_s)] : ["No answer", ago(age_s)];
}

function drawHome() {
  const sources = ["push", "jenkins"].filter(uses);
  const lines = sources.map((source, i) => {
    const [what, when] = received(source);
    const from = source === "push" ? "a server" : "Jenkins";
    if (i === 0) { text("now", what || "No message yet"); }
    const line = document.createElement("p");
    line.textContent = !what ? "Lumnal waits for " + from + "." : i === 0 ? "From " + from + ", " + when : "Jenkins: " + what + ", " + when;
    return line;
  });
  $("sources").replaceChildren(...lines);
  const jenkins = uses("jenkins") ? (state.jenkins.url ? POLL[state.jenkins.reason] || "" : "Lumnal has no connection to Jenkins. Enter the address of your job.") : "";
  text("problem", STORES[state.store][1] || STORES[state.jenkins.store][1] || jenkins);
  text("home-light", state.on ? (FLOWS[state.flow] || [state.flow])[0] : "Off");
  text("home-jenkins", state.jenkins.url ? state.jenkins.url.split("/")[2] + (state.jenkins.old ? ". Old encryption permitted" : "") : "Not connected");
  text("home-wifi", state.ssid);
  text("home-name", state.name);
}

function drawFlows() {
  const old = document.activeElement && document.activeElement.dataset.flow;
  $("flows").replaceChildren(...state.flows.map((name) => {
    const [title, about] = FLOWS[name] || [name, ""];
    const item = document.createElement("li");
    const button = add(item, "button", "");
    button.type = "button";
    button.dataset.flow = name;
    button.setAttribute("aria-pressed", String(name === state.flow));
    add(button, "b", title);
    add(button, "small", (name === state.flow ? "In use. " : "") + about);
    button.onclick = () => change("light", "flow", { name });
    return item;
  }));
  if (old) { $("flows").querySelector("[data-flow='" + old + "']").focus(); }
}

function drawLight() {
  $("on").checked = state.on;
  if (document.activeElement !== $("max")) { $("max").value = state.max; }
  $("max-now").textContent = $("max").value + " %";
  drawFlows();
}

function drawJenkins() {
  const j = state.jenkins;
  const tries = j.tries_left === 0 ? " Lumnal does not ask again until you save the connection."
    : j.tries_left < 3 ? " Tries before Lumnal stops: " + j.tries_left + "." : "";
  text("jenkins-problem", STORES[j.store][1] || (POLL[j.reason] ? POLL[j.reason] + (j.reason === "http" ? " Code " + j.http + "." : "") + tries : ""));
  text("jenkins-now", !j.url ? "" : !uses("jenkins") ? "The light does not use Jenkins. Choose another light first."
    : j.reason === "ok" ? "Last answer: " + j.state + ", " + ago(j.age_s) + ". The certificate " + j.cert.name + " is valid until " + j.cert.until + "."
      : j.reason === "never" ? "Lumnal waits for the first answer." : "");
  $("jenkins-form").hidden = ["wiped", "locked", "unclean", "full"].includes(j.store);
  $("j-remove").hidden = !j.url;
  $("j-old-line").hidden = !j.url;
  $("j-old-on").hidden = !j.old;
  text("j-token-label", j.token ? "Token. Leave it empty to keep the stored one" : "Token");
  text("j-cert-label", j.url ? "Certificate of the authority. Choose no file to keep the stored one" : "Certificate of the authority");
  if (filled !== j.url) { // a new page or another connection, not while a person types
    filled = j.url;
    $("j-url").value = j.url;
    $("j-user").value = j.user;
    $("j-time").value = j.time;
    $("j-old").checked = j.old;
  }
}

function drawDetails() {
  text("host", "https://" + state.host);
  text("address", "https://" + state.address);
  text("print", state.fingerprint.match(/.{1,24}/g).join("\n")); // 8 bytes in a line
  $("events").replaceChildren(...state.events.map(([at, kind, count]) => {
    const item = document.createElement("li");
    item.append((EVENTS[kind] || "Event " + kind) + (count > 1 ? ", " + count + " times" : ""));
    add(item, "span", ago(Math.max(state.now - at, 0)));
    return item;
  }));
}

function drawUpdate() {
  if (!firmware) { return; }
  const { running, last, confirmed, state: step } = firmware;
  const busy = step !== "none";
  text("u-now", "Version " + running.version + ", " + running.hash + ". Build " + running.build + ".");
  text("u-last", !confirmed ? "Lumnal tries this firmware. If it does not work, the old one comes back. Wait half a minute."
    : work || busy || last.result !== "back" ? ""
      : "The new firmware " + last.hash + " does not run. Lumnal has the old one again." + (last.reason === "health" ? " The new one did not work correctly." : ""));
  $("u-test").hidden = !firmware.test;
  $("update-form").hidden = Boolean(work) || busy || !confirmed;
  $("u-work").hidden = !work && !busy;
  $("u-cancel").hidden = !["light", "receive"].includes(step);
  text("u-step", U_STEPS[step] || (work ? work.step : "An update runs. It ends by itself when no more data comes."));
  if (step === "receive") { $("u-bar").value = 100 * firmware.next / firmware.size; } else { $("u-bar").removeAttribute("value"); }
}

const DRAW = { home: drawHome, light: drawLight, jenkins: drawJenkins, details: drawDetails, update: drawUpdate };

function draw() {
  const stores = [state.store, state.jenkins.store];
  const worst = ["failed", "locked", "pending"].find((s) => stores.includes(s)) || "saved";
  text("saved", changed || worst !== "saved" ? STORES[worst][0] : "");
  if (DRAW[screen]) { DRAW[screen](); }
  text("wifi-now", "Lumnal is in the network " + state.ssid + ".");
  text("wifi-problem", WHY[state.reason] ? "The last change of the network failed. " + WHY[state.reason] : "");
  document.title = state.name;
}

// The requests of the clock do not keep the session alive.
async function refresh(automatic) {
  clearTimeout(clock);
  if (work) { return; } // the upload asks by itself
  const trial = firmware && !firmware.confirmed; // its end can come after the answer with the state
  const { code, data } = await ask("state", null, automatic ? { "X-Lumnal-Auto": "1" } : {});
  text("gone", code === 0 && screen !== "moving" ? NO_ANSWER + " Check that this device is in the same network." : "");
  if (code === 401) { logged_out(state ? "The session is over." : ""); return; }
  if (code === 200) {
    state = data;
    extra["X-Lumnal-Csrf"] = data.csrf;
    if (next && (data.ssid === next || data.reason)) {
      next = null;
      history.replaceState(null, "", "#networks");
      route();
    }
    if (screen === "login" || screen === "") { route(); }
    if (screen === "update") { await askUpdate(true); }
    if (!state || work) { return; }
    draw();
  }
  if (!document.hidden) {
    const soon = next || trial || (screen === "update" && firmware && (!firmware.confirmed || firmware.state !== "none")) || (code === 200 && [data.store, data.jenkins.store].includes("pending"));
    clock = setTimeout(() => refresh(true), soon ? 1000 : POLL_MS);
  }
}

// ---- the screens: the address of the page has the name ----

function shown(name) {
  $("back").hidden = Boolean(work) || ["login", "home", "moving", "ended"].includes(name);
  $("back").hash = ["other", "wifi"].includes(name) ? "networks" : name === "reset" ? "device" : "";
}

function route() {
  const name = location.hash.slice(1);
  if (!state) { return; }
  if (work) { if (screen !== "update") { show("update"); } return; }
  show(["light", "jenkins", "push", "networks", "device", "reset", "details", "update"].includes(name) ? name : "home");
  $("push-new").hidden = true;
  $("command").textContent = "";
  if (screen === "device") { $("d-name").value = state.name; }
  if (screen === "networks") { search(false); }
  if (screen === "update") { askUpdate(false); }
  draw();
}

function logged_out(why) {
  state = null;
  changed = false;
  filled = firmware = work = null;
  delete extra["X-Lumnal-Csrf"];
  document.querySelectorAll("input").forEach((i) => { i.value = ""; });
  $("command").textContent = "";
  text("saved", "");
  text("login-why", why);
  show("login");
  $("login-password").focus();
}

const tooMany = (wait) => "Too many wrong passwords. Try again in " + wait + " seconds.";

// ---- the changes ----

// The text of the error, or "" when it is done.
async function send(path, body, errors) {
  const { code, data, wait } = await ask(path, body);
  if (code === 401) { logged_out("The session is over."); return null; }
  if (code === 200 || code === 202) {
    changed = true;
    return data;
  }
  const why = code === 429 ? tooMany(wait) : code === 0 ? NO_ANSWER + " Nothing was changed."
    : (errors || {})[data.error] || "Lumnal could not save this. " + RESTART + "Then try again.";
  throw new Error(why);
}

async function change(place, path, body, errors) {
  const error = $(place).querySelector(".error");
  const buttons = $(place).querySelectorAll("button");
  error.textContent = "";
  let leaves = false; // Lumnal changes its network: a request now gets lost
  buttons.forEach((b) => { b.disabled = true; });
  try {
    const answer = await send(path, body, errors);
    leaves = path === "wifi" && Boolean(answer);
    return answer;
  } catch (e) {
    error.textContent = e.message;
    return null;
  } finally {
    buttons.forEach((b) => { b.disabled = false; });
    if (state && !leaves) { await refresh(false); }
  }
}

function sure(question, yes) {
  $("sure-text").textContent = question;
  $("sure-yes").textContent = yes;
  $("sure").showModal();
  $("sure-no").focus();
  return new Promise((answer) => {
    $("sure").onclose = () => answer($("sure").returnValue === "yes");
    $("sure").returnValue = "";
    $("sure-yes").onclick = () => $("sure").close("yes");
    $("sure-no").onclick = () => $("sure").close("");
  });
}

// The DER form in base64, or an Error with the text for the user. A private key never leaves this page.
function certificate(bytes) {
  const file = new TextDecoder("latin1").decode(bytes);
  if (file.includes("PRIVATE KEY")) { throw new Error("This file has a private key. Choose a file with only the certificate."); }
  if (file.includes("-----BEGIN")) {
    const found = [...file.matchAll(/-----BEGIN CERTIFICATE-----([\sA-Za-z0-9+/=]*)-----END CERTIFICATE-----/g)];
    if (found.length !== 1) { throw new Error("Choose a file with one certificate, that of the authority."); }
    bytes = Uint8Array.from(atob(found[0][1]), (c) => c.charCodeAt(0));
  } else if (bytes[0] !== 0x30) {
    throw new Error("This file is not a certificate.");
  }
  if (bytes.length > CERT_MAX) { throw new Error("This certificate has " + bytes.length + " bytes. The maximum is " + CERT_MAX + "."); }
  return btoa(String.fromCharCode(...bytes));
}

async function saveJenkins() {
  const body = { cert: "" };
  const error = $("jenkins").querySelector(".error");
  for (const name of ["url", "user", "token", "time"]) { body[name] = $("j-" + name).value.trim(); }
  body.old = $("j-old").checked;
  document.querySelectorAll("#jenkins input").forEach((i) => { i.removeAttribute("aria-invalid"); });
  try {
    const file = $("j-cert").files[0];
    if (file && file.size > 65536) { throw new Error("This file is too large for a certificate."); }
    if (file) { body.cert = certificate(new Uint8Array(await file.arrayBuffer())); }
    if (!file && !state.jenkins.url) { throw new Error("Choose the certificate file of the authority."); }
  } catch (e) {
    error.textContent = e.message || "This file is not a certificate.";
    return;
  }
  const errors = Object.fromEntries(Object.entries(J_ERRORS).map(([name, [, why]]) => [name, why]));
  if (!state.jenkins.token) { errors.token_again = errors.token; }
  if (await change("jenkins", "jenkins", body, errors)) {
    $("j-token").value = $("j-cert").value = "";
    if (state) { $("j-old").checked = state.jenkins.old; } // off for a new server
    return;
  }
  const [field] = Object.values(J_ERRORS).find(([, why]) => why === error.textContent) || [""];
  if (field) { $("j-" + field).setAttribute("aria-invalid", "true"); $("j-" + field).focus(); }
}

function choose(ssid, open) {
  next = null;
  show("wifi");
  $("wifi-label").textContent = "Join " + ssid;
  $("password").value = "";
  $("wifi-entry").hidden = open;
  $("wifi").onsubmit = async (e) => {
    e.preventDefault();
    const answer = await change("wifi", "wifi", { ssid, password: open ? "" : $("password").value, open }, NET_ERRORS);
    if (!answer) { return; }
    $("password").value = "";
    $("moving-to").textContent = "Lumnal joins " + ssid;
    $("moving-host").textContent = "https://" + state.host;
    next = ssid;
    show("moving");
    clearTimeout(clock);
    clock = setTimeout(() => refresh(true), 3000);
  };
}

// ---- a new firmware (plan 40 section 4.3) ----

const wait = (ms) => new Promise((go) => { setTimeout(go, ms); });

async function askUpdate(automatic) {
  const { code, data } = await ask("update", null, automatic ? { "X-Lumnal-Auto": "1" } : {});
  if (code === 401) { logged_out(work ? "Lumnal started again. Log in to see the result." : "The session is over."); }
  if (code !== 200) { return code; }
  firmware = data;
  if (screen === "update") { drawUpdate(); }
  return code;
}

const failed = () => new Error(U_ERRORS[firmware.error] || "The update stopped. Try again.");

// The version in the header of the file is older than the one that runs.
function isOlder(bytes) {
  const is = [bytes[20], bytes[21], bytes[22] + 256 * bytes[23]];
  const now = firmware.running.version.split(".").map(Number);
  const i = is.findIndex((n, k) => n !== now[k]);
  return i >= 0 && is[i] < now[i];
}

// Until the state is not `step`. A lost answer is no error before U_TRIES.
async function waitWhile(...steps) {
  for (let lost = 0; lost < U_TRIES;) {
    lost = await askUpdate(true) === 200 ? 0 : lost + 1;
    if (!state) { return; }
    if (lost === 0 && !steps.includes(firmware.state)) { return; }
    await wait(1000);
  }
  throw new Error(NO_ANSWER + " The update stopped.");
}

async function sendPieces(bytes) {
  for (let lost = 0; firmware.state === "receive" && firmware.next < bytes.length;) {
    const at = firmware.next;
    const { code, data } = await ask("update/data?at=" + at, bytes.subarray(at, at + PIECE));
    if (code === 200) {
      lost = 0;
      firmware.next = data.next;
      drawUpdate();
    } else {
      lost++;
      if (lost === U_TRIES) { throw new Error(NO_ANSWER + " The update stopped."); }
      if (code === 0) { await wait(1000); }
      await askUpdate(true); // the place to continue, or the error
      if (!state) { return; }
    }
  }
  if (firmware.state === "none") { throw failed(); }
}

// After the restart the session is over: the answer 401 tells that Lumnal is there again.
async function waitStart() {
  const end = Date.now() + U_START_S * 1000;
  while (state && Date.now() < end) {
    await wait(1000);
    await askUpdate(true);
  }
  if (state) { throw new Error("Lumnal is not in the network yet. Look again later."); }
}

async function install(bytes, password) {
  const { code, data, wait: s } = await ask("update/begin", { password, size: bytes.length });
  if (code === 401) { logged_out("The session is over."); return; }
  if (code !== 202) {
    throw new Error(code === 429 ? tooMany(s) : code === 0 ? NO_ANSWER : code === 409 ? "Lumnal cannot begin an update now. Wait a minute and try again."
      : data.error === "password" ? "The password is not correct." : U_ERRORS[data.error] || "Lumnal could not begin the update.");
  }
  await waitWhile("light");
  while (state && firmware.state === "receive") {
    await sendPieces(bytes);
    if (state) { await ask("update/end", {}); } // a lost answer: the state tells it
    if (state) { await askUpdate(true); }
  }
  if (state) { await waitWhile("check"); }
  if (state && firmware.state === "none") { throw failed(); }
  if (state) { await waitStart(); }
}

$("update-form").onsubmit = async (e) => {
  e.preventDefault();
  const error = $("update").querySelector(".error");
  const file = $("u-file").files[0];
  const password = $("u-password").value;
  error.textContent = "";
  if (!file) { error.textContent = "Choose a firmware file."; return; }
  if (!firmware && await askUpdate(false) !== 200) { error.textContent = NO_ANSWER; return; }
  const bytes = new Uint8Array(await file.arrayBuffer());
  if (bytes.length < 32 || [0x3d, 0xb8, 0xf3, 0x96].some((b, i) => bytes[i] !== b)) { error.textContent = U_ERRORS.file; return; }
  if (isOlder(bytes) && !await sure("This firmware is older than the one that runs. Install it?", "Install the older firmware")) { return; }
  work = { step: "Lumnal receives the file." };
  shown("update");
  drawUpdate();
  let why = "";
  try {
    await install(bytes, password);
  } catch (x) {
    why = x.message;
  }
  work = null;
  if (!state) { return; } // the login shows why
  $("u-password").value = "";
  shown("update");
  await refresh(false);
  error.textContent = why;
};
$("u-cancel").onclick = async () => { await ask("update/cancel", {}); if (!work) { refresh(false); } };

$("login").onsubmit = async (e) => {
  e.preventDefault();
  const { code, wait } = await ask("login", { password: $("login-password").value });
  if (code === 200) { $("login-password").value = ""; refresh(false); return; }
  wrong("login", code === 401 || code === 400 ? "This password is not correct." : code === 429 ? tooMany(wait) : NO_ANSWER);
};
$("logout").onclick = async () => {
  const { code } = await ask("logout", {});
  if (code === 200 || code === 401) { logged_out(""); } else { text("gone", "You are not logged out. Try again."); }
};
$("jenkins-form").onsubmit = (e) => { e.preventDefault(); saveJenkins(); };
$("j-remove").onclick = async () => {
  if (await sure("Remove the address, the user, the token and the certificate from Lumnal?", "Remove the connection")) { change("jenkins", "jenkins/remove", {}, {}); }
};
$("new-token").onclick = async () => {
  if (!await sure("Each server that uses the old token stops at once. Each server needs the new token.", "Make a new token")) { return; }
  const answer = await change("push", "token", {}, {});
  if (!answer) { return; }
  $("command").textContent = "curl --insecure --pinnedpubkey 'sha256//" + state.pin + "' -H 'Authorization: Bearer " + answer.token +
    "' -H 'Content-Type: application/json' -d '{\"state\":\"success\"}' " + location.origin + "/api/v1/push";
  $("push-new").hidden = false;
  $("command").focus();
};
$("copy").onclick = async () => {
  try {
    await navigator.clipboard.writeText($("command").textContent);
    $("copy").textContent = "Copied";
  } catch (e) {
    getSelection().selectAllChildren($("command"));
    $("copy").textContent = "Selected. Copy it with the keyboard";
  }
  setTimeout(() => { $("copy").textContent = "Copy the command"; }, 3000);
};
$("device-form").onsubmit = (e) => {
  e.preventDefault();
  change("device-form", "device", { name: $("d-name").value }, { name: "Use 1 to 32 letters, digits, spaces, points, hyphens or underscores." });
};
$("password-form").onsubmit = async (e) => {
  e.preventDefault();
  const body = { old: $("d-old").value, new: $("d-new").value };
  const errors = { old: "The current password is not correct.", new: "The new password is too short or too long." };
  try {
    if (await send("password", body, errors)) { logged_out("The password is changed. Log in with the new password."); }
  } catch (error) {
    $("password-form").querySelector(".error").textContent = error.message;
  }
};
$("on").onchange = () => change("light", "light", { on: $("on").checked });
$("max").oninput = () => { $("max-now").textContent = $("max").value + " %"; };
$("max").onchange = () => change("light", "light", { max: Number($("max").value) });
$("reset").onsubmit = async (e) => {
  e.preventDefault();
  try {
    if (await send("reset", { password: $("r-password").value }, { password: "The password is not correct." })) {
      logged_out("");
      clearTimeout(clock);
      show("ended");
    }
  } catch (error) {
    wrong("reset", error.message);
  }
};
window.onhashchange = route;
document.onvisibilitychange = () => { if (state && !document.hidden) { refresh(true); } };
refresh(false);
