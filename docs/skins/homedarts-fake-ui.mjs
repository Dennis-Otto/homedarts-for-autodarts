// A stand-in for `ui`, with which you test a scene in Node, without Home Assistant and without a
// browser:
//
//   import { fakeUi } from "./homedarts-fake-ui.mjs";
//   const { html } = scenes.game(state, fakeUi({ settings }));
//
// It makes HTML and escapes names as the card does. Its words are the names of the texts, such as
// `score_legs`, as the card has them in the language of its user.
// Licence of this file: MIT-0. Copy it into your repository.

class Html {
  constructor(html) {
    this.html = html;
  }
}

const ESCAPES = { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" };
const escape = (text) => String(text ?? "").replace(/[&<>"']/g, (char) => ESCAPES[char]);

function put(value, bare) {
  if (value === null || value === undefined || value === false) value = "";
  if (Array.isArray(value)) return value.map((item) => put(item)).join("");
  const text = value instanceof Html ? value.html : escape(value);
  return bare ? `"${text}"` : text;
}

const dash = (value, make) => (value === null || value === undefined ? "–" : make(value));

/**
 * `skin` is what you push, for the defaults of its settings; `over` has other values of them, and
 * the language, light or dark and the motion.
 * @param {{ settings?: { id: string, default?: string | number | boolean }[] }} [skin]
 * @param {{ settings?: object, language?: string, scheme?: "light" | "dark", motion?: "full" | "reduced" }} [over]
 */
export function fakeUi(skin = {}, { settings = {}, language = "en", scheme = "dark", motion = "full" } = {}) {
  const loops = new Set();
  const ended = new AbortController();
  return {
    html: (parts, ...values) =>
      new Html(values.reduce((text, value, index) => text + put(value, /=$/.test(parts[index])) + parts[index + 1], parts[0])),
    raw: (html) => new Html(String(html ?? "")),
    escape,
    file: (name) => name,
    t: (key, values = {}) => [key, ...Object.values(values)].join(" "),
    bed: (bed) => dash(bed, () => ({ BULL: "Bull", MISS: "Miss" })[bed] ?? bed),
    target: (target) => dash(target, () => (target === "BULL" ? "Bull" : target.replaceAll("_", " "))),
    number: (value, digits = 0) => dash(value, () => value.toFixed(digits)),
    percent: (value, digits = 0) => dash(value, () => `${value.toFixed(digits)} %`),
    language,
    scheme,
    motion,
    settings: { ...Object.fromEntries((skin.settings ?? []).map((setting) => [setting.id, setting.default])), ...settings },
    // What only a living scene has. `step` draws the frame at this time, as the browser does.
    frame: (callback) => loops.add(callback),
    step(time, delta = 16) {
      for (const callback of loops) if (callback(time, delta) === false) loops.delete(callback);
      return loops.size;
    },
    render: (element, { html }) => (element.innerHTML = html),
    signal: ended.signal,
    end: () => ended.abort(),
  };
}
