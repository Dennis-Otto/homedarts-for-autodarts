// The darts of the players: the same one as the integration has for a name, the editor that dresses
// them from the players card and the new game screen, and the hero of the stickers.
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { test } from "node:test";

import { $, $$, DEVICE, loadCards, makeHass, mount, READY, settle, text, update, window } from "./dom.mjs";
import { apart, dartByName, openDresser, TO_WEAR } from "../../custom_components/homedarts/frontend/dresser.js";
import { hero, HERO_FACES, HERO_HATS, heroOf } from "../../custom_components/homedarts/frontend/tricks/hero.js";
import { DART_WORDS } from "../../custom_components/homedarts/frontend/tricks/words.js";

await loadCards();

const KNOWN = JSON.parse(readFileSync(new URL("../fixtures/darts.json", import.meta.url), "utf8"));
const MINE = { color: "#8b5cf6", face: "cool", hat: "viking" };
const worn = ({ color, face, hat }) => ({ color, face, hat });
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
const opened = async (card) => {
  for (let turn = 0; turn < 50 && !$(card, ".dresser"); turn += 1) await settle();
  return $(card, ".dresser");
};

test("a name has the dart that the integration has for it, and there is as much to wear", () => {
  assert.deepEqual([TO_WEAR.color, TO_WEAR.face, TO_WEAR.hat], [KNOWN.colors, KNOWN.faces, KNOWN.hats]);
  for (const [name, dart] of Object.entries(KNOWN.names)) {
    const [guest, seat] = name.split("#");
    assert.deepEqual(worn(dartByName(guest === "" ? null : name, Number(seat))), dart, name);
  }
  // Those who play together, as well: no two have the same color without choosing it.
  const seat = (name) => (name[0] === "#" ? null : name);
  const together = Object.keys(KNOWN.names).slice(0, 8);
  // The guests of the table sit in the first two seats, and the order of the others doesn't matter.
  const seated = [...together.slice(6), ...together.slice(0, 6)].map((name, index) => ({ name: seat(name), dart: dartByName(seat(name), index + 1) }));
  const colors = apart(seated).map(({ color }) => color);
  assert.deepEqual([...colors.slice(2), ...colors.slice(0, 2)], KNOWN.together);
  assert.equal(new Set(colors).size, 8);
  // Whoever chose a color keeps it, and where all are taken, two have the same.
  const chosen = (color) => ({ name: "Alex", dart: { ...dartByName("Alex"), color, face: "cool", hat: "none" } });
  const sam = { name: "Sam", dart: dartByName("Sam") };
  const [one, two] = apart([chosen(sam.dart.color), sam]);
  assert.ok(one.color === sam.dart.color && two.color !== one.color);
  assert.equal(apart([...TO_WEAR.color.map(chosen), sam]).at(-1).color, sam.dart.color);
  // Every one of them is drawn, and the bot's besides.
  assert.deepEqual(Object.keys(HERO_FACES), [...KNOWN.faces, "robot"]);
  assert.deepEqual(Object.keys(HERO_HATS), [...KNOWN.hats, "antenna"]);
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

const profile = (name, more) => ({ name, legs_played: 3, legs_won: 1, ...more });
const profilesOf = (...players) => ({ "sensor.player_profiles": { state: String(players.length), attributes: { players } } });

test("everybody dresses a dart from the players card, and the first one comes back", async () => {
  const asked = [];
  const callWS = async (message) => {
    asked.push(message);
    return { dart: message.dart };
  };
  const states = profilesOf(profile("Alex", { dart: { ...MINE, now: [], earned: ["cape"] } }), profile("Sam"));
  const card = mount("homedarts-players-card", makeHass({ states, callWS, language: "de" }));
  const buttons = $$(card, ".profile .dress");
  assert.deepEqual(buttons.map((one) => one.getAttribute("aria-label")), ["Dart von Alex anziehen", "Dart von Sam anziehen"]);
  assert.ok(buttons[0].innerHTML.includes(MINE.color) && buttons[1].innerHTML.includes(dartByName("Sam").color));
  buttons[0].click();
  let dialog = await opened(card);
  assert.equal(dialog.open, true);
  assert.deepEqual(chosen(dialog), MINE);
  assert.equal(text(card, ".dresser h2"), "Der Dart von Alex");
  assert.equal(dialog.querySelectorAll("input").length, 24);
  assert.equal(dialog.querySelector("input[name=color]").getAttribute("aria-label"), "Rot");
  assert.equal(dialog.querySelectorAll(".lives li").length, 4);
  // The cape of this player is on the large one, and a choice is tried on at once.
  const before = dialog.querySelector(".picture").innerHTML;
  assert.ok(before.includes("#c1121f"));
  pick(dialog, "hat", "crown");
  assert.notEqual(dialog.querySelector(".picture").innerHTML, before);
  assert.equal(dialog.style.getPropertyValue("--flight"), MINE.color);
  // The dice changes every part.
  const last = chosen(dialog);
  dialog.querySelector(".dice").click();
  for (const part of ["color", "face", "hat"]) assert.notEqual(chosen(dialog)[part], last[part]);
  pick(dialog, "color", "#ffc21a");
  const mine = chosen(dialog);
  await done(dialog);
  assert.deepEqual(asked, [{ type: "homedarts/dress_dart", device_id: DEVICE, name: "Alex", dart: mine }]);
  assert.equal($(card, ".dresser"), null);
  // That of the name is none of one's own.
  $$(card, ".profile .dress")[1].click();
  dialog = await opened(card);
  pick(dialog, "hat", "chef");
  dialog.querySelector(".first").click();
  assert.deepEqual(chosen(dialog), worn(dartByName("Sam")));
  await done(dialog);
  assert.equal(asked[1].dart, null);
  // A tap beside a dart opens nothing, and neither does the card editor.
  $(card, ".profile").click();
  await settle();
  assert.equal($(card, ".dresser"), null);
  card.preview = true;
  assert.equal(await openDresser(card, { name: "Alex", shown: "Alex", dart: MINE }), null);
});

test("what didn't work is said in the editor, which stays", async () => {
  let works = false;
  const callWS = async ({ dart }) => {
    if (!works) throw new Error("away");
    return { dart };
  };
  const card = mount("homedarts-players-card", makeHass({ states: profilesOf(profile("Alex")), callWS }));
  $(card, ".dress").click();
  const dialog = await opened(card);
  // Only one at a time.
  assert.equal(await openDresser(card, { name: "Alex", shown: "Alex", dart: MINE }), null);
  const saving = done(dialog);
  // A second tap while it is on its way changes nothing.
  await Promise.all([saving, done(dialog)]);
  assert.equal(dialog.querySelector(".wrong").textContent, "That didn’t work. Try again.");
  works = true;
  await done(dialog);
  assert.equal($(card, ".dresser"), null);
});

test("the new game screen dresses the players and the guests", async () => {
  const asked = [];
  const callWS = async (message) => {
    if (message.type !== "homedarts/dress_dart") return {};
    asked.push(message);
    return { dart: { ...(message.dart ?? dartByName(message.name ?? null, message.seat)), now: [], earned: [] } };
  };
  const dressed = { ...MINE, color: "#2a9d5b" };
  const evening = { players: [{ key: "2", guest: 1, player: 2, dart: dressed }, null] };
  const states = {
    ...READY,
    ...profilesOf(profile("Alex", { dart: MINE })),
    "sensor.practice_remaining": { state: "unknown", attributes: { evening } },
    "select.practice_game": { state: "off", attributes: { options: ["off", "501"] } },
  };
  const hass = makeHass({ states, callWS });
  const card = mount("homedarts-scoreboard-card", hass, {});
  $(card, ".lobby-toggle").click();
  $(card, '[data-lobby="game"][data-value="501"]').click();
  const guest = () => $(card, '[data-lobby="guest"]').click();
  while ($$(card, ".lobby-player").length < 3) guest();
  card._lobby.players[0] = "Alex";
  card._update();
  const buttons = () => $$(card, ".lobby-player .dress");
  assert.ok(buttons()[0].innerHTML.includes(MINE.color));
  assert.ok(buttons()[1].innerHTML.includes(dressed.color));
  assert.ok(buttons()[2].innerHTML.includes(dartByName(null, 3).color));
  assert.equal(buttons()[2].getAttribute("aria-label"), "Dress Player 3’s dart");
  buttons()[2].click();
  let dialog = await opened(card);
  assert.equal(text(card, ".dresser h2"), "Player 3’s dart");
  const other = TO_WEAR.color.find((color) => color !== dartByName(null, 3).color);
  pick(dialog, "color", other);
  await done(dialog);
  assert.deepEqual([asked[0].seat, asked[0].name, asked[0].dart.color], [3, undefined, other]);
  // Before the first dart, only this screen knows it.
  assert.ok(buttons()[2].innerHTML.includes(other));
  buttons()[0].click();
  dialog = await opened(card);
  await done(dialog);
  assert.equal(asked[1].name, "Alex");
  card.hass = update(hass, profilesOf(profile("Alex", { dart: { ...MINE, color: "#e5383b" } })));
  assert.ok(buttons()[0].innerHTML.includes("#e5383b"));
});
