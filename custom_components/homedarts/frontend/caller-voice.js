/*
 * How the caller speaks: the sound of the page, which wants a tap, the browser's own voice, the
 * sounds of a voice pack and the crowd after a 180. What it says is in caller.js, and whose turn
 * it is in caller-queue.js.
 */

import { CallerQueue } from "./caller-queue.js";
import { makeCrowd } from "./crowd.js";
import { keepHere, keptHere } from "./page.js";

// The sound of the page ---------------------------------------------------------

// One audio context for every card; browsers allow sound only after a tap. `wanted` says that
// somebody switched the sound on here before the page was loaded, null until a card asks;
// `waits`, that the browser wants another tap for it; and `voice`, whether the browser has a
// voice of its own, null as long as nobody knows.
export const callerAudio = { unlocked: false, context: null, wanted: null, waits: false, voice: null };

// What this device keeps: whether somebody wants the sound, and that it told of its poor voice.
const SOUND = "homedarts-sound";
const ROBOT = "homedarts-robot";
// Within this time, a browser that lets a page sound without a tap has done so, in milliseconds.
const SETTLED = 800;
let settling;

// Every card of the page shows whether the sound is on.
const tell = () => window.dispatchEvent(new CustomEvent("homedarts-sound"));

// Browsers start and resume sound only after a tap; one that still refuses says so in vain,
// as the next tap asks again.
export const resumeCaller = () => callerAudio.context?.resume?.()?.catch?.(() => {});

function soundContext() {
  const Context = window.AudioContext || window.webkitAudioContext;
  if (!callerAudio.context && Context) callerAudio.context = new Context();
  return callerAudio.context;
}

function unlock() {
  clearTimeout(settling);
  Object.assign(callerAudio, { unlocked: true, wanted: false, waits: false });
  findVoice();
}

// Turns the sound of the page on or off, with the tap that browsers want for it. The device
// remembers it: what somebody switched off stays off.
export function switchSound(on) {
  keepHere(SOUND, on ? "on" : "off");
  if (on) {
    soundContext();
    resumeCaller();
    unlock();
  } else {
    Object.assign(callerAudio, { unlocked: false, wanted: false, waits: false });
    silenceCaller();
  }
  tell();
}

// Whoever switched the sound on here has it again after the page was loaded anew: at once where
// the browser allows that, as a kiosk can, or on a page that somebody has tapped already, and
// otherwise with the next tap, see waits.
export function restoreSound() {
  if (callerAudio.unlocked || callerAudio.wanted !== null) return;
  callerAudio.wanted = keptHere(SOUND) === "on";
  if (!callerAudio.wanted) return;
  const context = soundContext();
  const sounds = () => {
    if (!callerAudio.wanted || context?.state !== "running") return;
    unlock();
    tell();
  };
  context?.addEventListener("statechange", sounds);
  resumeCaller();
  sounds();
  if (!callerAudio.wanted) return;
  settling = setTimeout(() => {
    callerAudio.waits = true;
    tell();
  }, SETTLED);
}

// A tablet that slept, or a phone call in between, can leave the audio context suspended:
// the recorded calls and the fanfare then stay silent. It goes on as the page shows again,
// or at the latest with the next tap, where the browser wants one.
export function wakeCaller() {
  const { unlocked, context } = callerAudio;
  // iOS calls it interrupted.
  if (!unlocked || !["suspended", "interrupted"].includes(context?.state) || document.visibilityState === "hidden") return;
  resumeCaller();
}

// The browser's voice ------------------------------------------------------------

// The voices that a device brings, by what their names say of them, the best first: those that
// sound like a person, and at the end the robot of a small computer with Linux.
const GRADES = [/premium|natural|neural|siri/i, /enhanced|erweitert|améliorée|mejorada|verbeterd/i];
const ROBOTS = /espeak/i;
const spoken = (lang) => String(lang).toLowerCase().replace("_", "-");
const called = (voice) => `${voice.name} ${voice.voiceURI}`;

function voicesOf(lang) {
  const own = spoken(lang).split("-")[0];
  const voices = window.speechSynthesis?.getVoices?.() ?? [];
  return voices.filter((voice) => spoken(voice.lang).split("-")[0] === own);
}

// A voice of the device that is better than the one the browser would take, or null. One that
// sends the words to the internet is nobody's choice but the user's.
export function bestVoice(lang) {
  const local = voicesOf(lang).filter((voice) => voice.localService);
  const near = [...local.filter((voice) => spoken(voice.lang) === spoken(lang)), ...local];
  for (const grade of GRADES) {
    const found = near.find((voice) => grade.test(called(voice)));
    if (found) return found;
  }
  return null;
}

