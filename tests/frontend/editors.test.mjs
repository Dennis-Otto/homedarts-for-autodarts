// The visual editors: Home Assistant's forms for the cards, and the editor of the dashboard strategy.
import assert from "node:assert/strict";
import { test } from "node:test";

import { DEVICE, READY, loadCards, makeHass, mount, settle, window, withLanguage } from "./dom.mjs";

await loadCards();

const CARDS = ["", "training-", "status-", "scoreboard-", "players-", "doubles-"].map((name) => `homedarts-${name}card`);
const formOf = (type) => customElements.get(type).getConfigForm();
// Field names of a schema, with grids and sections as nested lists.
const names = (schema) => schema.map((field) => (field.schema ? names(field.schema) : field.name));
const labels = (field) => field.selector.select.options.map((option) => option.label);
const DEVICE_FIELD = { name: "device_id", selector: { device: { filter: { integration: "homedarts" } } } };
const TITLE_FIELD = { name: "title", selector: { text: {} } };
const ACCENT_FIELD = { name: "accent_color", selector: { ui_color: { default_color: "primary" } } };

test("every card brings a form of Home Assistant and no editor element of its own", async () => {
  for (const type of CARDS) {
    const card = customElements.get(type);
    assert.equal(card.getConfigElement, undefined, type);
    const form = await card.getConfigForm();
    assert.deepEqual(form.schema.slice(0, 2), [DEVICE_FIELD, TITLE_FIELD], type);
    // Every card has its accent colour in the editor.
    assert.ok(JSON.stringify(form.schema).includes('"accent_color"'), type);
  }
  class BareCard extends Object.getPrototypeOf(customElements.get("homedarts-card")) {}
  assert.equal(BareCard.getConfigForm(), undefined);
});

test("the live card form offers layout, board style, highlight, every switch and both colours", () => {
  const form = formOf("homedarts-card");
  assert.deepEqual(names(form.schema), [
    "device_id",
    "title",
    ["layout", "board_style"],
    "highlight",
    [
      "blink",
      "show_markers",
      "show_numbers",
      "show_stats",
      "show_recent",
      "show_practice",
      "show_connection",
      "show_controls",
      "show_summary",
      "corrections",
      "keypad",
    ],
    "summary_seconds",
    "scoreboard_path",
    ["accent_color", "highlight_color"],
  ]);
  const [layout, style] = form.schema[2].schema;
  assert.deepEqual(labels(layout), ["Automatic", "Board on the right", "Board below", "Board only"]);
  assert.deepEqual(layout.selector.select.options[0], { value: "auto", label: "Automatic" });
  assert.equal(layout.selector.select.mode, "dropdown");
  assert.deepEqual(labels(style), ["Classic", "Flat"]);
  assert.deepEqual(labels(form.schema[3]), ["All darts of the visit", "Last dart only", "Off"]);
  // Switches show their default until the configuration sets them.
  assert.deepEqual(form.schema[4].schema[0], { name: "blink", selector: { boolean: {} }, default: true });
  // The scoreboard's view, chosen as Home Assistant's own cards choose a page.
  assert.deepEqual(form.schema[6], { name: "scoreboard_path", selector: { navigation: {} } });
  assert.equal(form.computeLabel(form.schema[6]), "Scoreboard view");
  assert.match(form.computeHelper(form.schema[6]), /opens the new game screen there/);
  assert.deepEqual(form.schema[7].schema, [ACCENT_FIELD, { name: "highlight_color", selector: { ui_color: {} } }]);
  // The summary of a finished match shows until the next game, unless seconds are set.
  assert.deepEqual(form.schema[5], {
    name: "summary_seconds",
    selector: { number: { min: 0, max: 600, step: 1, mode: "box", unit_of_measurement: "s" } },
    default: 0,
  });
  assert.equal(form.computeLabel(form.schema[5]), "Match summary (seconds)");
  assert.match(form.computeHelper(form.schema[5]), /0 keeps it until the next game starts/);
  assert.throws(() => form.assertConfig({ summary_seconds: "long" }), /summary_seconds/);
});

