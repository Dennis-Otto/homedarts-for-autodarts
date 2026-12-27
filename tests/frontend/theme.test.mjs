// A dashboard with a theme of its own: every card follows it, down to what the browser draws.
import assert from "node:assert/strict";
import { mock, test } from "node:test";

import { loadCards, makeHass, mount, READY, window } from "./dom.mjs";
import { frame } from "./skins-browser.mjs";
import { brightness, onDark } from "../../custom_components/homedarts/frontend/page.js";

await loadCards();

// What the browser says of a card in a view with this theme, and of an element with this color.
function wearing(theme) {
  const read = mock.method(window, "getComputedStyle", (element) => ({
    // happy-dom knows no color() and no lab(), which a browser reads as they are.
    color: read.color ?? element.style.color,
    getPropertyValue: (name) => read.theme[name] ?? "",
  }));
  return Object.assign(read, { theme });
}
const MIDNIGHT = { "--primary-text-color": " rgb(238, 241, 255)", "--card-background-color": "rgb(18, 24, 48)" };
const DAY = { "--primary-text-color": "rgb(33, 33, 33)", "--card-background-color": "rgb(255, 255, 255)" };

test("an open list, a date and a scroll bar of every card are light or dark as its texts are", () => {
  const read = wearing(MIDNIGHT);
  const themes = { darkMode: false };
  const hass = { ...makeHass({ states: READY }), themes };
  const cards = ["", "-scoreboard", "-training", "-players", "-status", "-doubles", "-leaderboard"].map((name) =>
    mount(`homedarts${name}-card`, hass)
  );
  const schemes = () => [...new Set(cards.map((card) => card.style.colorScheme))];
  // The theme comes onto the dashboard after the cards have heard of it.
  assert.deepEqual(schemes(), [""]);
  frame();
  assert.deepEqual(schemes(), ["dark"]);
  // A state changes no theme, so nothing is read again.
  const asked = read.mock.callCount();
  for (const card of cards) card.hass = { ...hass };
  frame();
  assert.deepEqual([schemes(), read.mock.callCount()], [["dark"], asked]);
  read.theme = DAY;
  for (const card of cards) card.hass = { ...hass, themes: { ...themes } };
  frame();
  assert.deepEqual(schemes(), ["light"]);
  // Outside of Home Assistant there is no theme, and the page says it.
  read.theme = {};
  for (const card of cards) card.hass = { ...hass, themes: { ...themes } };
  frame();
  assert.deepEqual(schemes(), [""]);
  read.mock.restore();
});

test("a card that comes back to the page reads the theme again", () => {
  const read = wearing(DAY);
  const card = mount("homedarts-training-card", makeHass({ states: READY }));
  frame();
  assert.equal(card.style.colorScheme, "light");
  const { parentNode } = card;
  card.remove();
  read.theme = MIDNIGHT;
  card.hass = { ...card._hass, themes: {} };
  frame();
  assert.equal(card.style.colorScheme, "light");
  parentNode.append(card);
  frame();
  assert.equal(card.style.colorScheme, "dark");
  read.mock.restore();
});

test("dark is a text that is brighter than its ground, not a bright text", () => {
  const card = mount("homedarts-status-card", makeHass({ states: READY }));
  const read = wearing({});
  const dark = (words, ground, more = {}) => {
    read.theme = { "--primary-text-color": words, "--card-background-color": ground, ...more };
    return onDark(card);
  };
  assert.equal(dark("rgb(255, 48, 48)", "rgb(0, 0, 0)"), true);
  assert.equal(dark("rgb(255, 48, 48)", "rgb(255, 255, 255)"), false);
  assert.equal(dark("rgb(120, 120, 120)", ""), false);
  assert.equal(dark("rgb(200, 200, 200)", ""), true);
  // Cards of glass and with a gradient: what lies behind them says it.
  const night = { "--primary-background-color": "rgb(0, 0, 0)" };
  assert.equal(dark("rgb(255, 255, 255)", "rgba(255, 255, 255, 0.1)", night), true);
  assert.equal(dark("rgb(255, 255, 255)", "linear-gradient(white, black)", night), true);
  assert.equal(dark("rgb(255, 255, 255)", "rgb(255, 255, 255)", { "--ha-card-background": "rgb(9, 9, 9)" }), true);
  read.mock.restore();
});

test("the brightness of a color, however the browser writes it", () => {
  const card = mount("homedarts-status-card", makeHass({ states: READY }));
  const read = wearing({});
  const of = (value) => {
    read.color = value;
    const found = brightness(card, value);
    return found === null ? null : Math.round(found * 100) / 100;
  };
  const colors = ["rgb(255, 255, 255)", "rgb(0 0 0 / 0.9)", "color(srgb 1 1 1)", "color(display-p3 1 1e-05 0)", "oklch(0.6 0.1 100)", "lab(90 -1 1)"];
  assert.deepEqual(colors.map(of), [1, 0, 1, 0.3, 0.5, 0.75]);
  assert.deepEqual(["nonsense", "canvastext", "rgba(0, 0, 0, 0)", "color(srgb 1 1 1 / 0.2)"].map(of), [null, null, null, null]);
  read.mock.restore();
});