// Whether the device speaks this language like a robot only, told once.
export function robotVoice(lang) {
  const voices = voicesOf(lang);
  if (!voices.length || !voices.every((voice) => ROBOTS.test(called(voice))) || keptHere(ROBOT)) return false;
  keepHere(ROBOT, "told");
  return true;
}

// How often and how long to look for the voices of the browser, which come a moment after the
// page, in milliseconds.
const LOOK = 250;
const LOOKS = 12;

// Whether the browser can say words at all. The WebView of Android has no speech, and a computer
// with Linux may have no voice for it; then nothing would be heard, and nobody would know why.
async function findVoice() {
  const speech = window.speechSynthesis;
  const speaks = Boolean(speech) && typeof SpeechSynthesisUtterance !== "undefined";
  const known = () => callerAudio.voice || typeof speech.getVoices !== "function" || speech.getVoices().length > 0;
  for (let look = 0; speaks && look < LOOKS && !known(); look += 1) await new Promise((done) => setTimeout(done, LOOK));
  callerAudio.voice = speaks && known();
  tell();
}

// Words in the browser's voice, in the language of the card; nothing without a voice.
export function utter(text, lang, volume = 1) {
  const speech = window.speechSynthesis;
  if (!text || !speech || typeof SpeechSynthesisUtterance === "undefined") return null;
  const utterance = new SpeechSynthesisUtterance(text);
  // The words are those of the card's language, so the voice must be too.
  utterance.lang = lang;
  utterance.volume = volume;
  const voice = bestVoice(lang);
  if (voice) utterance.voice = voice;
  // A browser that speaks has a voice, also one that lists none.
  utterance.onstart = () => {
    if (callerAudio.voice) return;
    callerAudio.voice = true;
    tell();
  };
  // Browsers forget an utterance that nobody holds, and never tell its end.
  callerVoice.words = utterance;
  speech.speak(utterance);
  return utterance;
}

// How much longer than its words a call may take before the next one comes anyway, and how often
// to look whether a browser that doesn't tell the end has fallen silent, in milliseconds.
const SPEECH_GRACE = 3000;
const SPEECH_PER_CHARACTER = 120;
const LISTEN = 200;

export function sayWords(text, lang, volume) {
  callerVoice.cheering?.quiet();
  const utterance = utter(text, lang, volume);
  if (!utterance) return null;
  const speech = window.speechSynthesis;
  return new Promise((resolve) => {
    const until = Date.now() + SPEECH_GRACE + text.length * SPEECH_PER_CHARACTER;
    let began = false;
    const watch = setInterval(() => {
      if ((began && speech.speaking === false) || Date.now() >= until) done();
      began ||= speech.speaking === true;
    }, LISTEN);
    const playing = {};
    const done = () => {
      clearInterval(watch);
      if (callerVoice.playing === playing) callerVoice.playing = null;
      resolve();
    };
    playing.stop = done;
    callerVoice.playing = playing;
    Object.assign(utterance, { onend: done, onerror: done });
  });
}

// The sounds of a pack -----------------------------------------------------------

// `sounds` are the decoded ones, kept for the next calls; `files` those that came ahead of their
// call, as Home Assistant sent them; `playing` is what plays now, `rest` until when on the clock
// of the audio context, `cheering` the crowd, and `sounded` when a film or a skin had a sound for a
// moment last. Whatever ends a call begins a new round.
export const callerVoice = {
  round: 0,
  sounds: new Map(),
  files: new Map(),
  ahead: null,
  playing: null,
  rest: 0,
  words: null,
  crowd: null,
  cheering: null,
  sounded: 0,
};
// The decoded sounds kept, the most recent last.
const KEPT_SOUNDS = 64;
// How much longer than its sound a part of a call may take before the next one comes anyway, as
// when a suspended audio context never ends a sound.
const SOUND_GRACE = 1000;
// A sound that hasn't come by then leaves its call to the browser's voice, in milliseconds.
const SOUND_WAIT = 1200;

// A call of several sounds is one sentence: each sound is played from its first tone to its
// last, whatever silence the file has around them, and the next one comes after the short
// pause of a comma. The next call waits as long as between two sentences.
const COMMA = 0.12;
const FULL_STOP = 0.35;
// Whatever is quieter than a hundredth of the loudest tone is silence, and the seconds kept of
// it, so that no consonant is cut off.
const SILENCE = 0.01;
const KEEP_BEFORE = 0.01;
const KEEP_AFTER = 0.04;
// How loud the sounds of a pack that HomeDarts recorded are, as the root mean square of their
// tones: engines speak one word louder than the next. A pack from elsewhere keeps the loudness
// its maker gave it. No sound gets louder than it can without distortion.
const LOUDNESS = 0.12;
const LOUDEST = 0.98;

