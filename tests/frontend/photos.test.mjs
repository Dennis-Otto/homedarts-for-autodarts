// The photos of the players: fetched with the login and shown where the picture of a person shows, and how somebody
// chooses, takes, cuts and removes one in the dialog of the nickname.

import assert from "node:assert/strict";
import { afterEach, beforeEach, test } from "node:test";

import { $, $$, entityId, loadCards, makeHass, mount, READY, settle, text, update, window } from "./dom.mjs";
import { COMING, personLinks } from "../../custom_components/homedarts/frontend/entities.js";
import { lobbyChange } from "../../custom_components/homedarts/frontend/lobby.js";
import { PHOTO_SIDE, photoPlace } from "../../custom_components/homedarts/frontend/photo-field.js";
import { photoReady, photoUrl } from "../../custom_components/homedarts/frontend/photos.js";
import { microphone } from "./microphone.mjs";

await loadCards();

const PICTURE = "/api/image/serve/alex/512x512";
const { createObjectURL, revokeObjectURL } = URL;
// A token of its own for each photo, as a page keeps what it has fetched.
let photos = 0;
const token = () => `photo${String((photos += 1)).padStart(17, "0")}`;
// What the page has drawn on a canvas, and which addresses of files it has given back.
let drawn = [];
let returned = [];

beforeEach(() => {
  drawn = [];
  returned = [];
  URL.createObjectURL = (blob) => `blob:${blob.name}`;
  URL.revokeObjectURL = (address) => returned.push(address);
  // The pictures of a test by the names of their files, in pixels; none that a browser can't read.
  globalThis.Image = class {
    async decode() {
      const [, wide, high] = this.src.match(/(\d+)x(\d+)/) ?? [];
      if (!wide) throw new Error("EncodingError");
      Object.assign(this, { naturalWidth: Number(wide), naturalHeight: Number(high) });
    }
  };
  window.HTMLCanvasElement.prototype.getContext = function getContext() {
    const canvas = this;
    return {
      setTransform: () => (drawn = drawn.filter(([one]) => one !== canvas)),
      fillRect() {},
      translate: (...by) => drawn.push([canvas, "translate", ...by]),
      rotate: (by) => drawn.push([canvas, "rotate", by]),
      scale: (by) => drawn.push([canvas, "scale", by]),
      drawImage: (image, ...at) => drawn.push([canvas, "image", ...at]),
      measureText: () => ({ width: 0 }),
    };
  };
  window.HTMLCanvasElement.prototype.toDataURL = (type, quality) => `data:${type};base64,${quality}`;
  // A browser takes a stream of its own alone, and a test has none.
  Object.defineProperty(window.HTMLVideoElement.prototype, "srcObject", { configurable: true, writable: true, value: null });
  window.HTMLCanvasElement.prototype.setPointerCapture = () => {};
});
afterEach(() => {
  Object.assign(URL, { createObjectURL, revokeObjectURL });
  delete globalThis.Image;
  window.isSecureContext = false;
});

// Home Assistant with these players and photos. It gives every photo to whoever is signed in, but for the `lost` ones.
function house({ photos: kept = {}, players = [], people = {}, lost = [], game = {}, ...more } = {}) {
  const home = { asked: [], wishes: [], answers: [] };
  home.hass = makeHass({
    states: {
      ...READY,
      ...game,
      "select.practice_game": { state: "501", attributes: { options: ["501", "cricket"] } },
      "sensor.player_profiles": { state: String(players.length), attributes: { players, ...(kept && { photos: kept }) } },
    },
    callWS: async ({ type, device_id: _, ...wanted }) => {
      if (type === "homedarts/nicknames") return { players: wanted.players.map(() => ({ nickname: null, fresh: false })) };
      if (type === "homedarts/birthday") return { birthday: "", today: false, spared: false };
      if (type === "homedarts/voice_packs") return { packs: [] };
      if (type !== "homedarts/photo") return {};
      home.wishes.push(wanted);
      const answer = home.answers.shift() ?? { photo: wanted.photo && token() };
      if (answer instanceof Error || answer.code) throw answer;
      return answer;
    },
    ...more,
  });
  for (const [id, state] of Object.entries(people)) home.hass.states[id] = { entity_id: id, ...state };
  home.hass.fetchWithAuth = async (address) => {
    home.asked.push(address);
    if (lost.some((one) => address.endsWith(one))) return { ok: false };
    return { ok: true, blob: async () => ({ name: address.split("/").pop() }) };
  };
  return home;
}

