/*
 * The look of one scoreboard: it draws the middle of the card with the scene of a skin, and
 * gives it back to the standard look wherever the skin has none, or fails.
 *
 * The card draws everything else as ever, and tells the look with each of its updates what
 * the middle shows. A moment, such as a 180, will be asked for in show(), where the news of a
 * change are known; until then the celebration of the card lies over a scene as over the
 * standard look.
 */

import { changesTo, lastTold } from "./change.js";
import { paint, readColors, schemeOf } from "./colors.js";
import { helpers, livingHelpers } from "./helpers.js";
import { Html, render } from "./html.js";
import { settingsOf } from "./settings.js";
import { skinState } from "./state.js";

// The entities of the board come one by one: after this many milliseconds, one of the two
// that tell a dart comes alone.
const APART = 60;
// A drawing that takes longer is worth a word to the author.
const SLOW = 100;

// The room of a scene. It is the container of what is in it, in a card of any height.
const ROOM_CSS = `
  :host { all: initial; position: relative; }
  /* Over its place and not as high as 100% of it: Safari up to 16 makes that two pixels more
     where the place takes its height from a shape. */
  .room {
    container-type: size; position: absolute; inset: 0; overflow: hidden;
    font: 400 16px/1.25 system-ui, sans-serif; color: var(--ad-text);
    print-color-adjust: exact; -webkit-print-color-adjust: exact;
  }
  @media (prefers-reduced-motion: reduce) {
    *, *::before, *::after {
      transition-duration: 0s !important; animation-duration: 0s !important; animation-iteration-count: 1 !important;
    }
  }
`;

// What the card needs for the place of a scene. Where the card has no height of its own, the
// scene has a shape. On a background that is a pattern, the texts of the card get a calm ground.
const PLACE_CSS = (tileWords) => `
  .main.staged { container-type: inline-size; }
  .main > .scene { flex: none; min-height: 0; pointer-events: none; aspect-ratio: var(--ad-shape-wide, 16 / 9); }
  @container (max-width: 499.98px) { .main > .scene { aspect-ratio: var(--ad-shape-narrow, 4 / 5); } }
  .scoreboard.full .main > .scene { flex: 1 1 0; min-height: 96px; aspect-ratio: auto; }
  .scoreboard.patterned :is(.heading, .main:not(.staged)) {
    border-radius: 6px; background: var(--ad-own-tile); box-shadow: 0 0 0 6px var(--ad-own-tile);
  }
  .scoreboard.patterned .lobby-actions { background: var(--ad-own-tile); }
  ${tileWords(".scoreboard.patterned :is(.heading, .main:not(.staged))")}
`;

const element = (kind) => Object.assign(document.createElement("div"), { className: kind });

export class Look {
  // `until` is how long the middle may stay empty for a skin that isn't there yet.
  constructor(host, id, until, { card, registry }) {
    Object.assign(this, { host, id, until, card, registry });
    this.sheet = host.shadowRoot.appendChild(document.createElement("style"));
    this.sheet.textContent = card.styles(PLACE_CSS(card.tileWords));
    // The size of the scene, once the card has a place for it.
    this.size = null;
    // What the card says of the middle; null while it shows no game.
    this.middle = null;
    // The colors where no scene shows a game, see colorless().
    this.plain = null;
    // The state for which the scene had nothing, or failed.
    this.refused = null;
    // The drawing that is due, with the next frame or after a while.
    this.frame = this.timer = null;
    this.forget();
  }

  // What the scene showed last: none of it holds for the next one.
  forget() {
    this.shown = null;
    this.seen = null;
    this.sources = null;
  }

  get skin() {
    return this.registry.off ? undefined : this.registry.known.get(this.id);
  }

  // What the card asks for ------------------------------------------------------------------

  // Every update of the card ends here.
  draw(middle) {
    this.middle = middle;
    if (this.host.isConnected) this.registry.looks.add(this);
    const { skin } = this;
    if (skin?.file) this.registry.fetch(skin);
    if (!middle) {
      this.end();
      this.dress(skin);
    } else if (this.stage?.isConnected) {
      this.surround();
      this.later();
    } else this.show();
  }

