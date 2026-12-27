// The pictures of the games on the new game screen: ours, which the page loads with the first
// such screen, and those of a skin.
import assert from "node:assert/strict";
import { mock, test } from "node:test";

import { setParts } from "../../custom_components/homedarts/frontend/page.js";
import { $, $$, makeHass, mount, READY, settle, update } from "./dom.mjs";
import { ISSUES, look } from "./skins-browser.mjs";
import { drawPictures, GAME_PICTURES_CSS, gamePicture } from "../../custom_components/homedarts/frontend/game-pictures.js";
import { KNOWN_GAMES } from "../../custom_components/homedarts/frontend/games.js";
import { pictureOf } from "../../custom_components/homedarts/frontend/homedarts-pictures.js";

const { register, registry } = look;
const said = [];
for (const kind of ["info", "warn"]) mock.method(console, kind, (words) => said.push(words));

const choosing = (config = {}, options = ["off", "501", "killer", "bingo"]) => {
  const card = mount("homedarts-scoreboard-card", makeHass({ states: { ...READY, "select.practice_game": { state: "off", attributes: { options } } } }), config);
  $(card, ".lobby-cta").click();
  return card;
};
const picture = (card, game) => $(card, `.game[data-value="${game}"] > .game-picture`);
// Whether the picture of a game is ours.
const isOurs = (card, game) => {
  const root = document.createElement("div");
  root.innerHTML = `<svg>${pictureOf(game)}</svg>`;
  return (inside(card, game) ?? picture(card, game)).innerHTML === root.firstElementChild.innerHTML;
};
// What a picture of a skin shows, which is an element of its own.
const inside = (card, game) => picture(card, game).shadowRoot?.querySelector(".frame").firstElementChild;
const source = (card, game) => inside(card, game).getAttribute("src");

test("a screen without the file with the pictures keeps their places, and the next one asks again", async () => {
  const root = document.createElement("div");
  root.innerHTML = gamePicture("501") + gamePicture("golf");
  const load = mock.fn(async () => null);
  for (const asked of [1, 2]) {
    drawPictures(root, load);
    await settle();
    assert.equal(load.mock.callCount(), asked);
    assert.equal(root.querySelectorAll(".game-picture:empty").length, 2);
  }
  // One without a place for a picture asks for nothing.
  drawPictures(document.createElement("div"), load);
  assert.equal(load.mock.callCount(), 2);
});

test("the place of a picture is there before the pictures are", async () => {
  const card = choosing();
  assert.deepEqual($$(card, ".game").map((button) => button.textContent), ["501", "Killer", "bingo"]);
  for (const game of ["501", "killer", "bingo"]) {
    const place = picture(card, game);
    // The name beside it says it all, so a screen reader hears nothing of it.
    assert.deepEqual([place.localName, place.getAttribute("aria-hidden"), place.innerHTML], ["svg", "true", ""]);
    assert.equal(place.nextElementSibling.localName, "span");
  }
  const killer = picture(card, "killer");
  await settle();
  // Nothing was drawn anew for them, so whoever taps meanwhile hits what they see.
  assert.equal(picture(card, "killer"), killer);
  assert.equal(killer.innerHTML.length > 100, true);
  // The next drawing of the screen takes them over.
  const button = $(card, '.game[data-value="killer"]');
  button.click();
  assert.notEqual($(card, '.game[data-value="killer"]'), button);
  assert.equal(picture(card, "killer"), killer);
  assert.deepEqual($$(card, ".game > .game-picture").map((one) => one.dataset.picture), ["501", "killer", "bingo"]);
  assert.equal(picture(card, "bingo").innerHTML, picture(choosing({}, ["off", "newer"]), "newer").innerHTML);
  // From now on, a screen asks for nothing.
  const root = document.createElement("div");
  root.innerHTML = gamePicture("501");
  const load = mock.fn();
  drawPictures(root, load);
  assert.deepEqual([root.querySelectorAll(".game-picture:empty").length, load.mock.callCount()], [0, 0]);
});