const profilesOf = ({ hass }) => hass.states[entityId("sensor.player_profiles")];
const avatars = (card, selector) => $$(card, `${selector} .avatar`).map((image) => image.getAttribute("src"));
const arrive = async () => {
  await settle();
  await new Promise((resolve) => setTimeout(resolve, 50));
};

// A test that ends once the cards have drawn the last photo.
const photoTest = (name, body) =>
  test(name, async () => {
    await body();
    await arrive();
  });

// On the cards -------------------------------------------------------------------------------------------------------

photoTest("a photo shows before the picture of the person, in the players card and in a new game", async () => {
  const [alex, sam] = [token(), token()];
  const players = [
    { name: "Alex", person: "person.alex", legs_played: 2, legs_won: 1 },
    { name: "Kim", person: "person.kim", legs_played: 2, legs_won: 1 },
    { name: "Sam", person: null, legs_played: 1, legs_won: 0 },
  ];
  const person = { state: "home", attributes: { entity_picture: PICTURE } };
  const home = house({ photos: { ALEX: alex, Sam: sam }, players, people: { "person.alex": person, "person.kim": person } });
  const card = mount("homedarts-players-card", home.hass);
  // While it is on its way, nothing shows in its place, also not the other picture.
  assert.deepEqual(avatars(card, ".profile-name"), [COMING, PICTURE, COMING]);
  await arrive();
  assert.deepEqual(avatars(card, ".profile-name"), [`blob:${alex}`, PICTURE, `blob:${sam}`]);
  assert.deepEqual(home.asked, [`/api/homedarts/photo/${alex}`, `/api/homedarts/photo/${sam}`]);
  // The page keeps it, for this card and for any other one.
  const board = mount("homedarts-scoreboard-card", home.hass);
  $(board, ".lobby-toggle").click();
  await settle();
  assert.deepEqual(avatars(board, ".lobby").sort(), [PICTURE, `blob:${alex}`, `blob:${sam}`].sort());
  assert.equal(home.asked.length, 2);
  // Another photo has another token. A card that has left the page is drawn no more.
  const next = token();
  card.remove();
  card.hass = update(home.hass, { "sensor.player_profiles": { state: "3", attributes: { players, photos: { Alex: next } } } });
  await arrive();
  assert.deepEqual(avatars(card, ".profile-name"), [COMING, PICTURE]);
  document.body.append(card);
  card._update();
  assert.deepEqual(avatars(card, ".profile-name"), [`blob:${next}`, PICTURE]);
});

photoTest("a photo that comes in the middle of a game shows at once, also on a scoreboard that was away", async () => {
  const [alex, sam] = [token(), token()];
  const players = ["Alex", "Sam"].map((name) => ({ name, person: null }));
  const scores = players.map(({ name }, index) => ({ player: index + 1, name, remaining: 501, legs: 0, sets: 0 }));
  const leg = { "sensor.practice_remaining": { state: "501", attributes: { game: 501, player: 1, name: "Alex", scores } } };
  const game = (photos) => house({ photos, players, game: leg }).hass;
  const card = mount("homedarts-scoreboard-card", game({ Alex: alex }));
  assert.deepEqual(avatars(card, ".player .name"), [COMING]);
  await arrive();
  assert.deepEqual(avatars(card, ".player .name"), [`blob:${alex}`]);
  card.remove();
  document.body.append(card);
  card.hass = game({ Alex: alex, Sam: sam });
  await arrive();
  assert.deepEqual(avatars(card, ".player .name"), [`blob:${alex}`, `blob:${sam}`]);
  // A stream goes out to everybody: its overlay shows none.
  const stream = mount("homedarts-scoreboard-card", game({ Alex: alex }), { overlay: "transparent" });
  await arrive();
  assert.match(text(stream, ".main"), /Alex/);
  assert.deepEqual(avatars(stream, ""), []);
});

