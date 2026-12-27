// A browser for the skins: what happy-dom lacks, or has without a size, a frame or a color, and
// the skins of the page as a card finds them.
import { loadCards, window } from "./dom.mjs";

export const ISSUES = "https://example.com/issues";
export const browser = { hidden: false };
export const wishes = { reduce: false, dark: false };
export const media = [];
export const fonts = new Set();
export const observers = new Set();

// A drawing takes no time, unless a test says how long: on a busy computer it takes longer than
// HomeDarts lets a skin draw, and the console then says so in the middle of any test.
performance.now = () => 0;

// Frames come when a test asks for them.
let frames = [];
let time = 0;
export function frame(passed = 16) {
  time += passed;
  const due = frames;
  frames = [];
  for (const callback of due) callback?.(time);
}

// Every element has the size that a test gives the room of the scenes.
const room = { width: 800, height: 450 };
export function resize(width, height) {
  Object.assign(room, { width, height });
  for (const { callback } of [...observers]) callback();
}
for (const [side, name] of [
  ["clientWidth", "width"],
  ["clientHeight", "height"],
]) {
  Object.defineProperty(window.HTMLElement.prototype, side, { configurable: true, get: () => room[name] });
}

Object.assign(window, {
  requestAnimationFrame: (callback) => frames.push(callback),
  cancelAnimationFrame(id) {
    if (id) frames[id - 1] = null;
  },
  matchMedia: (query) => ({
    get matches() {
      return query.includes("reduce") ? wishes.reduce : wishes.dark;
    },
    addEventListener: (_, listener) => media.push(listener),
  }),
  FontFace: class {
    constructor(...said) {
      this.said = said;
    }
  },
  ResizeObserver: class {
    constructor(callback) {
      this.callback = callback;
    }

    observe(element) {
      this.watched ??= element;
      observers.add(this);
    }

    unobserve() {}

    disconnect() {
      observers.delete(this);
    }
  },
});
// A gradient or a picture is a background and no color, nor is the name of one of the theme.
const isColor = (value) => value !== "primary" && !/gradient|url|nonsense/.test(value);
globalThis.CSS = {
  supports: (property, value) => value === undefined || (property === "color" ? isColor(value) : !/nonsense/.test(value)),
};
Object.defineProperty(window, "CSS", { configurable: true, value: globalThis.CSS });
Object.defineProperty(document, "fonts", { configurable: true, value: fonts });
Object.defineProperty(document, "hidden", { configurable: true, get: () => browser.hidden });

await loadCards();
const { loadLooks } = await import("../../custom_components/homedarts/frontend/looks.js");
const looks = await loadLooks();
let count = 0;

export const look = {
  ...looks,
  // Registers a skin as its file does, under a name of its own.
  register(parts, id = `skin-${(count += 1)}`) {
    window.homedartsSkins.push({ id, name: "Test", version: "1.0", api: 1, issues: ISSUES, ...parts });
    return id;
  },
};
