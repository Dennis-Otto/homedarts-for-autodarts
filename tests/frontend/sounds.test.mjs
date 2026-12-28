// The sounds behind the caller, which tools/sounds makes: that those that ship are the ones that its code
// makes, that a loop goes round without a seam, that each has its loudness, and that chance is the same
// every time. Nobody listens here, so everything is made at a small part of the rate.
import assert from "node:assert/strict";
import { spawnSync } from "node:child_process";
import { readdirSync, readFileSync } from "node:fs";
import { test } from "node:test";
import { fileURLToPath } from "node:url";

process.env.SOUND_RATE = "1500";
const { BEAT, joy, swing, tight, TICK } = await import("../../tools/sounds/band.mjs");
const { BARS, HIT, HITS } = await import("../../tools/sounds/news.mjs");
const { convolve, dice, filter, loudness, note, RATE, Track } = await import("../../tools/sounds/dsp.mjs");
const { cheer } = await import("../../tools/sounds/crowd.mjs");
const { brass } = await import("../../tools/sounds/music.mjs");
const { made, makeAll, pack, samples, SEAM, shipped, SOUNDS, sources, VOICE } = await import("../../tools/sounds/make.mjs");
const { loadCards } = await import("./dom.mjs");
const { BAND_BEHIND, BANDS, BEHIND, birthdaySheet, HEART, SONG, soundsOfShow, victorySheet, WALK_ON } = await loadCards();

const { sources: madeOf, files } = JSON.parse(readFileSync(new URL("../../tools/sounds/made.json", import.meta.url), "utf-8"));
const FRONTEND = new URL("../../custom_components/homedarts/frontend/", import.meta.url);
const near = (value, wanted, by, what) => assert.ok(Math.abs(value - wanted) <= by, `${what}: ${value} instead of ${wanted}`);
const sounds = (track) => {
  assert.ok(track.peak > 0.01, "nothing is heard");
  assert.ok([...track.left, ...track.right].every(Number.isFinite), "no number");
};

test("the sounds that ship are those that the code makes", () => {
  // After a change of tools/sounds: node tools/sounds/make.mjs, which needs ffmpeg.
  assert.equal(madeOf, sources());
  const there = readdirSync(FRONTEND).filter((name) => name.startsWith("desk-") && name.endsWith(".mp3"));
  assert.deepEqual(there, Object.keys(SOUNDS).map((name) => `desk-${name}.mp3`).sort());
  assert.deepEqual(Object.keys(files).sort(), Object.keys(SOUNDS).sort());
  for (const [name, { sha256 }] of Object.entries(files)) assert.equal(shipped(name).sha256, sha256, name);
  // What a leg or the beginning of a match needs comes while somebody throws, also over a slow Wi-Fi.
  const size = (names) => names.reduce((sum, name) => sum + shipped(name.replace(/^desk-|\.mp3$/g, "")).bytes, 0);
  const show = { closes: true, progress: 1, tension: 1 };
  for (const piece of BANDS.keys()) assert.ok(size(soundsOfShow(show, piece)) < 400_000);
  assert.ok(size(WALK_ON) < 250_000);
});

test("a loop has a little of itself at both ends, and goes round without a seam", () => {
  const track = made({ make: () => tight(3), level: -27, loop: true });
  near(track.seconds, 3 * TICK + 2 * SEAM, 0.01, "its length");
  const round = Math.round(3 * TICK * RATE);
  for (const side of [track.left, track.right]) {
    let [apart, all] = [0, 0];
    for (let n = 0; n + round < side.length; n += 1) {
      apart += (side[n] - side[n + round]) ** 2;
      all += side[n] ** 2;
    }
    assert.ok(apart < all * 0.01, `a seam of ${apart / all}`);
  }
});

test("every sound has its loudness, and none is louder than a speaker can play", () => {
  for (const [level, make] of [[-15, SOUNDS.boom.make], [-3, () => new Track(1).add(brass(220, 0.8), 0, 3)], [-17, () => joy(1.5, { count: 5, clap: 60, whistles: 2, seed: 3 })]]) {
    const track = made({ make, level });
    near(loudness(track), level, 3, "its loudness");
    assert.ok(track.peak <= 10 ** (-1.2 / 20) + 1e-9);
    sounds(track);
  }
});

test("the band is no louder than the voice before it, also with the crowd behind it", () => {
  const crowd = made(SOUNDS.cheer);
  for (const { file } of BANDS) {
    const band = made(SOUNDS[file.replace(/^desk-|\.mp3$/g, "")]);
    assert.ok(loudness(band) <= VOICE, file);
    // Here, both begin at once; on the page, the crowd is two seconds ahead, and quieter by then.
    const both = new Track(band.seconds);
    for (const side of ["left", "right"]) both[side] = band[side].map((value, n) => value + (crowd[side][n] ?? 0));
    assert.ok(loudness(both) <= VOICE + 0.5, `${file}: ${loudness(both)}`);
  }
});