photoTest("nothing on a tile moves for a photo that arrives, and a skin has none until then", async () => {
  const alex = token();
  const scores = [{ player: 1, name: "Alex", remaining: 501, legs: 0, sets: 0 }];
  const leg = { "sensor.practice_remaining": { state: "501", attributes: { game: 501, player: 1, name: "Alex", scores } } };
  const card = mount("homedarts-scoreboard-card", house({ photos: { Alex: alex }, players: [{ name: "Alex", person: null }], game: leg }).hass);
  const seen = [];
  const draw = (middle, { ui }) => seen.push([middle.ui.avatar("Alex"), ui.avatar("Alex")]);
  card._look = new Proxy({ draw, due: false }, { get: (look, key) => (key in look ? look[key] : () => null) });
  card._update();
  const shape = () => $(card, ".players").outerHTML.replaceAll(/src="[^"]*"/g, "");
  const before = shape();
  assert.match(before, /class="face"/);
  await arrive();
  card._update();
  assert.equal(shape(), before);
  assert.deepEqual([seen[0], seen.at(-1)], [[null, null], [`blob:${alex}`, `blob:${alex}`]]);
  card._look = null;
});

photoTest("large details take the room of the large face, and the small one stands before the name", async () => {
  const alex = token();
  const scores = [{ player: 1, name: "Alex", remaining: 501, legs: 0, sets: 0, average: 60.1 }];
  const leg = { "sensor.practice_remaining": { state: "501", attributes: { game: 501, player: 1, name: "Alex", scores } } };
  const { hass } = house({ photos: { Alex: alex }, players: [{ name: "Alex", person: null }], game: leg });
  const faces = {};
  for (const details of ["normal", "large", "very_large"]) {
    const card = mount("homedarts-scoreboard-card", hass, { details });
    await arrive();
    card._update();
    faces[details] = [$$(card, ".player .face").length, avatars(card, ".player")];
  }
  const small = [0, [`blob:${alex}`]];
  assert.deepEqual(faces, { normal: [1, [`blob:${alex}`]], large: small, very_large: small });
});

photoTest("only the photos of those on the screen are fetched, and home is still where the person is", async () => {
  const [alex, sam] = [token(), token()];
  const home = house({ photos: { Alex: alex, Sam: sam }, players: [{ name: "Alex", person: "person.alex" }], people: { "person.alex": { state: "home", attributes: {} } } });
  const links = personLinks(home.hass, profilesOf(home));
  assert.deepEqual([links.get("alex").home, links.get("alex").person, links.get("sam").home, links.get("sam").person], [true, "person.alex", false, null]);
  assert.deepEqual(home.asked, []);
  assert.equal(links.get("sam").picture, COMING);
  assert.deepEqual(home.asked, [`/api/homedarts/photo/${sam}`]);
  assert.equal(await photoReady(home.hass, sam), `blob:${sam}`);
  assert.equal(links.get("sam").picture, `blob:${sam}`);
});

test("without the photo, the picture of the person shows, and a minute later the page asks again", async (t) => {
  t.mock.timers.enable({ apis: ["Date", "setTimeout"] });
  const lost = token();
  const home = house({ photos: { Alex: lost, Sam: lost }, lost: [lost], players: [{ name: "Alex", person: "person.alex" }], people: { "person.alex": { state: "home", attributes: { entity_picture: PICTURE } } } });
  const links = personLinks(home.hass, profilesOf(home));
  assert.equal(links.get("alex").picture, COMING);
  assert.equal(await photoReady(home.hass, lost), "");
  assert.deepEqual([links.get("alex").picture, links.get("sam").picture, home.asked.length], [PICTURE, null, 1]);
  t.mock.timers.tick(60_000);
  // The other picture stays while it does.
  assert.deepEqual([links.get("alex").picture, home.asked.length], [PICTURE, 2]);
  assert.equal(await photoReady(home.hass, lost), "");
});

photoTest("what is no token is asked of nobody", async () => {
  const home = house();
  for (const wrong of ["", "../../secrets.yaml", `${token()}/x`, null, 5]) {
    assert.deepEqual([photoUrl(home.hass, wrong), await photoReady(home.hass, wrong)], ["", ""]);
  }
  assert.deepEqual(home.asked, []);
  // An integration that says something else than photos has none.
  for (const wrong of [null, "x", 5]) {
    assert.equal(personLinks(home.hass, { attributes: { photos: wrong } }).size, 0);
  }
});

// The dialog ---------------------------------------------------------------------------------------------------------