  // The scene goes with the page that the card was on: Home Assistant keeps the cards of a
  // view that it left and says nothing more to them.
  end() {
    window.cancelAnimationFrame(this.frame);
    clearTimeout(this.timer);
    this.frame = this.timer = null;
    this.resized?.disconnect();
    this.leave();
    this.stage?.remove();
    this.spoken?.remove();
    this.buttons?.remove();
    this.host._el.main.classList.remove("staged");
    this.stage = this.spoken = this.buttons = this.resized = this.containers = null;
    if (!this.size?.width || !this.size.height) this.size = null;
    this.forget();
  }

  // The card gets another look, or leaves the page.
  off() {
    this.end();
    this.wear(null, null);
    this.registry.looks.delete(this);
  }

  // The card was away from the page or from Home Assistant: what comes next is no news.
  away() {
    this.shown = this.seen = null;
    this.registry.again(this.skin);
  }

  // The skin, or its parts, came, or came anew.
  changed(id) {
    if (id !== this.id) return;
    // What the one before couldn't draw, this one may.
    this.refused = null;
    this.end();
    this.host._update();
  }

  // One drawing for all that changes until the next frame. A page that nobody sees has none.
  later() {
    if (document.hidden) {
      window.cancelAnimationFrame(this.frame);
      this.frame = null;
    }
    if (!this.middle || this.frame !== null || this.timer !== null) return;
    const draw = () => {
      this.frame = this.timer = null;
      if (this.half()) this.timer = setTimeout(() => this.settle(), APART);
      else this.show();
    };
    if (document.hidden) this.timer = setTimeout(draw);
    else this.frame = window.requestAnimationFrame(draw);
  }

  // A dart changes the game and the visit. One of them alone is half a dart, unless the other
  // stays away.
  half() {
    const now = this.now();
    return this.sources !== null && now.filter((state, index) => state !== this.sources[index]).length === 1;
  }

  settle() {
    this.timer = null;
    this.show();
  }

  now() {
    return [this.host._state("practice"), this.host._state("visit")];
  }

  // Around the scene ------------------------------------------------------------------------

  // The colors that hold for the whole card. Those of a function follow the game that the
  // scene draws, see scene(); everywhere else, it is asked without one.
  dress(skin) {
    const colors = skin?.parts?.colors;
    if (typeof colors !== "function") this.wear(skin, colors);
    else if (!this.middle || !skin.parts.scenes?.game) this.wear(skin, this.colorless(skin));
    else if (!this.scheme) this.wear(skin, null);
  }

  // The colors of a function where no scene shows a game, such as on the new game screen. One
  // that can't do without a game leaves the colors of the dashboard.
  colorless(skin) {
    const ui = this.helpers(skin);
    // Asked once for all that they can follow: a clock draws the card every second.
    const text = JSON.stringify([ui.language, ui.motion, this.dark]);
    if (this.plain?.skin === skin && this.plain.text === text) return this.plain.colors;
    this.plain = { skin, text, colors: null };
    try {
      this.plain.colors = this.registry.guarded(skin, () => this.asked(skin.parts.colors, null, ui));
    } catch (error) {
      this.registry.hint(skin, `colors failed without a game, where state is null (${error?.message ?? error})`);
    }
    return this.plain.colors;
  }

  // While a skin says its colors, light or dark is what the dashboard is.
  asked(colors, state, ui) {
    this.asking = true;
    try {
      return colors(state, ui);
    } finally {
      this.asking = false;
    }
  }

  get dark() {
    return this.host._hass.themes?.darkMode ?? window.matchMedia("(prefers-color-scheme: dark)").matches;
  }

  wear(skin, colors) {
    const read = readColors(colors, this.color, (text) => this.registry.hint(skin, text));
    const { dark } = this;
    const { themes } = this.host._hass;
    const worn = JSON.stringify([read, dark]);
    if (worn === this.worn && themes === this.themes) return;
    Object.assign(this, { worn, themes, scheme: schemeOf(this.host, read, dark) });
    paint(this.host, read, this.scheme);
  }

  color = (value) => this.card.cssColor(value, null);

