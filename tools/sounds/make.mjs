/*
 * Makes the sounds behind the caller, which ship as frontend/desk-*.mp3:
 *
 *     node tools/sounds/make.mjs [name …]
 *
 * ffmpeg packs them. Where it isn't installed, the image of Home Assistant has it, and FFMPEG says how to call it:
 *
 *     FFMPEG="docker run --rm -i --network none --entrypoint ffmpeg ghcr.io/home-assistant/home-assistant:stable"
 *
 * made.json keeps what they were made of, and a test compares it: whoever changes a formula makes the sounds anew.
 */
import { spawnSync } from "node:child_process";
import { createHash } from "node:crypto";
import { readdirSync, readFileSync, writeFileSync } from "node:fs";
import { boom, button, drumroll, joy, march, tight } from "./band.mjs";
import { birthday } from "./birthday.mjs";
import { BEAT, heart, PAUSE } from "../../custom_components/homedarts/frontend/show/heart.js";
import { master, RATE, Track } from "./dsp.mjs";
import { ending, hits, news, opening } from "./news.mjs";
import { anthem, shuffle, triumph } from "./victory.mjs";

const HERE = new URL("./", import.meta.url);
const FRONTEND = new URL("../../custom_components/homedarts/frontend/", HERE);
const MADE = new URL("made.json", HERE);
// The formula that the scoreboards have as well.
const HEART = "../../custom_components/homedarts/frontend/show/heart.js";

// How loud a recorded voice is on the page, which gives each word the same loudness (caller-voice.js), by the measure below. Nothing that
// plays after a victory is louder, also not the band and the crowd together.
export const VOICE = -14;
// Three beats of the heart before a dart that can win, for a speaker in a room, of which nobody knows how large it is: with overtones for a
// small one, and few enough for a large one. A scoreboard makes its own, which goes on (show/tension.js).
const beats = () => {
  const track = new Track(BEAT * 2 + 0.6);
  for (const round of [0, 1, 2]) track.add(heart(RATE, { deep: 1, high: 1 }), round * BEAT - PAUSE);
  return track;
};
// Every sound: how it is made, how loud its loudest 400 ms are, in LUFS, and the kilobits a second that it takes. One with `loop` goes round
// and round, and is mono.
export const SOUNDS = {
  boom: { make: boom, level: -16, rate: 96 },
  cheer: { make: () => joy(9, { count: 240, clap: 480, whistles: 5, seed: 130 }), level: -20, rate: 80 },
  tight: { make: tight, level: -27, rate: 64, loop: true },
  triumph: { make: triumph, level: -17, rate: 80 },
  shuffle: { make: shuffle, level: -17, rate: 80 },
  anthem: { make: anthem, level: -17, rate: 80 },
  // For whoever has a birthday, before the match.
  birthday: { make: birthday, level: -17, rate: 80 },
  // The walk-on of the players. The hit and the crowd come together, as loud as the voice before them.
  march: { make: march, level: -21, rate: 64, loop: true },
  roll: { make: drumroll, level: -19, rate: 64 },
  button: { make: button, level: -16, rate: 80 },
  "button-high": { make: () => button(true), level: -16, rate: 80 },
  "cheer-big": { make: () => joy(4, { count: 170, clap: 420, whistles: 2, seed: 90 }), level: -18.5, rate: 80 },
  // Behind the number that somebody requires.
  heart: { make: beats, level: -19, rate: 64 },
  // The crowd of a 180, as loud as the call before it: nobody says anything just then.
  "cheer-180": { make: () => joy(3.8, { count: 200, clap: 420, whistles: 2, seed: 180 }), level: VOICE, rate: 80 },
  // The sports report, which Home Assistant puts together (broadcast_mix.py).
  news: { make: news, level: -20, rate: 56, loop: true },
  "news-open": { make: opening, level: -18, rate: 96 },
  "news-hits": { make: hits, level: -19, rate: 80 },
  "news-end": { make: ending, level: -17.5, rate: 96 },
};