const lobby = async (home, choice = [["add", "Lisa"], ["guest"]]) => {
  const card = mount("homedarts-scoreboard-card", home.hass);
  $(card, ".lobby-toggle").click();
  for (const [action, value] of choice) card._lobby = lobbyChange(card._lobby, action, value);
  card._update();
  await settle();
  return card;
};
const opens = async (card, seat = 0) => {
  $(card, `.nick[data-value="${seat}"]`).click();
  await settle();
  return $(card, ".nick-dialog");
};
const buttons = (dialog) => [...dialog.querySelectorAll(".photo button")].map((button) => button.dataset.photo);
const taps = async (dialog, what) => {
  dialog.querySelector(`[data-photo="${what}"]`).click();
  await settle();
};
const chooses = async (dialog, name) => {
  const input = dialog.querySelector(".photo input[type=file]");
  Object.defineProperty(input, "files", { configurable: true, value: name ? [{ name }] : [] });
  input.dispatchEvent(new window.Event("change", { bubbles: true }));
  await settle();
};
const says = (dialog) => dialog.querySelector(".photo-error").textContent;
const waits = (dialog) => [...dialog.querySelectorAll("form > .controls button")].map((button) => button.disabled);
const canvas = (dialog) => dialog.querySelector(".photo canvas");
// Where the picture lies: the way from the middle, the turn and the size.
const lies = (dialog) => {
  const [, [, , x, y], [, , turn], [, , size]] = [null, ...drawn.filter(([one]) => one === canvas(dialog))];
  return { x: Math.round(x - PHOTO_SIDE / 2), y: Math.round(y - PHOTO_SIDE / 2), turn: Math.round((turn * 2) / Math.PI), size };
};
const point = (dialog, type, id, x, y) => canvas(dialog).dispatchEvent(Object.assign(new window.Event(type, { bubbles: true }), { pointerId: id, clientX: x, clientY: y }));

photoTest("the dialog of a player has the photo, the nickname and the birthday, below the name", async () => {
  const card = await lobby(house());
  const dialog = await opens(card);
  assert.equal(dialog.querySelector("h2").textContent, "Lisa");
  assert.deepEqual([...dialog.querySelectorAll("form h3")].map((title) => title.textContent), ["Photo", "Nickname", "Birthday"]);
  assert.deepEqual([...dialog.querySelectorAll("[role=group]")].map((part) => part.getAttribute("aria-labelledby")), ["photo-title", "nick-part", "birthday-title"]);
  // Having no nickname belongs to the nickname, and what went wrong stands beside *Done*, which stays in sight.
  assert.ok(dialog.querySelector('.nick-part [data-nick="none"]'));
  assert.deepEqual([...dialog.querySelector("form > .controls").children].map((one) => one.className), ["manage-error", "action primary"]);
  // The keyboard of a phone doesn't come before somebody wants to type.
  const field = dialog.querySelector("input[type=text]");
  assert.equal(card.shadowRoot.activeElement, dialog.querySelector("h2"));
  field.value = "The Lamp";
  field.focus();
  assert.deepEqual([field.selectionStart, field.selectionEnd], [0, 8]);
  dialog.close();
  // A guest has no photo, and the nickname is all that somebody can have come for.
  const guest = await opens(card, 1);
  assert.deepEqual([guest.querySelector('[data-place="photo"]').children.length, card.shadowRoot.activeElement.type], [0, "text"]);
});

photoTest("the voice of a player has its place between the nickname and the birthday, and stays while a photo comes", async () => {
  const home = house();
  const { callWS } = home.hass;
  let [voice, tell] = [""];
  const told = new Promise((resolve) => (tell = resolve));
  home.hass.callWS = async ({ type, ...wanted }) => {
    if (type !== "homedarts/own_caller") return callWS({ type, ...wanted });
    await told;
    voice = wanted.pack ?? voice;
    return { pack: voice, voices: [{ pack: "cori", language: "en" }] };
  };
  const card = await lobby(home);
  const dialog = await opens(card);
  const titles = () => [...dialog.querySelectorAll("form h3")].map((title) => title.textContent);
  // Nothing moves below a finger: the birthday comes with the voices, which take a moment longer.
  assert.deepEqual(titles(), ["Photo", "Nickname"]);
  tell();
  await settle();
  assert.deepEqual(titles(), ["Photo", "Nickname", "Own caller", "Birthday"]);
  const select = dialog.querySelector(".own-caller select");
  select.value = "cori";
  select.dispatchEvent(new window.Event("change", { bubbles: true }));
  await settle();
  await chooses(dialog, "800x600.jpg");
  await taps(dialog, "use");
  assert.deepEqual([voice, select.value, home.wishes], ["cori", "cori", [{ name: "Lisa", photo: "0.92" }]]);
  assert.deepEqual([buttons(dialog), dialog.inert], [["choose", "remove"], false]);
});

