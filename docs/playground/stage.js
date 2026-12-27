/*
 * The stage of the playground: one scoreboard, or two, of the integration as it is, with the
 * skin that somebody works on, in a frame of its own (stage.html). The page around it says
 * what to show, and hears what the skin did (wire.js); check-skin.mjs speaks to it directly.
 */

import { CHECKS, emptyField, textsOf } from "./check.js";
import { addressesOf, blobAddress, isModule } from "./files.js";
import { Board, Games, hassOf, LONG_NAMES, NAMES } from "./games.js";
import { Leaks } from "./leaks.js";
import { BRAKE, brake, braked } from "./loops.js";
import { line } from "./wire.js";

const TAG = "homedarts-scoreboard-card";
// What the card does to a scene where the device asks for less motion.
// Whoever types is done after this many milliseconds.
const QUIET = 700;
const STILL = "* { transition-duration: 0s !important; animation-duration: 0s !important; animation-iteration-count: 1 !important; }";

// Where in a file an error happened: the first line of the stack that names one of them.
export function placeIn(stack, addresses) {
  for (const row of String(stack ?? "").split("\n")) {
    for (const [file, address] of addresses) {
      const at = row.indexOf(address);
      // Behind the address of a server stands the version of the skin.
      const place = at === -1 ? null : /^(?:\?[^\s:)]*)?:(\d+):(\d+)/.exec(row.slice(at + address.length));
      if (place) return { file, line: Number(place[1]), column: Number(place[2]) };
    }
  }
  return {};
}

export class Stage {
  constructor(window, { cards, looks, recorded, tell }) {
    this.window = window;
    this.registry = looks.registry;
    this.switchSound = cards.switchSound;
    // Whether the skin sounds; a page that was here before may have left it on.
    this.sounds = null;
    this.blanks = looks.blanks;
    this.games = new Games(recorded);
    this.tell = tell;
    this.boards = [new Board("board", "Dartboard", cards.KNOWN_GAMES), new Board("second", "Second board", cards.KNOWN_GAMES)];
    this.cards = [];
    this.view = null;
    this.still = this.quiet = this.checking = this.probing = false;
    this.addresses = new Map();
    // The skins that the file being run pushes, and what was said since it runs.
    this.pushed = [];
    this.heard = [];
    this.leaks = new Leaks(window, (stack) => [...this.addresses.values()].some((address) => stack.includes(address)));
    window[BRAKE] = brake(window);
    this.calm(window);
    cards.register();
    this.listen();
  }

  // A device that asks for less motion, where somebody wants to see it: for the card, for the
  // skin, and for the styles of a scene, which no page can tell what the device wants.
  calm(window) {
    const { matchMedia } = window;
    window.matchMedia = (query) => {
      const found = matchMedia.call(window, query);
      if (!/prefers-reduced-motion:\s*reduce/.test(query)) return found;
      return { matches: this.still || found.matches, addEventListener: (...said) => found.addEventListener(...said) };
    };
    const { attachShadow } = window.Element.prototype;
    const stage = this;
    window.Element.prototype.attachShadow = function (how) {
      const root = attachShadow.call(this, how);
      if (stage.still && this.className === "scene") root.append(Object.assign(this.ownerDocument.createElement("style"), { textContent: STILL }));
      return root;
    };
  }

  // What the registry of the skins and the browser have to say goes to the page.
  listen() {
    const { registry, window } = this;
    // A skin that stopped a page stays off in a dashboard; here somebody is mending it.
    registry.hung = {};
    const add = registry.add.bind(registry);
    registry.add = (said) => {
      this.pushed.push(said?.id);
      add(said);
    };
    const hint = registry.hint.bind(registry);
    registry.hint = (skin, text) => {
      if (this.probing) return;
      if (!skin.hinted.has(text)) {
        const { unsure, level = "hint", ...known } = emptyField(text) ?? { text };
        if (unsure) this.wonder();
        else this.say(level, known);
      }
      hint(skin, text);
    };
    const complain = registry.complain.bind(registry);
    registry.complain = (skin, text, error) => {
      if (this.probing) return;
      if (!skin.hinted.has(text)) this.say("error", text, placeIn(error?.stack, this.addresses));
      complain(skin, text, error);
    };
    const address = registry.address.bind(registry);
    registry.address = (skin, name) => {
      if (/^(?:blob|data):/.test(name)) return name;
      if (name.includes("/")) this.say("warning", { code: "folder", file: name });
      if (this.served) return address(skin, name);
      if (this.addresses.has(name)) return this.addresses.get(name);
      this.say("error", { code: "missing", file: name });
      return "data:,";
    };
    window.addEventListener("error", (event) => {
      // A picture that didn't load has no message.
      if (!event.message) return;
      const [file] = [...this.addresses].find(([, known]) => known === event.filename) ?? [];
      this.say("error", event.message.replace(/^Uncaught /, ""), file ? { file, line: event.lineno, column: event.colno } : {});
    });
    window.addEventListener("unhandledrejection", ({ reason }) => {
      this.say("error", String(reason?.message ?? reason), placeIn(reason?.stack, this.addresses));
    });
  }

