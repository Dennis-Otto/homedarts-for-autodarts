// A browser for the card elements: a happy-dom window as globals and a fake Home Assistant.
import assert from "node:assert/strict";
import { basename } from "node:path";
import { after, afterEach } from "node:test";
import { isDeepStrictEqual } from "node:util";

import { Window } from "happy-dom";

// Dates read the same on every machine and on every day: the clock stands still at noon of
// Tuesday, 15 December 2026, a few weeks after the games of the tests. With the real clock, a
// test would read another date once its games are half a year old, when the cards show their
// year. A test that lets time pass mocks the clock with its timers.
process.env.TZ = "UTC";
export const TODAY = Date.UTC(2026, 11, 15, 12);
globalThis.Date = class Date extends globalThis.Date {
  constructor(...moment) {
    super(...(moment.length ? moment : [TODAY]));
  }

  static now() {
    return TODAY;
  }
};

export const window = new Window({ url: "http://localhost:8123/lovelace/0" });
globalThis.window = window;
for (const name of ["document", "customElements", "HTMLElement", "CustomEvent"]) globalThis[name] = window[name];

// happy-dom drops a numeric 0 written to textContent; browsers write "0" like any other number.
const textContent = Object.getOwnPropertyDescriptor(window.Element.prototype, "textContent");
Object.defineProperty(window.Element.prototype, "textContent", {
  ...textContent,
  set(value) {
    textContent.set.call(this, value === null ? "" : String(value));
  },
});

// happy-dom walks past the document when the focused element sits in another card's shadow
// root and fails; a browser answers that no element of this shadow root has the focus.
const activeElement = Object.getOwnPropertyDescriptor(window.ShadowRoot.prototype, "activeElement");
Object.defineProperty(window.ShadowRoot.prototype, "activeElement", {
  ...activeElement,
  get() {
    try {
      return activeElement.get.call(this);
    } catch {
      return null;
    }
  },
});

// For tests that draw hundreds of cards on a page without a theme: a card asks for the colors of
// its theme, and happy-dom works out every style of the page for each answer, a fifth of the time.
export function withoutTheme() {
  Object.defineProperty(window, "getComputedStyle", { configurable: true, value: () => ({ getPropertyValue: () => "" }) });
}

// Node writes both values of a failed assertion out in full, 1,000 levels deep. An element
// links to its page and so to every card on it: instead of a message, the failure took all
// the memory of the machine. An element stands in the message as its tag, and an object of a
// class of ours or of the browser, which may lead to one, as its name.
const plain = (value) => [Object.prototype, null].includes(Object.getPrototypeOf(value));
const ofNode = (value) => globalThis[value.constructor?.name] === value.constructor;
const leadsToPage = (value, seen = new Set()) => {
  if (typeof value !== "object" || value === null || seen.has(value)) return false;
  seen.add(value);
  if (Array.isArray(value) || plain(value)) return Object.values(value).some((one) => leadsToPage(one, seen));
  return value instanceof window.Node || !ofNode(value);
};
const readable = (value, above = []) => {
  if (!leadsToPage(value)) return value;
  if (above.includes(value)) return "[Circular]";
  const inside = (one) => readable(one, [...above, value]);
  if (value instanceof window.Element) return value.cloneNode(false).outerHTML;
  if (value instanceof window.Node) return value.nodeName;
  if (Array.isArray(value)) return value.map(inside);
  if (plain(value)) return Object.fromEntries(Object.entries(value).map(([key, one]) => [key, inside(one)]));
  return `[${value.constructor.name}]`;
};
for (const name of ["equal", "strictEqual", "notEqual", "notStrictEqual", "deepEqual", "deepStrictEqual"]) {
  const check = assert[name];
  assert[name] = function checked(actual, expected, message) {
    if (!leadsToPage(actual) && !leadsToPage(expected)) {
      check(actual, expected, message);
      return;
    }
    const same = name.startsWith("deep") ? isDeepStrictEqual(actual, expected) : Object.is(actual, expected);
    if (same !== name.startsWith("not")) return;
    throw new assert.AssertionError({
      message,
      actual: readable(actual),
      expected: readable(expected),
      operator: check.name,
      stackStartFn: checked,
    });
  };
}