photoTest("somebody chooses a photo, moves the face into the circle, and the page sends a small square", async () => {
  const home = house();
  const card = await lobby(home);
  const dialog = await opens(card);
  assert.match(text(card, ".photo .muted"), /^Ask Lisa first, and for a child the parents\./);
  assert.deepEqual(buttons(dialog), ["choose"]);
  let opened = 0;
  dialog.querySelector("input[type=file]").addEventListener("click", () => (opened += 1));
  await taps(dialog, "choose");
  assert.equal(opened, 1);
  // The browser tells of a file twice.
  dialog.querySelector("input[type=file]").dispatchEvent(new window.Event("input", { bubbles: true }));
  // A dialog of files that somebody left changes nothing.
  await chooses(dialog, null);
  assert.deepEqual([buttons(dialog), waits(dialog)], [["choose"], [false]]);

  // Four thousand pixels are more than an old tablet likes to move.
  await chooses(dialog, "4000x3000.jpg");
  assert.deepEqual(returned, ["blob:4000x3000.jpg"]);
  assert.deepEqual(drawn[0].slice(1), ["image", 0, 0, 1333, 1000]);
  assert.deepEqual([buttons(dialog), waits(dialog)], [["use", "turn", "cancel"], [true]]);
  assert.equal(card.shadowRoot.activeElement, canvas(dialog));
  assert.deepEqual(lies(dialog), { x: 0, y: 0, turn: 0, size: 0.4 });
  // An arrow moves it, as far as the picture goes, and no other key does.
  const press = (key) => canvas(dialog).dispatchEvent(new window.KeyboardEvent("keydown", { key, bubbles: true, cancelable: true }));
  press("ArrowRight");
  press("ArrowUp");
  press("x");
  assert.deepEqual(lies(dialog), { x: 16, y: 0, turn: 0, size: 0.4 });
  // So does a finger, by as much as it moves on the screen, where the square has half its size.
  canvas(dialog).getBoundingClientRect = () => ({ width: PHOTO_SIDE / 2 });
  point(dialog, "pointermove", 1, 5, 5);
  point(dialog, "pointerdown", 1, 100, 100);
  point(dialog, "pointermove", 2, 150, 150);
  point(dialog, "pointermove", 1, 110, 100);
  point(dialog, "pointerup", 1, 110, 100);
  point(dialog, "pointermove", 1, 0, 0);
  assert.deepEqual(lies(dialog), { x: 36, y: 0, turn: 0, size: 0.4 });
  // Going into the picture keeps the middle of the circle.
  const zoom = dialog.querySelector("input[type=range]");
  zoom.value = "2";
  zoom.dispatchEvent(new window.Event("input", { bubbles: true }));
  assert.deepEqual(lies(dialog), { x: 72, y: 0, turn: 0, size: 0.8 });
  await taps(dialog, "turn");
  assert.deepEqual(lies(dialog), { x: 0, y: 72, turn: 1, size: 0.8 });
  await taps(dialog, "use");
  assert.deepEqual(home.wishes, [{ name: "Lisa", photo: "0.92" }]);
  assert.deepEqual([buttons(dialog), waits(dialog)], [["choose", "remove"], [false]]);
  assert.equal(dialog.querySelector(".photo img").getAttribute("alt"), "Photo of Lisa");
  assert.match(dialog.querySelector(".photo img").getAttribute("src"), /^blob:photo0/);
  // Whoever does something else there sends no photo.
  dialog.querySelector("input[type=text]").dispatchEvent(new window.Event("input", { bubbles: true }));
  dialog.querySelector(".photo h3").click();
  dialog.querySelector(".photo h3").dispatchEvent(new window.Event("pointerdown", { bubbles: true }));
  await taps(dialog, "remove");
  assert.deepEqual(home.wishes[1], { name: "Lisa", photo: null });
  assert.deepEqual([buttons(dialog), dialog.querySelector(".photo img")], [["choose"], null]);
});

test("a picture always fills the square, however it lies", () => {
  for (const [wide, high] of [[1000, 1000], [3000, 1000], [1000, 1333]]) {
    for (const turns of [0, 1, 2, 3]) {
      for (const zoom of [1, 3]) {
        const { scale, x, y } = photoPlace({ wide, high, zoom, turns, x: 9999, y: -9999 });
        const [across, down] = turns % 2 ? [high, wide] : [wide, high];
        assert.ok(Math.abs((across * scale) / 2 - x - PHOTO_SIDE / 2) < 1e-6 && Math.abs((down * scale) / 2 + y - PHOTO_SIDE / 2) < 1e-6);
      }
    }
  }
});

