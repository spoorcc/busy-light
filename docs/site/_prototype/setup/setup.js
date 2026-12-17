// SPDX-License-Identifier: Apache-2.0
// Design prototype of the setup web page (plan 29). Shows one screen per URL hash; clicks move between screens.
(function () {
  "use strict";

  var SCREENS = ["choose-network", "wifi-password", "web-password", "connecting", "could-not-connect", "ready"];

  // The ring: 16 LEDs on one circle (NEED-003). Colours run around the circle along the ramp of docs/design.md.
  // The ring pattern in each stage is an illustration of the design. The device states are not defined yet (plan 29, O2).
  var RAMP = ["#c52525", "#e55e02", "#e57513", "#e6a01c", "#e6d09e", "#308c89", "#1e4e5a"];
  var LEDS = 16;

  function colourOf(i) {
    return RAMP[Math.round(i * (RAMP.length - 1) / (LEDS - 1))];
  }

  // Each stage shows one state. The setup pattern (plan 29, O2) is the full ring in rainbow colours, dimming slightly
  // and brightening again at 0.3 Hz. The failed stage keeps the ring with a red gap at the top left.
  function buildRing(stage) {
    var mode = stage.getAttribute("data-ring");
    var ring = stage.querySelector(".ring");
    for (var i = 0; i < LEDS; i++) {
      var led = document.createElement("span");
      led.className = "led";
      led.style.setProperty("--a", (i * 360 / LEDS) + "deg");
      led.style.setProperty("--c", colourOf(i));
      led.style.setProperty("--d", (i * 0.1) + "s");
      if (mode === "broken" && i >= 13) { led.classList.add("gap"); }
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
