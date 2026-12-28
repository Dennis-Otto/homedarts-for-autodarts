// What a scoreboard goes by: the settings of the dashboard, what somebody chose for all screens
// and for this one, and the mood of the evening on top.
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { beforeEach, test } from "node:test";

import { $, DEVICE, loadCards, makeHass, mount, READY, update, window } from "./dom.mjs";

const { chooseHere, EVENING_MOODS, HOUSE_OPTIONS, layered, screenChoices, SKIN_SETTINGS } = await loadCards();
const PYTHON = readFileSync(new URL("../../custom_components/homedarts/household.py", import.meta.url), "utf8");
const PRACTICE = "sensor.practice_remaining";

beforeEach(() => window.localStorage.clear());

test("a mood changes the evening, and what is off stays off", () => {
  const config = { tricks: "rare", moments: "full", call_sounds: true, skin: "pixel" };
  const at = (mood, over = {}) => layered({ ...config, ...over }, { mood, options: {} }, {});
  assert.deepEqual(at(null), config);
  assert.deepEqual(at("a mood of a later release"), config);
  assert.deepEqual(at("party"), { ...config, tricks: "party" });
  for (const off of ["off", false]) assert.equal(at("party", { tricks: off }).tricks, "off");
  assert.deepEqual(at("calm"), {
    ...config,
    tricks: "off",
    moments: "light",
    moments_sound: false,
    music: false,
    tension: false,
    call_sounds: false,
    call_show: false,
    call_sayings: false,
  });
  assert.equal(at("calm", { moments: "off" }).moments, "off");
  assert.deepEqual(at("children"), { ...config, teasing: false });
  // But for the one that everybody in the room has said yes to.
  const raging = { ...config, tricks: "party", call_sayings: true, teasing: true };
  assert.deepEqual(at("ragebait", { call_sayings: false, teasing: false }), raging);
  // While somebody plays who must not hear it, it rests, and every screen is as it is set.
  const set = { ...config, call_sayings: false, teasing: false };
  for (const closed of ["children", "spared"]) assert.deepEqual(layered(set, { mood: "ragebait", options: {}, sayings: { closed } }, {}), set);
  // Surprises that somebody has switched off stay so, and as a level of the sayings it changes nothing else.
  for (const off of ["off", false]) assert.equal(at("ragebait", { tricks: off }).tricks, "off");
  assert.deepEqual(layered(config, { mood: null, options: {}, sayings: { cheek: "ragebait" } }, {}), config);
});

test("this screen lies over all screens, those over the dashboard, and the mood over everything", () => {
  const dashboard = { tricks: "normal", skin: "standard", caller_volume: 100, keypad: true };
  const household = { mood: null, options: { tricks: "rare", skin: "pixel", keypad: false, moments: "loud" } };
  assert.deepEqual(layered(dashboard, household, {}), { ...dashboard, tricks: "rare", skin: "pixel" });
  assert.deepEqual(layered(dashboard, household, { skin: "big-show", caller_volume: 40 }), {
    ...dashboard,
    tricks: "rare",
    skin: "big-show",
    caller_volume: 40,
  });
  assert.equal(layered(dashboard, { ...household, mood: "party" }, { tricks: "off" }).tricks, "off");
  assert.equal(layered(dashboard, { ...household, mood: "calm" }, { tricks: "party" }).tricks, "off");
  // An integration of before this page tells nothing.
  assert.deepEqual(layered(dashboard, undefined, {}), dashboard);
});

test("each setting of a skin lies over the others by itself", () => {
  const dashboard = { skin: "pixel", skin_pixel: { led: "green", beeps: true, brightness: 80 } };
  const options = { skin_pixel: { led: "red", beeps: false }, "skin_big-show": { world: "moon" } };
  assert.deepEqual(layered(dashboard, { options }, { skin_pixel: { led: "blue" } }), {
    skin: "pixel",
    skin_pixel: { led: "blue", beeps: false, brightness: 80 },
    "skin_big-show": { world: "moon" },
  });
  assert.deepEqual(dashboard.skin_pixel, { led: "green", beeps: true, brightness: 80 });
  // What is no setting of a skin, or not one that a screen can keep.
  for (const broken of [{ skin_pixel: null }, { skin_pixel: "red" }, { skin_pixel: { led: ["red"], Led: "red", __proto__: { led: "red" } } }, { skin_Pixel: { led: "red" } }]) {
    assert.deepEqual(layered(dashboard, { options: broken }, {}), dashboard);
  }
  chooseHere("a", { skin_pixel: { led: "blue", beeps: true } });
  chooseHere("a", { skin_pixel: { led: undefined, brightness: 40 } });
  assert.deepEqual(screenChoices("a"), { skin_pixel: { beeps: true, brightness: 40 } });
  chooseHere("a", { skin_pixel: { beeps: undefined, brightness: undefined } });
  assert.deepEqual(screenChoices("a"), {});
  chooseHere("a", { skin_pixel: { led: "blue" } });
  chooseHere("a", { skin_pixel: undefined });
  assert.deepEqual(screenChoices("a"), {});
});