photoTest("what can't be read or kept says so, and the photo from before stays", async () => {
  const before = token();
  const home = house({ photos: { lisa: before } });
  const dialog = await opens(await lobby(home));
  assert.equal(dialog.querySelector(".photo img").getAttribute("src"), `blob:${before}`);
  // Also a drawing that has no size.
  for (const wrong of ["words.txt", "0x0.svg"]) {
    await chooses(dialog, wrong);
    assert.deepEqual([says(dialog), buttons(dialog)], ["The browser can't read this file as a photo. Choose another one, such as a JPEG.", ["choose", "remove"]]);
  }
  await chooses(dialog, "300x500.png");
  assert.equal(says(dialog), "");
  home.answers.push({ code: "photos_full" }, new Error("timeout"));
  await taps(dialog, "use");
  assert.equal(says(dialog), "This home keeps no more than 200 photos. Remove one first.");
  await taps(dialog, "use");
  const error = dialog.querySelector(".manage-error");
  assert.deepEqual([says(dialog), error.hidden, error.textContent], ["", false, "That did not work. Try again."]);
  assert.deepEqual(buttons(dialog), ["use", "turn", "cancel"]);
  await taps(dialog, "cancel");
  assert.deepEqual([buttons(dialog), waits(dialog)], [["choose", "remove"], [false]]);
  assert.equal(home.wishes.length, 2);
});

photoTest("under https, the page takes the photo itself, and no camera stays open", async () => {
  const camera = microphone();
  const home = house();
  const card = await lobby(home);
  const dialog = await opens(card);
  assert.deepEqual(buttons(dialog), ["choose", "camera"]);
  await taps(dialog, "camera");
  const video = dialog.querySelector("video");
  assert.deepEqual([buttons(dialog), waits(dialog), video.muted], [["take", "cancel"], [true], true]);
  // Before the first picture, there is nothing to take.
  Object.defineProperty(video, "videoWidth", { configurable: true, value: 0 });
  assert.ok(video.srcObject);
  await taps(dialog, "take");
  assert.deepEqual([buttons(dialog), camera.stopped], [["take", "cancel"], 0]);
  Object.defineProperties(video, { videoWidth: { value: 1280 }, videoHeight: { value: 720 } });
  await taps(dialog, "take");
  assert.deepEqual([buttons(dialog), camera.stopped], [["use", "turn", "cancel"], 1]);
  assert.deepEqual(drawn[0].slice(1), ["image", 0, 0, 1280, 720]);
  await taps(dialog, "cancel");
  await taps(dialog, "camera");
  await taps(dialog, "cancel");
  assert.equal(camera.stopped, 2);
  await taps(dialog, "camera");
  dialog.close();
  assert.equal(camera.stopped, 3);
  // Whoever is gone before it opens finds it closed.
  let opened;
  camera.asks = new Promise((resolve) => (opened = resolve));
  const again = await opens(card);
  await taps(again, "camera");
  again.close();
  opened();
  await settle();
  assert.equal(camera.stopped, 4);
});

