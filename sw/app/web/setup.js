// SPDX-License-Identifier: Apache-2.0
// The setup page of the device (SYS-012; plan 39 section 4.3). It uses common.js.
const STEPS = { networks: 1, other: 1, wifi: 2, web: 3 };
const chosen = { ssid: "", password: "", open: false, web: "" };
const LOST = NO_ANSWER + " Join the network of Lumnal again.";
let host = "";
let patience = 0; // the answers "setup" that can come before Lumnal begins to join

function shown(name) { $("step").textContent = STEPS[name] ? "Step " + STEPS[name] + " of 3" : ""; }

function choose(ssid, open) {
  if (ssid !== chosen.ssid) { $("password").value = ""; }
  chosen.ssid = ssid;
  chosen.open = open;
  $("wifi-label").textContent = "Password of " + ssid;
  $("open-warn").hidden = !open;
  show(open ? "web" : "wifi");
}

// ---- the join ----

async function connect() {
  chosen.password = chosen.open ? "" : $("password").value;
  chosen.web = $("web-password").value;
  join();
  const { code, data } = await ask("setup", chosen);
  if (code === 400) {
    const form = { ssid: "other", password: "wifi" }[data.error];
    wrong(form || "web", NET_ERRORS[data.error] || "This password is too short or too long.");
  } else if (code === 503) {
    fail("not_saved");
  } else {
    watch();
  }
}

function join() {
  $("joining-to").textContent = "Lumnal connects to " + (chosen.ssid || "your network");
  $("gone").hidden = true;
  patience = 3;
  show("joining");
}

function fail(reason) {
  $("why").textContent = WHY[reason] || WHY.timeout;
  show("failed");
}

// The phone can lose the setup network for some seconds. After it, the state is still there.
async function watch() {
  const { code, data } = await ask("setup");
  if (screen !== "joining") { return; }
  if (code === 200 && data.state === "done") { done(data); return; }
  if (code === 200 && data.state === "setup" && data.reason) { fail(data.reason); return; }
  if (code === 200 && data.state === "setup" && patience-- <= 0) { show("networks"); search(false); return; }
  $("gone").hidden = code === 200;
  $("gone").textContent = LOST + " If that network is gone, " +
    "join your own network and open https://" + host;
  timer = setTimeout(watch, 2000);
}

function done(data) {
  $("host").textContent = "https://" + data.host;
  $("address").textContent = "https://" + data.address;
  $("print").textContent = data.fingerprint.match(/.{1,24}/g).join("\n"); // 8 bytes in a line
  $("password").value = $("web-password").value = chosen.password = chosen.web = "";
  show("done");
}

// ---- the buttons ----

$("retry").onclick = () => {
  if (chosen.ssid) { choose(chosen.ssid, chosen.open); } else { show("networks"); search(false); }
};
$("finish").onclick = async () => { await ask("setup/done", {}); $("end-host").textContent = "https://" + host; show("end"); };
$("wifi").onsubmit = (e) => { e.preventDefault(); show("web"); };
$("web").onsubmit = (e) => { e.preventDefault(); connect(); };

(async () => {
  const { code, data } = await ask("setup");
  host = data.host || "the address on the label";
  if (code === 200 && data.state !== "setup") { chosen.ssid = data.ssid; join(); watch(); return; }
  if (data.reason) { fail(data.reason); return; }
  show("networks");
  search(false);
})();