test("a tap on the new game screen leaves the parts alone that it doesn't change", async () => {
  const card = choosing({}, ["off", ...KNOWN_GAMES]);
  await settle();
  const all = () => $$(card, ".lobby, .lobby *");
  // How many elements a tap builds or moves, which an old tablet gives their styles and places anew.
  const anew = (selector) => {
    const before = new Set(all());
    const buttons = new Set($$(card, ".game"));
    $(card, selector).click();
    const games = $$(card, ".game");
    assert.equal(games.length, KNOWN_GAMES.length);
    return [games.filter((game) => !buttons.has(game)).length, all().filter((one) => !before.has(one)).length];
  };
  const inGroup = (group) => $$(card, `.lobby-group.${group} .game`).length;
  // Whoever adds a player, opens the options or chooses how the game begins has the same games before them. With the
  // second player, a part comes that wasn't there.
  for (const selector of ['[data-lobby="guest"]', '[data-lobby="guest"]', '[data-lobby="more"]', '[data-lobby="in_mode"][data-value="double"]']) {
    const [games, elements] = anew(selector);
    assert.equal(games, 0, selector);
    assert.ok(elements < 60, `${selector}: ${elements}`);
  }
  // Another game: its group, and that of the one before.
  assert.equal(anew('.game[data-value="killer"]')[0], inGroup("x01") + inGroup("party"));
  assert.equal(anew('.game[data-value="golf"]')[0], inGroup("party"));
  assert.deepEqual($$(card, '.game[aria-pressed="true"]').map((game) => game.dataset.value), ["golf"]);
  assert.equal($$(card, ".lobby-rules").length, 1);
  assert.deepEqual($$(card, ".game-picture").filter((one) => !one.innerHTML), []);
});

test("a part that is the same stays in its place, whatever comes and goes around it", () => {
  const room = document.createElement("div");
  const show = (html) => {
    const next = document.createElement("div");
    next.innerHTML = html;
    const before = new Set(room.querySelectorAll("*"));
    setParts(room, next);
    assert.equal(room.innerHTML, html);
    return [...room.querySelectorAll("*")].filter((one) => !before.has(one)).map((one) => one.id);
  };
  const frame = (id, ...inside) => `<div id="${id}">${inside.join("")}</div>`;
  const [a, b, c, d] = ["a", "b", "c", "d"].map((id) => `<p id="${id}" data-part="${id}">${id}</p>`);
  assert.deepEqual(show(frame("all", a, b, c)), ["all", "a", "b", "c"]);
  assert.deepEqual(show(frame("all", a, b, c)), []);
  assert.deepEqual(show(frame("all", a, c)), []);
  assert.deepEqual(show(frame("all", d, a, b, c)), ["d", "b"]);
  assert.deepEqual(show(frame("all", a, b.replace("b<", "B<"), c, d)), ["b", "d"]);
  // One in another order comes anew.
  assert.deepEqual(show(frame("all", c, a)), ["a"]);
  // A frame in a frame, for which the same holds, and one that is another.
  assert.deepEqual(show(frame("all", c, frame("in", a, b), d)), ["in", "a", "b", "d"]);
  assert.deepEqual(show(frame("all", c, frame("in", b), d)), []);
  assert.deepEqual(show(frame("all", frame("in", b, a), d)), ["a"]);
  assert.deepEqual(show(frame("all", frame("on", b, a), d)), ["on", "b", "a"]);
  // What is no part and has none stays as well as long as all of it is the same.
  const line = (words) => `<p id="line">${words}</p>`;
  assert.deepEqual(show(frame("all", line("one"), d)), ["line"]);
  assert.deepEqual(show(frame("all", line("one"), a)), ["a"]);
  assert.deepEqual(show(frame("all", line("two"), a)), ["line"]);
  // Another screen, and none at all.
  assert.deepEqual(show(frame("other", d)), ["other", "d"]);
  assert.deepEqual(show(line("one")), ["line"]);
  assert.deepEqual(show(line("one")), ["line"]);
  assert.deepEqual(show(""), []);
  assert.deepEqual(show(a), ["a"]);
  assert.deepEqual(show(""), []);
});

