// SPDX-License-Identifier: Apache-2.0
// Design prototype of the Lumnal web interface (SYS-014, SYS-015, SYS-016). One screen per URL hash.
// The ring uses the same LED positions as the setup prototype: two arches of 16 LEDs with a gap at the
// connector (right) and at the radio module (left), as on the board (SYS-001, ADR-0027, flow zones arc_a and arc_b).
(function () {
  "use strict";

  var SCREENS = ["flow", "login", "status", "sources", "jenkins", "push", "teams", "appearance", "settings"];

  // The setup prototype's LED geometry (setup.js): angles of D1 to D32 in degrees clockwise from the top.
  var RAMP = ["#c52525", "#e55e02", "#e57513", "#e6a01c", "#e6d09e", "#308c89", "#1e4e5a"];
  var ANGLES = [65.5, 56.8, 48.0, 39.3, 30.6, 21.8, 13.1, 4.4, 355.6, 346.9, 338.2, 329.4, 320.7, 312.0, 303.2, 294.5, 245.5, 236.8, 228.0, 219.3, 210.6, 201.8, 193.1, 184.4, 175.6, 166.9, 158.2, 149.4, 140.7, 132.0, 123.2, 114.5];
  var RING_PX = 26 * 110 / 32.75;
  var GAP_FROM = 12; // the connection-error gap: D13 to D16 (as the setup prototype's failed screen)
  var GAP_TO = 16;
  var ROTATE_MS = 53; // 1.7 s per turn over 32 LEDs (the Jenkins running icon, as in the status pictures)
  var BLINK_MS = 500; // 1 Hz (SYS-061)
  var ARC = 8;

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

  // ---------- the ring ----------

  function buildLeds(stage) {
    var ring = stage.querySelector(".ring");
    ring.innerHTML = "";
    stage._leds = [];
    for (var i = 0; i < ANGLES.length; i++) {
      var led = document.createElement("span");
      led.className = "led";
      led.style.setProperty("--a", ANGLES[i] + "deg");
      led.style.setProperty("--r", RING_PX.toFixed(1) + "px");
      led.style.setProperty("--c", "#ffffff");
      led.style.setProperty("--d", (i * 0.05) + "s");
      ring.appendChild(led);
      stage._leds.push(led);
    }
  }

  function stopRing(stage) {
    if (stage._timer) { clearInterval(stage._timer); stage._timer = null; }
    stage._leds.forEach(function (led) {
      led.classList.remove("pulse", "gap", "dim");
      led.style.opacity = "";
    });
  }

  // The setup pattern: the rainbow ring of the setup page (plan 29, O2).
  function paintSetup(stage) {
    stopRing(stage);
    stage._leds.forEach(function (led, i) {
      led.style.setProperty("--c", RAMP[Math.round(i * (RAMP.length - 1) / (ANGLES.length - 1))]);
    });
  }

  // A state: the colour and the pattern come from the Appearance table (SYS-002, SYS-061).
  function paintState(stage, colour, pattern, unknown) {
    stopRing(stage);
    stage._leds.forEach(function (led) { led.style.setProperty("--c", colour); });
    if (unknown) {
      stage._leds.forEach(function (led) { led.classList.add("dim"); }); // white at 20 % (SYS-061)
    }
    if (pattern === "pulse") {
      stage._leds.forEach(function (led) { led.classList.add("pulse"); });
    } else if (pattern === "blink") {
      var on = true;
      stage._timer = setInterval(function () {
        on = !on;
        stage._leds.forEach(function (led) { led.style.opacity = on ? "" : "0"; });
      }, BLINK_MS);
    } else if (pattern === "rotate") {
      var head = 0;
      stage._timer = setInterval(function () {
        head = (head + 1) % ANGLES.length;
        stage._leds.forEach(function (led, i) {
          var behind = (head - i + ANGLES.length) % ANGLES.length;
          led.style.opacity = behind < ARC ? String(1 - 0.8 * behind / ARC) : "0.12";
        });
      }, ROTATE_MS);
    }
  }

  // The connection error: the arches in grey with a red gap (SYS-010 differs from every state).
  function paintLost(stage) {
    stopRing(stage);
    stage._leds.forEach(function (led, i) {
      led.style.setProperty("--c", "#8a8886");
      if (i >= GAP_FROM && i < GAP_TO) { led.classList.add("gap"); }
    });
  }

  function rowOf(state) {
    return document.querySelector('tr[data-state-row="' + state + '"]');
  }

  function appearanceOf(state) {
    var row = rowOf(state);
    return {
      colour: row.querySelector('input[type="color"]').value,
      pattern: row.querySelector("select").value
    };
  }

  // ---------- the state shown on Status ----------

  var statusStage = document.querySelector('.stage[data-ring="state"]');
  var setupStage = document.querySelector('.stage[data-ring="setup"]');

  function applyState(state) {
    var error = document.getElementById("status-error");
    var name = document.getElementById("state-name");
    if (state === "lost") {
      paintLost(statusStage);
      name.textContent = "connection error";
      error.hidden = false;
      document.body.setAttribute("data-look-alert", "lost");
      return;
    }
    var look = appearanceOf(state);
    paintState(statusStage, look.colour, look.pattern, state === "unknown");
    name.textContent = state;
    error.hidden = true;
    document.body.removeAttribute("data-look-alert");
  }

  function currentPreview() {
    return document.getElementById("preview-state").value;
  }

  // ---------- screens ----------

  function show(name) {
    if (SCREENS.indexOf(name) === -1) { name = "login"; }
    SCREENS.forEach(function (s) {
      var el = document.getElementById(s);
      if (el) { el.classList.toggle("active", s === name); }
    });
    document.body.setAttribute("data-screen", name);
    document.getElementById("page").classList.toggle("wide", name === "flow");
    if (name === "flow") { fitCanvas(); }
    window.scrollTo(0, 0);
  }

  document.addEventListener("click", function (event) {
    var target = event.target.closest("[data-go]");
    if (!target) { return; }
    event.preventDefault();
    if (target.id === "jenkins-save" && !validatePoll()) { return; }
    var go = target.getAttribute("data-go");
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
  address.addEventListener("input", function () {
    document.getElementById("http-warning").hidden = address.value.indexOf("http://") !== 0;
  });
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

  // Appearance: the preview ring shows the row that is being edited, and the Status ring follows it at once.
  // Reset restores the approved defaults (SYS-061).
  var appearanceStage = document.getElementById("appearance-ring").parentElement;
  var previewState = "building";
  function previewRow(state) {
    previewState = state;
    var look = appearanceOf(state);
    paintState(appearanceStage, look.colour, look.pattern, state === "unknown");
    document.getElementById("preview-caption").textContent = "Preview: " + state + " (" + look.pattern + ")";
  }
  document.querySelectorAll("tr[data-state-row]").forEach(function (row) {
    var state = row.getAttribute("data-state-row");
    row.addEventListener("focusin", function () { previewRow(state); });
    row.querySelector('input[type="color"]').addEventListener("input", function () {
      previewRow(state);
      refreshRing();
    });
    row.querySelector("select").addEventListener("change", function () {
      previewRow(state);
      refreshRing();
    });
  });
  function refreshRing() {
    if (currentPreview() !== "lost") { applyState(currentPreview()); }
  }
  document.getElementById("reset-defaults").addEventListener("click", function () {
    previewRow(previewState);
    document.querySelectorAll("tr[data-state-row]").forEach(function (row) {
      row.querySelector('input[type="color"]').value = row.getAttribute("data-colour");
      var pattern = row.getAttribute("data-pattern");
      Array.prototype.forEach.call(row.querySelector("select").options, function (option) {
        option.selected = option.value === pattern;
      });
    });
    refreshRing();
  });

  document.getElementById("preview-state").addEventListener("change", function (event) {
    applyState(event.target.value);
  });

  document.querySelector('input[type="range"]').addEventListener("input", function (event) {
    document.getElementById("brightness-value").textContent = event.target.value + " %";
  });

  // ---------- the flow overview ----------

  function frameCentre(id) {
    var f = FRAMES.filter(function (item) { return item.id === id; })[0];
    return { x: f.x + 100, y: f.y + 48 };
  }

  function buildFlow() {
    var canvas = document.getElementById("flow-canvas");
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
    window.addEventListener("resize", fitCanvas);
  }

  // Scale the flow canvas to the width of its window, so a narrow docs column still shows every frame.
  function fitCanvas() {
    var canvas = document.getElementById("flow-canvas");
    var width = canvas.parentElement.clientWidth;
    if (width <= 0) { return; } // hidden screen: fit when it is shown
    canvas.style.zoom = Math.min(1, (width - 2) / 1000);
  }

  // ---------- boot ----------

  buildLeds(statusStage);
  buildLeds(setupStage);
  paintSetup(setupStage);
  var previewRing = document.getElementById("appearance-ring").parentElement;
  buildLeds(previewRing);
  buildFlow();
  applyState(currentPreview());
  show(window.location.hash.slice(1) || "login");
})();
