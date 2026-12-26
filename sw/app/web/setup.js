// SPDX-License-Identifier: Apache-2.0
// The setup page of the device (SYS-012; plan 39 section 4.3). All texts from the device go into the page with textContent.
"use strict";
const $ = (id) => document.getElementById(id);
const STEPS = { networks: 1, other: 1, wifi: 2, web: 3 };
const WHY = {
  refused: "The network refused the password. Check the password and try again.",
  not_found: "Lumnal did not find the network. Put Lumnal near your router and try again.",
  no_address: "The network gave no address. Restart your router and try again.",
  timeout: "The network did not answer in time. Put Lumnal near your router and try again.",
  not_saved: "Lumnal could not save your network. Remove the power, connect it again, and start again."
};
const chosen = { ssid: "", password: "", open: false, web: "" };
let screen = "";
let timer = 0;
let host = "";

function show(name) {
  screen = name;
  clearTimeout(timer);
  document.querySelectorAll(".screen").forEach((s) => { s.hidden = s.id !== name; });
  document.querySelectorAll(".error[role]").forEach((e) => { e.textContent = ""; });
  document.body.dataset.screen = name;
  $("step").textContent = STEPS[name] ? "Step " + STEPS[name] + " of 3" : "";
  window.scrollTo(0, 0);
  $(name).querySelector("h1").focus();
}

async function ask(path, body) {
  const stop = new AbortController();
  const limit = setTimeout(() => stop.abort(), 8000);
  const how = { signal: stop.signal, cache: "no-store" };
  if (body) {
    how.method = "POST";
    how.headers = { "Content-Type": "application/json" };
    how.body = JSON.stringify(body);
  }
  try {
    const answer = await fetch("/api/v1/" + path, how);
    return { code: answer.status, data: await answer.json() };
  } catch (e) {
    return { code: 0, data: {} };
  } finally {
    clearTimeout(limit);
  }
}

function wrong(form, text) {
  show(form);
  $(form).querySelector(".error").textContent = text;
}

// ---- the list of networks ----

function bars(rssi) {
  const box = document.createElement("span");
  const level = rssi > -60 ? 3 : rssi > -75 ? 2 : 1;
  box.className = "bars";
  box.setAttribute("role", "img");
  box.setAttribute("aria-label", ["", "weak signal", "good signal", "strong signal"][level]);
  for (let i = 1; i <= 3; i++) {
    box.appendChild(document.createElement("i")).className = i > level ? "off" : "";
  }
  return box;
}

function row(net) {
  const button = document.createElement("button");
  button.type = "button";
  button.appendChild(document.createElement("b")).textContent = net.ssid;
  if (net.security === "unsupported") {
    button.disabled = true;
    button.appendChild(document.createElement("small")).textContent = "Not supported";
  } else {
    if (net.security === "open") {
      button.appendChild(document.createElement("small")).textContent = "No password";
    }
    button.appendChild(bars(net.rssi));
    button.onclick = () => choose(net.ssid, net.security === "open");
  }
  const item = document.createElement("li");
  item.appendChild(button);
  return item;
}

async function search(again) {
  const { code, data } = await ask("networks" + (again ? "?again=1" : ""));
  if (screen !== "networks") { return; }
  const nets = data.networks || [];
  if (code === 200) { $("list").replaceChildren(...nets.map(row)); }
  const busy = code !== 200 || data.scanning;
  $("again").disabled = busy;
  $("searching").hidden = !busy && nets.length > 0;
  $("searching").textContent = code === 0 ? "This page has no connection with Lumnal. Join the network of Lumnal again."
    : busy ? "Searching for networks." : "No networks found. Put Lumnal near your router.";
  if (busy) { timer = setTimeout(() => search(false), 1000); }
}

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
    if (data.error === "ssid") {
      wrong("other", "The name must have 1 to 32 characters.");
    } else if (data.error === "password") {
      wrong("wifi", "The Wi-Fi password must have 8 to 63 characters.");
    } else {
      wrong("web", "This password is too short or too long.");
    }
  } else if (code === 503) {
    fail("not_saved");
  } else {
    watch();
  }
}

function join() {
  $("joining-to").textContent = "Lumnal connects to " + (chosen.ssid || "your network");
  $("gone").hidden = true;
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
  if (code === 200 && data.state === "setup") { show("networks"); search(false); return; }
  $("gone").hidden = code === 200;
  $("gone").textContent = "This page has no connection with Lumnal. Join the network of Lumnal again. If that network is gone, " +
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

$("again").onclick = () => { $("again").disabled = true; search(true); };
$("hidden-net").onclick = () => show("other");
$("retry").onclick = () => {
  if (chosen.ssid) { choose(chosen.ssid, chosen.open); } else { show("networks"); search(false); }
};
$("finish").onclick = async () => { await ask("setup/done", {}); $("end-host").textContent = "https://" + host; show("end"); };
document.querySelectorAll("[data-to]").forEach((b) => { b.onclick = () => { show(b.dataset.to); search(false); }; });
document.querySelectorAll(".show").forEach((b) => {
  b.onclick = () => {
    const input = b.previousElementSibling;
    input.type = input.type === "text" ? "password" : "text";
    b.textContent = input.type === "text" ? "Hide" : "Show";
  };
});
$("other").onsubmit = (e) => { e.preventDefault(); choose($("name").value, $("open").checked); };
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
