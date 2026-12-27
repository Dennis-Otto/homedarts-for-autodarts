/*
 * How the sounds of one sentence are joined, so that it is heard as one: in which tone a name is
 * said beside the other words, and how long the voice pauses between two of them. The integration
 * records the names in these tones, see pack_names.py.
 */

// The pauses between two sounds, in seconds, beside the little silence that each keeps: none where
// nobody would pause, that of a comma, and that of a full stop.
export const JOINED = 0;
export const COMMA = 0.1;
export const SENTENCE = 0.3;

// The file of a name is its plain lower case, not the key of a player: Weiß is weiß.
export const soundName = (words) => String(words).trim().toLowerCase();

// The tone of a name beside what is said in a mood; whatever isn't here is loud, as a game shot is.
const TONE_OF = { calm: "calm", sleepy: "calm", happy: "warm", teasing: "warm", tipsy: "warm", whisper: "whisper" };
// The tones that come closest to one, the nearest first. Nobody whispers a name into a loud call.
const NEAREST = {
  calm: ["calm", "warm", "loud"],
  warm: ["warm", "calm", "loud"],
  loud: ["loud", "warm", "calm"],
  whisper: ["whisper", "calm", "warm", "loud"],
};

// The key of a name in a tone. The plain one is warm and ends a sentence: it is the only one of a
// pack of darts-caller, of a voice without moods and of a pack from before there were tones.
const toned = (key, tone, goesOn) => (tone === "warm" && !goesOn ? key : `${key}_${tone}_${goesOn ? "on" : "end"}`);

// The sound of a name beside what is said in a mood, whether the sentence goes on after it or not:
// the nearest one that a pack has, null without any.
export function nameSound(name, mood, goesOn, has) {
  const key = soundName(name);
  const keys = NEAREST[TONE_OF[mood] ?? "loud"].flatMap((tone) => [goesOn, !goesOn].map((on) => toned(key, tone, on)));
  return keys.find(has) ?? null;
}

// The sound of when an evening was, such as "last Friday", beside what is said in a mood: a voice with
// moods has a calm one and a lively one, every other voice one for all.
export function timeSound(key, mood, has) {
  const [calm, lively] = [`when_${key}`, `when_${key}_warm`];
  const keys = ["calm", "whisper"].includes(TONE_OF[mood]) ? [calm, lively] : [lively, calm];
  return keys.find(has) ?? calm;
}

// Every sound that a name can have, the plain one first.
export function nameSounds(name) {
  const key = soundName(name);
  const others = Object.keys(NEAREST).flatMap((tone) => [true, false].map((on) => toned(key, tone, on)));
  return [key, ...others.filter((one) => one !== key)];
}

// The key of a whole sentence that is said with a name, such as yr_40@alex.
export const wholeSound = (key, name) => `${key}@${soundName(name)}`;

// The pause between two parts of a sentence, by the marks that stand between them. Whoever whispers
// breathes in before the next words, and that is as long as a comma.
export function pauseOf(marks, whispered = false) {
  if (/[.:!?…]/.test(marks)) return SENTENCE;
  return /[,;–—]/.test(marks) && !whispered ? COMMA : JOINED;
}