export const DEVICE = "8d6c1f2e0a9b4c3d";

// Registry ids read like Home Assistant's: sensor.local_status becomes sensor.dartboard_local_status.
export const entityId = (key) => (key.includes(".dartboard_") ? key : key.replace(".", ".dartboard_"));

// A board that is connected, detects darts and waits for the next visit.
export const READY = {
  "binary_sensor.local_connected": "on",
  "binary_sensor.realtime_connected": "on",
  "binary_sensor.cameras_active": "on",
  "binary_sensor.calibrating": "off",
  "binary_sensor.camera_problem": "off",
  "binary_sensor.hand_detected": "off",
  "binary_sensor.takeout_partial": "off",
  "sensor.local_status": "throw",
  "sensor.num_throws": "0",
  "switch.detection": "on",
  "button.start": "unknown",
  "button.stop": "unknown",
  "button.reset": "unknown",
  "button.calibrate": "unknown",
};

const toState = (id, value) =>
  value !== null && typeof value === "object"
    ? { entity_id: id, attributes: {}, ...value, state: String(value.state) }
    : { entity_id: id, state: String(value), attributes: {} };

// The entities of one camera, grouped by the camera attribute like the integration does.
export function camera(number, { problem = "off", fps = "30", calibrate = "unknown", image = "idle" } = {}) {
  const entities = {
    "binary_sensor.individual_camera_problem": problem,
    "sensor.camera_fps": fps,
    "button.calibrate_camera": calibrate,
    "camera.board_camera": image,
  };
  return Object.entries(entities)
    .filter(([, state]) => state !== null)
    .map(([key, state]) => ({
      key,
      id: `${key.split(".")[0]}.dartboard_camera_${number}_${key.split(".")[1]}`,
      state: { state, attributes: { camera: number } },
    }));
}

// hass as a card sees it: registry entries of one board, their states and service calls.
export function makeHass({ language = "en", states = {}, cameras = [], device = {}, callWS, connection, user } = {}) {
  const entities = {};
  const all = {};
  const add = (key, id, value) => {
    entities[id] = { entity_id: id, platform: "homedarts", device_id: DEVICE, translation_key: key.split(".")[1] };
    if (value !== undefined) all[id] = toState(id, value);
  };
  for (const [key, value] of Object.entries(states)) add(key, entityId(key), value);
  for (const entry of cameras.flat()) add(entry.key, entry.id, entry.state);
  const calls = [];
  return {
    language,
    locale: { language },
    devices: { [DEVICE]: { id: DEVICE, name: "Dartboard", name_by_user: null, sw_version: "1.4.2", ...device } },
    entities,
    states: all,
    calls,
    callService(domain, service, data) {
      calls.push([domain, service, data]);
      return Promise.resolve();
    },
    ...(callWS ? { callWS } : {}),
    ...(connection ? { connection } : {}),
    ...(user ? { user } : {}),
  };
}

// The next hass object after state changes; unchanged states keep their identity.
export function update(hass, states) {
  const changed = Object.fromEntries(
    Object.entries(states).map(([key, value]) => [entityId(key), toState(entityId(key), value)])
  );
  return { ...hass, states: { ...hass.states, ...changed } };
}

export const withLanguage = (hass, language) => ({ ...hass, language, locale: { ...hass.locale, language } });

// A device with a graphics card, which draws 3D; happy-dom draws nothing.
window.HTMLCanvasElement.prototype.getContext = (kind) => (kind === "webgl2" ? { getExtension: () => null } : null);

