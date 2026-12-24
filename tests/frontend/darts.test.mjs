// The darts of the players: the same one as the integration has for a name, the editor that dresses
// them from the players card and the new game screen, and the hero of the stickers.
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { test } from "node:test";

import { $, $$, loadCards, makeHass, mount, READY, settle, update, window } from "./dom.mjs";
import { openDresser } from "../../custom_components/homedarts/frontend/dresser.js";
import { TO_WEAR } from "../../custom_components/homedarts/frontend/tricks/dresser.js";
import { hero, HERO_FACES, HERO_HATS, heroOf } from "../../custom_components/homedarts/frontend/tricks/hero.js";
import { DART_WORDS } from "../../custom_components/homedarts/frontend/tricks/words.js";

await loadCards();

const KNOWN = JSON.parse(readFileSync(new URL("../fixtures/darts.json", import.meta.url), "utf8"));
const MINE = { color: "#8b5cf6", face: "cool", hat: "viking" };
const FIRST = { color: "#3a86ff", face: "amazed", hat: "cowboy" };
const LOOK = { dart: { ...FIRST, now: [], earned: [] }, own: {}, first: { ...FIRST, earned: [] }, known: true };
// What the dialog shows as chosen, and a tap on a choice.
const chosen = (dialog) => Object.fromEntries([...dialog.querySelectorAll("input:checked")].map((input) => [input.name, input.value]));
const pick = (dialog, part, value) => {
  const input = dialog.querySelector(`input[name=${part}][value="${value}"]`);
  input.checked = true;
  input.dispatchEvent(new window.Event("change", { bubbles: true }));
};
const done = async (dialog) => {
  dialog.querySelector("form").dispatchEvent(new window.Event("submit", { bubbles: true, cancelable: true }));
  await settle();
};
const editor = (card) => $(card, ".dresser-host")?.shadowRoot.querySelector("dialog") ?? null;
const opened = async (card) => {
  for (let turn = 0; turn < 50 && !editor(card); turn += 1) await settle();
  return editor(card);
};

test("there is as much to wear as the integration takes, and every part has its drawing", () => {
  assert.deepEqual(TO_WEAR, KNOWN);
  assert.deepEqual(Object.keys(HERO_FACES), [...KNOWN.face, "robot"]);
  assert.deepEqual(Object.keys(HERO_HATS), [...KNOWN.hat, "antenna"]);
});

test("every language has every word of the editor", () => {
  for (const [lang, words] of Object.entries(DART_WORDS)) {
    assert.deepEqual(Object.keys(words), Object.keys(DART_WORDS.en), lang);
    for (const [key, word] of Object.entries(words)) assert.ok(word && word.length < 90, `${lang} ${key}`);
    assert.ok(words.dress_title.includes("{name}") && words.dress_lead.includes("{name}"));
  }
  for (const one of [...TO_WEAR.face, ...TO_WEAR.hat]) assert.ok(DART_WORDS.en[`dress_${one}`], one);
});

test("the hero wears what the player chose, and a scene keeps its own joke", () => {
  const plain = heroOf(undefined)("#e5383b", { mouth: "grin" });
  const own = heroOf(MINE)("#e5383b", { mouth: "grin" });
  assert.ok(own.includes(MINE.color) && own.includes(HERO_FACES.cool) && own.includes(HERO_HATS.viking) && !plain.includes(MINE.color));
  const scene = heroOf(MINE)("#e5383b", { eyes: "shut", hat: "<g id='hat'></g>" });
  assert.ok(scene.includes("id='hat'") && !scene.includes(HERO_HATS.viking) && !scene.includes(HERO_FACES.cool));
  // What this card doesn't know, and no word but a color gets into the picture.
  const odd = hero({ color: '"><script>', face: "of tomorrow", hat: "of tomorrow" });
  assert.ok(odd.includes("#e5383b") && odd.includes(HERO_FACES.happy) && !odd.includes("script"));
  // The evening and what is for good.
  const lives = [{}, { now: ["hot"] }, { now: ["plaster"] }, { now: ["sleepy"] }, { earned: ["cape"] }].map((more) => hero({ ...MINE, ...more }));
  assert.equal(new Set(lives).size, lives.length);
  assert.ok(!lives[3].includes(HERO_FACES.cool) && lives[3].includes(">Z<"));
  assert.doesNotMatch(lives.join(), /undefined|NaN/);
});