test("everybody cheers on the last note of the song for a birthday, no louder than the voice before it", () => {
  const song = made(SOUNDS.birthday);
  assert.ok(loudness(song) <= VOICE);
  const at = Math.round((SONG.cheers / 1000) * RATE);
  assert.ok(at < song.left.length);
  const crowd = made(SOUNDS["cheer-big"]);
  const both = new Track(SONG.lasts / 1000);
  for (const side of ["left", "right"]) both[side] = both[side].map((_, n) => (song[side][n] ?? 0) + (n < at ? 0 : (crowd[side][n - at] ?? 0)));
  assert.ok(loudness(both) <= VOICE + 0.5, String(loudness(both)));
  assert.deepEqual(birthdaySheet(1, true).map(({ file, after, at: begins = 0 }) => [file, after, begins]), [[SONG.file, 1, 0], ["desk-cheer-big.mp3", 1, SONG.cheers]]);
  // The integration waits as long before the bot throws.
  const host = readFileSync(new URL("../../custom_components/homedarts/host.py", import.meta.url), "utf8");
  assert.equal(Number(host.match(/^SONG = ([\d.]+)$/m)[1]) * 1000, SONG.lasts);
});

test("the integration knows the beat, the chords and the hits of the band of the report", () => {
  const mix = readFileSync(new URL("../../custom_components/homedarts/broadcast_mix.py", import.meta.url), "utf8");
  const says = (name) => mix.match(new RegExp(`^${name} = "?([^"\\n]+)"?$`, "m"))[1];
  const [minute, beats] = says("BEAT").split(" / ").map(Number);
  near(minute / beats, BEAT, 1e-9, "the beat");
  assert.equal(says("CHORDS"), BARS.map(([chord]) => chord).join(""));
  assert.equal(says("HITS"), Object.keys(HITS).join(""));
  assert.equal(Number(says("HIT")), HIT);
  assert.equal(Number(says("SPARE")), SEAM);
  near(Number(says("SWING")), swing(0.5) / BEAT, 1e-9, "the second half of a beat");
});

test("the hit and the crowd for whoever walks on are no louder than their name", () => {
  const crowd = made(SOUNDS["cheer-big"]);
  for (const name of ["button", "button-high"]) {
    const both = made(SOUNDS[name]);
    for (const side of ["left", "right"]) both[side] = both[side].map((value, n) => value + (crowd[side][n] ?? 0));
    assert.ok(loudness(both) <= VOICE + 0.5, `${name}: ${loudness(both)}`);
  }
});

test("three hearts for a speaker end by themselves, are softer than the voice, and a small one plays them, too", () => {
  const hearts = made(SOUNDS.heart);
  const loud = Array.from({ length: 30 }, (_, index) => Math.max(...hearts.left.slice(index * 0.1 * RATE, (index + 1) * 0.1 * RATE).map(Math.abs)));
  for (const beat of [0, 1.2, 2.4]) {
    const [first, second, after] = [0, 3, 8].map((tenths) => loud[Math.round(beat * 10) + tenths] ?? 0);
    assert.ok(first > 0.3 && second > 0.2 && after < 0.01, `${beat} s: ${[first, second, after]}`);
  }
  assert.ok(hearts.left.at(-1) ** 2 < 1e-6);
  assert.ok(loudness(hearts) + 20 * Math.log10(HEART.volume.match) < VOICE - 4);
  const small = (sound) => loudness(new Track(sound.seconds).both((_, side) => filter(side ? sound.right : sound.left, "high", 250)));
  assert.ok(small(hearts) > loudness(hearts) - 12, `${small(hearts)} of ${loudness(hearts)}`);
});

test("whatever lies behind a word is more than 20 dB below it, and the band more than 25", () => {
  const below = (name, share) => VOICE - SOUNDS[name].level - 20 * Math.log10(share);
  for (const name of ["march", "tight", "cheer", "cheer-big"]) assert.ok(below(name, BEHIND) > 20, `${name}: ${below(name, BEHIND)}`);
  for (const name of ["triumph", "shuffle", "anthem", "birthday"]) assert.ok(below(name, BAND_BEHIND) > 25, `${name}: ${below(name, BAND_BEHIND)}`);
  for (const piece of BANDS.keys()) {
    const band = victorySheet([{}], true, { size: "whole", piece }).sounds.find(({ file }) => file === BANDS[piece].file);
    assert.equal(band.behind, BAND_BEHIND);
  }
});

test("the desk ends a piece early where one of its parts rings out, and not in the middle of a note", () => {
  for (const { file, short, middle } of BANDS) {
    const track = SOUNDS[file.replace(/^desk-|\.mp3$/g, "")].make();
    const level = (from) => {
      const [start, end] = [from, from + 200].map((at) => Math.round((at / 1000) * RATE));
      const sum = (side) => side.slice(start, end).reduce((all, value) => all + value ** 2, 0);
      return 10 * Math.log10(sum(track.left) + sum(track.right));
    };
    for (const end of [short, middle]) {
      const before = [1000, 800, 600, 400, 200].map((back) => level(end - back));
      assert.deepEqual([...before].sort((a, b) => b - a), before, `${file} rings out until ${end}`);
      assert.ok(level(end) > before.at(-1) + 2, `${file} goes on at ${end}`);
    }
  }
});

