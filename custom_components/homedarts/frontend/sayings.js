/*
 * What the caller has to say besides the numbers. Which saying it is, for whom and when, the
 * integration decides once for all screens and tells it as a fact, see sayings.py; here are the
 * words of it, in the language that this screen or its voice pack speaks.
 */

// The words of a language by the identifiers of the sayings, once for all scoreboards of the page.
// They come with the first saying: a caller who has nothing to say needs none.
const books = new Map();

export function sayingBook(hass, device, lang) {
  if (!books.has(lang)) {
    const asked = hass
      .callWS({ type: "homedarts/sayings", device_id: device, language: lang })
      .then(({ sayings }) => new Map(sayings.map((saying) => [saying.id, saying])));
    books.set(lang, asked);
    // Without an answer, the next one asks again.
    asked.catch(() => books.delete(lang));
  }
  return books.get(lang);
}

// Another page of the same browser, as in the tests, begins without the words.
export const forgetBooks = () => books.clear();

// Those that ask for somebody at the board: not while the screen shows that somebody is busy with it.
export const ASKING = ["wait", "wait_more", "slow"];

// After so many milliseconds, nobody knows any more what a saying is about.
const TOLD_LATE = 15_000;
// The time by the clock of Home Assistant, as far as its newest state tells: a tablet that slept or
// was away for a while gets everything at once, and its own clock can be wrong.
const serverTime = (states) => Object.values(states).reduce((newest, { last_updated: at }) => Math.max(newest, Date.parse(at) || 0), 0);

// The saying among the news of a game, or null: only one of just now, to the last darts that somebody
// threw. After a gap in the connection, the news can hold those of a visit that is long over. Their
// identifiers are the time in milliseconds.
export function sayingOf(news, states) {
  const told = (news ?? []).filter(({ type }) => type === "saying").pop();
  if (!told) return null;
  const thrown = news.filter(({ type, id }) => ["dart", "visit"].includes(type) && id > told.id);
  const over = thrown.some(({ visit }) => visit !== told.visit || ASKING.includes(told.moment));
  return over || serverTime(states) - told.id > TOLD_LATE ? null : told;
}

const NAME = "{name}";
const LETTER = /\p{L}/u;

// The sounds of a saying in a voice pack: one, or the parts around the name of a player, which has
// a sound of its own. As sayings.py names them.
export function sayingSounds({ id, say }, name) {
  if (!say.includes(NAME)) return [`say_${id}`];
  const [before, after] = say.split(NAME);
  const parts = [before, after].filter((part) => LETTER.test(part));
  const sounds = parts.map((_, index) => `say_${id}_${index + 1}`);
  return LETTER.test(before) ? [sounds[0], name.toLowerCase(), ...sounds.slice(1)] : [name.toLowerCase(), ...sounds];
}

export const sayingWords = ({ say }, name) => say.replace(NAME, () => name);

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
