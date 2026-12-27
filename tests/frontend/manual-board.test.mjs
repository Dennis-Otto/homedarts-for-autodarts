// A dartboard without Autodarts on the cards: its status, the keypad on the live card and
// the scoreboard, the status card with nothing to show, and the dashboard without a board view.
import assert from "node:assert/strict";
import { test } from "node:test";

import { $, $$, DEVICE, READY, loadCards, makeHass, mount, text, update, window, withLanguage } from "./dom.mjs";

const { dashboardStrategy } = await loadCards();

const ENTRY = "01JMANUAL";
// The entities a dartboard without Autodarts has for the cards: no connection, detection,
// cameras or manual entry switch.
const MANUAL = {
  "sensor.local_status": "manual",
  "sensor.practice_remaining": {
    state: "501",
    attributes: {
      game: 501,
      player: 1,
      name: "Alex",
      scores: [
        { player: 1, name: "Alex", remaining: 501, legs: 0, sets: 0, average: null },
        { player: 2, name: "Sam", remaining: 501, legs: 0, sets: 0, average: null },
      ],
    },
  },
  "sensor.training_darts": "0",
};
const visit = (...throws) => ({
  "sensor.local_visit_score": {
    state: String(throws.reduce((sum, dart) => sum + dart.number * dart.multiplier, 0)),
    attributes: { throws },
  },
});
const dart = (number, multiplier, extra = {}) => ({ number, multiplier, segment: "x", manual: true, ...extra });
const board = (states = {}, options = {}) =>
  makeHass({ states: { ...MANUAL, ...visit(), ...states }, device: { primary_config_entry: ENTRY }, ...options });
const actions = (hass) =>
  hass.calls.filter(([domain]) => domain === "homedarts").map(([, service, data]) => [service, data]);

test("a dartboard without Autodarts asks for the darts, and says when the visit is complete", () => {
  const hass = board();
  const card = mount("homedarts-scoreboard-card", hass);
  assert.equal(text(card, ".pill"), "Enter your darts");
  // The pill keeps the width of the longest words it takes on such a board.
  assert.equal($(card, ".pill").dataset.widest, "Enter your darts");
  card.hass = update(hass, visit(dart(20, 3, { dart: 1 }), dart(20, 3, { dart: 2 })));
  assert.equal(text(card, ".pill"), "Enter your darts");
  card.hass = update(hass, visit(dart(20, 3, { dart: 1 }), dart(20, 3, { dart: 2 }), dart(20, 1, { dart: 3 })));
  assert.equal(text(card, ".pill"), "Visit complete");
  assert.match(card.style.getPropertyValue("--ad-status"), /amber/);
  // In German, too.
  const german = mount("homedarts-scoreboard-card", withLanguage(board(), "de"));
  assert.equal(text(german, ".pill"), "Darts eingeben");
  assert.equal($(german, ".pill").dataset.widest, "Aufnahme komplett");
});

test("the scoreboard of a dartboard without Autodarts has the keypad, unless its settings switch it off", () => {
  const hass = board();
  const card = mount("homedarts-scoreboard-card", hass);
  // No keypad option and no manual entry switch: the keypad is how darts come at all.
  assert.equal($(card, ".pad-area").hidden, false);
  assert.equal(text(card, ".pad .section-label"), "Enter a dart");
  $(card, '[data-pad="multiplier"][data-value="3"]').click();
  $(card, '.pad-number[data-value="T20"]').click();
  assert.deepEqual(actions(hass), [["throw_dart", { config_entry_id: ENTRY, segment: "T20" }]]);
  // Every dart is entered by hand, so only a correction and the bot's darts stand out.
  card.hass = update(hass, visit(dart(20, 3, { dart: 1 }), dart(5, 1, { dart: 2, corrected: true })));
  assert.deepEqual(
    $$(card, ".visit .dart").map((item) => item.className),
    ["dart tappable", "dart corrected tappable", "dart empty"],
  );
  // A screen at the board without touch, such as a TV, switches it off.
  const tv = mount("homedarts-scoreboard-card", hass, { keypad: false });
  assert.equal($(tv, ".pad-area").hidden, true);
  // With Autodarts, the keypad stays an option for darts the board missed.
  const detected = mount(
    "homedarts-scoreboard-card",
    makeHass({ states: { ...READY, ...visit(dart(20, 3, { dart: 1 })) } }),
    { keypad: true },
  );
  assert.equal($(detected, ".pad-area").hidden, true);
  assert.equal($(detected, ".visit .dart").className, "dart manual tappable");
});

