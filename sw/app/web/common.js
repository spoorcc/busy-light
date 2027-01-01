// SPDX-License-Identifier: Apache-2.0
// What the setup page and the web interface share. All texts from the device go into the page with textContent.
"use strict";
const $ = (id) => document.getElementById(id);
const WHY = {
  refused: "The network refused the password. Check the password and try again.",
  not_found: "Lumnal did not find the network. Put Lumnal near your router and try again.",
  no_address: "The network gave no address. Restart your router and try again.",
  timeout: "The network did not answer in time. Put Lumnal near your router and try again.",
  not_saved: "Lumnal could not save your network. Remove the power, connect it again, and start again."
};
const NET_ERRORS = {
  ssid: "The name must have 1 to 32 characters.",
  password: "The Wi-Fi password must have 8 to 63 characters."
};
const NO_ANSWER = "This page has no connection with Lumnal.";
const extra = {}; // more headers for each request
let screen = "";
let timer = 0;

function show(name) {
  screen = name;
  clearTimeout(timer);
  document.querySelectorAll(".screen").forEach((s) => { s.hidden = s.id !== name; });
  document.querySelectorAll(".error[role]").forEach((e) => { e.textContent = ""; });
  document.body.dataset.screen = name;
  shown(name);
  window.scrollTo(0, 0);
  $(name).querySelector("h1").focus();
}

async function ask(path, body, more) {
  const stop = new AbortController();
  const limit = setTimeout(() => stop.abort(), 8000);
  const how = { signal: stop.signal, cache: "no-store", headers: { ...extra, ...more } };
  if (body) {
    const bytes = body instanceof Uint8Array;
    how.method = "POST";
    how.headers["Content-Type"] = bytes ? "application/octet-stream" : "application/json";
    how.body = bytes ? body : JSON.stringify(body);
  }
  try {
    const answer = await fetch("/api/v1/" + path, how);
    const text = await answer.text();
    return { code: answer.status, data: text ? JSON.parse(text) : {}, wait: answer.headers.get("Retry-After") };
  } catch (e) {
    return { code: 0, data: {} };
  } finally {
    clearTimeout(limit);
  }
}

function wrong(form, text) {
  if (screen !== form) { show(form); }
  $(form).querySelector(".error").textContent = text;
}

function add(parent, kind, text) {
  const element = parent.appendChild(document.createElement(kind));
  element.textContent = text;
  return element;
}

// ---- the list of networks ----

function bars(rssi) {
  const box = document.createElement("span");
  const level = rssi > -60 ? 3 : rssi > -75 ? 2 : 1;
  box.className = "bars";
  box.setAttribute("role", "img");
  box.setAttribute("aria-label", ["", "weak signal", "good signal", "strong signal"][level]);
  for (let i = 1; i <= 3; i++) { add(box, "i", "").className = i > level ? "off" : ""; }
  return box;
}

function row(net) {
  const item = document.createElement("li");
  const button = add(item, "button", "");
  button.type = "button";
  add(button, "b", net.ssid);
  if (net.security === "unsupported") {
    button.disabled = true;
    add(button, "small", "Not supported");
  } else {
    if (net.security === "open") { add(button, "small", "No password"); }
    button.appendChild(bars(net.rssi));
    button.onclick = () => choose(net.ssid, net.security === "open");
  }
  return item;
}

// auto: the page asks by itself, which must not keep a session open
async function search(again, auto) {
  const { code, data } = await ask("networks" + (again ? "?again=1" : ""), undefined, auto ? { "X-Lumnal-Auto": "1" } : {});
  if (screen !== "networks") { return; }
  const nets = data.networks || [];
  if (code === 200) { $("list").replaceChildren(...nets.map(row)); }
  const busy = code !== 200 || data.scanning;
  $("again").disabled = busy;
  $("searching").hidden = !busy && nets.length > 0;
  $("searching").textContent = code === 0 ? LOST
    : busy ? "Searching for networks." : "No networks found. Put Lumnal near your router.";
  if (busy) { timer = setTimeout(() => search(false, true), 1000); }
}

$("again").onclick = () => { $("again").disabled = true; search(true); };
$("hidden-net").onclick = () => show("other");
$("other").onsubmit = (e) => { e.preventDefault(); choose($("name").value, $("open").checked); };
document.querySelectorAll("[data-to]").forEach((b) => { b.onclick = () => { show(b.dataset.to); search(false); }; });
document.querySelectorAll(".show").forEach((b) => {
  b.onclick = () => {
    const input = b.previousElementSibling;
    input.type = input.type === "text" ? "password" : "text";
    b.textContent = input.type === "text" ? "Hide" : "Show";
  };
});
