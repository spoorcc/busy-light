// SPDX-License-Identifier: Apache-2.0
// The live circuits of the site (plan 28, docs/design.md): theme colours, the control panel and live values.
"use strict";

document.addEventListener("DOMContentLoaded", () => {
  // the requirement flow lights the lineage of the cell that the reader points at
  for (const flow of document.querySelectorAll(".flow")) {
    const edges = [...flow.querySelectorAll(".e")];
    const above = new Map(); // id -> ids of its parents
    const below = new Map(); // id -> ids of its children
    for (const e of edges) {
      const { p, c } = e.dataset;
      if (!below.has(p)) below.set(p, []);
      if (!above.has(c)) above.set(c, []);
      below.get(p).push(c);
      above.get(c).push(p);
    }
    const reach = (start, graph) => {
      const seen = new Set([start]);
      const todo = [start];
      while (todo.length) for (const next of graph.get(todo.pop()) ?? []) if (!seen.has(next)) { seen.add(next); todo.push(next); }
      return seen;
    };
    const clear = () => {
      flow.classList.remove("focus");
      for (const el of flow.querySelectorAll(".on")) el.classList.remove("on");
    };
    const light = (id) => {
      clear();
      const up = reach(id, above);
      const down = reach(id, below);
      flow.classList.add("focus");
      for (const e of edges) {
        const { p, c } = e.dataset;
        if ((up.has(p) && up.has(c)) || (down.has(p) && down.has(c))) e.classList.add("on");
      }
      for (const n of flow.querySelectorAll(".n")) if (up.has(n.dataset.id) || down.has(n.dataset.id)) n.classList.add("on");
    };
    const tip = document.createElement("div");
    tip.className = "flow-tip";
    tip.hidden = true;
    flow.append(tip);
    const showTip = (n, x, y) => {
      const [title, state] = n.dataset.title.split("|");
      tip.replaceChildren();
      const id = document.createElement("b");
      id.textContent = n.dataset.id;
      const name = document.createElement("span");
      name.textContent = title;
      const note = document.createElement("small");
      note.textContent = state ?? "";
      tip.append(id, name, note);
      tip.hidden = false;
      const box = flow.getBoundingClientRect();
      const left = Math.min(Math.max(x - box.left, tip.offsetWidth / 2 + 4), box.width - tip.offsetWidth / 2 - 4);
      tip.style.left = `${left}px`;
      tip.style.top = `${y - box.top - tip.offsetHeight - 14}px`;
    };
    const at = (n) => { const r = n.getBoundingClientRect(); return [r.left + r.width / 2, r.top]; };
    for (const n of flow.querySelectorAll(".n")) {
      n.addEventListener("pointerenter", (e) => { light(n.dataset.id); showTip(n, e.clientX, n.getBoundingClientRect().top); });
      n.addEventListener("pointermove", (e) => showTip(n, e.clientX, n.getBoundingClientRect().top));
      n.addEventListener("focus", () => { light(n.dataset.id); showTip(n, ...at(n)); });
      for (const ev of ["pointerleave", "blur"]) n.addEventListener(ev, () => { clear(); tip.hidden = true; });
    }
  }

  // the board map lights the parts of the block that the reader points at
  for (const link of document.querySelectorAll(".map-link")) {
    const group = link.closest(".board-map").querySelector(`.g[data-block="${link.dataset.block}"]`);
    for (const [event, on] of [["pointerenter", true], ["focus", true], ["pointerleave", false], ["blur", false]]) {
      link.addEventListener(event, () => group?.classList.toggle("lit", on));
    }
  }

  const COLOURS = {
    light: { white: true, background: "#FFFFFF", positive: "#1F7A76", neutral: "#8B9098", current: "#E57513" },
    dark: { white: false, background: "#171A1F", positive: "#5FBDB8", neutral: "#7C828B", current: "#F2B33D" },
  };
  const system = window.matchMedia("(prefers-color-scheme: dark)");
  const mode = () => {
    const chosen = document.body.dataset.theme; // set by the theme: auto, light or dark
    return chosen === "dark" || (chosen !== "light" && system.matches) ? "dark" : "light";
  };
  const address = (source) => {
    const c = COLOURS[mode()];
    const colour = (value) => encodeURIComponent(value);
    return (
      `${source}&whiteBackground=${c.white}&background=${colour(c.background)}` +
      `&positiveColor=${colour(c.positive)}&neutralColor=${colour(c.neutral)}` +
      `&currentColor=${colour(c.current)}&selectColor=${colour("#E55E02")}&negativeColor=${colour("#C52525")}`
    );
  };

  const amps = (value) => (Math.abs(value) < 1 ? `${Math.round(Math.abs(value) * 1000)} mA` : `${Math.abs(value).toFixed(2)} A`);
  const volts = (value) => `${(Math.abs(value) < 0.005 ? 0 : value).toFixed(2)} V`;

  for (const lab of document.querySelectorAll(".lab")) {
    const frame = lab.querySelector("iframe.circuit");
    const controls = lab.querySelectorAll(".lab-panel button, .lab-panel input");
    let timer = 0;

    const simulator = () => {
      const sim = frame.contentWindow?.CircuitJS1;
      return sim && sim.getElements().length ? sim : null;
    };

    const refresh = () => {
      const sim = simulator();
      controls.forEach((control) => { control.disabled = !sim; });
      if (!sim) {
        return;
      }
      for (const group of lab.querySelectorAll("[data-switch]")) {
        const position = sim.getSwitchPosition(Number(group.dataset.switch));
        for (const button of group.querySelectorAll("button")) {
          button.setAttribute("aria-pressed", String(Number(button.dataset.position) === position));
        }
      }
      for (const value of lab.querySelectorAll("dd[data-kind]")) {
        const { kind, target } = value.dataset;
        let text;
        let state = "";
        if (kind === "amp") {
          text = amps(sim.getElements()[Number(target)].getCurrent());
        } else {
          const v = sim.getNodeVoltage(target);
          text = volts(v);
          if (kind === "logic") {
            state = v > 2.475 ? "high" : v < 0.825 ? "low" : "undefined";
            text = state.toUpperCase();
          } else if (kind === "reads") {
            const needed = sim.getNodeVoltage("THRESHOLD");
            state = v > needed ? "high" : v < 0.5 ? "low" : "undefined";
            text = { high: "a one", low: "a zero", undefined: "nothing certain" }[state];
          }
        }
        value.textContent = text;
        value.dataset.state = state;
      }
    };

    lab.addEventListener("click", (event) => {
      const button = event.target.closest("button");
      const sim = simulator();
      if (!button) {
        return;
      }
      if (button.classList.contains("lab-reset")) {
        frame.contentWindow.location.reload();
        return;
      }
      const group = button.closest("[data-switch]");
      if (group && sim) {
        const element = Number(group.dataset.switch);
        for (let turn = 0; turn < 3 && sim.getSwitchPosition(element) !== Number(button.dataset.position); turn++) {
          sim.toggleSwitch(element);
        }
        refresh();
      }
    });
    lab.addEventListener("input", (event) => {
      const slider = event.target.closest("input[data-level]");
      const sim = simulator();
      if (slider && sim) {
        sim.setMaxVoltage(Number(slider.dataset.level), Number(slider.value));
        slider.closest(".control").querySelector("output").textContent = volts(Number(slider.value));
      }
    });

    frame.addEventListener("load", () => {
      for (const slider of lab.querySelectorAll("input[data-level]")) {
        slider.value = slider.max; // the circuit starts again with its own values
        slider.closest(".control").querySelector("output").textContent = volts(Number(slider.max));
      }
      // on a narrow screen the simulator shows a button for the sidebar that this page does not use
      const style = frame.contentDocument.createElement("style");
      style.textContent = ".triggerLabel, .trigger { display: none !important; }";
      frame.contentDocument.head.append(style);
      // the wheel scrolls the page, not the circuit
      frame.contentWindow.addEventListener(
        "wheel",
        (event) => {
          event.preventDefault();
          event.stopImmediatePropagation();
          window.scrollBy(0, event.deltaY);
        },
        { capture: true, passive: false },
      );
      window.clearInterval(timer);
      timer = window.setInterval(refresh, 150);
    });
  }

  const show = () => {
    for (const lab of document.querySelectorAll(".lab")) {
      const frame = lab.querySelector("iframe.circuit");
      const wanted = address(frame.dataset.src);
      if (frame.getAttribute("src") !== wanted) {
        frame.setAttribute("src", wanted); // a change of mode starts the circuit again
        lab.querySelector("a.circuit-page").href = wanted;
      }
    }
  };
  new MutationObserver(show).observe(document.body, { attributeFilter: ["data-theme"] });
  system.addEventListener("change", show);
  show();
});

// Enlarge: a figure with the class zoomable opens a copy of its picture in a dialog. The pictures are
// vectors or large renders, so they stay sharp at the size of the window.
document.addEventListener("DOMContentLoaded", () => {
  document.querySelectorAll("figure.zoomable").forEach((figure) => {
    const picture = figure.querySelector("svg, img");
    if (!picture) return;
    const dialog = document.createElement("dialog");
    dialog.className = "zoom-dialog";
    dialog.setAttribute("aria-label", picture.getAttribute("aria-label") || "Enlarged picture");
    const close = document.createElement("button");
    close.type = "button";
    close.className = "zoom-close";
    close.textContent = "Close";
    close.addEventListener("click", () => dialog.close());
    dialog.append(close, picture.cloneNode(true));
    document.body.append(dialog);
    const open = document.createElement("button");
    open.type = "button";
    open.className = "zoom-open";
    open.textContent = "Enlarge";
    open.addEventListener("click", () => dialog.showModal());
    figure.prepend(open);
  });
});