test("fields are labelled and explained in the page's language, with the default of every list", () => {
  const form = formOf("homedarts-card");
  assert.equal(form.computeLabel({ name: "board_style" }), "Board style");
  assert.equal(form.computeLabel({ name: "" }), undefined);
  // A field without a text of its own reads as its name, and Home Assistant may add its own.
  assert.equal(form.computeLabel({ name: "grid_options" }), "grid_options");
  assert.equal(
    form.computeHelper({ name: "device_id" }),
    "Optional. Without a selection, the card uses the first board."
  );
  assert.match(form.computeHelper({ name: "accent_color" }), /^A theme color from the list, or any CSS color such as #00e5ff\./);
  assert.match(form.computeHelper({ name: "highlight_color" }), /gold \(#ffd60a\)/);
  assert.equal(form.computeHelper({ name: "layout" }), "Default: Automatic");
  assert.equal(form.computeHelper({ name: "highlight" }), "Default: All darts of the visit");
  assert.equal(form.computeHelper({ name: "title" }), undefined);
  assert.equal(form.computeHelper({ name: "blink" }), undefined);
  assert.equal(formOf("homedarts-training-card").computeHelper({ name: "board_style" }), "Default: Muted");

  // Home Assistant sets the page language; the form follows it.
  window.document.documentElement.lang = "de";
  const german = formOf("homedarts-card");
  assert.deepEqual(labels(german.schema[2].schema[0]), ["Automatisch", "Scheibe rechts", "Scheibe unten", "Nur Scheibe"]);
  assert.equal(german.computeLabel({ name: "layout" }), "Anordnung");
  assert.equal(german.computeHelper({ name: "layout" }), "Standard: Automatisch");
  window.document.documentElement.lang = "";
});

test("every card has the form of its own options", () => {
  const training = formOf("homedarts-training-card");
  assert.deepEqual(names(training.schema), [
    "device_id",
    "title",
    ["mode", "board_style", "heatmap_palette"],
    "player",
    "history_size",
    [
      "show_form",
      "show_heatmap",
      "show_heatmap_controls",
      "show_stats",
      "show_bests",
      "show_top",
      "show_history",
      "show_sessions",
      "show_reset",
    ],
    "scoreboard_path",
    "accent_color",
  ]);
  assert.match(training.computeHelper(training.schema[6]), /^The view with your scoreboard, .*: Start opens it/);
  const [mode, style, palette] = training.schema[2].schema;
  assert.deepEqual(labels(mode), ["Beds", "Numbers", "Positions", "Aim"]);
  assert.deepEqual(labels(style), ["Muted", "Classic", "Flat"]);
  assert.deepEqual(labels(palette), ["Accessible", "Thermal"]);
  assert.equal(training.computeLabel(palette), "Color scale");
  assert.equal(training.computeHelper(palette), "Default: Accessible");
  // The heatmap's player has help of its own.
  assert.match(training.computeHelper(training.schema[3]), /this player's darts instead of the session's/);
  assert.deepEqual(training.schema[4], {
    name: "history_size",
    selector: { number: { min: 5, max: 60, step: 1, mode: "slider" } },
    default: 20,
  });
  assert.deepEqual(names(formOf("homedarts-status-card").schema), [
    "device_id",
    "title",
    ["show_connection", "show_system", "show_cameras", "show_controls"],
    "accent_color",
  ]);
  const players = formOf("homedarts-players-card");
  assert.deepEqual(names(players.schema), [
    "device_id",
    "title",
    ["show_evening", "show_head_to_head", "show_matches", "show_badges", "show_locked", "show_trends", "show_spread", "export"],
    "trend_weeks",
    "export_format",
    "accent_color",
  ]);
  // The export writes player names into a file: off unless asked for.
  assert.equal(players.schema[2].schema[7].default, false);
  assert.deepEqual(players.schema[3].selector, { number: { min: 4, max: 12, step: 1, mode: "slider" } });
  assert.deepEqual(labels(players.schema[4]), [
    "CSV that fits your number format",
    "CSV (a ZIP file with one table each)",
    "CSV for Excel with a decimal comma",
    "JSON",
  ]);
  assert.equal(players.computeHelper({ name: "export_format" }), "Default: CSV that fits your number format");
  const leaderboard = formOf("homedarts-leaderboard-card");
  assert.deepEqual(names(leaderboard.schema), [
    "device_id",
    "title",
    ["period", "limit"],
    ["show_period"],
    "accent_color",
  ]);
  assert.deepEqual(labels(leaderboard.schema[2].schema[0]), ["All time", "Last 4 weeks", "This week"]);
  assert.equal(leaderboard.computeHelper({ name: "period" }), "Default: All time");
  assert.throws(() => leaderboard.assertConfig({ period: "year" }), /The option period does not accept "year"/);
  leaderboard.assertConfig({ period: "week", limit: 5, show_period: false });
});

test("the caller's calls, the new game screen and idle mode wait in sections of their own", async () => {
  const form = await formOf("homedarts-scoreboard-card");
  assert.deepEqual(names(form.schema), [
    "device_id",
    "title",
    "chosen",
    "skin",
    [
      "full_height",
      "show_visit",
      "show_status",
      "caller",
      "show_summary",
      "fullscreen_button",
      "menu",
      "keep_awake",
      "sound_button",
    ],
    "details",
    "summary_seconds",
    [
      ["call_scores", "call_checkouts", "call_results", "call_match", "call_turn", "call_sounds", "call_sayings", "call_show", "call_sentences", "call_route", "call_target"],
      "call_darts",
      "caller_voice",
      "caller_volume",
      "caller_sayings",
      "caller_speaker",
    ],
    [["lobby"], "lobby_games", "lobby_after"],
    [["idle"], ["idle_after", "idle_interval"], "idle_panels"],
    [["corrections", "keypad"]],
    [
      "moments",
      ["big", "small", "fails"],
      "tricks",
      ["party_meter", "teasing", "moments_screen", "moments_sound", "music", "tension", "replay", "show_only"],
      "music_volume",
    ],
    [["overlay", "overlay_layout"], "overlay_color"],
    "accent_color",
  ]);
  assert.equal(form.schema[4].schema[4].default, true);
  // The full-screen button, and the screen kept on in full screen, are on by default.
  assert.deepEqual(
    form.schema[4].schema.slice(5).map((field) => [form.computeLabel(field), field.default]),
    [
      ["Full-screen button", true],
      ["One Menu button", true],
      ["Keep the screen on in full screen", true],
      ["“Sound & show” button", true],
    ]
  );
  assert.match(form.computeHelper(form.schema[4].schema[7]), /at an https:\/\/ address, such as with Home Assistant Cloud/);
  const [caller, lobby, idle] = form.schema.slice(7, 10);
  assert.deepEqual([caller.type, caller.name, caller.flatten], ["expandable", "caller_options", true]);
  assert.equal(form.computeLabel(caller), "Caller options");
  assert.equal(form.computeHelper(caller), "These calls are made while the caller is on.");
  assert.equal(form.schema[4].schema[3].default, false);
  assert.equal(caller.schema[0].schema[0].default, true);
  // Whose turn it is, off until somebody wants it.
  assert.deepEqual([form.computeLabel(caller.schema[0].schema[4]), caller.schema[0].schema[4].default], ["Call who throws next", false]);
  // For blind and low-vision players: every dart, the route and the target, all off by default.
  assert.deepEqual(
    caller.schema[0].schema.slice(6).map((field) => [field.name, form.computeLabel(field), field.default]),
    [
      ["call_sayings", "Say something besides the numbers", true],
      ["call_show", "The match as a show: everybody walks on, music under the game, silence before the last darts, a band for whoever wins", true],
      ["call_sentences", "Whole sentences until the end: “Alex, you require 40” instead of only “40”", false],
      ["call_route", "Call the checkout route", false],
      ["call_target", "Call the next target", false],
    ]
  );
  const darts = caller.schema[1];
  assert.equal(form.computeLabel(darts), "Call every dart");
  assert.deepEqual(labels(darts), ["Off", "By its points, such as 60", "By its bed, such as Treble 20 or Single 8"]);
  assert.match(form.computeHelper(darts), /^For players who can't see the board well/);
  form.assertConfig({ call_darts: "bed", call_route: true, call_target: false });
  assert.throws(() => form.assertConfig({ call_darts: true }), /The option call_darts does not accept true/);
  // The voice has an element of its own, see voice-picker.test.mjs; any name of a pack fits.
  assert.deepEqual(caller.schema[2], { name: "caller_voice", type: "homedarts_voice", context: { device: "device_id" } });
  assert.equal(form.computeLabel(caller.schema[2]), "Voice");
  assert.match(form.computeHelper(caller.schema[2]), /^Recorded calls sound like a person/);
  form.assertConfig({ caller_voice: "russ-bray" });
  // How loud it is, beside the volume of the device.
  assert.equal(form.computeLabel(caller.schema[3]), "Volume of the caller");
  assert.equal(caller.schema[3].default, 100);
  form.assertConfig({ caller_volume: 40, call_match: false });

  // The new game screen is on by default and offers every game, unless the card names some.
  assert.deepEqual([lobby.type, lobby.name, lobby.flatten], ["expandable", "lobby_section", true]);
  assert.equal(form.computeLabel(lobby), "New game screen");
  assert.match(form.computeHelper(lobby), /^Tap New game to choose the game/);
  assert.equal(lobby.schema[0].schema[0].default, true);
  const games = lobby.schema[1];
  assert.deepEqual([games.selector.select.multiple, games.selector.select.mode], [true, "dropdown"]);
  // Without a board on the page, the form offers every game the card knows.
  assert.deepEqual(labels(games).slice(5, 13), [
    "1001",
    "Cricket",
    "Cut-Throat Cricket",
    "Tactics",
    "Wild Mouse",
    "Random Cricket",
    "Hidden Cricket",
    "Shanghai",
  ]);
  assert.equal(labels(games).at(-1), "99 at treble 20");
  assert.equal(form.computeLabel(games), "Games offered");
  assert.equal(form.computeHelper(games), "Empty offers every game of the board.");

  assert.deepEqual([idle.type, idle.name, idle.flatten], ["expandable", "idle_section", true]);
  assert.equal(form.computeLabel(idle), "Idle mode");
  assert.equal(idle.schema[0].schema[0].default, true);
  const seconds = (min, max) => ({ number: { min, max, step: 1, mode: "box", unit_of_measurement: "s" } });
  assert.deepEqual(idle.schema[1].schema, [
    { name: "idle_after", selector: seconds(10, 3600), default: 180 },
    { name: "idle_interval", selector: seconds(3, 120), default: 10 },
  ]);
  assert.deepEqual(labels(idle.schema[2]), [
    "Tournament",
    "Leaderboard",
    "Personal bests",
    "Today",
    "Last match",
    "Clock",
  ]);

  // Lists accept the games and panels they offer, and nothing else.
  assert.doesNotThrow(() => form.assertConfig({ lobby_games: [501, "cricket"], idle_panels: [], idle_after: 60 }));
  assert.throws(() => form.assertConfig({ lobby_games: ["pool"] }), /lobby_games/);
  assert.throws(() => form.assertConfig({ idle_panels: "clock" }), /idle_panels/);
  assert.throws(() => form.assertConfig({ idle_after: "soon" }), /idle_after/);
});

test("the details can be large from the start, for whoever reads them from far away", async () => {
  const form = await formOf("homedarts-scoreboard-card");
  const field = form.schema.find(({ name }) => name === "details");
  assert.deepEqual([form.computeLabel(field), labels(field)], ["Details", ["Normal", "Large", "Very large"]]);
  assert.match(form.computeHelper(field), /^Average, legs, checkout route and marks/);
  assert.throws(() => form.assertConfig({ details: "huge" }), /The option details does not accept "huge"/);
  form.assertConfig({ details: "very_large" });
});

test("the big moments have a section of their own, and stay off where they were off before", async () => {
  const form = await formOf("homedarts-scoreboard-card");
  const section = form.schema.find((field) => field.name === "moments_section");
  assert.deepEqual([section.type, section.flatten, form.computeLabel(section)], ["expandable", true, "Big moments"]);
  const [level, rules, tricks, switches] = section.schema;
  assert.equal(form.computeLabel(level), "Celebrate with");
  assert.deepEqual([rules.type, rules.name, rules.flatten, form.computeLabel(rules)], ["expandable", "moment_rules", undefined, "Which moments"]);
  assert.deepEqual(rules.schema.map((field) => form.computeLabel(field)), ["Big moments", "Small surprises", "What goes wrong"]);
  assert.deepEqual(labels(rules.schema[0]), labels(level));
  assert.deepEqual(labels(level), ["Films, glow and confetti", "Glow and confetti", "Nothing"]);
  assert.match(form.computeHelper(level), /^Default: Films, glow and confetti\. The films are your own: files such as 180\.mp4/);
  assert.equal(form.computeLabel(tricks), "Party fun");
  assert.deepEqual(labels(tricks), [
    "Party: every visit with something special in it",
    "Normal: about every third visit",
    "Rare: only for rare darts",
    "Off",
  ]);
  assert.match(form.computeHelper(tricks), /^Default: Normal: about every third visit\. Three doubles, 26 once more/);
  assert.throws(() => form.assertConfig({ tricks: "always" }), /The option tricks does not accept "always"/);
  // The heartbeat and the second screen are off.
  assert.deepEqual(
    switches.schema.map((field) => [form.computeLabel(field), field.default]),
    [
      ["Party meter", true],
      ["Also tease about darts that went wrong", true],
      ["Films on the whole screen", true],
      ["Films with their sound", true],
      ["Music of the look", true],
      ["Heartbeat before a dart that can win", false],
      ["Replay of the highlight clips", false],
      ["Second screen: only the big moments", false],
    ]
  );
  // A card of an earlier release that celebrates nothing says so.
  form.assertConfig({ celebrations: false });
  assert.match(form.computeHelper(level), /^Default: Nothing\. /);
  form.assertConfig({ celebrations: false, moments: "light" });
  assert.match(form.computeHelper(level), /^Default: Nothing\. /);
  form.assertConfig({ moments: "light" });
  assert.match(form.computeHelper(level), /^Default: Films, glow and confetti\. /);
  assert.throws(() => form.assertConfig({ moments: "loud" }), /The option moments does not accept "loud"/);
});

test("the overlay of a stream waits in a section of its own, off by default", async () => {
  const form = await formOf("homedarts-scoreboard-card");
  const overlay = form.schema.find((field) => field.name === "overlay_section");
  assert.deepEqual([overlay.type, overlay.flatten], ["expandable", true]);
  assert.equal(form.computeLabel(overlay), "Stream overlay");
  assert.match(form.computeHelper(overlay), /^The scoreboard alone over the picture of a stream, for a browser source in OBS/);
  const [mode, layout] = overlay.schema[0].schema;
  assert.equal(form.computeLabel(mode), "Overlay");
  assert.deepEqual(labels(mode), ["Off", "On a key colour", "See-through"]);
  assert.equal(form.computeHelper(mode), "Default: Off");
  assert.equal(form.computeLabel(layout), "Place in the picture");
  assert.deepEqual(labels(layout), ["Lower third", "Top-left corner", "Whole picture"]);
  assert.equal(form.computeHelper(layout), "Default: Lower third");
  const color = overlay.schema[1];
  assert.deepEqual(color.selector, { text: {} });
  assert.equal(form.computeLabel(color), "Key colour");
  assert.match(form.computeHelper(color), /chroma key filter of OBS/);
  assert.doesNotThrow(() => form.assertConfig({ overlay: "chroma", overlay_layout: "corner", overlay_color: "#FF00FF" }));
  assert.throws(() => form.assertConfig({ overlay: "green" }), /The option overlay does not accept "green"/);
  assert.throws(() => form.assertConfig({ overlay_layout: "middle" }), /overlay_layout/);
});

test("the editor offers the games of the board on the page", async () => {
  const hass = makeHass({
    states: {
      ...READY,
      "select.practice_game": { state: "off", attributes: { options: ["off", "501", "cricket", "bingo"] } },
    },
  });
  // The practice game of another integration does not count.
  const other = { entity_id: "select.other_game", platform: "other", translation_key: "practice_game" };
  hass.entities = { "select.other_game": other, ...hass.entities };
  mount("homedarts-scoreboard-card", hass).remove();
  const games = (await formOf("homedarts-scoreboard-card")).schema[8].schema[1];
  assert.deepEqual(games.selector.select.options, [
    { value: "501", label: "501" },
    { value: "cricket", label: "Cricket" },
    { value: "bingo", label: "bingo" },
  ]);
  // A board without the practice game leaves the list of every game the card knows.
  mount("homedarts-scoreboard-card", makeHass({ states: READY })).remove();
  const known = await formOf("homedarts-scoreboard-card");
  assert.equal(known.schema[8].schema[1].selector.select.options.length, 30);
});

test("the doubles form offers the named players and takes any other name", () => {
  let form = formOf("homedarts-doubles-card");
  assert.deepEqual(labels(form.schema[3]), ["Accessible", "Thermal"]);
  assert.equal(form.computeHelper(form.schema[3]), "Default: Accessible");
  assert.deepEqual(form.schema[2], {
    name: "player",
    selector: { select: { mode: "dropdown", custom_value: true, options: [] } },
  });
  assert.equal(
    form.computeHelper({ name: "player" }),
    "Optional. Pick or type a player name for that player's doubles; empty shows everybody's."
  );
  // A card on the page brings Home Assistant, and with it the profiles of every board.
  const profiles = { state: "2", attributes: { players: [{ name: "Sam" }, { name: "Alex" }, { name: "" }, null] } };
  const hass = makeHass({ states: { ...READY, "sensor.player_profiles": profiles } });
  hass.entities["sensor.other_profiles"] = { entity_id: "sensor.other_profiles", platform: "other", translation_key: "player_profiles" };
  hass.entities["sensor.empty_profiles"] = { entity_id: "sensor.empty_profiles", platform: "homedarts", translation_key: "player_profiles" };
  mount("homedarts-doubles-card", hass).remove();
  form = formOf("homedarts-doubles-card");
  assert.deepEqual(form.schema[2].selector.select.options, [
    { value: "Alex", label: "Alex" },
    { value: "Sam", label: "Sam" },
  ]);
  // The language of that Home Assistant wins over the page's.
  mount("homedarts-doubles-card", withLanguage(hass, "de")).remove();
  assert.equal(formOf("homedarts-doubles-card").computeLabel({ name: "player" }), "Spieler");
  mount("homedarts-doubles-card", hass).remove();
});

test("options the form cannot show send the editor to the code view", () => {
  const form = formOf("homedarts-card");
  for (const config of [
    { type: "custom:homedarts-card" },
    { layout: "vertical", blink: false, accent_color: "#00e5ff", device_id: "", title: null },
    { highlight_color: "anything" },
  ]) {
    assert.doesNotThrow(() => form.assertConfig(config));
  }
  assert.throws(() => form.assertConfig({ layout: "diagonal" }), {
    message: 'The option layout does not accept "diagonal".',
  });
  assert.throws(() => form.assertConfig({ blink: "yes" }), { message: 'The option blink does not accept "yes".' });
  const training = formOf("homedarts-training-card");
  assert.throws(() => training.assertConfig({ history_size: "many" }), /history_size/);
  assert.doesNotThrow(() => training.assertConfig({ history_size: 40 }));
  // The doubles card takes any player name.
  assert.doesNotThrow(() => formOf("homedarts-doubles-card").assertConfig({ player: "Somebody new" }));
  assert.doesNotThrow(() => form.assertConfig(undefined));
});

// Home Assistant's form element, reduced to the properties the strategy editor sets.
class FakeForm extends HTMLElement {}

test("the dashboard strategy has an editor with the board and the title", async () => {
  const Strategy = customElements.get("ll-strategy-dashboard-homedarts");
  // Without card helpers the editor just waits for the form.
  delete window.loadCardHelpers;
  const waiting = await Strategy.getConfigElement();
  assert.equal(waiting.localName, "homedarts-strategy-editor");
  window.loadCardHelpers = async () => {
    throw new Error("helpers unavailable");
  };
  const failing = await Strategy.getConfigElement();
  const hass = makeHass({ states: READY });
  for (const element of [waiting, failing]) {
    element.setConfig({ type: "custom:homedarts" });
    element.hass = hass;
    document.body.append(element);
    assert.equal(element.querySelector("ha-form"), null);
  }
  // A built-in card editor defines the form, as it does in Home Assistant.
  const created = [];
  window.loadCardHelpers = async () => ({
    createCardElement: async (config) => {
      created.push(config);
      return new (class EntitiesCard {
        static getConfigElement() {
          customElements.define("ha-form", FakeForm);
        }
      })();
    },
  });
  const loading = await Strategy.getConfigElement();
  assert.deepEqual(created, [{ type: "entities", entities: [] }]);
  await settle();
  for (const element of [waiting, failing]) assert.ok(element.querySelector("ha-form") instanceof FakeForm);
  // Once the form exists, nothing needs loading any more.
  window.loadCardHelpers = async () => assert.fail("loaded twice");
  await Strategy.getConfigElement();
  delete window.loadCardHelpers;

  loading.setConfig({ type: "custom:homedarts", title: "Darts" });
  document.body.append(loading);
  assert.equal(loading.querySelector("ha-form"), null);
  loading.hass = hass;
  const form = loading.querySelector("ha-form");
  const [device, title, theme, chosen, scoreboard] = form.schema;
  assert.deepEqual([device, title], [DEVICE_FIELD, TITLE_FIELD]);
  // Home Assistant's own picker of the installed themes.
  assert.deepEqual(theme, { name: "theme", selector: { theme: {} } });
  assert.equal(form.computeLabel(theme), "Theme");
  assert.match(form.computeHelper(theme), /this dashboard alone/);
  // What the page "Sound & show" says instead of these settings, for the board of the dashboard.
  assert.deepEqual(chosen, { name: "chosen", type: "homedarts_chosen", context: { device: "device_id" } });
  // The scoreboard view's options sit in a section of their own, stored under "scoreboard".
  assert.equal(scoreboard.type, "expandable");
  assert.equal(scoreboard.name, "scoreboard");
  assert.equal(scoreboard.flatten, undefined);
  // First how it looks, then what it offers.
  assert.deepEqual([scoreboard.schema[0].name, form.computeLabel(scoreboard.schema[0])], ["skin", "Look: Standard"]);
  assert.deepEqual(
    scoreboard.schema[1].schema.map((field) => [field.name, field.default]),
    [
      ["caller", false],
      ["keypad", false],
      ["corrections", true],
      ["idle", true],
      ["fullscreen_button", true],
      ["menu", true],
      ["keep_awake", true],
      ["sound_button", true],
    ]
  );
  assert.equal(scoreboard.schema[2].name, "caller_voice");
  assert.equal(scoreboard.schema[3].name, "caller_volume");
  assert.equal(scoreboard.schema[4].name, "caller_speaker");
  // The calls for blind and low-vision players, as on the scoreboard card.
  assert.equal(scoreboard.schema[5].name, "call_darts");
  assert.deepEqual(
    scoreboard.schema[6].schema.map((field) => [field.name, field.default]),
    [
      ["call_match", true],
      ["call_turn", false],
      ["call_sayings", true],
      ["call_show", true],
      ["call_sentences", false],
      ["call_route", false],
      ["call_target", false],
    ]
  );
  // What the caller says besides the numbers is no value of the form: the board keeps it.
  assert.deepEqual(scoreboard.schema[7].context, { device: "device_id", pack: "caller_voice" });
  assert.equal(scoreboard.schema[8].name, "lobby_games");
  assert.equal(scoreboard.schema[9].selector.select.options[0].label, "Tournament");
  assert.deepEqual(scoreboard.schema[10].selector.select.options.map((option) => option.label), [
    "Films, glow and confetti",
    "Glow and confetti",
    "Nothing",
  ]);
  // How much each kind of moment may show is an object of its own.
  const rules = scoreboard.schema[11];
  assert.deepEqual([rules.name, rules.flatten, form.computeLabel(rules)], ["moment_rules", undefined, "Which moments"]);
  assert.deepEqual(
    rules.schema.map((field) => [field.name, form.computeLabel(field), field.selector.select.options.map((option) => option.value).join()]),
    [
      ["big", "Big moments", "full,light,off"],
      ["small", "Small surprises", "full,light,off"],
      ["fails", "What goes wrong", "full,light,off"],
    ]
  );
  assert.match(form.computeHelper(rules.schema[2]), /^A bust/);
  assert.deepEqual(
    [scoreboard.schema[12].name, ...scoreboard.schema[12].selector.select.options.map((option) => option.value)],
    ["tricks", "party", "normal", "rare", "off"]
  );
  assert.deepEqual(
    scoreboard.schema[13].schema.map((field) => [field.name, field.default]),
    [
      ["party_meter", true],
      ["teasing", true],
      ["moments_screen", true],
      ["moments_sound", true],
      ["music", true],
      ["tension", false],
      ["replay", false],
    ]
  );
  assert.deepEqual(form.data, { type: "custom:homedarts", title: "Darts" });
  assert.equal(form.hass, hass);
  assert.equal(form.computeLabel({ name: "device_id" }), "Board");
  assert.equal(
    form.computeHelper({ name: "device_id" }),
    "Optional. Without a selection, the dashboard shows every board."
  );
  assert.equal(form.computeHelper({ name: "title" }), undefined);
  assert.equal(form.computeLabel({ name: "lamp" }), "lamp");
  assert.equal(form.computeLabel({ name: "" }), undefined);
  assert.equal(form.computeLabel(scoreboard), "Scoreboard view: look, caller, party fun");
  assert.match(form.computeHelper(scoreboard), /^Options of the scoreboard in its view/);
  assert.equal(form.computeLabel({ name: "keypad" }), "Keypad for darts entered by hand");
  assert.match(form.computeHelper({ name: "keypad" }), /manual entry/);
  assert.match(form.computeHelper({ name: "caller" }), /^Calls scores, checkouts and winners/);
  assert.equal(form.computeLabel({ name: "caller_voice" }), "Voice");
  assert.match(form.computeHelper({ name: "caller_voice" }), /voice pack of darts-caller/);

  const changes = [];
  loading.addEventListener("config-changed", (event) => changes.push(event.detail.config));
  const outside = [];
  document.addEventListener("value-changed", () => outside.push(true), { once: true });
  form.dispatchEvent(
    new CustomEvent("value-changed", {
      bubbles: true,
      detail: { value: { type: "custom:homedarts", title: "", device_id: DEVICE } },
    })
  );
  assert.deepEqual(changes, [{ type: "custom:homedarts", device_id: DEVICE }]);
  assert.deepEqual(outside, []);
  // Scoreboard options that are set stay; an empty list or a section without any goes.
  for (const [scoreboard, expected] of [
    [{ caller: true, lobby_games: [], idle_panels: ["clock"] }, { caller: true, idle_panels: ["clock"] }],
    [{ caller_voice: "russ-bray" }, { caller_voice: "russ-bray" }],
    // Switched off, the full-screen button and the screen kept on stay off.
    [
      { fullscreen_button: false, keep_awake: false, sound_button: false },
      { fullscreen_button: false, keep_awake: false, sound_button: false },
    ],
    [
      { call_darts: "bed", call_route: true, call_target: false },
      { call_darts: "bed", call_route: true, call_target: false },
    ],
    [{ lobby_games: [], caller_voice: "" }, undefined],
  ]) {
    form.dispatchEvent(
      new CustomEvent("value-changed", { detail: { value: { type: "custom:homedarts", scoreboard } } })
    );
    assert.deepEqual(changes.at(-1), { type: "custom:homedarts", ...(expected ? { scoreboard: expected } : {}) });
  }
  // The overlay view's own section, stored under "overlay_view", with no choice to switch it off.
  const overlay = form.schema[5];
  assert.deepEqual([overlay.type, overlay.name, overlay.flatten], ["expandable", "overlay_view", undefined]);
  assert.equal(form.computeLabel(overlay), "Stream overlay view");
  assert.match(form.computeHelper(overlay), /with \/overlay at its end, for a browser source in OBS/);
  const [mode, layout] = overlay.schema[0].schema;
  assert.deepEqual(labels(mode), ["On a key colour", "See-through"]);
  assert.deepEqual(labels(layout), ["Lower third", "Top-left corner", "Whole picture"]);
  assert.equal(form.computeLabel(overlay.schema[1]), "Key colour");
  for (const [view, expected] of [
    [{ overlay: "chroma", overlay_layout: "corner", overlay_color: "#FF00FF" }, undefined],
    [{ overlay: "", overlay_layout: "full" }, { overlay_layout: "full" }],
    [{ overlay: "", overlay_color: "" }, null],
  ]) {
    form.dispatchEvent(new CustomEvent("value-changed", { detail: { value: { type: "custom:homedarts", overlay_view: view } } }));
    const stored = expected === undefined ? view : expected;
    assert.deepEqual(changes.at(-1), { type: "custom:homedarts", ...(stored ? { overlay_view: stored } : {}) });
  }
  // A theme that somebody clears leaves the settings.
  for (const theme of ["Midnight", "", undefined]) {
    form.dispatchEvent(new CustomEvent("value-changed", { detail: { value: { type: "custom:homedarts", theme } } }));
    assert.deepEqual(changes.at(-1), { type: "custom:homedarts", ...(theme ? { theme } : {}) });
  }
  // A new configuration keeps the form.
  loading.setConfig({ type: "custom:homedarts" });
  assert.equal(loading.querySelector("ha-form"), form);
  assert.deepEqual(form.data, { type: "custom:homedarts" });
  loading.hass = withLanguage(hass, "de");
  assert.equal(form.computeLabel({ name: "title" }), "Titel");

  // That of a new dashboard shows the caller that it has from the start, and leaves it off once
  // somebody switched it off.
  const added = await customElements.get("ll-strategy-dashboard-homedarts-dashboard").getConfigElement();
  const type = "custom:homedarts-dashboard";
  added.setConfig({ type });
  added.hass = hass;
  document.body.append(added);
  const own = added.querySelector("ha-form");
  assert.deepEqual(own.data, { type, scoreboard: { caller: true } });
  added.setConfig({ type, scoreboard: { caller: false, keypad: true } });
  assert.deepEqual(own.data, { type, scoreboard: { caller: false, keypad: true } });
});
