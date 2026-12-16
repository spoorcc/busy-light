// SPDX-License-Identifier: Apache-2.0
// The circuit simulations take the light or dark mode of the page (plan 28, docs/design.md).
"use strict";

document.addEventListener("DOMContentLoaded", () => {
  const system = window.matchMedia("(prefers-color-scheme: dark)");
  const dark = () => {
    const chosen = document.body.dataset.theme; // set by the theme: auto, light or dark
    return chosen === "dark" || (chosen !== "light" && system.matches);
  };
  // The simulator has no dark side panel of its own. It is on the same origin, so the page gives it one.
  const panel = (frame) => {
    const inside = frame.contentDocument;
    if (!inside?.head || !frame.getAttribute("src")?.endsWith("whiteBackground=false")) {
      return;
    }
    const style = inside.createElement("style");
    style.textContent =
      "body { background: #25292F; } .verticalPanel { background: #25292F !important; color: #F4F3EE; }" +
      " .verticalPanel canvas { filter: invert(0.88) hue-rotate(180deg); }"; // the slider tracks
    inside.head.append(style);
  };
  const show = () => {
    for (const frame of document.querySelectorAll("iframe.circuit")) {
      const address = frame.dataset.src + "&whiteBackground=" + !dark();
      if (frame.getAttribute("src") !== address) {
        frame.setAttribute("src", address); // a change of mode starts the circuit again
        frame.parentElement.querySelector("a.circuit-page").href = address;
      }
    }
  };
  for (const frame of document.querySelectorAll("iframe.circuit")) {
    frame.addEventListener("load", () => panel(frame));
  }
  new MutationObserver(show).observe(document.body, { attributeFilter: ["data-theme"] });
  system.addEventListener("change", show);
  show();
});