  // `undefined` in the HTML can be a field that only other games have, such as the lives in
  // Killer, or one with a wrong name. A moment later, when nothing is typed, the stage finds out.
  wonder() {
    const { window } = this;
    window.clearTimeout(this.wondering);
    if (!this.checking) this.wondering = window.setTimeout(() => this.probe(), QUIET);
  }

  // Draws two moves of every game on a card that nobody sees, and says which places never had
  // anything in them. What else goes wrong there is for the game in which it happens.
  async probe() {
    const { document } = this.window;
    const { skin, settings } = this.view;
    const away = document.createElement("div");
    away.style.cssText = "position:fixed;left:-5000px;top:0;width:1280px;height:640px;visibility:hidden";
    const card = document.createElement(TAG);
    card.setConfig({ type: `custom:${TAG}`, device_id: this.boards[0].id, full_height: true, celebrations: false, skin, ...(settings && { [`skin_${skin}`]: settings }) });
    this.probing = true;
    try {
      for (const name of this.games.names) {
        const count = this.games.moves(name).length;
        for (const move of [Math.floor(count / 2), count - 1]) {
          card.hass = this.hass([{ name, move }], { ...this.view, names: null });
          if (!card.isConnected) {
            document.body.append(away);
            away.append(card);
          }
          while (card._look && !card._look.settle) await null;
          card._look?.settle();
        }
      }
    } finally {
      away.remove();
      this.probing = false;
      for (const known of this.registry.known.values()) known.failures.clear();
    }
    for (const tag of this.blanks.list()) this.say("warning", { code: "never_filled", value: "undefined", tag });
  }

  // Marks a text of the scene, for whoever wants to see what a finding is about.
  point(value) {
    const { document } = this.window;
    const room = this.page() ?? this.scene();
    const found = room && [...textsOf(room, this.window)].find(({ text }) => text.startsWith(value));
    if (!found) return;
    const { left, top, width, height } = found.box;
    this.pointer = document.createElement("div");
    this.pointer.style.cssText = `position:fixed;left:${left - 8}px;top:${top - 8}px;width:${width + 16}px;height:${height + 16}px;border:4px solid #ff2d95;border-radius:10px;pointer-events:none;z-index:9999`;
    document.body.append(this.pointer);
  }

  // `text` is a text of the cards, or a code with its values that the page has words for.
  say(level, text, place = {}) {
    const message = { level, ...(typeof text === "string" ? { text } : text), ...place };
    this.heard.push(message);
    this.tell("message", message);
  }

  // Runs the file `main` of a skin: with `files`, their contents by their names, or in the
  // folder of a server, whose files have the names `served`.
  async run({ files = {}, main, folder, served }) {
    this.leaks.forget();
    this.served = Boolean(folder);
    for (const old of this.addresses.values()) URL.revokeObjectURL(old);
    if (folder) this.addresses = new Map(served.map((name) => [name, new URL(name, folder).href]));
    else {
      const texts = Object.entries(files).map(([name, one]) => [name, isModule(name) && typeof one === "string" ? braked(one) : one]);
      this.addresses = await addressesOf(Object.fromEntries(texts), blobAddress);
    }
    this.pushed = [];
    this.heard = [];
    this.blanks.clear();
    await this.execute(main);
    this.askPictures();
    return this.skins();
  }

  // Runs a module, until it has registered its skin or failed.
  async execute(main) {
    const { document } = this.window;
    const script = Object.assign(document.createElement("script"), { type: "module", src: this.addresses.get(main) });
    await new Promise((resolve) => {
      script.addEventListener("load", resolve);
      script.addEventListener("error", () => {
        this.say("error", { code: "unread", file: main });
        resolve();
      });
      document.head.append(script);
    });
    script.remove();
  }

  // No game shows the picture of a skin, so one that isn't there would show only in the list of the looks.
  askPictures() {
    for (const id of new Set(this.pushed)) {
      const skin = this.registry.known.get(id);
      if (skin?.from && typeof skin.picture === "string" && !skin.picture.startsWith("data:")) {
        this.registry.get(this.registry.address(skin, skin.picture)).catch(() => {});
      }
    }
  }

  // What the page has to know of the skins that the file pushed: their names and settings.
  skins() {
    const known = [...new Set(this.pushed)].map((id) => this.registry.known.get(id)).filter(Boolean);
    return known.map(({ id, name, version, settings, trouble }) => structuredClone({ id, name, version, settings, trouble }));
  }

