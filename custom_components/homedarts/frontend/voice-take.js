/*
 * The words in a recording of a microphone, see voice-mic.js: cut out by how loud the room itself is, and as
 * loud as an engine says them.
 *
 * An engine is silent before and after its words. A room is not: it hums and hisses, somebody breathes, and the
 * recording ends with the tap on the screen. So the quietest moments before and after say how loud the room is,
 * and whatever clearly stands out of it for longer than a tap are the words.
 */

// The level is measured in steps of so many seconds, each over twice as long, in dB below full and never below the
// last of these, and only above so many hertz: a room hums below that, and a soft S lies above.
const HEARD_EACH = 0.01;
const HUM = 300;
const SILENT = -80;
// Louder than the room by this much is a sound, and by this much one that somebody has made. Measured with the noise
// of five rooms, which never gets there, also not in the first moment, in which a browser still learns what noise is.
const OVER_ROOM = 6;
const STANDS_OUT = 12;
// So much silence is within a sound, in seconds, and so much between words that belong together.
const GAP = 0.03;
const WITHIN = 0.25;
// What is over so soon and far from every word was the tap on the screen, or a dart. What is so much quieter than the
// loudest words was somebody else, in dB, and right beside them a breath.
const TAP = 0.09;
const FAR = 20;
const BREATHES = 35;
// A room that is closer than this to the loudest words, in dB, covers soft endings: of the calls in five languages,
// at least one in five lost a part there, and at most one in ten where it is farther away.
const COVERS = 28;
// A recorder may begin and end with so many seconds of nothing at all, which say nothing about the room.
const EDGE = 0.25;
// What is kept before and after the words, so that no letter is lost, and how fast it comes and goes, in seconds.
const [BEFORE, AFTER, RISES, FALLS] = [0.04, 0.06, 0.01, 0.03];
// Lower than any voice, in hertz: a hand at the microphone, or a wire beside it.
const RUMBLE = 70;
// How loud an engine speaks, see LOUDNESS in caller-voice.js. A speaker plays the file for an automation as it is.
const LIKE_AN_ENGINE = 0.12;
const NO_LOUDER = 0.98;

// The samples without what is lower than so many hertz.
function without(samples, rate, below) {
  const turn = (2 * Math.PI * below) / rate;
  const [cos, alpha] = [Math.cos(turn), Math.sin(turn) * Math.SQRT1_2];
  const [a, b, c] = [(1 + cos) / 2, -2 * cos, 1 - alpha].map((one) => one / (1 + alpha));
  let [x1, x2, y1, y2] = [samples[0], samples[0], 0, 0];
  return samples.map((x) => {
    const y = a * (x - 2 * x1 + x2) - b * y1 - c * y2;
    [x2, x1, y2, y1] = [x1, x, y1, y];
    return y;
  });
}

function levelsOf(samples, step) {
  const levels = [];
  for (let at = 0; at + 2 * step <= samples.length; at += step) {
    let sum = 0;
    for (let index = at; index < at + 2 * step; index += 1) sum += samples[index] ** 2;
    levels.push(10 * Math.log10(sum / 2 / step + 10 ** (SILENT / 10)));
  }
  return levels;
}

// The level of each step, where the recorder had nothing yet as in the first one with a sound.
function heardFrom(levels) {
  // That one may have it only at its end.
  const first = levels.findIndex((level) => level > SILENT + 1) + 1;
  return first > 1 && first <= EDGE / HEARD_EACH && first < levels.length ? levels.map((level, at) => (at < first ? levels[first] : level)) : levels;
}

// The quietest level until then, for each step.
function quietest(levels) {
  let least = 0;
  return levels.map((level) => (least = Math.min(least, level)));
}

// Where somebody speaks, as the first step and the last one, and how far the loudest words are above the room; null
// where nobody does.
function speaks(samples, step) {
  const back = heardFrom(heardFrom(levelsOf(samples, step)).reverse());
  const after = quietest(back).reverse();
  const levels = back.reverse();
  // The room is as loud as before or as after, whichever is louder: a browser holds its noise down only bit by bit.
  const room = quietest(levels).map((level, at) => Math.max(level, after[at]));
  const sounds = [];
  let sound = null;
  levels.forEach((level, at) => {
    if (level < room[at] + OVER_ROOM) return;
    if (!sound || at - sound.end > GAP / HEARD_EACH) sounds.push((sound = { begin: at, loudest: SILENT, made: false }));
    Object.assign(sound, { end: at, loudest: Math.max(sound.loudest, level), made: sound.made || level > room[at] + STANDS_OUT });
  });
  const groups = [];
  let group = null;
  for (const one of sounds.filter(({ made }) => made)) {
    if (!group || one.begin - group.end > WITHIN / HEARD_EACH) groups.push((group = { all: [], lasts: 0 }));
    group.all.push(one);
    group.end = one.end;
    group.lasts += HEARD_EACH * levels.slice(one.begin, one.end + 1).filter((level) => level > one.loudest - FAR).length;
  }
  const loudest = (list) => Math.max(...list.map((one) => one.loudest));
  const words = groups.filter(({ lasts }) => lasts > TAP).map(({ all }) => ({ all, loudest: loudest(all) }));
  const most = loudest(words);
  const said = words.filter((one) => one.loudest > most - FAR).flatMap(({ all }) => all.filter((one) => one.loudest > most - BREATHES));
  if (!said.length) return null;
  const [begin, end] = [said[0].begin, said[said.length - 1].end];
  return { begin, end, above: most - Math.max(room[begin], room[end]) };
}

// The words of a recording without what is around them, as loud as those of an engine, and whether the room was so
// `loud` that a part of them may be missing; null where nobody spoke.
export function spokenWords(samples, rate) {
  const step = Math.round(HEARD_EACH * rate);
  const where = speaks(without(samples, rate, HUM), step);
  if (!where) return null;
  const from = Math.max(0, where.begin * step - Math.round(BEFORE * rate));
  const words = without(samples, rate, RUMBLE).slice(from, (where.end + 2) * step + Math.round(AFTER * rate));
  // As loud as the scoreboard would play them, see soundShape(): by their tones, without the silence at both ends.
  const peak = words.reduce((most, value) => Math.max(most, Math.abs(value)), 0);
  const isTone = (value) => Math.abs(value) > peak / 100;
  const last = words.reduce((at, value, index) => (isTone(value) ? index : at), 0);
  const tones = words.slice(words.findIndex(isTone), last + 1);
  const mean = Math.sqrt(tones.reduce((sum, value) => sum + value ** 2, 0) / tones.length);
  const gain = Math.min(LIKE_AN_ENGINE / mean, NO_LOUDER / peak);
  const said = words.map((value, at) => value * gain * Math.min(1, at / RISES / rate, (words.length - 1 - at) / FALLS / rate));
  return { said, loud: where.above < COVERS };
}