// Home Assistant's app element lets the module register its cards.
export async function loadCards() {
  if (!customElements.get("home-assistant")) customElements.define("home-assistant", class extends HTMLElement {});
  const module = await import("../../custom_components/homedarts/frontend/homedarts-card.js");
  await customElements.whenDefined("homedarts-card");
  return module;
}

export function mount(type, hass, config = {}) {
  const card = document.createElement(type);
  card.setConfig({ type: `custom:${type}`, ...config });
  if (hass) card.hass = hass;
  document.body.append(card);
  return card;
}

export const $ = (card, selector) => card.shadowRoot.querySelector(selector);
export const $$ = (card, selector) => [...card.shadowRoot.querySelectorAll(selector)];
export const text = (card, selector) => $(card, selector)?.textContent.replace(/\s+/g, " ").trim();
// The words of an element, with the name of each sign that the cards draw in its place.
export function signed(element) {
  const copy = element.cloneNode(true);
  for (const drawn of copy.querySelectorAll("[data-sign]")) drawn.replaceWith(`${drawn.getAttribute("data-sign")} `);
  return copy.textContent.replace(/\s+/g, " ").trim();
}

// Entity ids of the more-info dialogs a card asks for.
export function moreInfo(card) {
  const opened = [];
  card.addEventListener("hass-more-info", (event) => opened.push(event.detail.entityId));
  return opened;
}

// Lets pending promises of the card settle.
export const settle = () => new Promise((resolve) => setImmediate(resolve));

// Words that the browser has said as soon as somebody wants to know their end. The caller says
// one call after the other, so the next one comes once this one has settled.
export class Utterance {
  constructor(words) {
    this.text = words;
    this.lang = "";
  }

  set onend(ended) {
    ended();
  }
}

// The real timers that the cards and the tests set and that still run, with what they
// call. Mocked timers, happy-dom's and those of the test runner do not pass through here.
const running = new Map();
for (const name of ["setTimeout", "setInterval"]) {
  const set = globalThis[name];
  globalThis[name] = (callback, delay, ...args) => {
    const timer = set(
      (...given) => {
        if (name === "setTimeout") running.delete(timer);
        callback(...given);
      },
      delay,
      ...args
    );
    running.set(timer, `${name}(${String(callback).replace(/\s+/g, " ").slice(0, 80)}, ${delay})`);
    return timer;
  };
}
for (const name of ["clearTimeout", "clearInterval"]) {
  const clear = globalThis[name];
  globalThis[name] = (timer) => {
    running.delete(timer);
    clear(timer);
  };
}

export const timers = () => running.size;

// The cards leave the page, which ends their timers. A timer that still runs then would keep
// the file running for ever: it ends, and the test or the file that left it fails with its
// name and what the timer calls.
async function leaveThePage(where) {
  document.body.replaceChildren();
  await settle();
  if (running.size === 0) return;
  const left = [...running.values()];
  for (const timer of running.keys()) clearTimeout(timer);
  const plural = left.length === 1 ? "" : "s";
  throw new Error(`${where} left ${left.length} timer${plural} running after its cards left the page:\n${left.join("\n")}`);
}

// happy-dom, like a browser, goes on when a listener of an event throws, and tells the window.
// A test would pass with a tap that broke halfway: it fails with the error instead.
const thrown = [];
window.addEventListener("error", (event) => thrown.push(event.error));

// The cards of a test leave the page when it ends. A card that stayed would go on in the next
// tests with its real timers: the countdown of a tournament redrew it every second, and when
// that happened while a later test mocked setTimeout, the card cleared its idle timer with
// the mock, which clears nothing, and the real one ran on (#106). The mocks end first, so the
// cards clear their real timers with the real clearTimeout.
afterEach(async (context) => {
  context.mock.timers.reset();
  await leaveThePage(`The test "${context.name}"`);
  const [error] = thrown.splice(0);
  if (error) throw new Error(`A listener failed in the test "${context.name}"`, { cause: error });
});

// Cards that a file puts on the page outside its tests leave after the last one.
after(() => leaveThePage(basename(process.argv[1])));
