/*
 * How a match is directed, its beginning and its end. Everybody walks on once in an evening: a line about them
 * while the march plays, a roll, the name, and then the band and the crowd. Whoever is there already is only named
 * after that.
 *
 * And the end. The closer it comes, the fewer the words; music lies under the last third of the leg that can end
 * it, a minute at most, and breaks off before the dart that can. Then nobody hears anything but the number that
 * is left. Whoever wins gets all of it at once: a blow, the call, the name, the crowd and the band. How tense it
 * is, the integration says, see tension() in sayings.py, and how much of a victory there is, victories.js.
 */

const [TENSE, BREATHLESS] = [3, 4];
const REQUIRES = ["require", "setup"];
export const RESULTS = ["leg", "limit_leg", "draw", "match", "limit_match"];
// From this part of the leg on, the end is near.
const NEAR = 2 / 3;
// The files are loaded a little ahead of it.
const COMES = 0.45;

// A low note and a tick that go round and round, in seconds, for so many milliseconds in a leg: after a minute,
// nobody wants to hear a clock any more.
export const BED = { file: "desk-tight.mp3", loop: 11.04, rises: 2.5, lasts: 60_000 };
const [BOOM, CHEER] = ["desk-boom.mp3", "desk-cheer.mp3"];
// The band has three pieces, and each of them is three, as its parts end on a chord that rings: two hits, a
// phrase, and all of it. Here is when the first two are over, in milliseconds, see tools/sounds/victory.mjs.
export const BANDS = [
  { file: "desk-triumph.mp3", short: 1700, middle: 4850 },
  { file: "desk-shuffle.mp3", short: 1400, middle: 4400 },
  { file: "desk-anthem.mp3", short: 1500, middle: 4450 },
];
export const isBand = (file) => BANDS.some((band) => band.file === file);

// Three beats of a heart, which a speaker gets in the same sound as the number that is left, so many milliseconds
// after it: one that goes round and round would beat on for as long as the speaker is late. How loud, by what is at
// stake, as on the screen (show/tension.js).
export const HEART = { file: "desk-heart.mp3", waits: 350, volume: { leg: 0.6, set: 0.77, match: 0.95 } };

// So little is left of the band behind the caller, who may announce the next match over it. Measured as BEHIND
// in desk.js: with a tenth of it, every third sentence is lost that is understood without it, and with this much
// hardly any.
export const BAND_BEHIND = 0.07;

// The silence before "Game on" and before the number that is left, in milliseconds.
const BEFORE_THE_GAME = [0, 800, 1000, 1400, 1800];
const BEFORE_THE_NUMBER = 900;
// The victory in its three sizes: when the blow comes, after a moment without anything, and the call right behind
// it; how long it is the turn of the crowd until he says who it was; and how long they cheer, in milliseconds,
// null for as long as they can.
const SIZES = {
  whole: { blow: 300, call: 750, name: 900, cheers: null },
  middle: { blow: 300, call: 750, name: 600, cheers: 5000 },
  short: { blow: 100, call: 450, name: 0, cheers: 2600 },
};

// What the show needs in this leg, as soon as it may need it, with the piece that the band plays.
export const soundsOfShow = ({ closes, progress, tension }, piece) =>
  closes && tension && progress >= COMES ? [BED.file, BOOM, CHEER, BANDS[piece].file] : [];

// What becomes of the music under the end of a match: it "lies" there, "breaks" off as somebody can win with
// the next darts, or "goes", also where nobody plays, as after a draw. Null leaves it as it is: while somebody
// throws, nothing begins and nothing ends.
export function bedOf({ closes, progress, tension, darts, stakes, won, winner }) {
  if (!closes || !tension || progress < NEAR || won || winner !== null) return "goes";
  if (tension >= BREATHLESS && stakes === "match") return "breaks";
  if (darts > 0) return null;
  return tension < BREATHLESS ? "lies" : "breaks";
}

// Whether the match or the leg on the board is decided.
export const isOver = ({ won, winner, draw }) => won || draw || winner !== null;

