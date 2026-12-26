// SPDX-License-Identifier: Apache-2.0
// The parts dashboard (scripts/docs_bom.py writes the page and its data). No data is typed here.
(() => {
  const root = document.getElementById("bom");
  if (!root) return;
  const data = JSON.parse(document.getElementById("bom-data").textContent);
  const lines = new Map(data.lines.map((l) => [l.id, l]));
  const cards = [...root.querySelectorAll(".bom-card")];
  const marks = [...root.querySelectorAll(".bom-mark")];
  const detail = root.querySelector("[data-detail]");
  const state = { boards: 5, view: "supply", block: "", find: "", line: "", ref: "" };

  // ---- small helpers: every text goes in as text, never as HTML
  const el = (tag, attributes = {}, ...children) => {
    const node = document.createElement(tag);
    for (const [k, v] of Object.entries(attributes)) {
      if (v === false || v === undefined) continue;
      if (k === "onclick") node.addEventListener("click", v);
      else node.setAttribute(k, v);
    }
    node.append(...children.filter((c) => c !== null && c !== undefined && c !== false && c !== ""));
    return node;
  };
  const link = (href, text) => el("a", { href, class: "reference" }, text);
  const slug = (text) => text.toLowerCase().replace(/[^a-z0-9]+/g, "-");
  const count = (n) => Number(n).toLocaleString("en-US");
  const money = (v) => (v >= 1 ? `$${v.toFixed(2)}` : v >= 0.01 ? `$${v.toFixed(3)}` : `$${v.toFixed(4)}`);
  const price = (ladder, n) => ladder.reduce((p, [start, v]) => (n >= start ? v : p), ladder[0][1]);
  const perBoard = (l) => l.refs.length * price(l.shops.jlc.ladder, l.refs.length * state.boards);
  const stock = (shops) => Math.max(0, ...Object.values(shops).filter(Boolean).map((s) => s.stock));

  // ---- the same rules as estimate() and supply() of docs_bom.py
  const estimate = () => {
    const q = state.boards, f = data.fees;
    const joints = (hand) => q * data.lines.reduce((s, l) => s + (l.hand === hand ? l.joints : 0), 0);
    const parts = data.lines.reduce((s, l) => s + perBoard(l) * q, 0);
    const feeders = data.lines.filter((l) => l.shops.jlc.class !== "basic").length * f.per_extended_part;
    const fixed = f.per_order.setup + f.per_order.stencil + f.per_order.placement_confirmation;
    const work = joints(false) * f.per_joint.machine + joints(true) * f.per_joint.hand
      + (joints(true) ? f.per_order.hand_solder_labour : 0);
    return { parts, feeders, fixed, work, total: parts + feeders + fixed + work };
  };
  const supply = (l) => {
    const need = l.refs.length * state.boards * data.thin;
    if (l.shops.jlc.stock < need) return "low";
    return l.candidates.some((c) => c.status === "lead" && stock(c.shops) >= need) ? "ok" : "single";
  };

  const chip = (level) => {
    const [sign, words] = data.levels[level];
    return el("span", { class: "bom-chip", "data-level": level }, el("b", { "aria-hidden": "true" }, sign), ` ${words}`);
  };

  // ---- the panel beside the board
  const bars = (rows, unit) => {
    const top = Math.max(...rows.map((r) => r.value));
    return el("div", { class: "bom-bars" }, ...rows.map((r) => {
      const row = el(r.id ? "button" : "div", {
        class: "bom-bar", type: r.id && "button", onclick: r.id && (() => select(r.id)),
      }, el("span", { class: "bom-bar-name" }, r.name), el("span", { class: "bom-bar-value" }, unit(r.value)));
      const track = el("span", { class: "bom-bar-track", "aria-hidden": "true" });
      const fill = el("i", { "data-kind": r.kind });
      fill.style.width = `${Math.max(1, (100 * r.value) / top)}%`;
      track.append(fill);
      row.append(track);
      return row;
    }));
  };

  const overview = () => {
    const e = estimate(), q = state.boards;
    const sorted = [...data.lines].sort((a, b) => perBoard(b) - perBoard(a));
    const first = sorted.slice(0, 6);
    const rest = sorted.slice(6);
    const rows = [
      ...first.map((l) => ({ id: l.id, name: `${l.value} (${l.refText})`, value: perBoard(l), kind: "part" })),
      { name: `${rest.length} other parts`, value: rest.reduce((s, l) => s + perBoard(l), 0), kind: "part" },
      { name: "Feeder fees for extended parts", value: e.feeders / q, kind: "fee" },
      { name: "Setup, stencil, placement check", value: e.fixed / q, kind: "fee" },
      { name: "Soldering", value: e.work / q, kind: "fee" },
    ].sort((a, b) => b.value - a.value);
    return [
      el("h3", {}, "Where the money goes"),
      el("p", { class: "bom-note" }, `One board of an order of ${q}, in USD. Select a bar to open the part.`),
      el("p", { class: "bom-key" }, el("i", { "data-kind": "part" }), "Parts ", el("i", { "data-kind": "fee" }), "Shop fees"),
      bars(rows, money),
    ];
  };

  const shopRow = (name, address, shop, need) => el("tr", {},
    el("th", { scope: "row" }, link(address, name)),
    el("td", {}, shop ? count(shop.stock) : "not read"),
    el("td", {}, shop && shop.ladder.length ? money(price(shop.ladder, need)) : "-"));

  const candidate = (l, c) => {
    const need = l.refs.length * state.boards;
    const now = price(l.shops.jlc.ladder, need);
    const shop = c.shops.jlc?.ladder.length ? c.shops.jlc : c.shops.lcsc;
    const cost = shop?.ladder.length ? price(shop.ladder, need) : null;
    const change = cost === null || !now ? "" : cost >= now * 1.005 ? `${money(cost - now)} more` : cost <= now * 0.995 ? `${money(now - cost)} less` : "same price";
    return el("li", { "data-status": c.status },
      el("div", { class: "bom-cand-top" }, el("strong", {}, c.mpn), el("span", {}, c.maker)),
      el("div", { class: "bom-cand-facts" },
        el("span", {}, c.status === "lead" ? data.relations[c.relation] : "Not suitable"),
        el("span", {}, `${count(stock(c.shops))} in stock`),
        cost !== null && el("span", {}, `${money(cost)} each, ${change}`),
        c.shops.jlc?.class === "basic" && el("span", {}, "no feeder fee")),
      el("p", {}, c.status === "lead" ? `Before use: ${c.check}` : c.check),
      el("p", { class: "bom-links" }, link(data.sources.jlc.replace("<order number>", c.lcsc), `JLCPCB ${c.lcsc}`),
        c.evidence && link(`evidence-register.html#${slug(c.evidence)}`, "Datasheet facts")));
  };

  const part = (l) => {
    const need = l.refs.length * state.boards;
    const jlc = l.shops.jlc, lcsc = l.shops.lcsc;
    const enough = Math.floor(jlc.stock / l.refs.length);
    const life = l.lifecycle.state === "unknown" ? "not checked at the maker" : `${l.lifecycle.state}, ${l.lifecycle.checked_on}`;
    const extended = jlc.class !== "basic";
    return [
      el("button", { type: "button", class: "bom-back", onclick: () => select("") }, "← Cost overview"),
      el("h3", {}, `${l.value}`),
      el("p", { class: "bom-note" }, `${l.maker} `, el("strong", {}, l.mpn)),
      chip(supply(l)),
      el("div", { class: "bom-facts" },
        el("div", {}, el("strong", {}, `${l.refs.length}×`), el("span", {}, l.refText)),
        el("div", {}, el("strong", {}, money(perBoard(l))), el("span", {}, "for each board")),
        el("div", {}, el("strong", {}, count(enough)), el("span", {}, "boards from the JLCPCB stock"))),
      el("h4", {}, "What it does"),
      ...l.texts.map(([refs, text]) => el("p", {}, l.texts.length > 1 ? el("strong", {}, `${refs}. `) : "", text)),
      el("p", { class: "bom-links" }, ...l.blocks.map((b) => link(`../explanation/${b}.html`, data.blocks[b]))),
      el("h4", {}, "Buy it"),
      el("table", { class: "bom-shops" },
        el("thead", {}, el("tr", {}, el("th", { scope: "col" }, "Shop"), el("th", { scope: "col" }, "Stock"), el("th", { scope: "col" }, `Each, for ${count(need)}`))),
        el("tbody", {}, shopRow("JLCPCB", data.sources.jlc.replace("<order number>", l.order), jlc, need),
          shopRow("LCSC", data.sources.lcsc.replace("<order number>", l.order), lcsc, need))),
      el("p", { class: "bom-note" }, `Order number ${l.order}. ${extended ? "Extended part: the shop asks a feeder fee." : "Basic part: no feeder fee."}`
        + ` Lifecycle: ${life}. RoHS mark at LCSC: ${lcsc?.rohs ?? "not shown"}.`),
      l.evidence || Object.keys(l.records).length ? el("h4", {}, "Where the project names it") : null,
      l.evidence && el("p", {}, link(`evidence-register.html#${slug(l.evidence)}`, `${l.facts[0]} datasheet facts`),
        l.facts[1] ? `, ${l.facts[1]} not verified` : ""),
      ...Object.entries(l.records).map(([kind, rows]) => el("details", { class: "bom-records" },
        el("summary", {}, `${data.kinds[kind]} (${rows.length})`),
        el("ul", {}, ...rows.map(([id, title, url]) => el("li", {}, link(url, id), ` ${title}`))))),
      el("h4", {}, "What can replace it"),
      l.candidates.length
        ? el("ul", { class: "bom-cands" }, ...[...l.candidates].sort((a, b) => (a.status > b.status) - (a.status < b.status)).map((c) => candidate(l, c)))
        : el("p", {}, l.reason),
      l.candidates.length ? el("p", { class: "bom-note" }, "A candidate is not an approved part. Each change needs the check above and a decision.") : null,
    ];
  };

  // ---- drawing
  const costSteps = [0.01, 0.1, 0.5, 1.5]; // USD for each board: five steps of one colour
  const costStep = (l) => costSteps.filter((s) => perBoard(l) >= s).length;
  const visible = (l) => (!state.block || l.blocks.includes(state.block))
    && (!state.find || cards.find((c) => c.dataset.line === l.id).dataset.search.includes(state.find));

  const legend = () => {
    const node = root.querySelector("[data-legend]");
    const swatch = (attributes, text) => el("span", {}, el("i", attributes), text);
    node.replaceChildren(...(state.view === "supply"
      ? ["ok", "single", "low"].map((k) => swatch({ "data-level": k }, `${data.levels[k][0]} ${data.levels[k][1]}`))
      : ["under $0.01", "$0.01", "$0.10", "$0.50", "$1.50 and up"].map((t, i) => swatch({ "data-step": i }, t))));
    if (state.view === "cost") node.prepend("For each board: ");
  };

  const draw = () => {
    root.dataset.view = state.view;
    let shown = 0;
    for (const card of cards) {
      const l = lines.get(card.dataset.line), level = supply(l);
      card.hidden = !visible(l);
      shown += !card.hidden;
      card.dataset.level = level;
      card.setAttribute("aria-pressed", String(l.id === state.line));
      card.querySelector("[data-cost]").textContent = `${money(perBoard(l))} per board`;
      const c = card.querySelector("[data-chip]");
      const fresh = chip(level);
      fresh.setAttribute("data-chip", "");
      fresh.hidden = level === "ok"; // a badge only for an exception
      c.replaceWith(fresh);
    }
    for (const mark of marks) {
      const l = lines.get(mark.dataset.line);
      mark.dataset.level = supply(l);
      mark.dataset.step = costStep(l);
      mark.classList.toggle("off", !visible(l) || (state.line !== "" && l.id !== state.line));
      mark.classList.toggle("on", l.id === state.line);
      mark.classList.toggle("one", mark.dataset.ref === state.ref);
    }
    root.querySelector("[data-found]").textContent = shown === cards.length ? `All ${shown} parts` : `${shown} of ${cards.length} parts`;
    root.querySelector('[data-kpi="board"]').textContent = `$${(estimate().total / state.boards).toFixed(2)}`;
    root.querySelector('[data-kpi="qty"]').textContent = state.boards;
    root.querySelector('[data-kpi="risk"]').textContent = data.lines.filter((l) => supply(l) !== "ok").length;
    for (const key of ["boards", "view", "block"]) {
      for (const b of root.querySelectorAll(`button[data-${key}]`)) b.setAttribute("aria-pressed", String(b.dataset[key] === String(state[key])));
    }
    legend();
    detail.replaceChildren(...(state.line ? part(lines.get(state.line)) : overview()).filter(Boolean));
    detail.scrollTop = 0;
  };

  const select = (id, ref = "", move = true) => {
    const old = state.line;
    state.line = id; state.ref = ref;
    draw();
    // the address names the part, so a reader can share it and the back button works
    const address = id ? `#part-${id}` : location.pathname + location.search;
    if (id !== old) history.pushState(null, "", address);
    if (move) {
      detail.focus({ preventScroll: true });
      const box = detail.getBoundingClientRect();
      if (box.top < 0 || box.top > window.innerHeight * 0.6) detail.scrollIntoView({ block: "start" });
    }
  };
  const fromAddress = () => {
    const id = decodeURIComponent(location.hash).replace(/^#part-/, "");
    // #part-U7 works too: the reference names its line
    const l = lines.get(id) ?? data.lines.find((x) => x.refs.includes(id));
    state.line = l?.id ?? ""; state.ref = l && l.id !== id ? id : "";
    draw();
    if (l) detail.scrollIntoView({ block: "center" });
  };

  for (const card of cards) {
    card.addEventListener("click", () => select(card.dataset.line === state.line ? "" : card.dataset.line));
    const lit = (on) => () => marks.forEach((m) => m.dataset.line === card.dataset.line && m.classList.toggle("lit", on));
    for (const [ev, on] of [["pointerenter", true], ["focus", true], ["pointerleave", false], ["blur", false]]) card.addEventListener(ev, lit(on));
  }
  for (const mark of marks) mark.addEventListener("click", () => select(mark.dataset.line, mark.dataset.ref));
  for (const b of root.querySelectorAll("button[data-boards]")) b.addEventListener("click", () => { state.boards = Number(b.dataset.boards); draw(); });
  for (const b of root.querySelectorAll("button[data-view]")) b.addEventListener("click", () => { state.view = b.dataset.view; draw(); });
  for (const b of root.querySelectorAll("button[data-block]")) b.addEventListener("click", () => { state.block = state.block === b.dataset.block ? "" : b.dataset.block; draw(); });
  root.querySelector("[data-find]").addEventListener("input", (e) => { state.find = e.target.value.trim().toLowerCase(); draw(); });
  window.addEventListener("popstate", fromAddress);
  window.addEventListener("hashchange", fromAddress);
  root.classList.add("ready");
  fromAddress();
})();