test("the live card of a dartboard without Autodarts enters darts and has no footer", (t) => {
  t.mock.timers.enable({ apis: ["setTimeout"] });
  const hass = board();
  const card = mount("homedarts-card", hass);
  assert.equal(text(card, ".pill"), "Enter your darts");
  // There are no connections to show and no detection to control.
  assert.equal($(card, ".footer").hidden, true);
  assert.equal($(card, ".pad-area").hidden, false);
  assert.equal(text(card, ".pad .section-label"), "Enter a dart");
  $(card, '[data-value="BULL"]').click();
  assert.deepEqual(actions(hass), [["throw_dart", { config_entry_id: ENTRY, segment: "BULL" }]]);
  // A tap on a dart corrects it, and the keypad comes back after the correction.
  card.hass = update(hass, visit(dart(25, 2, { dart: 1 })));
  $(card, '[data-dart="1"]').click();
  assert.equal(text(card, ".pad .section-label"), "Correct dart 1");
  $(card, '[data-pad="cancel"]').click();
  assert.equal(text(card, ".pad .section-label"), "Enter a dart");
  // The next player needs a second tap, which times out.
  hass.calls.length = 0;
  $(card, '[data-pad="next"]').click();
  assert.equal(text(card, '[data-pad="next"]'), "Confirm?");
  t.mock.timers.tick(4000);
  assert.equal(text(card, '[data-pad="next"]'), "Next player");
  $(card, '[data-pad="next"]').click();
  $(card, '[data-pad="next"]').click();
  assert.deepEqual(actions(hass), [["next_player", { config_entry_id: ENTRY }]]);
  // The last visit can be undone while no dart of the next one is in; the key keeps its
  // place meanwhile, and says why it waits.
  assert.equal($(card, '[data-pad="undo"]').disabled, true);
  assert.equal($(card, '[data-pad="undo"]').title, "Takes back the last visit until a dart of the next one is entered; again, the visit before it");
  const undoable = {
    ...visit(),
    "sensor.practice_remaining": {
      ...MANUAL["sensor.practice_remaining"],
      attributes: { ...MANUAL["sensor.practice_remaining"].attributes, undo: true },
    },
  };
  card.hass = update(hass, undoable);
  $(card, '.pad [data-pad="undo"]').click();
  $(card, '.pad [data-pad="undo"]').click();
  assert.deepEqual(actions(hass).at(-1), ["undo_visit", { config_entry_id: ENTRY }]);
  // With the darts of the visit that came back, the key takes back the one before it.
  card.hass = update(hass, { ...undoable, ...visit(dart(20, 1, { dart: 1 })) });
  assert.equal($(card, '[data-pad="undo"]').disabled, false);
  // A dart of the next visit ends the way back.
  card.hass = update(hass, { ...MANUAL, ...visit(dart(20, 1, { dart: 1 })) });
  assert.equal($(card, '[data-pad="undo"]').disabled, true);
  // Switched off in the card's settings, and in the preview of the card editor, it stays away.
  assert.equal($(mount("homedarts-card", hass, { keypad: false }), ".pad-area").hidden, true);
  const preview = document.createElement("homedarts-card");
  preview.setConfig({ type: "custom:homedarts-card" });
  preview.preview = true;
  preview.hass = hass;
  document.body.append(preview);
  assert.equal($(preview, ".pad-area").hidden, true);
});

