/*
 * How the end of a match is directed. The closer it comes, the fewer the words; music lies under the last
 * third of the leg that can end it, and breaks off before the dart that can. Then nobody hears anything but
 * the number that is left. Whoever wins gets all of it at once: a blow, the call, the name, the crowd and the
 * band. How tense it is, the integration says, see tension() in sayings.py.
 */

const [TENSE, BREATHLESS] = [3, 4];
const REQUIRES = ["require", "setup"];
const RESULTS = ["leg", "limit_leg", "draw", "match", "limit_match"];
// From this part of the leg on, the end is near.
const NEAR = 2 / 3;
// The files are loaded a little ahead of it.
const COMES = 0.45;

// A low note and a tick that go round and round, in seconds.
export const BED = { file: "desk-tight.mp3", loop: 11.04, rises: 2.5 };
const [BOOM, CHEER, TRIUMPH] = ["desk-boom.mp3", "desk-cheer.mp3", "desk-triumph.mp3"];

// The silence before "Game on" and before the number that is left, in milliseconds.
const BEFORE_THE_GAME = [0, 800, 1000, 1400, 1800];
const BEFORE_THE_NUMBER = 900;
// The blow comes after a moment without anything, and the call right behind it. Then it is the crowd's turn,
// until he says who it was.
const BLOW = 300;
const CALL = 750;
const BEFORE_THE_NAME = 900;

// What the show needs in this leg, as soon as it may need it.
export const soundsOfShow = ({ closes, progress, tension }) =>
  closes && tension !== null && progress >= COMES ? [BED.file, BOOM, CHEER, TRIUMPH] : [];

// What becomes of the music under the end of a match: it "lies" there, "breaks" off as somebody can win with
// the next darts, or "goes". Null leaves it as it is: while somebody throws, nothing begins and nothing ends.
export function bedOf({ closes, progress, tension, darts, stakes, won, winner }) {
  if (!closes || tension === null || progress < NEAR || won || winner !== null) return "goes";
  if (tension >= BREATHLESS && stakes === "match") return "breaks";
  if (darts > 0) return null;
  return tension < BREATHLESS ? "lies" : "breaks";
}

// Whether a match that somebody has won is still the one on the board.
export const isOver = ({ won, winner }) => won || winner !== null;

// How a call is said in the show: with a silence before it, in fewer words, as a whisper, with what the crowd
// does after it, or as the victory in a match; null for one that nobody says. `aids` says that somebody at the
// board goes by the words, as they can't see it. Alone, nobody has an audience.
export function directed(call, { tension, players, match }, aids) {
  const { kind } = call;
  if (players < 2) return call;
  if (kind === "game_on") return { ...call, pause: BEFORE_THE_GAME[tension ?? 0] };
  if (REQUIRES.includes(kind)) {
    if (aids || !(tension >= TENSE)) return call;
    if (kind === "setup") return null;
    return tension >= BREATHLESS ? { ...call, whisper: true, pause: BEFORE_THE_NUMBER } : { ...call, brief: true };
  }
  if (!RESULTS.includes(kind)) return call;
  // Nobody cheers for a machine.
  if (kind.endsWith("match")) return call.bot ? { ...call, crowd: "groan" } : { ...call, victory: match };
  return call.bot ? call : { ...call, crowd: "applause" };
}

// The cue sheet of a victory, see desk.js, for the parts of its call.
export function victorySheet(parts, crowd) {
  const last = parts.length;
  return {
    voice: parts.map((part, index) => (index < last - 1 ? { ...part, rest_after: BEFORE_THE_NAME } : part)),
    voice_at: CALL,
    sounds: [{ file: BOOM, at: BLOW }, ...(crowd ? [{ file: CHEER, after: 1 }] : []), { file: TRIUMPH, after: last, at: 120 }],
  };
}

// A device with little memory, as an old tablet has, plays no music under the game, as the darts come first
// there, nor does one that saves data. The number of its processors says nothing: WebKit names two at most on iOS.
export const isModest = ({ deviceMemory = 4, connection }) => deviceMemory < 2 || connection?.saveData === true;
