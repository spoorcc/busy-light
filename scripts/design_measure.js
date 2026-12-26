// SPDX-License-Identifier: Apache-2.0
// The measures of design_shots.py, run inside the page. Returns a list of texts.
// Pictures (svg) have their own units, so text in them is not measured.
(finger) => {
  const out = [], canvas = document.createElement('canvas').getContext('2d', {willReadFrequently: true});
  canvas.canvas.width = canvas.canvas.height = 1;
  const rgb = (list) => { // paints the colours over each other
    canvas.fillStyle = '#fff'; canvas.fillRect(0, 0, 1, 1);
    for (const c of list) { canvas.fillStyle = c; canvas.fillRect(0, 0, 1, 1); }
    return [...canvas.getImageData(0, 0, 1, 1).data].slice(0, 3);
  };
  const light = (c) => c.map((v) => (v /= 255) <= 0.04045 ? v / 12.92 : ((v + 0.055) / 1.055) ** 2.4)
    .reduce((s, v, i) => s + v * [0.2126, 0.7152, 0.0722][i], 0);
  const name = (e) => e.tagName.toLowerCase() + (e.id ? '#' + e.id : '')
    + (typeof e.className === 'string' && e.className.trim() ? '.' + e.className.trim().split(/\s+/)[0] : '')
    + ' "' + (e.textContent || e.getAttribute('aria-label') || '').trim().replace(/\s+/g, ' ').slice(0, 24) + '"';
  const shown = (e) => e.checkVisibility({opacityProperty: true, visibilityProperty: true}) && e.getClientRects().length;
  const width = document.documentElement.clientWidth;
  if (document.documentElement.scrollWidth > width) out.push(`page scrolls sideways: ${document.documentElement.scrollWidth} > ${width}`);

  for (const box of document.querySelectorAll('article section')) {
    const b = box.getBoundingClientRect();
    for (const e of box.children) {
      if (!shown(e) || getComputedStyle(e).position === 'absolute') continue;
      // a heading hangs over its column by its padding, so its text is on the line: measure the text box
      const r = e.getBoundingClientRect(), s = getComputedStyle(e), inner = /^H\d$/.test(e.tagName);
      const left = r.left + (inner ? parseFloat(s.paddingLeft) : 0) - b.left;
      const right = r.right - (inner ? parseFloat(s.paddingRight) : 0) - b.right;
      if (left < -1 || right > 1) out.push(`outside its column: ${name(e)} ${Math.round(left)}/${Math.round(right)} px`);
    }
  }
  const root = document.querySelector('article') || document.querySelector('main') || document.body;
  for (const e of root.querySelectorAll('*')) {
    if (e.closest('svg') || !shown(e)) continue;
    const css = getComputedStyle(e), r = e.getBoundingClientRect();
    if (r.width < 2 || r.height < 2) continue;
    if (e.matches('button, select, summary, input:not([type=hidden]):not([type=checkbox]):not([type=radio]):not([type=range])')) {
      const least = finger ? 44 : 32;
      if (r.height < least - 0.5) out.push(`control lower than ${least} px: ${name(e)} ${Math.round(r.height)} px`);
    }
    const text = [...e.childNodes].some((n) => n.nodeType === 3 && n.textContent.trim());
    if (!text) continue;
    const size = parseFloat(css.fontSize);
    if (size < 11.9) out.push(`text smaller than 12 px: ${name(e)} ${size.toFixed(1)} px`);
    if (css.overflowX !== 'visible' && css.overflowX !== 'auto' && css.overflowX !== 'scroll' && e.scrollWidth > e.clientWidth + 1) out.push(`text is cut: ${name(e)}`);
    const layers = []; let known = true;
    for (let p = e; p; p = p.parentElement) {
      const s = getComputedStyle(p);
      if (s.backgroundImage !== 'none' || s.opacity !== '1') { known = false; break; }
      if (s.backgroundColor !== 'rgba(0, 0, 0, 0)') layers.unshift(s.backgroundColor);
    }
    if (!known || e.closest(':disabled')) continue;
    const a = light(rgb(layers)), t = light(rgb([...layers, css.color]));
    const ratio = (Math.max(a, t) + 0.05) / (Math.min(a, t) + 0.05);
    const large = size >= 24 || (size >= 18.6 && parseInt(css.fontWeight) >= 700);
    if (ratio < (large ? 3 : 4.5)) out.push(`contrast ${ratio.toFixed(1)}:1: ${name(e)}`);
  }
  return [...new Set(out)];
}
