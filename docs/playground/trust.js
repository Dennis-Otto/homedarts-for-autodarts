/*
 * What the page takes from its stage. A skin runs there, and that of somebody else can say
 * whatever it likes in the name of the stage: so everything from there is read by its shape, and
 * what has another one is left out. The page shows it as text, never as HTML.
 */

import { SIZES } from "./check.js";
import { FINDINGS, GAMES, SIDES, TEXT } from "./texts.js";

const LEVELS = ["error", "warning", "hint", "note"];
const TYPES = ["select", "switch", "number", "color", "text"];
// A skin has a few of each; more is no skin, and would only make the page slow.
const [MOST, LONGEST, FINDINGS_MOST] = [50, 400, 5000];

const named = (value, pattern) => typeof value === "string" && pattern.test(value);
const own = (set, key) => typeof key === "string" && Object.hasOwn(set, key);
const text = (value) => (typeof value === "string" ? value.slice(0, LONGEST) : undefined);
const number = (value) => (Number.isFinite(value) ? value : undefined);
const list = (value, most = MOST) => (Array.isArray(value) ? value.slice(0, most) : []);
const plain = (value) => (typeof value === "boolean" ? value : (number(value) ?? text(value)));
const record = (value) => (value !== null && typeof value === "object" ? value : {});
const filled = (made) => Object.fromEntries(Object.entries(made).filter(([, value]) => value !== undefined));

// A text for everybody, or one for each language.
function words(value) {
  if (typeof value === "string") return text(value);
  return filled(Object.fromEntries(Object.keys(TEXT).map((language) => [language, text(record(value)[language])])));
}

function settingFrom(value) {
  const { id, type, label, unit, min, max, step, values, default: first } = record(value);
  if (!named(id, /^[a-z][a-z0-9_]{0,40}$/) || !TYPES.includes(type)) return [];
  const choices = list(values)
    .map(record)
    .map((one) => ({ value: text(one.value) ?? "", label: words(one.label) }));
  return [filled({ id, type, label: words(label), unit: text(unit), min: number(min), max: number(max), step: number(step), values: choices, default: plain(first) })];
}

// The skins that a file registered.
export const skinsFrom = (value) =>
  list(value).flatMap((one) => {
    const { id, name, version, settings } = record(one);
    if (!named(id, /^[a-z][a-z0-9-]{1,31}$/)) return [];
    return [{ id, name: words(name), version: text(version) ?? "", settings: list(settings).flatMap(settingFrom) }];
  });

// What is wrong with a skin: a text of the cards, or a code that the page has words for.
export function messageFrom(value) {
  const said = record(value);
  if (!LEVELS.includes(said.level) || !(own(FINDINGS.en, said.code) || typeof said.text === "string")) return null;
  const { settings } = said;
  return filled({
    level: said.level,
    code: own(FINDINGS.en, said.code) ? said.code : undefined,
    name: own(GAMES.en, said.name) ? said.name : undefined,
    size: own(SIZES, said.size) ? said.size : undefined,
    side: own(SIDES.en, said.side) ? said.side : undefined,
    long: said.long === true || undefined,
    ...Object.fromEntries(["text", "value", "tag", "around", "what", "file", "language", "setting", "page"].map((key) => [key, text(said[key])])),
    ...Object.fromEntries(["line", "column", "move", "pixels", "least", "contrast", "ms", "width", "height", "megabytes", "all", "count"].map((key) => [key, number(said[key])])),
    settings: settings && filled(Object.fromEntries(Object.entries(record(settings)).slice(0, MOST).map(([key, one]) => [key, plain(one)]))),
  });
}

export const findingsFrom = (value) => list(value, FINDINGS_MOST).map(messageFrom).filter(Boolean);