test("the band plays its pieces, each from its beginning to its end", () => {
  const played = Object.values(SOUNDS).map(({ make }) => make());
  played.forEach(sounds);
  assert.deepEqual(played.map(({ seconds }) => Math.round(seconds)), [2, 9, 11, 13, 13, 13, 9, 7, 2, 4, 4, 4, 3, 4, 22, 5, 13, 5]);
});

test("the same code makes the same sound every time", () => {
  const some = () => joy(1, { count: 4, clap: 40, whistles: 1, seed: 7 });
  assert.deepEqual(samples(some()), samples(some()));
  assert.notDeepEqual(samples(some()), samples(joy(1, { count: 4, clap: 40, whistles: 1, seed: 8 })));
  const [one, two] = [dice(5), dice(5)];
  assert.deepEqual([one(), one.span(2, 3), one.bell(), one.pick([1, 2, 3])], [two(), two.span(2, 3), two.bell(), two.pick([1, 2, 3])]);
});

test("a note has its pitch, a hall its echo, and what lies beyond a track is cut off", () => {
  assert.deepEqual(["A4", "A3", "C5", "Bb4", "F#4"].map((name) => Math.round(note(name))), [440, 220, 523, 466, 370]);
  assert.deepEqual([...convolve([1, 0, 2], [1, 0.5])].map((value) => Math.round(value * 1000) / 1000), [1, 0.5, 2, 1, 0]);
  const track = new Track(1).add(new Float64Array(RATE).fill(1), 0.5).add(new Float64Array(10).fill(1), -1);
  assert.deepEqual([track.left[0], track.left[RATE - 1] > 0], [0, true]);
  assert.ok(Math.max(...brass(220, 0.2)) > 0.01, "a pitch may be a number");
  // Nobody shouts longer than there is time for.
  const short = new Track(0.2);
  cheer(short, { seconds: 0.2, count: 3 });
  assert.equal(short.peak, 0);
});

test("ffmpeg packs them, here or in a container, and its failure is told", (t) => {
  const before = process.env.FFMPEG;
  t.after(() => (before === undefined ? delete process.env.FFMPEG : (process.env.FFMPEG = before)));
  delete process.env.FFMPEG;
  const track = new Track(0.01);
  const calls = [];
  const run = (command, args, { input }) => (calls.push([command, args, input.length]), { status: 0, stdout: Buffer.from("mp3") });
  assert.equal(String(pack(track, { rate: 96 }, run)), "mp3");
  process.env.FFMPEG = "docker run -i image";
  pack(track, { rate: 64, loop: true }, run);
  assert.deepEqual(calls.map(([command, args, size]) => [command, args.slice(0, 3), args.slice(args.lastIndexOf("-ac"), args.lastIndexOf("-ac") + 2), size]), [
    ["ffmpeg", ["-v", "error", "-f"], ["-ac", "2"], track.length * 8],
    ["docker", ["run", "-i", "image"], ["-ac", "1"], track.length * 8],
  ]);
  assert.throws(() => pack(track, { rate: 96 }, () => ({ status: 1, stderr: "no such codec" })), /ffmpeg failed: no such codec/);
  assert.throws(() => pack(track, { rate: 96 }, () => ({ status: null, error: new Error("not found") })), /ffmpeg failed: not found/);
});

test("whoever makes one of them writes down what it was made of", () => {
  const written = new Map();
  const said = [];
  const io = { run: () => ({ status: 0, stdout: Buffer.from("mp3") }), write: (url, data) => written.set(url.href.split("/").pop(), data), log: (line) => said.push(line) };
  makeAll(["boom"], io);
  assert.deepEqual([...written.keys()], ["desk-boom.mp3", "made.json"]);
  assert.deepEqual(said, ["boom: 2.4 s, 0 KB"]);
  const kept = JSON.parse(written.get("made.json"));
  assert.equal(kept.sources, sources());
  assert.notEqual(kept.files.boom.sha256, files.boom.sha256);
  assert.deepEqual(kept.files.tight, files.tight);
  written.clear();
  makeAll([], io);
  assert.deepEqual([...written.keys()], [...Object.keys(SOUNDS).map((name) => `desk-${name}.mp3`), "made.json"]);
  // From the command line as well, where a slip makes none.
  const { SOUND_RATE: _, ...env } = process.env;
  const { status, stderr } = spawnSync(process.execPath, [fileURLToPath(new URL("../../tools/sounds/make.mjs", import.meta.url)), "bomm"], { env, encoding: "utf-8" });
  assert.equal(status, 1);
  assert.match(stderr, /No sound is called bomm. There are boom, cheer, tight, triumph, shuffle, anthem, birthday, march, roll, button, button-high, cheer-big, heart, cheer-180, news, news-open, news-hits, news-end./);
});