test("the live card of a board with Autodarts has the keypad as an option", () => {
  const hass = makeHass({ states: { ...READY, ...visit(), "switch.practice_manual_entry": "off" } });
  const card = mount("homedarts-card", hass, { keypad: true });
  assert.equal($(card, ".footer").hidden, false);
  assert.equal($(card, ".pad-area").hidden, true);
  card.hass = update(hass, { "switch.practice_manual_entry": "on" });
  assert.equal($(card, ".pad-area").hidden, false);
  // Without the option, the board's darts are corrected only.
  assert.equal($(mount("homedarts-card", card._hass), ".pad-area").hidden, true);
});

// An Autodarts board without cameras yet, as Board Manager 2.1 reports it: no camera running,
// the detection stopped. Its darts come from the keypad, as tests/test_board_manager_2_1.py
// counts them for the board's training.
test("the scoreboard of an Autodarts board without cameras enters darts with the keypad", () => {
  const states = {
    ...READY,
    ...MANUAL,
    ...visit(),
    "binary_sensor.cameras_active": "off",
    "switch.detection": "off",
    "sensor.local_status": "stopped",
    "switch.practice_manual_entry": "on",
  };
  const hass = makeHass({ states, device: { primary_config_entry: ENTRY } });
  const card = mount("homedarts-scoreboard-card", hass, { keypad: true });
  assert.equal($(card, ".pad-area").hidden, false);
  assert.equal(text(card, ".pad .section-label"), "Enter a dart");
  $(card, '[data-pad="multiplier"][data-value="3"]').click();
  $(card, '.pad-number[data-value="T20"]').click();
  assert.deepEqual(actions(hass), [["throw_dart", { config_entry_id: ENTRY, segment: "T20" }]]);
  // Without Practice manual entry, or without the option, there is no keypad.
  card.hass = update(hass, { "switch.practice_manual_entry": "off" });
  assert.equal($(card, ".pad-area").hidden, true);
  assert.equal($(mount("homedarts-scoreboard-card", hass), ".pad-area").hidden, true);
});

test("the status card of a dartboard without Autodarts says why it has nothing to show", () => {
  const card = mount("homedarts-status-card", board());
  assert.equal(text(card, ".pill"), "Enter your darts");
  assert.equal($(card, ".manual-note").hidden, false);
  assert.match(text(card, ".manual-note"), /^This dartboard has no Autodarts: its darts are entered on the keypad/);
  for (const part of [".detection", ".info", ".controls"]) assert.equal($(card, part).hidden, true, part);
  // A board with Autodarts shows all of it.
  const detected = mount("homedarts-status-card", makeHass({ states: READY }));
  assert.equal($(detected, ".manual-note").hidden, true);
  assert.equal($(detected, ".detection").hidden, false);
});

test("the dashboard of a dartboard without Autodarts has no board view", () => {
  const entity = (entity_id, translation_key) => ({ entity_id, translation_key, device_id: "dev1", platform: "homedarts" });
  const entities = [
    entity("sensor.garage_darts", "training_darts"),
    entity("sensor.garage_status", "local_status"),
  ];
  const hass = (status) => ({
    locale: { language: "en" },
    entities: Object.fromEntries(entities.map((item) => [item.entity_id, item])),
    devices: { dev1: { id: "dev1", name: "Garage" } },
    states: { "sensor.garage_status": { entity_id: "sensor.garage_status", state: status, attributes: {} } },
  });
  const paths = (status) => dashboardStrategy(hass(status)).views.map((view) => view.path);
  assert.deepEqual(paths("manual"), ["live", "scoreboard", "training", "overlay", "show"]);
  assert.deepEqual(paths("throw"), ["live", "scoreboard", "training", "board", "overlay", "show"]);
});

// -- the keypad switch --------------------------------------------------------------------

// Each screen keeps its choice of the keypad in the browser, by board.
const KEPT = `homedarts-keypad-${DEVICE}`;
const forget = (t) => t.after(() => window.localStorage.clear());