const profile = (name, more) => ({ name, legs_played: 3, legs_won: 1, dart: LOOK.dart, ...more });
const profilesOf = (...players) => ({ "sensor.player_profiles": { state: String(players.length), attributes: { players } } });
// An integration that keeps the darts, with what it was asked.
const integration = (own = {}) => {
  const asked = [];
  const callWS = async ({ type, ...message }) => {
    asked.push([type.slice(10), message]);
    if (type === "homedarts/dress_dart") own[message.name ?? message.seat] = message.dart ?? {};
    if (type !== "homedarts/darts") return {};
    const looks = message.players.map(({ name, dart }, index) => {
      const mine = dart ?? own[name ?? index + 1] ?? {};
      const first = { ...FIRST, color: KNOWN.color[index], earned: name === "Alex" ? ["cape"] : [] };
      return { dart: { ...first, ...mine, now: [] }, own: mine, first, known: name in own || (!name && index + 1 in own) };
    });
    return { players: looks };
  };
  return { own, callWS, dressed: () => asked.filter(([kind]) => kind === "dress_dart").map(([, { device_id: _, ...more }]) => more), asked };
};

test("a player's dart is dressed from the players card, only with what somebody chose", async () => {
  const board = integration({ Alex: { hat: "viking" }, Sam: {} });
  const states = profilesOf(profile("Alex", { dart: { ...MINE, now: [], earned: ["cape"] } }), profile("Sam"), profile("Kim", { dart: undefined }));
  const card = mount("homedarts-players-card", makeHass({ states, callWS: board.callWS, language: "de" }));
  const buttons = $$(card, ".profile .dress");
  // A profile without a dart, as in an old recording, has no button.
  assert.deepEqual(buttons.map((one) => one.getAttribute("aria-label")), ["Dart von Alex anziehen", "Dart von Sam anziehen"]);
  assert.ok(buttons[0].innerHTML.includes(MINE.color));
  buttons[0].click();
  let dialog = await opened(card);
  assert.equal(dialog.open, true);
  assert.deepEqual(chosen(dialog), { ...FIRST, color: KNOWN.color[0], hat: "viking" });
  assert.equal(dialog.querySelector("h2").textContent, "Der Dart von Alex");
  assert.equal(dialog.querySelectorAll("input").length, 24);
  assert.equal(dialog.querySelector("input[name=color]").getAttribute("aria-label"), "Rot");
  assert.equal(dialog.querySelectorAll(".lives li").length, 4);
  // The cape of this player is on the large one, and a choice is tried on at once.
  const before = dialog.querySelector(".picture").innerHTML;
  assert.ok(before.includes("#c1121f"));
  pick(dialog, "hat", "crown");
  assert.notEqual(dialog.querySelector(".picture").innerHTML, before);
  // The color is still that of the name.
  await done(dialog);
  assert.deepEqual(board.dressed(), [{ name: "Alex", dart: { hat: "crown" } }]);
  assert.equal(editor(card), null);
  // The dice changes every part.
  $(card, ".profile .dress").click();
  dialog = await opened(card);
  const last = chosen(dialog);
  dialog.querySelector(".dice").click();
  for (const part of ["color", "face", "hat"]) assert.notEqual(chosen(dialog)[part], last[part]);
  assert.equal(dialog.style.getPropertyValue("--flight"), chosen(dialog).color);
  // As in the beginning is no choice at all.
  dialog.querySelector(".first").click();
  await done(dialog);
  assert.deepEqual(board.dressed().at(-1), { name: "Alex", dart: null });
  // A tap beside a dart opens nothing, and neither does the preview of the card editor.
  $(card, ".profile").click();
  card.preview = true;
  $(card, ".profile .dress").click();
  await settle();
  assert.equal(editor(card), null);
});

