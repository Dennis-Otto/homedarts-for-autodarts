/*
 * What the caller has to say besides the numbers. Which saying it is, for whom and when, the
 * integration decides once for all screens and tells it as a fact, see sayings.py; here are the
 * words of it, in the language that this screen or its voice pack speaks.
 */

import { nameSound, pauseOf, SENTENCE, timeSound } from "./joints.js";

// The words of a language by the identifiers of the sayings, once for all scoreboards of the page.
// They come with the first saying: a caller who has nothing to say needs none.
const books = new Map();

function sayingBook(hass, device, lang) {
  const asked = hass
    .callWS({ type: "homedarts/sayings", device_id: device, language: lang })
    // Until Home Assistant restarts after an update, the integration before it knows no dialogues.
    .then(({ sayings, dialogues = [], when }) => new Map([...sayings, ...dialogues.map(asSaying)].map((saying) => [saying.id, { ...saying, when }])));
  books.set(lang, asked);
  // Without an answer, the next one asks again.
  asked.catch(() => books.delete(lang));
  return asked;
}

// What the host talks about with the expert, as a saying among the others: its words are those of both, with a
// dash where the other one begins, in the mood in which the first one does.
export const asSaying = (talk) => ({ ...talk, say: talk.turns.map(({ say }) => say).join(" – "), mood: talk.turns[0].mood });

// A saying by its identifier. While children play along, a board tells only the nice ones: one that
// is missing is asked for once more. One without words in this language has no identifier here.
export async function sayingIn(hass, device, lang, id) {
  if (!id) return null;
  const known = books.get(lang);
  const saying = known && (await known).get(id);
  return saying ?? (await sayingBook(hass, device, lang)).get(id);
}

// A connection that was away for a while tells everything at once when it is back. So many
// milliseconds later it has caught up, and what comes then is new.
const CAUGHT_UP = 5000;
const connections = new WeakSet();
let back = 0;

export function followConnection(connection) {
  if (!connection?.addEventListener || connections.has(connection)) return;
  connections.add(connection);
  connection.addEventListener("ready", () => {
    back = Date.now();
  });
}

// Another page of the same browser, as in the tests, begins without the words.
export function forgetBooks() {
  books.clear();
  back = 0;
}

// Those that ask for somebody at the board, or for another game: not while the screen shows that
// somebody is busy with it.
export const ASKING = ["wait", "wait_more", "slow", "host_next", "host_birthday_bye", "host_bye", "host_break", "host_ceremony"];
// What the host says before the first throw of a match or of a leg: before "Game on!", and gone with
// that throw.
export const OPENING = ["host_welcome", "host_match", "host_between"];

// What he says to all further darts of a visit, and not to the newest one alone.
export const STAYING = ["one_dart"];

// After so many milliseconds, nobody knows any more what a saying is about.
const TOLD_LATE = 15_000;
// The time by the clock of Home Assistant, as far as its newest state tells: a tablet that slept or
// was away for a while gets everything at once, and its own clock can be wrong.
const serverTime = (states) => Object.values(states).reduce((newest, { last_updated: at }) => Math.max(newest, Date.parse(at) || 0), 0);

// Whether a fact is no news any more. After a gap in the connection, the news of a game can hold those of a visit
// that is long over. Their identifiers are the time in milliseconds.
export const isStale = ({ id }, states) => Date.now() - back < CAUGHT_UP || serverTime(states) - id > TOLD_LATE;

// The saying among the news of a game, or null: only one of just now, to the last darts that somebody
// threw.
export function sayingOf(news, states) {
  const told = (news ?? []).filter(({ type }) => type === "saying").pop();
  if (!told || isStale(told, states)) return null;
  const thrown = news.filter(({ type, id }) => ["dart", "visit"].includes(type) && id > told.id);
  const before = [...ASKING, ...OPENING].includes(told.moment);
  const over = thrown.some(({ visit }) => visit !== told.visit || before);
  return over ? null : told;
}

const PLACES = /\{(\w+)\}/;
// The place for how long ago an evening was, and what stands before the first word of a sentence.
const WHEN = "when";
const BEGINS = /(^|[.!?…])[\s¡¿]*$/;
const LETTER = /\p{L}/u;
// What stands before the first letter of some words, and after the last one.
const FIRST = /^[^\p{L}\p{N}]*/u;
const LAST = /[^\p{L}\p{N}]*$/u;

