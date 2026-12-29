/*
 * What the scenes of the surprises are made of, see scene.js: parts that move each by itself, and
 * a chance that is the same on every screen.
 */

// Numbers from 0 to 1, or between two others, which come in the same order for the same seed.
export function chanceOf(seed) {
  let state = (Math.round(seed) % 2147483646) + 1;
  return (from = 0, to = 1) => {
    state = (state * 48271) % 2147483647;
    return from + ((to - from) * state) / 2147483647;
  };
}

// A part of a scene, so many units wide and high, see unitOf in scene.js. `more` are further styles.
export const layer = (what, { width, height = width, name = "", more = "" }) =>
  `<div class="part ${name}" style="width:calc(var(--u) * ${width});height:calc(var(--u) * ${height});${more}">${what}</div>`;
// Its drawing, in the ink of the stickers.
export const drawing = (what, view) => `<svg viewBox="${view.join(" ")}" stroke="#1d2433" stroke-width="4" stroke-linejoin="round" stroke-linecap="round">${what}</svg>`;
// Where a part is, in units.
export const laid = (left, top) => `left:calc(var(--u) * ${left.toFixed(2)});top:calc(var(--u) * ${top.toFixed(2)});`;
// Something of the scene with its feet at x, y; `k` is how large it is.
export const put = (what, [left, top, wide, high], k, x, y, name = "") => layer(drawing(what, [left, top, wide, high]), { width: wide * k, height: high * k, name, more: laid(x + left * k, y + top * k) });
// Names and numbers of the game, which end up in a picture.
export const safe = (value) => String(value).replace(/[&<>"]/g, (letter) => `&#${letter.charCodeAt(0)};`);