test("whoever changes nothing leaves the editor without a trace, on every way", async () => {
  const board = integration({ Alex: { hat: "viking" } });
  const card = mount("homedarts-players-card", makeHass({ states: profilesOf(profile("Alex")), callWS: board.callWS }));
  const press = (key) => window.document.body.dispatchEvent(new window.KeyboardEvent("keydown", { key, bubbles: true, composed: true }));
  const heard = [];
  const hear = (event) => heard.push(event.key);
  window.addEventListener("keydown", hear);
  const ways = {
    done: (dialog) => done(dialog),
    close: (dialog) => dialog.querySelector(".close").click(),
    beside: (dialog) => dialog.dispatchEvent(new window.Event("click", { bubbles: true })),
    escape: () => press("Escape"),
  };
  for (const [way, go] of Object.entries(ways)) {
    $(card, ".dress").click();
    const dialog = await opened(card);
    // Only one at a time, and a tap or a key within it closes nothing.
    await openDresser(card, { shown: "Alex", look: LOOK, save: () => {} });
    assert.equal($$(card, ".dresser-host").length, 1);
    dialog.querySelector(".choices").click();
    press("a");
    assert.ok(dialog.open, way);
    if (way !== "done") pick(dialog, "hat", "chef");
    await go(dialog);
    assert.equal(editor(card), null, way);
  }
  // The Escape closed the editor alone: a scoreboard that fills the page never heard it.
  assert.ok(!heard.includes("Escape") && heard.includes("a"));
  press("Escape");
  assert.ok(heard.includes("Escape"));
  window.removeEventListener("keydown", hear);
  assert.deepEqual(board.dressed(), []);
});

test("what didn't work is said in the editor, which stays", async () => {
  let works = false;
  const { callWS } = integration({ Alex: {} });
  const flaky = async (message) => {
    if (message.type === "homedarts/dress_dart" && !works) throw new Error("away");
    return callWS(message);
  };
  const card = mount("homedarts-players-card", makeHass({ states: profilesOf(profile("Alex")), callWS: flaky }));
  $(card, ".dress").click();
  const dialog = await opened(card);
  pick(dialog, "hat", "chef");
  // A second tap while it is on its way changes nothing.
  await Promise.all([done(dialog), done(dialog)]);
  assert.equal(dialog.querySelector(".wrong").textContent, "That didn’t work. Try again.");
  works = true;
  await done(dialog);
  assert.equal(editor(card), null);
});

const newGame = async (board, { game = "501", options = ["off", "501", "killer", "checkout"] } = {}) => {
  const states = { ...READY, "select.practice_game": { state: "off", attributes: { options } } };
  const hass = makeHass({ states, callWS: board.callWS });
  const card = mount("homedarts-scoreboard-card", hass, {});
  $(card, ".lobby-toggle").click();
  const tap = async (action, value) => {
    $(card, `[data-lobby="${action}"]${value === undefined ? "" : `[data-value="${value}"]`}`).click();
    await settle();
  };
  await tap("game", game);
  const add = async (name) => {
    if (!name) return tap("guest");
    $(card, ".lobby-name").value = name;
    return tap("add-name");
  };
  const buttons = () => $$(card, ".lobby-player .dress");
  const dress = async (index, part, value) => {
    buttons()[index].click();
    const dialog = await opened(card);
    pick(dialog, part, value);
    await done(dialog);
    await settle();
  };
  return { card, hass, tap, add, buttons, dress };
};