test("every game has a picture of its own, made of the colors of the board alone", () => {
  const drawn = new Map(KNOWN_GAMES.map((game) => [game, pictureOf(game)]));
  assert.deepEqual(KNOWN_GAMES.filter((game) => pictureOf(game) === pictureOf("bingo")), [], "each needs a line in PICTURES of homedarts-pictures.js");
  assert.equal(new Set(drawn.values()).size, KNOWN_GAMES.length);
  // The name of a game comes from Home Assistant, and an object has names of its own.
  for (const name of ["constructor", "toString", ""]) assert.equal(pictureOf(name), pictureOf("bingo"));
  const kinds = new Set(["ink", "hit", "good", "gold", "dim", "ground"]);
  for (const [game, html] of drawn) {
    const root = document.createElement("div");
    root.innerHTML = `<svg>${html}</svg>`;
    const forms = [...root.querySelectorAll("path, circle, rect, ellipse")];
    assert.ok(forms.length > 1 && html.length < 4000, game);
    for (const form of forms) {
      const [kind, ...more] = form.getAttribute("class").replace("line ", "").split(" ");
      assert.ok(kinds.has(kind) && more.every((one) => one === "thick"), `${game}: ${form.getAttribute("class")}`);
      assert.equal(form.hasAttribute("fill") || form.hasAttribute("stroke") || form.hasAttribute("style"), false);
    }
    assert.doesNotMatch(html, /NaN|undefined/, game);
    // Everything lies on the plate.
    for (const [, x, y] of html.matchAll(/[ML](-?[\d.]+) (-?[\d.]+)/g)) {
      assert.ok(Math.min(x, y) >= 2 && Math.max(x, y) <= 46, `${game}: ${x} ${y}`);
    }
  }
});