// How a call is said in the show: with a silence before it, in fewer words, as a whisper, with what the crowd
// does after it, or as the victory in a match; null for one that nobody says. `aids` says that somebody at the
// board goes by the words, as they can't see it, and `whole` that somebody likes the sentence better than the
// number alone. Alone, nobody has an audience.
export function directed(call, { tension, players, match }, aids, whole = false) {
  const { kind } = call;
  if (players < 2) return call;
  if (kind === "game_on") return { ...call, pause: BEFORE_THE_GAME[tension ?? 0] };
  if (REQUIRES.includes(kind)) {
    if (aids || !(tension >= TENSE)) return call;
    // Whoever wants to hear whose turn it is still does.
    if (kind === "setup" && !whole) return call.names ? { ...call, kind: "turn" } : null;
    if (kind === "require" && tension >= BREATHLESS) return { ...call, whisper: true, pause: BEFORE_THE_NUMBER, ...(whole && { whole }) };
    return whole ? call : { ...call, brief: true };
  }
  if (!RESULTS.includes(kind)) return call;
  // Nobody cheers for a machine.
  if (kind.endsWith("match")) return call.bot ? { ...call, crowd: "groan" } : { ...call, victory: match };
  return call.bot ? call : { ...call, crowd: "applause" };
}

// The cue sheet of a victory, see desk.js, for the parts of its call; `alone` leaves out the band, over the music of
// a skin.
export function victorySheet(parts, crowd, { size, piece, alone = false }) {
  const last = parts.length;
  const { blow, call, name, cheers } = SIZES[size];
  const band = BANDS[piece];
  return {
    voice: parts.map((part, index) => (index < last - 1 ? { ...part, rest_after: name } : part)),
    voice_at: call,
    sounds: [
      { file: BOOM, at: blow },
      ...(crowd ? [{ file: CHEER, after: 1, lasts: cheers }] : []),
      ...(alone ? [] : [{ file: band.file, after: last, at: 100, lasts: band[size] ?? null, behind: BAND_BEHIND }]),
    ],
  };
}

// The march under what is said of somebody who walks on, in seconds, and what comes after it. The last one gets the
// higher chord.
export const MARCH = { file: "desk-march.mp3", loop: (16 * 60) / 132, cue: "march" };
const [ROLL, HIT, LAST_HIT, BIG_CHEER] = ["desk-roll.mp3", "desk-button.mp3", "desk-button-high.mp3", "desk-cheer-big.mp3"];
export const WALK_ON = [MARCH.file, ROLL, HIT, LAST_HIT, BIG_CHEER];
// The march is alone for two beats, the roll for a little more, and the crowd until the next one walks on, in
// milliseconds.
const [ENTERS, ROLLS] = [900, 1150];
export const CHEERS = 2000;
// The silence that the crowd asks for after the last one.
export const HUSH = 900;
// And until the next name where it comes with nothing but the hit.
const RINGS = 1500;

// The song of the band for whoever has their birthday, see tools/sounds/birthday.mjs: when everybody cheers at the end of
// it, and how long all of it takes, in milliseconds. host.py waits as long.
export const SONG = { file: "desk-birthday.mp3", cheers: 7900, lasts: 10_000 };

// It comes after so many parts of the voice, and the crowd with it.
export function birthdaySheet(after, crowd) {
  const { file, cheers, lasts } = SONG;
  const cheer = { file: BIG_CHEER, after, at: cheers, lasts: lasts - cheers };
  return [{ file, after, behind: BAND_BEHIND }, ...(crowd ? [cheer] : [])];
}

// The cue sheet of somebody who walks on. `parts` are the line, where there is one, and the name. `brief` is the
// name with the hit alone, while another board of the tournament has the march. A speaker gets all of it as one
// sound from `afar`: without the march, nobody waits for the first word, and what comes after the name has the
// whole room at once, as after hit() in desk.js.
export function walkOnSheet(parts, { last, crowd, brief, afar = false }) {
  const name = parts.length;
  const loud = afar ? { behind: 1 } : {};
  const hit = { file: last ? LAST_HIT : HIT, after: name, ...loud };
  if (brief) return { voice: parts.map((part) => ({ ...part, rest_after: RINGS })), sounds: [hit] };
  const story = name - 1;
  const enters = afar ? 0 : ENTERS;
  const cheers = afar ? CHEERS + HUSH : CHEERS;
  const cheer = { file: BIG_CHEER, after: name, at: 50, ...(afar ? { lasts: cheers } : {}), ...loud };
  return {
    voice: parts.map((part, index) => ({ ...part, rest_after: index < story ? ROLLS : cheers })),
    voice_at: story ? enters : enters + ROLLS,
    sounds: [{ file: ROLL, after: story, at: story ? 0 : enters }, hit, ...(crowd ? [cheer] : [])],
  };
}

// A device with little memory, as an old tablet has, plays no music under the game, as the darts come first
// there, nor does one that saves data. The number of its processors says nothing: WebKit names two at most on iOS.
export const isModest = ({ deviceMemory = 4, connection }) => deviceMemory < 2 || connection?.saveData === true;
