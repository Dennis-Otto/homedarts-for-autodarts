// A browser for the stage of the playground (docs/playground/): it runs the files of a skin
// from their addresses, and gives each text the place that a test asks for.
import { readFileSync } from "node:fs";

import { BRAKE } from "../../docs/playground/loops.js";
import { Stage } from "../../docs/playground/stage.js";
import { look } from "./skins-browser.mjs";
import { loadCards, window } from "./dom.mjs";

const { document } = window;
export const RECORDED = JSON.parse(readFileSync(new URL("../../docs/playground/games.json", import.meta.url), "utf8"));

// The files behind the addresses of the page.
export const files = new Map();
let made = 0;
URL.createObjectURL = (blob) => {
  const address = `blob:null/${(made += 1)}`;
  files.set(address, blob);
  return address;
};
URL.revokeObjectURL = (address) => files.delete(address);

// The loops of a skin ask for their brake by its name, and what the page has is there for every script of a browser.
Object.defineProperty(globalThis, BRAKE, { get: () => window[BRAKE] });

// A module runs once it is in the page, and says when it has. It never gets there: happy-dom
// would answer that it runs none.
document.head.append = (script) => run(script);
async function run(script) {
  const source = files.get(script.getAttribute("src"));
  if (!source) {
    script.dispatchEvent(new window.Event("error"));
    return;
  }
  try {
    new Function(await source.text())();
  } catch (error) {
    raise("error", { message: `Uncaught ${error}`, filename: script.getAttribute("src"), lineno: 7, colno: 3 });
  }
  script.dispatchEvent(new window.Event("load"));
}

export const raise = (kind, about) => window.dispatchEvent(Object.assign(new window.Event(kind), about));

// The places of texts and elements: a test says where a text is, by its words or as that in an
// element of a class, everything else has the size of the scene.
export const places = new Map();
const box = (left, top, width, height) => ({ left, top, width, height, right: left + width, bottom: top + height });
const SCENE = box(0, 0, 800, 450);
window.Element.prototype.getBoundingClientRect = function () {
  return places.get(this.className) ?? SCENE;
};
document.createRange = () => ({
  selectNodeContents(node) {
    this.node = node;
  },
  getBoundingClientRect() {
    return places.get(this.node.data.trim()) ?? places.get(`in ${this.node.parentElement.className}`) ?? box(10, 10, 60, 40);
  },
});
export { box };

// What a stage changes on its page, which has one stage for its whole life; here each test has
// one of its own.
const { attachShadow } = window.Element.prototype;
const WATCHED = ["matchMedia", "setInterval", "clearInterval", "requestAnimationFrame", "cancelAnimationFrame", "addEventListener", "removeEventListener"];
const own = Object.fromEntries(WATCHED.map((name) => [name, window[name]]));
const heard = [];
export function fresh() {
  document.body.innerHTML = '<div id="cards"></div>';
  document.documentElement.className = "";
  files.clear();
  for (const [kind, listener] of heard.splice(0)) own.removeEventListener.call(window, kind, listener);
  Object.assign(window, own, {
    addEventListener(kind, listener, options) {
      if (kind === "error" || kind === "unhandledrejection") heard.push([kind, listener]);
      own.addEventListener.call(window, kind, listener, options);
    },
  });
  window.Element.prototype.attachShadow = attachShadow;
  delete document.addEventListener;
  delete document.removeEventListener;
  window.homedartsSkins.length = 0;
  for (const name of ["add", "hint", "complain", "address"]) delete look.registry[name];
  look.registry.known.clear();
  look.registry.looks.clear();
}

let last = null;
// Each time that a stage switched the sound of the cards.
export const switched = [];
export function stage() {
  fresh();
  const told = [];
  // A stage of the test before looks at nothing any more.
  clearTimeout(last?.wondering);
  const made = (last = new Stage(window, { cards: { register() {}, switchSound: (on) => switched.push(on) }, looks: look, recorded: RECORDED, tell: (_, value) => told.push(value) }));
  return { stage: made, told };
}

(await loadCards()).register();

// The styles that a test gives the elements of a class; everything else is plain.
export const styles = new Map();
const PLAIN = {
  overflow: "visible",
  textOverflow: "clip",
  display: "block",
  visibility: "visible",
  opacity: "1",
  fontSize: "20px",
  color: "rgb(255, 255, 255)",
  backgroundColor: "rgba(0, 0, 0, 0)",
  backgroundImage: "none",
};
const { getComputedStyle } = window;
window.getComputedStyle = (element) => {
  const real = getComputedStyle.call(window, element);
  const given = { ...PLAIN, ...styles.get(element.className) };
  // Not a proxy of the real style: a proxy looks up in what it stands for whether it may answer
  // so, and happy-dom works out all styles of the page for each such look.
  return new Proxy({}, { get: (_, key) => given[key] ?? (typeof real[key] === "function" ? real[key].bind(real) : real[key]) });
};

// What moves in a scene.
export const animations = [];
window.Element.prototype.getAnimations = () => animations;