test("a dartboard with Bluetooth enters its own darts, so the keypad waits for its switch", (t) => {
  forget(t);
  const hass = board({ "binary_sensor.bluetooth_connected": "on" });
  const card = mount("homedarts-scoreboard-card", hass);
  const toggle = $(card, ".keypad-toggle");
  assert.equal($(card, ".pad-area").hidden, true);
  assert.deepEqual([toggle.hidden, toggle.getAttribute("aria-pressed")], [false, "false"]);
  // It says what it is, with the keypad's icon and its name, unlike the full-screen button
  // beside it, and is finger-sized at a touch screen.
  assert.equal(toggle.textContent, "Keypad");
  assert.equal(toggle.querySelector("ha-icon").getAttribute("icon"), "mdi:dialpad");
  assert.equal(toggle.title, "Show or hide the keypad for darts entered by hand on this screen");
  assert.match($(card, "style").textContent, /@media \(any-pointer: coarse\) \{ \.keypad-toggle \{ min-height: 40px; \} \}/);
  // Without the menu, it comes before the scoreboard's buttons, so that on a phone, where they
  // follow in a row of their own, it stays in the title's row.
  const header = $(mount("homedarts-scoreboard-card", hass, { menu: false }), "header");
  assert.deepEqual([...header.children].map((child) => child.className).slice(0, 3), ["heading", "keypad-toggle", "header-actions"]);
  assert.equal(header.classList.contains("keypad-switch"), true);
  assert.match($(card, "style").textContent, /\.scoreboard > header\.keypad-switch > \.keypad-toggle \{ margin-inline-start: auto; \}/);
  assert.match($(card, "style").textContent, /\.stage \.overlay :is\(\.header-actions, \.keypad-toggle, /);
  // A tap shows it, for a dart that bounced out, and this screen keeps it so.
  toggle.click();
  assert.equal($(card, ".pad-area").hidden, false);
  assert.equal(toggle.getAttribute("aria-pressed"), "true");
  assert.equal(window.localStorage.getItem(KEPT), "shown");
  // The live card on the same screen follows, and its own switch hides it again for both
  // at once, while a card of another board stays as it is.
  const live = mount("homedarts-card", hass);
  assert.equal($(live, ".pad-area").hidden, false);
  assert.equal($(live, "header .keypad-toggle").getAttribute("aria-pressed"), "true");
  window.dispatchEvent(new window.CustomEvent("homedarts-keypad", { detail: "another-board" }));
  assert.equal($(live, ".pad-area").hidden, false);
  $(live, ".keypad-toggle").click();
  assert.equal($(live, ".pad-area").hidden, true);
  assert.equal(window.localStorage.getItem(KEPT), "hidden");
  assert.deepEqual([$(card, ".pad-area").hidden, toggle.getAttribute("aria-pressed")], [true, "false"]);
  // A card away from the page, such as on a view not shown, follows when it returns.
  live.remove();
  toggle.click();
  assert.equal($(card, ".pad-area").hidden, false);
  assert.equal($(live, ".pad-area").hidden, true);
  document.body.append(live);
  assert.equal($(live, ".pad-area").hidden, false);
  assert.equal($(mount("homedarts-scoreboard-card", hass), ".pad-area").hidden, false);
  // A Granboard set up before 2.7 has a connection of its own; the card's settings can
  // switch the keypad on for such a board, and off altogether, its switch with it.
  window.localStorage.clear();
  const granboard = board({ "binary_sensor.granboard_connected": "on" });
  assert.equal($(mount("homedarts-scoreboard-card", granboard), ".pad-area").hidden, true);
  assert.equal($(mount("homedarts-scoreboard-card", granboard, { keypad: true }), ".pad-area").hidden, false);
  const off = mount("homedarts-scoreboard-card", hass, { keypad: false });
  assert.deepEqual([$(off, ".pad-area").hidden, $(off, ".keypad-toggle").hidden], [true, true]);
  assert.equal($(off, "header").classList.contains("keypad-switch"), false);
});

test("the switch is for a dartboard without Autodarts, and stays away where it can't show", (t) => {
  forget(t);
  // A dartboard without Autodarts shows the keypad until a tap hides it.
  const card = mount("homedarts-scoreboard-card", board());
  assert.equal($(card, ".keypad-toggle").getAttribute("aria-pressed"), "true");
  $(card, ".keypad-toggle").click();
  assert.deepEqual([$(card, ".pad-area").hidden, $(card, ".keypad-toggle").getAttribute("aria-pressed")], [true, "false"]);
  // A board with Autodarts has no switch: Practice manual entry switches its keypad, which
  // also shows after the board got Autodarts, whatever a screen chose before.
  const entered = (on) => makeHass({ states: { ...READY, ...visit(), "switch.practice_manual_entry": on } });
  for (const type of ["homedarts-scoreboard-card", "homedarts-card"]) {
    const shown = mount(type, entered("on"), { keypad: true });
    assert.deepEqual([$(shown, ".pad-area").hidden, $(shown, ".keypad-toggle").hidden], [false, true]);
    for (const [states, config] of [
      ["off", { keypad: true }],
      ["on", {}],
    ]) {
      const none = mount(type, entered(states), config);
      assert.deepEqual([$(none, ".pad-area").hidden, $(none, ".keypad-toggle").hidden], [true, true]);
    }
  }
  // In the card editor the switch neither shows nor does anything.
  window.localStorage.clear();
  for (const type of ["homedarts-scoreboard-card", "homedarts-card"]) {
    const preview = document.createElement(type);
    preview.setConfig({ type: `custom:${type}` });
    preview.preview = true;
    preview.hass = board();
    document.body.append(preview);
    assert.equal($(preview, ".keypad-toggle").hidden, true);
    $(preview, ".keypad-toggle").click();
  }
  assert.equal(window.localStorage.getItem(KEPT), null);
});

test("where the browser keeps nothing, the page keeps the choice until it is left", (t) => {
  const own = Object.getOwnPropertyDescriptor(window, "localStorage");
  Object.defineProperty(window, "localStorage", {
    configurable: true,
    get() {
      throw new Error("The operation is insecure.");
    },
  });
  t.after(() => Object.defineProperty(window, "localStorage", own));
  const hass = board({ "binary_sensor.bluetooth_connected": "on" });
  const card = mount("homedarts-scoreboard-card", hass);
  assert.equal($(card, ".pad-area").hidden, true);
  $(card, ".keypad-toggle").click();
  assert.equal($(card, ".pad-area").hidden, false);
  assert.equal($(mount("homedarts-card", hass), ".pad-area").hidden, false);
});

test("the keypad switch has a name in every language of the cards", () => {
  const names = ["en", "de", "nl", "fr", "es"].map((lang) => {
    const card = mount("homedarts-scoreboard-card", withLanguage(board(), lang));
    return [$(card, ".keypad-toggle").textContent, $(card, ".keypad-toggle").title.length > 20];
  });
  assert.deepEqual(names, [
    ["Keypad", true],
    ["Tastenfeld", true],
    ["Toetsenblok", true],
    ["Pavé", true],
    ["Teclado", true],
  ]);
});

test("the player at the board comes into sight with the turn where the scores scroll above the keypad", (t) => {
  // A party of four above the keypad of a phone: 100 px of room, a tile of 60 px for each,
  // which move up by what the scores are scrolled.
  const names = ["Alex", "Sam", "Kim", "Lea"];
  const turn = (player) => ({
    "sensor.practice_remaining": {
      state: "501",
      attributes: {
        game: 501,
        player,
        name: names[player - 1],
        scores: names.map((name, index) => ({ player: index + 1, name, remaining: 501, legs: 0, sets: 0, average: null })),
      },
    },
  });
  const original = window.HTMLElement.prototype.getBoundingClientRect;
  t.after(() => (window.HTMLElement.prototype.getBoundingClientRect = original));
  window.HTMLElement.prototype.getBoundingClientRect = function () {
    if (!this.classList.contains("player")) return { top: 0, bottom: 100 };
    const top = [...this.parentElement.children].indexOf(this) * 60 - this.closest(".main").scrollTop;
    return { top, bottom: top + 60 };
  };
  const hass = board(turn(1));
  const card = mount("homedarts-scoreboard-card", hass, { full_height: true });
  const main = $(card, ".main");
  assert.equal(main.scrollTop, 0);
  // Only as far as the tile needs, down and up again.
  card.hass = update(hass, turn(3));
  assert.equal(main.scrollTop, 80);
  // Where somebody looks for another score, nothing scrolls back with the next dart.
  main.scrollTop = 0;
  card.hass = update(hass, { ...turn(3), ...visit(dart(20, 3, { dart: 1 })) });
  assert.equal(main.scrollTop, 0);
  card.hass = update(hass, turn(4));
  assert.equal(main.scrollTop, 140);
  card.hass = update(hass, turn(1));
  assert.equal(main.scrollTop, 0);
});

test("in Golf, the row of the player at the board comes into sight with the tile, where there is room for both", (t) => {
  // Eight players in two rows of tiles of 60 px, and below them a line of 20 px for each.
  const names = ["Alex", "Sam", "Kim", "Lea", "Tom", "Mia", "Ben", "Eva"];
  const turn = (player) => ({
    "sensor.practice_remaining": {
      state: "0",
      attributes: {
        game: "golf",
        player,
        name: names[player - 1],
        round: 1,
        rounds: 9,
        target: "1",
        scores: names.map((name, index) => ({ player: index + 1, name, points: 0, legs: 0, sets: 0, scorecard: [] })),
      },
    },
  });
  const original = window.HTMLElement.prototype.getBoundingClientRect;
  t.after(() => (window.HTMLElement.prototype.getBoundingClientRect = original));
  let height = 250;
  window.HTMLElement.prototype.getBoundingClientRect = function () {
    const [tile, row] = [this.classList.contains("player"), this.matches(".scorecard tbody tr")];
    if (!tile && !row) return { top: 0, bottom: height };
    const place = [...this.parentElement.children].indexOf(this);
    const top = (tile ? Math.floor(place / 4) * 60 : 140 + place * 20) - this.closest(".main").scrollTop;
    return { top, bottom: top + (tile ? 60 : 20) };
  };
  const scrolled = (player) => {
    const hass = board(turn(1));
    const card = mount("homedarts-scoreboard-card", hass, { full_height: true });
    card.hass = update(hass, turn(player));
    return $(card, ".main").scrollTop;
  };
  // The last line ends at 300 px. The tile of the second row begins at 60 px.
  assert.deepEqual([scrolled(3), scrolled(8)], [0, 50]);
  // Without room for both, the tile counts, which is in sight already.
  height = 150;
  assert.equal(scrolled(8), 0);
});

test("on a small phone, the header of the scoreboard gives its words up for the scores", () => {
  const card = mount("homedarts-scoreboard-card", board(), { full_height: true });
  // Its status only asks for the darts there; with an Autodarts board, it stays.
  assert.equal($(card, ".scoreboard").classList.contains("manual"), true);
  const detected = mount("homedarts-scoreboard-card", makeHass({ states: READY }), { full_height: true });
  assert.equal($(detected, ".scoreboard").classList.contains("manual"), false);
  // The words stay for screen readers: they are clipped, never without a name.
  const compact = $(card, "style").textContent.split("(max-height: 720px), (orientation: landscape) and (max-height: 440px) {")[1].split("\n  }")[0];
  for (const words of [".keypad-toggle > span", ".lobby-toggle > span:last-child", ".pad-head > .section-label", ".pill"]) {
    assert.ok(compact.includes(words), words);
  }
  assert.doesNotMatch(compact, /display: none|visibility: hidden/);
  assert.equal(text(card, ".keypad-toggle > span"), "Keypad");
});