  // The place of the scene, with the words of the card beside it for a screen reader, as a
  // scene is a picture, and below it the buttons that belong to the card.
  build(skin) {
    const { main } = this.host._el;
    main.textContent = "";
    main._adHtml = null;
    main.classList.add("staged");
    this.stage = element("scene");
    this.stage.inert = true;
    this.stage.setAttribute("aria-hidden", "true");
    const { shape } = skin.parts;
    if (typeof shape !== "function") this.shape(shape);
    const root = this.stage.attachShadow({ mode: "open" });
    const sheet = document.createElement("style");
    sheet.textContent = this.card.styles(`${ROOM_CSS}${skin.parts.styles ?? ""}`);
    root.append(sheet);
    if (!this.card.containerQueries()) this.containers = new this.card.LegacyContainers(root);
    this.spoken = element("visually-hidden");
    this.buttons = element("scene-buttons");
    main.append(this.stage, this.spoken, this.buttons);
    this.surround();
    this.size = this.measure();
    this.resized = new window.ResizeObserver(() => {
      const size = this.measure();
      if (size.width === this.size.width && size.height === this.size.height) return;
      this.size = size;
      this.later();
    });
    this.resized.observe(this.stage);
  }

  // The width of the scene by its height, where the card has no height of its own.
  shape(shape) {
    for (const side of ["wide", "narrow"]) {
      const share = shape?.[side];
      if (share > 0) this.stage.style.setProperty(`--ad-shape-${side}`, String(share));
      else this.stage.style.removeProperty(`--ad-shape-${side}`);
    }
  }

  measure() {
    return { width: this.stage.clientWidth, height: this.stage.clientHeight };
  }

  surround() {
    this.host._setHtml(this.spoken, this.middle.main);
    this.host._setHtml(this.buttons, this.middle.buttons);
    this.buttons.hidden = !this.middle.buttons;
  }

  // The middle -----------------------------------------------------------------------------

  standard() {
    this.end();
    this.middle.standard();
  }

  // The middle stays empty for a skin that is on its way, as the standard look would only
  // flash; after a second it shows until the skin is there.
  wait() {
    const left = this.until - Date.now();
    if (left <= 0) return this.standard();
    this.middle.empty();
    clearTimeout(this.timer);
    this.timer = setTimeout(() => this.settle(), left);
  }

  show() {
    const { skin, middle, registry } = this;
    this.dress(skin);
    if (!skin ? !registry.off : !skin.parts && !skin.trouble) return this.wait();
    const scene = skin?.trouble ? undefined : skin?.parts.scenes?.game;
    const kind = kindOf(middle.data.view);
    if (!scene || registry.gaveUp(skin, kind)) return this.standard();
    if (!this.host.isConnected) return middle.empty();
    if (!this.size) this.build(skin);
    // A scene always has a room: it waits until the card has a place on the page.
    if (!this.size.width || !this.size.height) return;
    this.sources = this.now();
    const ui = this.helpers(skin);
    const made = this.make(skin, ui);
    if (!made) {
      if (typeof skin.parts.colors === "function") this.wear(skin, this.colorless(skin));
      return this.standard();
    }
    const text = JSON.stringify([made.state, ui.language, ui.motion, this.scheme, this.host._hass.locale]);
    if (text === this.refused) return this.standard();
    if (text === this.shown?.text) return;
    const began = performance.now();
    try {
      const drawn = registry.guarded(skin, () => this.scene(skin, scene, made, ui, text));
      if (!drawn) {
        this.standard();
        this.refused = text;
      }
    } catch (error) {
      registry.failed(skin, kind, error);
      this.standard();
      this.refused = text;
    }
    const took = Math.round(performance.now() - began);
    if (took > SLOW) registry.hint(skin, `a drawing of ${kind} took ${took} ms, above ${SLOW} a dart feels late`);
  }

  // What the state is made of.
  input() {
    const { card, host, size } = this;
    const { data, ui, pad } = this.middle;
    const { plan } = data.view;
    return {
      view: data.view,
      attributes: host._state("practice").attributes,
      throws: card.visitThrows(host._state("visit")).slice(0, 3),
      ui: { ...ui, fill: card.fill },
      planName: plan ? card.planName(plan, ui) : null,
      tournament: data.label,
      board: { name: host._deviceName(), status: host._status()[0], byHand: host._manualBoard() },
      room: {
        ...size,
        keypad: pad ? (pad.board ? "board" : "keys") : null,
        screen: card.onCast() ? "cast" : host._fullscreen ? "full" : "card",
        preview: host.preview,
      },
    };
  }