// The two cards with the dialog, each with it open.
const withDialog = {
  scoreboard: async (home) => {
    const card = await lobby(home);
    return [card, await opens(card)];
  },
  players: async (home) => {
    const card = mount("homedarts-players-card", home.hass);
    card._menu = "Lisa";
    await card._openNick();
    return [card, $(card, ".nick-dialog")];
  },
};
const lisa = { players: [{ name: "Lisa", person: null, legs_played: 1, legs_won: 1 }] };
// What takes the dialog off the page without anybody closing it.
const leaves = {
  "the card leaves the page": (card) => card.remove(),
  "the card gets other settings": (card) => card.setConfig({ ...card._ownConfig }),
  "the board is gone": (card) => (card.hass = { ...card._hass, devices: {}, entities: {} }),
};
for (const [name, open] of Object.entries(withDialog)) {
  for (const [what, leave] of Object.entries(leaves)) {
    photoTest(`no camera stays open when ${what}: ${name}`, async () => {
      const camera = microphone();
      const [card, dialog] = await open(house(lisa));
      // A browser that draws nothing, as the page is hidden, doesn't tell that a dialog has closed.
      dialog.close = () => {};
      await taps(dialog, "camera");
      assert.equal(camera.stopped, 0);
      leave(card);
      assert.equal(camera.stopped, 1);
      assert.ok(!dialog.isConnected);
    });
  }
  photoTest(`no camera opens after the card has left the page: ${name}`, async () => {
    const camera = microphone();
    let opened;
    camera.asks = new Promise((resolve) => (opened = resolve));
    const [card, dialog] = await open(house(lisa));
    await taps(dialog, "camera");
    card.remove();
    assert.equal($(card, ".nick-dialog"), null);
    opened();
    await settle();
    assert.equal(camera.stopped, 1);
  });
  photoTest(`the camera ends with the page, and what is cut stays: ${name}`, async () => {
    const camera = microphone();
    const hides = () => window.dispatchEvent(new window.Event("pagehide"));
    const [, dialog] = await open(house(lisa));
    await taps(dialog, "camera");
    hides();
    // A page that comes back shows the dialog as it began.
    assert.deepEqual([buttons(dialog), waits(dialog), camera.stopped], [["choose", "camera"], [false], 1]);
    await chooses(dialog, "300x500.png");
    hides();
    assert.deepEqual(buttons(dialog), ["use", "turn", "cancel"]);
    await taps(dialog, "cancel");
    // One that is still to open as well.
    let opened;
    camera.asks = new Promise((resolve) => (opened = resolve));
    await taps(dialog, "camera");
    hides();
    opened();
    await settle();
    assert.deepEqual([buttons(dialog), camera.stopped], [["choose", "camera"], 2]);
    // The page forgets a dialog that is closed.
    dialog.close();
    dialog.querySelector(".photo").innerHTML = "";
    hides();
    assert.equal(dialog.querySelector(".photo").innerHTML, "");
  });
}

photoTest("photos of a newer version say why none can come or go", async () => {
  const home = house({ photos: {} });
  const dialog = await opens(await lobby(home));
  home.answers.push({ code: "photos_locked" });
  await chooses(dialog, "300x500.png");
  await taps(dialog, "use");
  assert.match(says(dialog), /^HomeDarts can't read the photos at the moment/);
  assert.ok(dialog.querySelector(".manage-error").hidden);
});

photoTest("whoever deletes or merges a player hears that the photo goes at every board", async () => {
  const players = ["Lisa", "Kim"].map((name) => ({ name, person: null, legs_played: 1, legs_won: 1 }));
  const card = mount("homedarts-players-card", house({ players, user: { id: "8f1c", is_admin: true } }).hass);
  const says = { delete: "A photo goes as well, at every board.", merge: "A photo of Lisa goes at every board; this player gets it if they have none yet." };
  for (const [action, words] of Object.entries(says)) {
    card._menu = "Lisa";
    card._openManage(action);
    await settle();
    assert.ok(text(card, ".manage-body").includes(words), action);
    $(card, "dialog").close();
  }
});

photoTest("a camera that nobody allows says how to, and one that nobody waits for says nothing", async () => {
  const camera = microphone({ refuse: true });
  const card = await lobby(house());
  const dialog = await opens(card);
  await taps(dialog, "camera");
  assert.equal(says(dialog), "The camera isn't available. Allow it for this page in the browser, or choose a photo.");
  let refused;
  camera.asks = new Promise((resolve) => (refused = resolve));
  await taps(dialog, "camera");
  dialog.close();
  refused();
  await settle();
  assert.equal(camera.stopped, 0);
});

photoTest("a guest has no photo, and an integration from before knows of none", async () => {
  const card = await lobby(house());
  assert.equal((await opens(card, 1)).querySelector(".photo"), null);
  assert.equal((await opens(await lobby(house({ photos: null })))).querySelector(".photo"), null);
});

photoTest("the players card has it in the dialog of a player as well", async () => {
  const home = house({ photos: { Alex: token() }, players: [{ name: "Alex", legs_played: 1, legs_won: 1 }], user: { id: "8f1c", is_admin: true } });
  const card = mount("homedarts-players-card", home.hass);
  $(card, "[data-manage]").click();
  $(card, '[data-action="nick"]').click();
  await settle();
  const dialog = $(card, ".nick-dialog");
  assert.deepEqual(buttons(dialog), ["choose", "remove"]);
  await taps(dialog, "remove");
  assert.deepEqual(home.wishes, [{ name: "Alex", photo: null }]);
});