test("each color of a picture is easy to tell from its plate, with the accent of any skin", () => {
  const channels = (color) => [1, 3, 5].map((from) => parseInt(color.slice(from, from + 2), 16));
  const luminance = (color) => {
    const [red, green, blue] = color.map((one) => (one / 255 <= 0.03928 ? one / 255 / 12.92 : ((one / 255 + 0.055) / 1.055) ** 2.4));
    return 0.2126 * red + 0.7152 * green + 0.0722 * blue;
  };
  const contrast = (one, other) => {
    const [low, high] = [luminance(one), luminance(other)].sort((a, b) => a - b);
    return (high + 0.05) / (low + 0.05);
  };
  const colors = Object.fromEntries(
    [...GAME_PICTURES_CSS.matchAll(/--picture-(\w+): (#\w{6});/g)].map(([, name, color]) => [name, channels(color)]).reverse()
  );
  const mixes = [...GAME_PICTURES_CSS.matchAll(/--picture-(\w+): color-mix\(in srgb, var\(--ad-own-accent, #f7b733\) (\d+)%, (#\w+)\)/g)];
  assert.deepEqual([Object.keys(colors).sort(), mixes.map(([, name]) => name)], [["dim", "gold", "good", "ground", "hit", "ink"], ["gold", "ground"]]);
  const tinted = (accent) =>
    mixes.map(([, name, share, other]) => {
      const with_ = channels(other.padEnd(7, "f"));
      return [name, channels(accent).map((one, at) => (one * share + with_[at] * (100 - share)) / 100)];
    });
  for (const accent of [null, "#000000", "#ffffff", "#ff0000", "#0000ff", "#00ff00", "#ffff00"]) {
    const { ground, ...drawn } = { ...colors, ...(accent && Object.fromEntries(tinted(accent))) };
    for (const [name, color] of Object.entries(drawn)) assert.ok(contrast(color, ground) >= 3, `${name} with ${accent}: ${contrast(color, ground)}`);
  }
});

test("a skin has pictures of its own, and ours beside them", async () => {
  said.length = 0;
  const id = register({
    from: "https://home.example/hacsfiles/test/test.js?hacstag=7",
    colors: { accent: "red" },
    pictures: { killer: "killer.svg", 501: "data:image/svg+xml,<svg/>" },
  });
  const card = choosing({ skin: id });
  await settle();
  assert.equal(source(card, "killer"), "https://home.example/hacsfiles/test/killer.svg?hacstag=7&v=1.0");
  assert.equal(source(card, "501"), "data:image/svg+xml,<svg/>");
  assert.deepEqual([inside(card, "killer").localName, inside(card, "killer").getAttribute("alt")], ["img", ""]);
  // The name beside it says it all.
  assert.equal(picture(card, "killer").getAttribute("aria-hidden"), "true");
  // A tap draws the screen anew, and leaves the picture as it is.
  const before = picture(card, "killer");
  const image = inside(card, "killer");
  $(card, '.game[data-value="killer"]').click();
  await settle();
  assert.deepEqual([picture(card, "killer"), inside(card, "killer")], [before, image]);
  assert.equal(isOurs(card, "bingo"), true);
  // Ours take a tint of its accent.
  const board = $(card, ".scoreboard");
  assert.equal(board.classList.contains("tinted"), true);
  card.setConfig({ skin: "standard" });
  assert.equal($(card, ".scoreboard").classList.contains("tinted"), false);
  assert.deepEqual(said, []);
});

test("a picture of a skin that doesn't load leaves its place to ours, until the skin comes back", async () => {
  said.length = 0;
  const id = register({ from: "https://home.example/local/test.js", pictures: { killer: "killer.svg", 501: "501.svg" } });
  const card = choosing({ skin: id });
  await settle();
  const other = picture(card, "501");
  const image = inside(card, "killer");
  image.onerror();
  assert.equal(isOurs(card, "killer"), true);
  // The others stay, and nobody asks for this one again with each tap.
  assert.equal(picture(card, "501"), other);
  $(card, '.game[data-value="501"]').click();
  assert.deepEqual([picture(card, "killer").localName, inside(card, "501").localName], ["svg", "img"]);
  assert.deepEqual(said, [`HomeDarts: the skin Test 1.0 didn't load the picture of killer. Report it at ${ISSUES}`]);
  // A tablet that wakes up has its Wi-Fi a moment later.
  card.hass = { ...card._hass, connected: false };
  card.hass = update({ ...card._hass, connected: true }, { "sensor.num_throws": "1" });
  card.hass = update(card._hass, { "sensor.num_throws": "2" });
  await settle();
  assert.equal(inside(card, "killer").localName, "img");
  inside(card, "killer").onerror();
  // Whoever makes the skin has mended it.
  register({ from: "https://home.example/local/test.js", pictures: { killer: "new.svg" } }, id);
  await settle();
  assert.match(source(card, "killer"), /new\.svg/);
});

test("the author of a skin hears what is wrong with its pictures", async () => {
  said.length = 0;
  const id = register({ pictures: { killer: "killer.svg", kiler: "killer.svg", 501: 7, "a new game": "x.svg" } });
  const card = choosing({ skin: id });
  await settle();
  for (const game of ["501", "killer"]) assert.equal(isOurs(card, game), true);
  const from = "HomeDarts: the skin Test 1.0: ";
  assert.deepEqual(said, [
    `${from}pictures.501 has to be the name of a file, or { still, moving } with the names of two`,
    `${from}pictures.kiler is no game of this HomeDarts, did you mean killer?`,
    `${from}pictures.a new game is no game of this HomeDarts`,
    `${from}the picture of killer can't be used: a file of a skin needs from: import.meta.url beside id`,
  ]);
  assert.equal(registry.known.get(id).issues, ISSUES);
});

test("ours show while a skin is on its way", async () => {
  const card = choosing({ skin: "comes-later" });
  assert.equal(picture(card, "killer").localName, "svg");
  await settle();
  register({ from: "https://home.example/local/test.js", pictures: { killer: "killer.svg" } }, "comes-later");
  await settle();
  assert.equal(inside(card, "killer").localName, "img");
});