  // The state now. A shape that follows it gives the scene another size, which is part of it.
  make(skin, ui) {
    const made = skinState(this.card, this.input());
    const { shape } = skin.parts;
    if (!made || typeof shape !== "function") return made;
    if (!this.stage) this.build(skin);
    const { width, height } = this.size;
    try {
      this.shape(shape(made.state, ui));
    } catch (error) {
      this.registry.complain(skin, `failed in shape (${error?.message ?? error})`, error);
    }
    this.size = this.measure();
    return width === this.size.width && height === this.size.height ? made : skinState(this.card, this.input());
  }

  // Draws a state, or says that this game looks standard.
  scene(skin, scene, { state, told }, ui, text) {
    const { colors } = skin.parts;
    if (typeof colors === "function") this.wear(skin, this.asked(colors, state, ui));
    const drawing = scene(state, ui);
    if (drawing === null) return false;
    if (!(drawing instanceof Html) && typeof drawing?.mount !== "function") throw new TypeError(nonsense(drawing));
    if (!this.stage) this.build(skin);
    const { shown } = this;
    const [facts, before] = [JSON.stringify([ui.language, ui.motion, this.scheme]), shown?.state ?? null];
    this.shown = { state, text, facts };
    if (drawing instanceof Html) {
      if (!this.room || this.living) this.enter();
      render(this.room, drawing);
      // The update took what an older browser knows of the containers.
      this.containers?.later();
    } else {
      const fresh = this.living?.scene !== drawing;
      if (fresh) this.mount(skin, drawing, state, ui);
      const still = ui.motion === "reduced" || document.hidden;
      const known = fresh ? null : before;
      const steps = changesTo(known, state, { told, seen: this.seen, settings: facts !== shown?.facts, still });
      this.living.drawn = false;
      for (const step of steps) this.living.live.update(step.state, step.change, this.living.ui);
    }
    this.seen = lastTold(told);
    return true;
  }

  // An empty room, for each scene a new one.
  enter() {
    this.leave();
    this.room = element("room");
    this.stage.shadowRoot.append(this.room);
  }

  mount(skin, scene, state, ui) {
    this.enter();
    const ended = new AbortController();
    const living = { scene, ended, live: null };
    this.living = living;
    living.ui = livingHelpers(ui, ended.signal, (action) => {
      try {
        // Only the first frame after an update has the mark: sixty times a second is too often.
        if (living.drawn) return action();
        living.drawn = true;
        return this.registry.guarded(skin, action);
      } catch (error) {
        this.registry.failed(skin, state.game.kind, error);
        this.refused = this.shown.text;
        this.standard();
        return false;
      }
    });
    living.live = scene.mount(this.room, state, living.ui);
    if (typeof living.live?.update !== "function") {
      throw new TypeError("mount() has to return { update(state, change, ui) { … } }");
    }
  }

  // The scene that shows ends.
  leave() {
    const { living } = this;
    this.living = null;
    living?.ended.abort();
    try {
      living?.live?.destroy?.();
    } catch (error) {
      this.registry.complain(this.skin, `failed in destroy() (${error?.message ?? error})`, error);
    }
    this.room?.remove();
    this.room = null;
  }

  helpers(skin) {
    if (this.helped?.skin !== skin) {
      const about = () => ({
        hass: this.host._hass,
        scheme: this.asking ? (this.dark ? "dark" : "light") : this.scheme,
        motion: window.matchMedia("(prefers-reduced-motion: reduce)").matches ? "reduced" : "full",
      });
      const settings = settingsOf(skin.settings, this.host._config[`skin_${skin.id}`], this.color);
      const file = (name) => this.registry.address(skin, name);
      const hint = (text) => this.registry.hint(skin, text);
      this.helped = { skin, ui: helpers(this.card, { about, settings, file, hint }) };
    }
    return this.helped.ui;
  }
}

const kindOf = ({ drill, bullOff, cricket, party }) => (bullOff ? "bull_off" : ((drill ?? cricket ?? party)?.kind ?? "x01"));

// What to do about something that a scene must not return.
function nonsense(drawing) {
  if (drawing === undefined) return "the scene returned nothing: return ui.html`…`, or null for the standard look";
  if (typeof drawing?.then === "function") return "the scene is async: it has to return its HTML at once";
  if (typeof drawing === "string") return "the scene returned a plain text: write ui.html before it";
  return `the scene returned ${Array.isArray(drawing) ? "an array" : `a ${typeof drawing}`}: return ui.html\`…\``;
}