test("a screen keeps what somebody chose for it, by its board", () => {
  const heard = [];
  const listen = ({ detail }) => heard.push(detail);
  window.addEventListener("homedarts-choices", listen);
  assert.deepEqual(screenChoices("a"), {});
  chooseHere("a", { caller: true, caller_volume: 60 });
  chooseHere("a", { caller_volume: undefined, tricks: "off" });
  assert.deepEqual(screenChoices("a"), { caller: true, tricks: "off" });
  assert.deepEqual(screenChoices("b"), {});
  assert.deepEqual(heard.splice(0), ["a", "a"]);
  chooseHere("a", { music: false, music_volume: 40 });
  assert.deepEqual(screenChoices("a"), { caller: true, tricks: "off", music: false, music_volume: 40 });
  // What no release knows, and what is broken.
  window.localStorage.setItem("homedarts-sound-a", '{"keypad":true,"tricks":"wild","caller_volume":"loud","caller":false}');
  assert.deepEqual(screenChoices("a"), { caller: false });
  for (const broken of ["{", "null", "7"]) {
    window.localStorage.setItem("homedarts-sound-a", broken);
    assert.deepEqual(screenChoices("a"), {});
  }
  window.removeEventListener("homedarts-choices", listen);
});

test("the cards and the integration know the same options and moods", () => {
  const listed = PYTHON.match(/SWITCHES = \(([^)]*)\)/)[1].match(/\w+/g);
  const others = [...PYTHON.match(/^OPTIONS[^{]*\{([^]*?)^\}/m)[1].matchAll(/^ {4}"(\w+)": (.*),$/gm)];
  assert.deepEqual([...listed, ...others.map(([, name]) => name)].sort(), Object.keys(HOUSE_OPTIONS).sort());
  for (const name of listed) assert.deepEqual([true, false, "on"].map(HOUSE_OPTIONS[name]), [true, true, false], name);
  for (const [, name, check] of others) {
    const values = check.match(/^vol\.In\(\((.*)\)\)$/)?.[1].match(/\w+/g);
    if (values) assert.ok(values.every(HOUSE_OPTIONS[name]) && !HOUSE_OPTIONS[name]("else"), name);
  }
  // The board and the cards take the settings of the same skins.
  const [id] = PYTHON.match(/^SKIN_SETTINGS = .*$/m)[0].match(/\^.*?(?=\\Z)/);
  assert.equal(SKIN_SETTINGS.source, `${id}$`);
  const sayings = readFileSync(new URL("../../custom_components/homedarts/sayings.py", import.meta.url), "utf8");
  assert.deepEqual(sayings.match(/MOODS = \(([^)]*)\)/)[1].match(/\w+/g), Object.keys(EVENING_MOODS));
});

const practice = (household) => ({ ...READY, [PRACTICE]: { state: "unknown", attributes: household ? { household } : {} } });
const scoreboard = (household, config = {}) =>
  mount("homedarts-scoreboard-card", makeHass({ states: practice(household) }), { device_id: DEVICE, ...config });

test("a scoreboard follows the board and its screen at once, and a gap changes nothing", () => {
  const card = scoreboard({ mood: null, options: {} }, { caller: true });
  const [first, config] = [$(card, ".scoreboard"), card._config];
  assert.equal(config.tricks, "normal");
  const follow = (household) => (card.hass = update(card._hass, practice(household)));
  follow({ mood: null, options: {}, everybody: false });
  // Nothing that shows has changed, so the card isn't built anew.
  assert.equal($(card, ".scoreboard"), first);
  follow({ mood: "party", options: { moments: "light" } });
  assert.deepEqual([card._config.tricks, card._config.moments], ["party", "light"]);
  assert.notEqual($(card, ".scoreboard"), first);
  // Home Assistant starts again: until the board is back, the last word holds.
  follow(null);
  assert.equal(card._config.tricks, "party");

  const built = $(card, ".scoreboard");
  chooseHere("another board", { tricks: "off" });
  chooseHere(DEVICE, { caller_volume: 30 });
  assert.equal(card._caller.volume, 0.3);
  assert.equal($(card, ".scoreboard"), built);
  chooseHere(DEVICE, { caller: false });
  assert.equal($(card, ".caller-toggle"), null);
  // A card that has left the page hears of it once it is back.
  card.remove();
  chooseHere(DEVICE, { caller: true });
  assert.equal($(card, ".caller-toggle"), null);
  document.body.append(card);
  assert.notEqual($(card, ".caller-toggle"), null);
});

test("the editor shows what it changes, and an overlay stays silent", () => {
  chooseHere(DEVICE, { caller: true, tricks: "off" });
  const household = { mood: "calm", options: { skin: "pixel" } };
  const card = document.createElement("homedarts-scoreboard-card");
  card.setConfig({ type: "custom:homedarts-scoreboard-card", device_id: DEVICE });
  card.preview = true;
  card.hass = makeHass({ states: practice(household) });
  document.body.append(card);
  assert.deepEqual([card._config.tricks, card._config.skin, card._config.caller], ["normal", undefined, false]);
  assert.equal(scoreboard(household, { overlay: "transparent" })._config.caller, false);
});
