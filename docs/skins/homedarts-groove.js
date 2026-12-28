// A skin with music that changes with the game, for you to copy: https://dennis-otto.github.io/homedarts-for-autodarts/skins.html
// Licence of this file: MIT-0.
//
// Most skins have files here, { calm: "calm.mp3", full: "full.mp3" }. This one makes its sounds itself, so that it needs none.
const [BPM, BARS, RATE] = [112, 4, 24000];
const BEAT = 60 / BPM;
// The bass, two notes a beat in each bar, as steps from the lowest A. 0 is a rest here.
const BASS = [[1, 0, 1, 1, 0, 4, 0, 6], [1, 0, 1, 1, 0, 4, 0, 8], [6, 0, 6, 6, 0, 8, 0, 6], [4, 0, 4, 4, 0, 1, 0, 11]];
const CHORDS = [[25, 28, 32], [25, 28, 32], [30, 33, 37], [28, 32, 35]];
const pitch = (step) => 55 * 2 ** ((step - 1) / 12);

// Each instrument says how high the wave is so many seconds after a note has begun. The small speaker of a tablet plays
// nothing below 300 Hz, so the bass needs its overtones, or nobody hears it there.
const saw = (turns) => 2 * (turns % 1) - 1;
const bass = (tone) => (time) => (saw(tone * time) + saw(1.005 * tone * time)) * Math.min(1, 300 * time) * Math.exp(-6 * time);
const chord = (tones) => (time) => tones.reduce((sum, tone) => sum + Math.tanh(3 * Math.sin(2 * Math.PI * tone * time)), 0) * Math.exp(-6 * time);
const kick = (time) => Math.sin(2 * Math.PI * (45 * time - 5 * Math.exp(-30 * time))) * Math.exp(-9 * time);
const hat = (time) => (Math.random() * 2 - 1) * Math.exp(-70 * time);
const clap = (time) => (Math.random() * 2 - 1) * Math.exp(-18 * time);
const bell = (tone) => (time) => (Math.sin(2 * Math.PI * tone * time) + 0.4 * Math.sin(8 * Math.PI * tone * time) * Math.exp(-9 * time)) * Math.exp(-5 * time);

// So many beats of silence, with what somebody plays into them, as the bytes of a WAV.
function record(beats, play) {
  const wave = new Float32Array(Math.round(beats * BEAT * RATE));
  // What rings behind the end is at the beginning again, so that the bars go round without a gap.
  play((beat, seconds, loud, instrument) => {
    const from = Math.round(beat * BEAT * RATE);
    for (let at = 0; at < seconds * RATE; at += 1) wave[(from + at) % wave.length] += loud * instrument(at / RATE);
  });
  return wav(wave);
}

// Four bars with as much of the band as `level` says.
const band = (level) =>
  record(4 * BARS, (add) => {
    for (let bar = 0; bar < BARS; bar += 1) {
      const first = 4 * bar;
      BASS[bar].forEach((note, half) => note && add(first + half / 2, 0.45, 0.15, bass(pitch(note))));
      for (const beat of [1.5, 3]) add(first + beat, 0.6, 0.05 + 0.02 * level, chord(CHORDS[bar].map(pitch)));
      for (let beat = 0; beat < 4; beat += 1) {
        if (level >= 2) add(first + beat + 0.5, 0.1, 0.2, hat);
        if (level >= 2 && beat % 2) add(first + beat, 0.25, 0.22, clap);
        if (level >= 3) add(first + beat, 0.4, 0.4, kick);
      }
    }
  });

// How the band answers the darts: a bell with the tones of the chord that plays, and eight strokes a beat for the roll. The
// bell is an A, two octaves above the first tone of the first chord.
const answers = {
  note: () => record(2, (add) => add(0, 1, 0.2, bell(pitch(49)))),
  tones: CHORDS.map((tones) => tones.map((step) => step - CHORDS[0][0])),
  roll: () =>
    record(4, (add) => {
      for (let stroke = 0; stroke < 32; stroke += 1) add(stroke / 8, 0.2, stroke % 8 ? 0.12 : 0.2, clap);
    }),
};

function wav(wave) {
  const bytes = new DataView(new ArrayBuffer(44 + 2 * wave.length));
  const text = (at, words) => [...words].forEach((letter, place) => bytes.setUint8(at + place, letter.charCodeAt(0)));
  text(0, "RIFF");
  bytes.setUint32(4, 36 + 2 * wave.length, true);
  text(8, "WAVEfmt ");
  bytes.setUint32(16, 16, true);
  bytes.setUint16(20, 1, true);
  bytes.setUint16(22, 1, true);
  bytes.setUint32(24, RATE, true);
  bytes.setUint32(28, 2 * RATE, true);
  bytes.setUint16(32, 2, true);
  bytes.setUint16(34, 16, true);
  text(36, "data");
  bytes.setUint32(40, 2 * wave.length, true);
  wave.forEach((value, at) => bytes.setInt16(44 + 2 * at, 32767 * Math.max(-1, Math.min(1, value)), true));
  return bytes.buffer;
}

(window.homedartsSkins ??= []).push({
  id: "groove",
  name: { en: "Groove", de: "Groove" },
  about: { en: "Warm colors, and a band that plays along with the game.", de: "Warme Farben und eine Band, die mit dem Spiel mitgeht." },
  version: "1.0.0",
  api: 1,
  issues: "https://github.com/Dennis-Otto/homedarts-for-autodarts/issues",
  colors: {
    background: "linear-gradient(160deg, #2b0f1f, #4a1d1a)",
    text: "#fff4e6",
    muted: "#d9b8a6",
    line: "#8a5148",
    accent: "#ffb347",
    tile: "#3a1620",
  },
  // The bass and a few chords play at the beginning of a leg, then the hi-hat and the claps come in, and at its end the
  // kick drum.
  music: { pieces: [{ bpm: BPM, parts: { calm: () => band(1), grow: () => band(2), full: () => band(3) }, answers }] },
});