// A sound that is cut off fades out within so many seconds: one that just stops clicks.
const CUT = 0.05;

// Where a decoded sound begins and ends, in seconds, and how much louder it has to be played.
export function soundShape(buffer) {
  const { sampleRate, length } = buffer;
  const channels = Array.from({ length: buffer.numberOfChannels }, (_, index) => buffer.getChannelData(index));
  let peak = 0;
  for (const data of channels) for (const value of data) peak = Math.max(peak, Math.abs(value));
  if (!peak) return { from: 0, length: length / sampleRate, gain: 1 };
  const loud = (index) => channels.some((data) => Math.abs(data[index]) > peak * SILENCE);
  let first = 0;
  while (!loud(first)) first += 1;
  let last = length - 1;
  while (!loud(last)) last -= 1;
  let sum = 0;
  for (const data of channels) for (let index = first; index <= last; index += 1) sum += data[index] ** 2;
  const mean = Math.sqrt(sum / channels.length / (last - first + 1));
  const from = Math.max(0, first / sampleRate - KEEP_BEFORE);
  const end = Math.min(length / sampleRate, (last + 1) / sampleRate + KEEP_AFTER);
  return { from, length: end - from, gain: Math.min(LOUDNESS / mean, LOUDEST / peak) };
}

// One of the files of a key, at random, as darts-caller plays them, of those that are here already.
export function soundUrl(urls) {
  const here = urls.filter((url) => callerVoice.files.has(url));
  const choice = here.length ? here : urls;
  return choice[Math.floor(Math.random() * choice.length)];
}

async function fetchSound(url, fetch) {
  const response = await fetch(url);
  if (!response.ok) throw Object.assign(new Error(`${url}: ${response.status}`), { status: response.status });
  return response.arrayBuffer();
}

// Decoding takes the data away, so what came ahead is copied for it.
const soundData = async (url, fetch) => callerVoice.files.get(url)?.slice(0) ?? fetchSound(url, fetch);

// A sound decoded for the audio context, with its shape; one that failed is asked for again
// next time.
export function loadSound(url, fetch, context) {
  const kept = callerVoice.sounds;
  const sound =
    kept.get(url) ??
    soundData(url, fetch)
      .then((data) => context.decodeAudioData(data))
      .then((buffer) => ({ buffer, ...soundShape(buffer) }));
  kept.delete(url);
  kept.set(url, sound);
  sound.catch(() => kept.delete(url));
  for (const old of [...kept.keys()].slice(0, -KEPT_SOUNDS)) kept.delete(old);
  return sound;
}

// How much of a pack comes ahead of its calls, in bytes.
const AHEAD = 16_000_000;

// Brings the files that the next calls may need while nothing happens, one after the other: a
// call then neither waits for the Wi-Fi nor goes to another voice for a hole in it. Whoever asks
// last is served; the files of another pack go. After one that Home Assistant can't be reached
// for, the next match asks again.
export async function loadAhead(urls, fetch) {
  const { files } = callerVoice;
  const mine = {};
  callerVoice.ahead = mine;
  const wanted = new Set(urls);
  for (const url of files.keys()) if (!wanted.has(url)) files.delete(url);
  let bytes = [...files.values()].reduce((sum, { byteLength }) => sum + byteLength, 0);
  for (const url of [...wanted].filter((one) => !files.has(one))) {
    await callerTurns.quiet();
    if (callerVoice.ahead !== mine || !callerAudio.unlocked || bytes >= AHEAD) return;
    const data = await fetchSound(url, fetch).catch(({ status }) => status);
    if (data === undefined) return;
    if (typeof data === "number") continue;
    files.set(url, data);
    bytes += data.byteLength;
  }
}

// Sounds that follow each other, on the clock of the audio context, so that no pause between
// them is longer than it should be, however busy the device is.
export function playSounds(sounds, context, even, volume = 1) {
  let at = Math.max(context.currentTime, callerVoice.rest);
  const gains = [];
  const sources = sounds.map((sound) => {
    const source = context.createBufferSource();
    source.buffer = sound.buffer;
    const gain = context.createGain();
    gain.gain.value = (even ? sound.gain : 1) * volume;
    gains.push(gain);
    source.connect(gain);
    gain.connect(context.destination);
    source.start(at, sound.from, sound.length);
    at += sound.length + COMMA;
    return source;
  });
  callerVoice.rest = at - COMMA + FULL_STOP;
  const silence = () => {
    // The clock of a context that sleeps stands still, and nothing on it would fade.
    const running = context.state === "running";
    if (running) for (const { gain } of gains) gain.setTargetAtTime(0, context.currentTime, CUT / 4);
    for (const source of sources) source.stop(running ? context.currentTime + CUT : 0);
  };
  const playing = {};
  callerVoice.playing = playing;
  const wait = (at - context.currentTime) * 1000 + SOUND_GRACE;
  return new Promise((resolve) => {
    const done = () => {
      clearTimeout(timer);
      if (callerVoice.playing === playing) callerVoice.playing = null;
      resolve();
    };
    // While a tablet sleeps, the clock of its audio context stands still, and what was put on
    // it would all be read out when it wakes: a call that is late is over.
    const timer = setTimeout(() => {
      callerVoice.rest = 0;
      playing.stop();
    }, wait);
    playing.stop = () => {
      silence();
      done();
    };
    sources[sources.length - 1].onended = done;
  });
}

