// SPDX-License-Identifier: Apache-2.0
// Design prototype of the setup web page (plan 29). Shows one screen per URL hash; clicks move between screens.
(function () {
  "use strict";

  var SCREENS = ["choose-network", "wifi-password", "web-password", "connecting", "could-not-connect", "ready"];

  // The ring: 32 LEDs in two arcs of 16, as on the board (SYS-001, ADR-0027). The angles of D1 to D32, in degrees
  // clockwise from the top, are the positions in hw/kicad/board/lumnal.kicad_pcb (scripts/tests/test_docs_led_layout.py
  // checks them). The gaps are at the connector (right) and at the radio module (left). The 4 LEDs under the centre
  // button are hidden by the logo. The ring is 26 mm in radius on a housing of 32.75 mm, which is 110 px here.
  // Colours run along the ramp of docs/design.md in the order of the LEDs. The ring pattern in each stage is an
  // illustration of the design. The device states are not defined yet (plan 29, O2).
  var RAMP = ["#c52525", "#e55e02", "#e57513", "#e6a01c", "#e6d09e", "#308c89", "#1e4e5a"];
  var ANGLES = [65.5, 56.8, 48.0, 39.3, 30.6, 21.8, 13.1, 4.4, 355.6, 346.9, 338.2, 329.4, 320.7, 312.0, 303.2, 294.5, 245.5, 236.8, 228.0, 219.3, 210.6, 201.8, 193.1, 184.4, 175.6, 166.9, 158.2, 149.4, 140.7, 132.0, 123.2, 114.5];
  var RING_PX = 26 * 110 / 32.75;

  function colourOf(i) {
    return RAMP[Math.round(i * (RAMP.length - 1) / (ANGLES.length - 1))];
  }

  // Each stage shows one state. The setup pattern (plan 29, O2) is the full ring in rainbow colours, dimming slightly
  // and brightening again at 0.3 Hz. The failed stage keeps the ring with a red gap at the top left (D13 to D16).
  function buildRing(stage) {
    var mode = stage.getAttribute("data-ring");
    var ring = stage.querySelector(".ring");
    for (var i = 0; i < ANGLES.length; i++) {
      var led = document.createElement("span");
      led.className = "led";
      led.style.setProperty("--a", ANGLES[i] + "deg");
      led.style.setProperty("--r", RING_PX.toFixed(1) + "px");
      led.style.setProperty("--c", colourOf(i));
      led.style.setProperty("--d", (i * 0.05) + "s");
      if (mode === "broken" && i >= 12 && i < 16) { led.classList.add("gap"); }
      ring.appendChild(led);
    }
  }

  document.querySelectorAll(".stage").forEach(buildRing);

  function show(name) {
    if (SCREENS.indexOf(name) === -1) { name = "choose-network"; }
    SCREENS.forEach(function (s) {
      document.getElementById(s).classList.toggle("active", s === name);
    });
    document.body.setAttribute("data-state", name);
    window.scrollTo(0, 0);
  }

  document.addEventListener("click", function (event) {
    var target = event.target.closest("[data-go]");
    if (!target) { return; }
    event.preventDefault();
    var go = target.getAttribute("data-go");
    if (window.location.hash === "#" + go) {
      show(go);
    } else {
      window.location.hash = go;
    }
  });

  document.querySelectorAll(".reveal").forEach(function (button) {
    button.addEventListener("click", function () {
      var input = button.parentElement.querySelector("input");
      var shown = input.type === "text";
      input.type = shown ? "password" : "text";
      button.textContent = shown ? "Show" : "Hide";
      button.setAttribute("aria-label", shown ? "Show password" : "Hide password");
    });
  });

  window.addEventListener("hashchange", function () {
    show(window.location.hash.slice(1));
  });

  // Walk-through only: "?demo=fail" or "?demo=ok" moves on from the connecting screen after 2.5 s.
  // The pictures are taken without a query, so they never show the demo.
  var demo = new URLSearchParams(window.location.search).get("demo");
  if (demo) {
    var goal = demo === "fail" ? "could-not-connect" : "ready";
    setInterval(function () {
      if (window.location.hash === "#connecting") { window.location.hash = goal; }
    }, 2500);
  }

  show(window.location.hash.slice(1));
})();