test("the new game screen shows the darts of the game and dresses them", async () => {
  // Alex has a profile, Tom is new, and the guests play for the first time.
  const board = integration({ Alex: {} });
  const { card, hass, tap, add, buttons, dress } = await newGame(board);
  for (const name of ["Alex", "", "Tom", ""]) await add(name);
  buttons().forEach((button, index) => assert.ok(button.innerHTML.includes(KNOWN.color[index]), String(index)));
  assert.equal(buttons()[1].getAttribute("aria-label"), "Dress Player 2’s dart");
  await dress(0, "hat", "chef");
  // The integration knows Alex, and nobody else yet.
  assert.deepEqual(board.dressed(), [{ name: "Alex", dart: { hat: "chef" } }]);
  await dress(1, "color", "#ff6fae");
  await dress(2, "face", "cool");
  assert.equal(board.dressed().length, 1);
  assert.ok(buttons()[1].innerHTML.includes("#ff6fae"));
  // The dart goes along with its guest.
  await tap("up", 1);
  assert.ok(buttons()[0].innerHTML.includes("#ff6fae"));
  assert.ok(!buttons()[1].innerHTML.includes("#ff6fae"));
  await tap("start");
  await settle();
  assert.equal(hass.calls.at(-1)[1], "start_game");
  assert.deepEqual(board.dressed().slice(1), [
    { seat: 1, dart: { color: "#ff6fae" } },
    { name: "Tom", dart: { face: "cool" } },
  ]);
  assert.equal(card._lobby, null);
  card.hass = update(hass, {});
});

test("a guest of the evening keeps the dart in another seat, and whoever leaves takes it along", async () => {
  // The guest in the second seat has played already, with a dart of their own.
  const board = integration({ 2: { hat: "crown" }, Alex: {} });
  const { tap, add, buttons, dress } = await newGame(board);
  for (const name of ["Alex", "", ""]) await add(name);
  // It counts at once, also when no new game follows.
  await dress(1, "face", "cool");
  assert.deepEqual(board.dressed(), [{ seat: 2, dart: { hat: "crown", face: "cool" } }]);
  // Alex goes home, and both guests move up.
  await tap("remove", 0);
  assert.equal(buttons().length, 2);
  await tap("start");
  await settle();
  // The first dart for whoever sits in the second seat now is no choice of theirs.
  assert.deepEqual(board.dressed().slice(1), [
    { seat: 1, dart: { hat: "crown", face: "cool" } },
    { seat: 2, dart: null },
  ]);
});

test("nothing is told when nobody changed anything, and a start without an answer goes on", async () => {
  const board = integration({ 1: { hat: "crown" }, 2: {} });
  const same = await newGame(board);
  await same.add("");
  await same.add("");
  await same.tap("start");
  assert.deepEqual(board.dressed(), []);
  // An integration that says nothing: no dart, and the game starts all the same.
  const silent = { callWS: async () => Promise.reject(new Error("away")) };
  const quiet = await newGame(silent);
  await quiet.add("Tom");
  assert.deepEqual(quiet.buttons().map(({ tagName }) => tagName), ["SPAN"]);
  await quiet.tap("start");
  assert.equal(quiet.hass.calls.at(-1)[1], "start_game");
  // One that starts, but can't keep the dart.
  const { callWS } = integration();
  const half = await newGame({ callWS: async (message) => (message.type === "homedarts/dress_dart" ? Promise.reject(new Error("away")) : callWS(message)) });
  await half.add("");
  await half.dress(0, "hat", "chef");
  await half.tap("start");
  assert.equal(half.card._lobby, null);
});

test("whoever rests takes no color, a tournament plays in pairs, and the answer of yesterday counts no more", async () => {
  const board = integration();
  const playing = () => board.asked.filter(([kind]) => kind === "darts").at(-1)[1].playing;
  const { card, tap, add } = await newGame(board, { game: "checkout" });
  await add("Alex");
  await add("Sam");
  assert.equal(playing(), 1);
  await tap("game", "killer");
  assert.equal(playing(), 8);
  card._lobby.tournament = true;
  card._update();
  assert.equal(playing(), 0);
  // The screen closed while the question was on its way.
  await add("Kim");
  card._askedDarts = null;
  card._update();
  await tap("close");
  assert.equal(card._lobby, null);
});

test("a match that starts elsewhere closes the editor", async () => {
  const board = integration({ Alex: {} });
  const { card, add, buttons } = await newGame(board);
  await add("Alex");
  buttons()[0].click();
  const dialog = await opened(card);
  pick(dialog, "hat", "chef");
  card._lobby = null;
  card._update();
  assert.equal(editor(card), null);
  assert.deepEqual(board.dressed(), []);
});