// The parts of a call, its sounds in a row together.
function runs(parts) {
  const found = [];
  for (const part of parts) {
    const before = found[found.length - 1];
    if (part.url && before?.sounds) before.sounds.push(part);
    else found.push(part.url ? { sounds: [part] } : part);
  }
  return found;
}

const inTime = (loading) =>
  new Promise((resolve, reject) => {
    const timer = setTimeout(() => reject(new Error("The sound is late")), SOUND_WAIT);
    loading.finally(() => clearTimeout(timer)).then(resolve, reject);
  });

// One call of a pack: its sounds one after the other, a name without a sound in the browser's
// voice. A sound that does not load in time leaves the whole call to the browser's voice; one the
// browser cannot play ends the call, and the next one still comes. `even` gives every sound
// the same loudness.
export async function playCall(parts, words, { round, lang, fetch, context, even = false, volume = 1 }) {
  let plan;
  try {
    const load = async (part) => (part.url ? { ...part, ...(await loadSound(part.url, fetch, context)) } : part);
    plan = await inTime(Promise.all(parts.map(load)));
  } catch {
    plan = [{ text: words }];
  }
  try {
    for (const part of runs(plan)) {
      if (round !== callerVoice.round) return;
      callerVoice.cheering?.quiet();
      await (part.sounds ? playSounds(part.sounds, context, even, volume) : sayWords(part.text, lang, volume));
    }
  } catch {
    // Nothing more of this call.
  }
}

// The crowd ----------------------------------------------------------------------

// How loud it is beside a voice of full volume, and how much of that is left once the caller speaks.
const CROWD = 0.9;
const BEHIND = 0.2;

// Makes the crowd before somebody needs it. A browser that can't gets along without one.
export const readyCrowd = () => (callerVoice.crowd ??= makeCrowd().catch(() => null));

// The crowd cheers, and goes on behind the calls that follow.
export async function cheer(volume) {
  const { context } = callerAudio;
  const buffer = context && (await readyCrowd());
  if (!buffer || !callerAudio.unlocked) return;
  const [source, gain] = [context.createBufferSource(), context.createGain()];
  source.buffer = buffer;
  // Never quite the same crowd.
  source.playbackRate.value = 0.94 + Math.random() * 0.12;
  gain.gain.value = CROWD * volume;
  source.connect(gain);
  gain.connect(context.destination);
  const fade = (level, seconds) => gain.gain.setTargetAtTime(level, context.currentTime, seconds);
  const cheering = {
    quiet: () => fade(CROWD * BEHIND * volume, 0.12),
    stop: () => {
      fade(0, 0.05);
      source.stop(context.currentTime + 0.3);
    },
  };
  source.onended = () => {
    if (callerVoice.cheering === cheering) callerVoice.cheering = null;
  };
  callerVoice.cheering = cheering;
  source.start();
}

// Whose turn it is ---------------------------------------------------------------

// What the caller says now ends.
function hushCaller() {
  callerVoice.round += 1;
  callerVoice.playing?.stop();
  callerVoice.rest = 0;
  window.speechSynthesis?.cancel();
}

// The calls of the page, one after the other: a call never talks over the one before.
export const callerTurns = new CallerQueue(hushCaller);

// The caller falls silent: what it plays stops, and the calls waiting are dropped.
export function silenceCaller() {
  callerTurns.clear();
  hushCaller();
  callerVoice.cheering?.stop();
}

// The scoreboards on the page. With the last one, its game leaves the page, and the caller has
// nothing more to say. One that is only put elsewhere, as when a tablet is turned, is back at once.
const callers = new Set();
export function callerComes(caller) {
  callers.add(caller);
}
export async function callerLeaves(caller) {
  callers.delete(caller);
  await null;
  if (callers.size || !callerAudio.unlocked) return;
  callerVoice.ahead = null;
  silenceCaller();
}