// So much of a loop is there twice, at each end, in seconds: a window of its exact length then goes round without a seam, wherever in it
// a browser begins, as each of them reads the silence before an mp3 in its own way.
export const SEAM = 0.25;
// The filters of the desk need a moment until they are where they stay.
const SETTLES = 0.5;

function around(track, more) {
  const { left, right, length } = track;
  const wider = new Track(track.seconds + more * 2);
  const from = Math.round(more * RATE);
  const at = (n) => (((n - from) % length) + length) % length;
  wider.left = wider.left.map((_, n) => left[at(n)]);
  wider.right = wider.right.map((_, n) => right[at(n)]);
  return wider;
}

// A sound as it ships, before it is packed.
export function made({ make, level, loop = false }) {
  const track = make();
  if (!loop) return master(track, level);
  const long = master(around(track, SEAM + SETTLES), level);
  const [from, to] = [SETTLES, long.seconds - SETTLES].map((at) => Math.round(at * RATE));
  return new Track((to - from) / RATE).both((_, side) => (side ? long.right : long.left).slice(from, to));
}

// The samples as ffmpeg reads them: 32 bits each, left and right in turn.
export const samples = ({ left, right }) => new Uint8Array(Float32Array.from({ length: left.length * 2 }, (_, n) => (n % 2 ? right : left)[n >> 1]).buffer);

export function pack(track, { rate, loop = false }, run = spawnSync) {
  const [command, ...before] = (process.env.FFMPEG ?? "ffmpeg").split(" ");
  const raw = ["-v", "error", "-f", "f32le", "-ar", RATE, "-ac", 2, "-i", "pipe:0"];
  const mp3 = ["-ac", loop ? 1 : 2, "-c:a", "libmp3lame", "-b:a", `${rate}k`, "-map_metadata", -1, "-f", "mp3", "pipe:1"];
  const { status, stdout, stderr, error } = run(command, [...before, ...raw, ...mp3].map(String), { input: samples(track), maxBuffer: 1e9 });
  if (status !== 0) throw new Error(`ffmpeg failed: ${error?.message ?? stderr}`);
  return stdout;
}

const digest = (data) => createHash("sha256").update(data).digest("hex");
export function sources() {
  const files = [...readdirSync(HERE).filter((name) => name.endsWith(".mjs")), HEART];
  // Git may give the lines another end on Windows.
  return digest(files.sort().map((name) => readFileSync(new URL(name, HERE), "utf-8").replaceAll("\r\n", "\n")).join("\n"));
}

export function shipped(name) {
  const data = readFileSync(new URL(`desk-${name}.mp3`, FRONTEND));
  return { sha256: digest(data), bytes: data.length };
}

// Makes them, some or all, and writes down what they were made of.
export function makeAll(names, { run = spawnSync, write = writeFileSync, log = console.log } = {}) {
  const unknown = names.filter((name) => !(name in SOUNDS));
  if (unknown.length) throw new Error(`No sound is called ${unknown.join(", ")}. There are ${Object.keys(SOUNDS).join(", ")}.`);
  const files = JSON.parse(readFileSync(MADE, "utf-8")).files;
  for (const name of names.length ? names : Object.keys(SOUNDS)) {
    const track = made(SOUNDS[name]);
    const data = pack(track, SOUNDS[name], run);
    write(new URL(`desk-${name}.mp3`, FRONTEND), data);
    files[name] = { sha256: digest(data), seconds: Number(track.seconds.toFixed(2)) };
    log(`${name}: ${track.seconds.toFixed(1)} s, ${Math.round(data.length / 1000)} KB`);
  }
  write(MADE, `${JSON.stringify({ sources: sources(), files }, null, 2)}\n`);
}

if (import.meta.main) makeAll(process.argv.slice(2));
