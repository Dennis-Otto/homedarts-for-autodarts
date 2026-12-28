/*
 * The music of a skin, as its file says it: pieces that are cut into parts, which the conductor of the
 * card plays (show/conductor.js). A piece that is said wrong costs that one alone, and its author hears
 * what is wrong with it.
 */

// How much of the band can play, and what the parts of a piece are, see show/course.js and show/score.js.
export const LEVELS = ["muffled", "calm", "grow", "full", "dark", "heart"];
const STEPS = ["calm", "grow", "full"];
const PIECE_PARTS = [...STEPS, "dark", "fill", "break", "win"];
const MUSIC_FIELDS = ["pieces", "level", "setting"];
const PIECE = ["bpm", "beats", "bars", "parts", "hooks", "answers"];
const ANSWERS = ["note", "tones", "roll"];
// So many tones a bar needs at least, and so far they can be from the note, in semitones.
const TONES = 3;
const FAR = 24;
// How fast a piece can be, in beats a minute.
const [SLOWEST, FASTEST] = [40, 240];

const isSound = (sound) => typeof sound === "function" || (typeof sound === "string" && sound !== "");
const isWhole = (value, least, most) => Number.isInteger(value) && value >= least && value <= most;
const listOf = (value) => (Array.isArray(value) ? value : value === undefined ? [] : [value]);

// How the band answers the darts, or null. What is wrong in it costs only itself, and even an empty one stops at a bust.
function readAnswers(said, name, { tell, meant, made }) {
  if (said === undefined) return null;
  if (!said || typeof said !== "object" || Array.isArray(said)) {
    tell(`${name} has to be { note, tones, roll }`);
    return null;
  }
  for (const field of Object.keys(said)) if (!ANSWERS.includes(field)) tell(`${name}.${field} is no part of the answers${meant(field, ANSWERS)}`);
  const { note, tones, roll } = said;
  for (const [field, sound] of Object.entries({ note, roll })) if (sound !== undefined && !isSound(sound)) tell(`${name}.${field} has to be the name of a file or a function that gives its bytes`);
  // A comma too many leaves a hole in a list, which `every` would pass over there, but not in a copy.
  const isBar = (bar) => Array.isArray(bar) && bar.length >= TONES && [...bar].every((tone) => isWhole(tone, -FAR, FAR));
  const right = Array.isArray(tones) && tones.length > 0 && [...tones].every(isBar);
  if ((note !== undefined || tones !== undefined) && !right) tell(`${name}.tones has to be at least ${TONES} tones for each bar, in semitones from the note, such as [[0, 3, 7], [-2, 2, 5]]`);
  if (right && note === undefined) tell(`${name}.tones needs a note, so no dart gets a tone`);
  return { note: right && isSound(note) ? made(note) : null, tones: right ? tones : [], roll: isSound(roll) ? made(roll) : null };
}

function readPiece(said, name, { tell, meant, made }) {
  if (!said || typeof said !== "object") return void tell(`${name} has to be { bpm, parts }`);
  const { bpm, beats = 4, bars, parts = {}, hooks, answers } = said;
  for (const field of Object.keys(said)) if (!PIECE.includes(field)) tell(`${name}.${field} is no part of a piece${meant(field, PIECE)}`);
  if (!(bpm >= SLOWEST && bpm <= FASTEST)) return void tell(`${name}.bpm has to be its beats in a minute, from ${SLOWEST} to ${FASTEST}, so it isn't played`);
  if (!isWhole(beats, 2, 12)) tell(`${name}.beats has to be the beats of a bar, from 2 to 12, so it is 4`);
  if (bars !== undefined && !isWhole(bars, 1, 64)) tell(`${name}.bars has to be the bars of calm, grow, full and dark, from 1 to 64`);
  // One file is enough, though somebody has to say what for.
  if (parts !== null && (typeof parts !== "object" || Array.isArray(parts))) return void tell(`${name}.parts has to say what each sound is for, such as { full: "tune.mp3" }, so it isn't played`);
  const soundsOf = (value, where) => {
    const list = listOf(value);
    const right = list.filter(isSound);
    if (right.length < list.length) tell(`${where} has to be the name of a file, a function that gives its bytes, or a list of them`);
    return [...new Set(right.map(made))];
  };
  const read = {};
  for (const [part, value] of Object.entries(parts ?? {})) {
    if (PIECE_PARTS.includes(part)) read[part] = soundsOf(value, `${name}.parts.${part}`);
    else tell(`${name}.parts.${part} is no part of a piece${meant(part, PIECE_PARTS)}`);
  }
  if (!STEPS.some((step) => read[step]?.length)) return void tell(`${name}.parts needs calm, grow or full, so it isn't played`);
  return {
    bpm: Number(bpm),
    beats: isWhole(beats, 2, 12) ? beats : 4,
    bars: isWhole(bars, 1, 64) ? bars : null,
    parts: read,
    hooks: soundsOf(hooks, `${name}.hooks`),
    answers: readAnswers(answers, `${name}.answers`, { tell, meant, made }),
  };
}

// What can be played of it, with the function that says the level and the setting of the skin that turns it off, or null.
// `tell` hears what is wrong with it, and `meant(name, known)` says which name somebody meant. `made(sound)` is what stands
// for a sound from then on, and `switches` are the settings that somebody can turn off.
export function readMusic(said, { tell, meant = () => "", made = (sound) => sound, switches = [] }) {
  if (!said || typeof said !== "object") {
    tell("music has to be { pieces: [{ bpm, parts }] }");
    return null;
  }
  for (const field of Object.keys(said)) if (!MUSIC_FIELDS.includes(field)) tell(`music.${field} is no part of the music${meant(field, MUSIC_FIELDS)}`);
  const { level, setting } = said;
  if (level !== undefined && typeof level !== "function") tell("music.level has to be a function: level(state, ui)");
  if (setting !== undefined && !switches.includes(setting)) tell(`music.setting has to be the id of a switch in settings${meant(String(setting), switches)}`);
  const list = listOf(said.pieces);
  if (!list.length) tell("music.pieces needs a piece, such as [{ bpm: 118, parts: { full: \"tune.mp3\" } }]");
  const pieces = list.map((piece, place) => readPiece(piece, `music.pieces[${place}]`, { tell, meant, made })).filter(Boolean);
  if (!pieces.length) return null;
  return { pieces, level: typeof level === "function" ? level : null, setting: switches.includes(setting) ? setting : null };
}
