/*
 * The stage of the playground: one scoreboard, or two, of the integration as it is, with the
 * skin that somebody works on, in a frame of its own (stage.html). The page around it says
 * what to show, and hears what the skin did (wire.js); check-skin.mjs speaks to it directly.
 */

import { CHECKS, emptyField } from "./check.js";
import { addressesOf, blobAddress, isModule } from "./files.js";
import { Board, Games, hassOf, LONG_NAMES, NAMES } from "./games.js";
import { Leaks } from "./leaks.js";
import { BRAKE, brake, braked } from "./loops.js";
import { line } from "./wire.js";

const TAG = "homedarts-scoreboard-card";
// What the card does to a scene where the device asks for less motion.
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
    this.blanks = looks.blanks;
    this.games = new Games(recorded);
    this.tell = tell;
    this.boards = [new Board("board", "Dartboard"), new Board("second", "Second board")];
    this.cards = [];
    this.view = null;
    this.still = this.quiet = false;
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
      if (!skin.hinted.has(text)) {
        const { level = "hint", ...known } = emptyField(text) ?? { text };
        this.say(level, known);
      }
      hint(skin, text);
    };
    const complain = registry.complain.bind(registry);
    registry.complain = (skin, text, error) => {
      if (!skin.hinted.has(text)) this.say("error", text, placeIn(error?.stack, this.addresses));
      complain(skin, text, error);
    };
    const address = registry.address.bind(registry);
    registry.address = (skin, name) => {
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

  // What the page has to know of the skins that the file pushed: their names and settings.
  skins() {
    const known = [...new Set(this.pushed)].map((id) => this.registry.known.get(id)).filter(Boolean);
    return known.map(({ id, name, version, settings, trouble }) => structuredClone({ id, name, version, settings, trouble }));
  }

  // Shows a move of a game; `view` has everything that the page can choose.
  show(view) {
    const { document } = this.window;
    const { skin, settings, full, second, dark, language, keypad = false, still = false, quiet = false } = view;
    this.view = view;
    if (still !== this.still || quiet !== this.quiet) for (const card of this.cards.splice(0)) card.remove();
    Object.assign(this, { still, quiet });
    document.documentElement.lang = language;
    document.documentElement.classList.toggle("dark", dark);
    document.documentElement.classList.toggle("full", full);
    const shown = second ? [view, second] : [view];
    while (this.cards.length > shown.length) this.cards.pop().remove();
    const hass = this.hass(shown, view);
    shown.forEach((_, place) => {
      const config = { type: `custom:${TAG}`, device_id: this.boards[place].id, full_height: full && !second, keypad, skin };
      if (settings) config[`skin_${skin}`] = settings;
      // Without what the card itself celebrates, for a picture of the skin.
      if (quiet) config.celebrations = false;
      const card = this.cards[place] ?? document.createElement(TAG);
      const text = JSON.stringify(config);
      if (card.said !== text) card.setConfig(config);
      card.said = text;
      card.hass = hass;
      if (this.cards[place]) return;
      this.cards.push(card);
      document.getElementById("cards").append(card);
    });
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

  // A part of the check, with everything that the skin said meanwhile. The first part has what
  // it said when its file ran.
  async check({ part, ...rest }) {
    const before = this.view;
    if (part !== "files") this.heard = [];
    for (const skin of this.registry.known.values()) skin.failures.clear();
    const found = await CHECKS[part](this, rest);
    // The registry says of each slow drawing how long it took; the check says it once a game.
    const heard = this.heard.filter(({ code, text }) => code !== "empty_field" && !/^a drawing of /.test(text));
    this.heard = [];
    this.show(before);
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
