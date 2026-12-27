// A value longer than a score of three digits on the scoreboard: the word for a dart beside the
// board in the bull-off, and a start score of 1001. It stays inside the tile of its player.
import assert from "node:assert/strict";
import { test } from "node:test";

import { $, $$, READY, loadCards, makeHass, mount } from "./dom.mjs";

await loadCards();

const NAMES = ["Alex", "Sam", "Kim", "Lea", "Mia", "Ben", "Tom", "Nora"];
// How wide the words are in the heaviest type that a device has for them, Arial Black, in em.
const WORDS = { de: ["Fehlwurf", 4.43], en: ["Miss", 2.34], es: ["Fallo", 2.45], fr: ["Raté", 2.38], nl: ["Mis", 1.77] };
// The card on phones, tablets and screens from 320 px on, with the margins of a dashboard, and on
// both sides of the width at which the tiles stand in pairs.
const WIDTHS = [296, 304, 344, 366, 480, 640, 641, 744, 1000, 1256, 1896];

const scoreboard = (players, { language = "de", attributes }) => {
  const scores = NAMES.slice(0, players).map((name, index) => ({ player: index + 1, name, remaining: 501, legs: 0, sets: 0 }));
  const state = { state: "501", attributes: { game: 501, player: 1, name: "Alex", scores, ...attributes(scores) } };
  const hass = makeHass({ states: { ...READY, "sensor.practice_remaining": state }, language });
  return mount("homedarts-scoreboard-card", hass);
};
const missed = (scores) => ({
  bull_off: { player: 1, by_distance: true, throws: scores.map(({ player, name }) => ({ player, name, hit: player === 1 ? "MISS" : null, distance: null })) },
});

// The styles of the numbers without full height, as rules of the selector that ends in it.
const css = (card) => $(card, "style").textContent.replace(/\/\*[\s\S]*?\*\//g, "").replace(/\s+/g, " ");
function declared(style, selector) {
  const found = {};
  for (const [, selectors, body] of style.matchAll(/([^{}]+)\{([^{}]*)\}/g)) {
    const whole = selectors.trim();
    // Each selector of a rule: the commas in brackets belong to one of them.
    const each = whole.replace(/^:is\(([^()]*)\)$/, "$1").split(/, (?![^(]*\))/);
    if (whole !== selector && !each.includes(selector)) continue;
    for (const [, name, value] of body.matchAll(/([\w-]+): ([^;]+);/g)) found[name] = value;
  }
  return found;
}
// A length in pixels, for a card of this width on a screen of this height.
function pixels(value, vars, width, height) {
  const plain = (text) =>
    text
      .replace(/var\((--[\w-]+)(?:, [^)]*)?\)/g, (_, name) => `(${plain(String(vars[name]))})`)
      .replace(/calc\(/g, "(")
      .replace(/([\d.]+)cqi/g, (_, share) => `(${share} * ${width / 100})`)
      .replace(/([\d.]+)vh/g, (_, share) => `(${share} * ${height / 100})`)
      .replace(/(\d)px/g, "$1");
  const clamp = (least, wanted, most) => Math.max(least, Math.min(wanted, most));
  return new Function("min", "clamp", `return ${plain(value)};`)(Math.min, clamp);
}

// The size of the value and the room on its tile, as the grid of the players gives it.
function measured(card, width, height) {
  const style = css(card);
  const wide = style.replace(/@container \(max-width: 640px\) \{(?: [^{}]+\{[^{}]*\})+ \}/g, "");
  const players = $(card, ".players");
  const own = `.${/\bn\d\b/.exec(players.className)[0]}`;
  const vars = {
    "--ad-pad": declared(style, ".scoreboard")["--ad-pad"],
    ...declared(style, ".players"),
    ...(/n[5-8]/.test(own) ? declared(style, ".players:is(.n5, .n6, .n7, .n8)") : {}),
    ...declared(width > 640 ? wide : style, own),
    "--chars": players.style.getPropertyValue("--chars"),
  };
  const long = players.classList.contains("long-values");
  const rule = long ? declared(style, ".scoreboard:not(.full, .overlay) .players.long-values .big:not(.lives)") : {};
  const number = declared(style, ":is(.players, .single) .big");
  const length = (value) => pixels(value, { ...vars, ...rule }, width, height);
  const columns = width <= 640 ? 2 : ({ ".n2": 2, ".n3": 3, ".n4": 4 }[own] ?? 4);
  const gap = length("var(--gap)");
  const tile = (width - 2 * length("var(--ad-pad)") - (columns - 1) * gap) / columns;
  return { size: length(rule["font-size"] ?? number["font-size"]), number: length(vars["--size"]), tile };
}

test("the word for a dart beside the board stays inside the tile of its player", () => {
  for (const [language, [word, em]] of Object.entries(WORDS)) {
    for (let players = 2; players <= 8; players += 1) {
      const card = scoreboard(players, { language, attributes: missed });
      assert.equal($$(card, ".player .big")[0].textContent, word);
      for (const width of WIDTHS) {
        const { size, tile } = measured(card, width, width < 700 ? 780 : 720);
        const at = `${word}, ${players} players, ${width} px: ${Math.round(size * em)} px wide on ${Math.round(tile)} px`;
        assert.ok(size * em <= tile, at);
        assert.ok(size >= 18, `${at}, ${size} px high`);
      }
    }
  }
});

test("a number of three digits keeps its size, and a longer value its line", () => {
  for (let players = 2; players <= 8; players += 1) {
    const usual = scoreboard(players, { attributes: () => ({}) });
    assert.equal($(usual, ".players").classList.contains("long-values"), false);
    for (const width of WIDTHS) {
      const { size, number } = measured(usual, width, 780);
      assert.equal(size, number);
    }
  }
  const long = scoreboard(2, { attributes: (scores) => ({ scores: scores.map((one) => ({ ...one, remaining: 1001 })) }) });
  assert.equal($(long, ".players").classList.contains("long-values"), true);
  const { size, number, tile } = measured(long, 296, 780);
  assert.ok(size < number && size * 2.51 <= tile);
  assert.equal(measured(long, 1000, 780).size, measured(long, 1000, 780).number);
  // Nothing moves on the page when the word comes: its line is as high as that of a number.
  const line = declared(css(long), ".scoreboard:not(.full) .players.long-values .big:not(.lives)");
  assert.equal(line["line-height"], "var(--size)");
});
