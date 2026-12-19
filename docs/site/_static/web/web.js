// SPDX-License-Identifier: Apache-2.0
// Design prototype of the Lumnal web interface (SYS-014, SYS-015, SYS-016). One screen per URL hash.
(function () {
  "use strict";

  var SCREENS = ["flow", "login", "status", "sources", "jenkins", "push", "teams", "appearance", "settings"];

  // The flow canvas: one frame per screen, and the transitions between them. Positions are in px on a 1000 x 620 canvas.
  var FRAMES = [
    { id: "login", title: "Sign in", note: "Web password (SYS-016)", x: 30, y: 260, start: true },
    { id: "status", title: "Status", note: "State and last valid update (SYS-015)", x: 300, y: 260 },
    { id: "sources", title: "Sources", note: "Where the state comes from", x: 580, y: 140 },
    { id: "jenkins", title: "Jenkins job", note: "Address, job, token, poll interval (SYS-007)", x: 800, y: 20 },
    { id: "push", title: "Push from a server", note: "Access token (SYS-004)", x: 800, y: 160 },
    { id: "teams", title: "Microsoft Teams", note: "Not available yet (SYS-055, Draft)", x: 800, y: 300, todo: true },
    { id: "appearance", title: "Appearance", note: "Colour and pattern of each state (SYS-002)", x: 580, y: 400 },
    { id: "settings", title: "Settings", note: "Device name, brightness, Advanced (SYS-015)", x: 300, y: 60 }
  ];
  var EDGES = [
    ["login", "status"], ["status", "sources"], ["status", "appearance"], ["status", "settings"],
    ["sources", "jenkins"], ["sources", "push"], ["sources", "teams"],
    ["jenkins", "sources"], ["push", "sources"], ["appearance", "status"], ["settings", "status"]
  ];

  function frameCentre(id) {
    var f = FRAMES.filter(function (item) { return item.id === id; })[0];
    return { x: f.x + 100, y: f.y + 48 };
  }

  function buildFlow() {
    var canvas = document.getElementById("flow-canvas");
    if (!canvas) { return; }
    var NS = "http://www.w3.org/2000/svg";
    var svg = document.createElementNS(NS, "svg");
    svg.setAttribute("class", "edges");
    svg.setAttribute("viewBox", "0 0 1000 620");
    svg.setAttribute("aria-hidden", "true");
    EDGES.forEach(function (edge) {
      var a = frameCentre(edge[0]);
      var b = frameCentre(edge[1]);
      var line = document.createElementNS(NS, "line");
      line.setAttribute("x1", a.x); line.setAttribute("y1", a.y);
      line.setAttribute("x2", b.x); line.setAttribute("y2", b.y);
      svg.appendChild(line);
    });
    canvas.appendChild(svg);
    FRAMES.forEach(function (f) {
      var link = document.createElement("a");
      link.className = "frame" + (f.todo ? " todo" : "") + (f.start ? " start" : "");
      link.href = "#" + f.id;
      link.style.left = f.x + "px";
      link.style.top = f.y + "px";
      link.innerHTML = '<span class="frame-id">' + f.id + '</span><span class="frame-title"></span><span class="frame-note"></span>';
      link.querySelector(".frame-title").textContent = f.title;
      link.querySelector(".frame-note").textContent = f.note;
      canvas.appendChild(link);
    });
    var legend = document.createElement("span");
    legend.className = "legend";
    legend.textContent = "Click a frame to open it. Dashed frame: not available yet.";
    canvas.appendChild(legend);
    fitCanvas();
    window.addEventListener("resize", fitCanvas);
  }

  // Scale the flow canvas to the width of its window, so a narrow docs column still shows every frame.
  function fitCanvas() {
    var canvas = document.getElementById("flow-canvas");
    if (!canvas || !canvas.parentElement) { return; }
    var width = canvas.parentElement.clientWidth;
    if (width <= 0) { return; } // hidden screen: fit when it is shown
    canvas.style.zoom = Math.min(1, (width - 2) / 1000);
  }

  // The ring colours come from the Appearance table, so a change there shows on the Status ring.
  function rowOf(state) {
    return document.querySelector('tr[data-state-row="' + state + '"]');
  }

  function applyLook(state) {
    var root = document.documentElement;
    var ring = document.getElementById("status-ring");
    var row = rowOf(state);
    if (state === "lost") {
      ring.style.setProperty("--c", "var(--look-lost)");
      ring.setAttribute("data-look", "lost");
      ring.className = "ring lost";
      document.getElementById("state-name").textContent = "connection error";
      document.getElementById("status-error").hidden = false;
      return;
    }
    document.getElementById("status-error").hidden = true;
    var colour = row.querySelector('input[type="color"]').value;
    var pattern = row.querySelector("select").value;
    setStateColour(state);
    ring.style.setProperty("--c", "var(--look-" + state + ")");
    ring.setAttribute("data-look", state);
    ring.className = "ring " + pattern;
    ring.style.opacity = state === "unknown" ? "0.2" : "1"; // unknown: white at 20 % (SYS-061)
    document.getElementById("state-name").textContent = state;
  }

  function setStateColour(state) {
    var row = rowOf(state);
    var colour = row.querySelector('input[type="color"]').value;
    document.documentElement.style.setProperty("--look-" + state, colour);
  }

  function show(name) {
    if (SCREENS.indexOf(name) === -1) { name = "login"; }
    SCREENS.forEach(function (s) {
      var el = document.getElementById(s);
      if (el) { el.classList.toggle("active", s === name); }
    });
    document.body.setAttribute("data-screen", name);
    var page = document.getElementById("page");
    if (page) { page.classList.toggle("wide", name === "flow"); }
    if (name === "flow") { fitCanvas(); }
    window.scrollTo(0, 0);
  }

  document.addEventListener("click", function (event) {
    var target = event.target.closest("[data-go]");
    if (!target) { return; }
    event.preventDefault();
    var go = target.getAttribute("data-go");
    if (go === "sources" && target.id === "jenkins-save") {
      if (!validatePoll()) { return; }
    }
    if (window.location.hash === "#" + go) { show(go); } else { window.location.hash = go; }
  });

  window.addEventListener("hashchange", function () {
    show(window.location.hash.slice(1));
  });

  // Reveal and hide buttons.
  document.querySelectorAll(".reveal").forEach(function (button) {
    if (button.id === "token-show" || button.id === "token-copy") { return; }
    button.addEventListener("click", function () {
      var input = button.parentElement.querySelector("input");
      var shown = input.type === "text";
      input.type = shown ? "password" : "text";
      button.textContent = shown ? "Show" : "Hide";
    });
  });

  // Jenkins: warn about plain http (SYS-007) and check the poll interval (SYS-006).
  var address = document.getElementById("jenkins-address");
  if (address) {
    address.addEventListener("input", function () {
      document.getElementById("http-warning").hidden = address.value.indexOf("http://") !== 0;
    });
  }
  function validatePoll() {
    var value = Number(document.getElementById("poll").value);
    var ok = Number.isInteger(value) && value >= 5 && value <= 300;
    document.getElementById("poll-error").hidden = ok;
    return ok;
  }

  // Push: the access token. The prototype shows a demo value only, never a real token.
  var DEMO_TOKEN = "DEMO-TOKEN-0000-NOT-REAL";
  var tokenShown = false;
  var tokenValue = document.getElementById("token-value");
  var tokenShow = document.getElementById("token-show");
  if (tokenShow) {
    tokenShow.addEventListener("click", function () {
      tokenShown = !tokenShown;
      tokenValue.textContent = tokenShown ? DEMO_TOKEN : "\u2022".repeat(12);
      tokenShow.textContent = tokenShown ? "Hide" : "Show";
    });
    document.getElementById("token-copy").addEventListener("click", function (event) {
      event.target.textContent = "Copied (demo)";
    });
    document.getElementById("token-new").addEventListener("click", function () {
      tokenShown = true;
      tokenValue.textContent = DEMO_TOKEN;
      tokenShow.textContent = "Hide";
    });
  }

  // Appearance: each row holds its default; a change updates the ring at once.
  document.querySelectorAll("tr[data-state-row]").forEach(function (row) {
    var state = row.getAttribute("data-state-row");
    row.querySelector('input[type="color"]').addEventListener("input", function () {
      setStateColour(state);
      refreshRing();
    });
    row.querySelector("select").addEventListener("change", refreshRing);
  });
  function refreshRing() {
    var current = document.getElementById("preview-state").value;
    if (current === "lost") { return; }
    applyLook(current);
  }
  var reset = document.getElementById("reset-defaults");
  if (reset) {
    reset.addEventListener("click", function () {
      document.querySelectorAll("tr[data-state-row]").forEach(function (row) {
        row.querySelector('input[type="color"]').value = row.getAttribute("data-colour");
        var pattern = row.getAttribute("data-pattern");
        Array.prototype.forEach.call(row.querySelector("select").options, function (option) {
          option.selected = option.value === pattern;
        });
      });
      refreshRing();
    });
  }

  // Status: the preview list shows each state with its appearance (prototype only).
  var preview = document.getElementById("preview-state");
  if (preview) {
    preview.addEventListener("change", function () { applyLook(preview.value); });
  }

  var brightness = document.querySelector('input[type="range"]');
  if (brightness) {
    brightness.addEventListener("input", function () {
      document.getElementById("brightness-value").textContent = brightness.value + " %";
    });
  }

  buildFlow();
  refreshRing();
  show(window.location.hash.slice(1) || "login");
})();