  // Shows a move of a game; `view` has everything that the page can choose.
  show(view) {
    const { document } = this.window;
    this.pointer?.remove();
    // Two frames later, the scene is drawn.
    if (view.mark) this.window.setTimeout(() => this.view === view && this.point(view.mark), 60);
    const { skin, settings, full, second, dark, language, keypad = false, still = false, quiet = false, sound = false } = view;
    this.view = view;
    if (still !== this.still || quiet !== this.quiet) for (const card of this.cards.splice(0)) card.remove();
    Object.assign(this, { still, quiet });
    if (sound !== this.sounds) this.switchSound(sound);
    this.sounds = sound;
    document.documentElement.lang = language;
    document.documentElement.classList.toggle("dark", dark);
    document.documentElement.classList.toggle("full", full);
    const shown = second ? [view, second] : [view];
    while (this.cards.length > shown.length) this.cards.pop().remove();
    const hass = this.hass(shown, view);
    shown.forEach((_, place) => {
      // Nothing answers what somebody would choose behind that button.
      const config = { type: `custom:${TAG}`, device_id: this.boards[place].id, full_height: full && !second, keypad, sound_button: false, skin };
      if (settings) config[`skin_${skin}`] = settings;
      // Without what the card itself celebrates, for a picture of the skin.
      if (quiet) config.celebrations = false;
      const card = this.cards[place] ?? document.createElement(TAG);
      const text = JSON.stringify(config);
      if (card.said !== text) card.setConfig(config);
      card.said = text;
      card.hass = hass;
      // As Home Assistant tells a card that is alone in its view.
      card.layout = full && !second ? "panel" : "grid";
      if (!this.cards[place]) {
        this.cards.push(card);
        document.getElementById("cards").append(card);
      }
    });
    this.cover(view);
  }

  // What lies over the game of the first card: the screen for a new game, which the skin can have
  // a page for, or one of its pages. A look that is on its way is waited for. What somebody opened
  // on the card itself stays.
  cover(view) {
    const [card] = this.cards;
    if (this.view !== view || !card.isConnected) return;
    const { choosing = false, page = null } = view;
    // At once, as the check goes on with the game as soon as the look is there.
    if (!choosing) card._lobbyAction("close");
    if (card._look && !card._look.settle) {
      this.window.setTimeout(() => this.cover(view), 20);
      return;
    }
    const pages = card._look?.pages;
    if (page) {
      if (pages && pages.open?.id !== page) pages.show(page);
    } else if (choosing) {
      // The skin may have its page only since the screen of the card is open.
      if (pages?.starter) card._lobbyAction("close");
      if (!pages?.open?.choosing) card._openLobby(false);
    } else if (this.covered) pages?.close();
    this.covered = choosing || Boolean(page);
  }

  hass(shown, { names, language, dark, keypad }) {
    const list = names === "long" ? LONG_NAMES : (names ?? NAMES);
    const states = shown.map(({ name, move, state }, place) => {
      const moves = this.games.moves(name);
      return this.boards[place].states(state ?? moves[Math.min(move, moves.length - 1)], list, keypad);
    });
    return hassOf(this.boards.slice(0, shown.length), states, { language, dark });
  }

  // What the first card draws: the scene of the skin, or its standard look.
  scene() {
    return this.cards[0]?.shadowRoot.querySelector(".main > .scene")?.shadowRoot.querySelector(".room") ?? null;
  }

  // The page of the skin that is open on the first card.
  page() {
    return this.cards[0]?._look?.pages?.open?.place.shadowRoot.querySelector(".room") ?? null;
  }

  // A part of the check, with everything that the skin said meanwhile. The first part has what
  // it said when its file ran.
  async check({ part, ...rest }) {
    const before = this.view;
    this.checking = true;
    // The check finds out by itself which fields never are there.
    this.window.clearTimeout(this.wondering);
    if (part !== "files") this.heard = [];
    for (const skin of this.registry.known.values()) skin.failures.clear();
    const found = await CHECKS[part](this, rest);
    // The registry says of each slow drawing how long it took; the check says it once a game. And of a
    // picture that doesn't load, the check says what to do.
    const heard = this.heard.filter(({ text }) => !/^(?:a drawing of |didn't load the (?:moving )?picture of )/.test(text));
    this.heard = [];
    this.show(before);
    this.checking = false;
    return [...heard.map((message) => ({ ...rest.name && { name: rest.name }, ...message })), ...found];
  }
}

// The stage in the frame of the page, which it answers once the cards are there. On a page of
// its own, whoever opened it speaks to it directly, as check-skin.mjs does.
export async function open(window, { cards, looks, recorded }) {
  const { parent } = window;
  if (parent === window) return new Stage(window, { cards, looks, recorded, tell: () => {} });
  const port = await new Promise((resolve) => {
    window.addEventListener("message", ({ source, ports }) => {
      if (source === parent && ports[0]) resolve(ports[0]);
    });
    parent.postMessage("ready", "*");
  });
  const wire = line(port, {
    run: (skin) => stage.run(skin),
    show: (view) => stage.show(view),
    check: (part) => stage.check(part),
    alive: () => true,
  });
  const stage = new Stage(window, { cards, looks, recorded, tell: wire.tell });
  return stage;
}