// What a voice says one after the other of a sentence with places: each `place`, and what is `spoken` around them, with
// the marks behind it. Those between two of them belong to the first.
export function sentenceParts(say, spoken = LETTER) {
  const found = [];
  const marked = (marks) => found.length && (found[found.length - 1].marks += marks);
  // Every second part is a place.
  say.split(PLACES).forEach((part, index) => {
    if (index % 2) found.push({ place: part, marks: "" });
    else if (spoken.test(part)) {
      marked(FIRST.exec(part)[0]);
      found.push({ marks: LAST.exec(part)[0] });
    } else marked(part);
  });
  return found;
}

// Whoever answers has listened first, so many seconds.
export const LISTENS = 0.35;

// The sounds of a dialogue, one for each turn: those of the expert in the second voice, or in that of the host, who
// speaks a bit deeper then, see pack_files.py.
function turnSounds({ id, turns }, has) {
  return turns.map(({ who }, index) => {
    const [host, expert] = ["say", "expert"].map((voice) => `${voice}_${id}_${index + 1}`);
    const pause = index < turns.length - 1 && { pause: LISTENS };
    if (who === "host") return { sound: host, ...pause };
    return has(expert) ? { sound: expert, ...pause } : { sound: host, deep: true, ...pause };
  });
}

// The sounds of a saying in a voice pack, each with the pause after it: one, or the parts around the
// names of the players, each of which has sounds of its own, as have the room and a number. As
// sayings.py names them. `who` is what stands in the places, and `has` tells what the pack has: a
// name comes in the tone of the saying, and goes on where its sentence does, see joints.js.
export function sayingSounds({ id, say, mood, turns }, who, has) {
  if (turns) return turnSounds({ id, turns }, has);
  if (!PLACES.test(say)) return [{ sound: `say_${id}` }];
  let spoken = 0;
  const found = sentenceParts(say).map(({ place, marks }) => {
    if (!place) return { sound: `say_${id}_${(spoken += 1)}`, marks };
    return { ...(place === WHEN ? { sound: timeSound(who.when, mood, has) } : { name: who[place] ?? "" }), marks };
  });
  const last = found.length - 1;
  const said = found.map(({ name, sound, marks }, index) => sound ?? nameSound(name, mood, index < last && pauseOf(marks) !== SENTENCE, has));
  const whispered = said.some((key) => key?.endsWith("_whisper_on"));
  return said.map((sound, index) => (index < last ? { sound, pause: pauseOf(found[index].marks, whispered) } : { sound }));
}

// When an evening was, by its key: "last Friday", with a capital where a sentence begins.
function wordsWhen(words, before) {
  return BEGINS.test(before) ? words.charAt(0).toUpperCase() + words.slice(1) : words;
}

// The words of a saying. `when` has those for how long ago an evening was, see ago.py.
export function sayingWords({ say, when }, who) {
  const words = (_, place, at) => (place === WHEN && when?.[who.when] ? wordsWhen(when[who.when], say.slice(0, at)) : (who[place] ?? "…"));
  return say.replace(new RegExp(PLACES, "g"), words);
}

// How the browser's own voice says it: it knows no moods, only how fast, how high and how loud.
export const TONES = {
  calm: { rate: 0.95, pitch: 0.95 },
  happy: { rate: 1.05, pitch: 1.15 },
  excited: { rate: 1.12, pitch: 1.2 },
  shout: { rate: 1.05, pitch: 1.1 },
  teasing: { rate: 1, pitch: 1.05 },
  annoyed: { rate: 0.95, pitch: 0.85 },
  whisper: { rate: 0.88, pitch: 0.9, volume: 0.6 },
  tipsy: { rate: 0.82, pitch: 1.05 },
  sleepy: { rate: 0.78, pitch: 0.8 },
  surprised: { rate: 1.05, pitch: 1.25 },
};

// The crowd groans and hushes before the words, and laughs and claps after them.
export const CROWD_FIRST = ["groan", "hush"];
