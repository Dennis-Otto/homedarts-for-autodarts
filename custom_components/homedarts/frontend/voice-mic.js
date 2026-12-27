/*
 * A call of somebody's own, spoken into the microphone of a phone or a computer, in the settings
 * of the caller. The browser records it, and a small WAV file of the words alone comes out, see
 * voice-take.js, whatever format its recorder has; Home Assistant keeps the file in the voice.
 * Browsers give the microphone to secure pages alone, so without https the settings say that
 * instead. Whatever happens, the microphone is off once nobody records.
 */

import { callerVoice, playCall, silenceCaller } from "./caller-voice.js";
import { sign } from "./signs.js";
import { escapeHtml } from "./texts.js";
import { spokenWords } from "./voice-take.js";

// The calls that somebody may want to shout, with a text of the cards that says what they are.
const MIC_CALLS = [
  ["180", "voice_try_shout"],
  ["140", null],
  ["100", null],
  ["26", null],
  ["0", "say_no_score"],
  ["busted", "say_bust"],
  ["gameshot_l1_n", "say_leg_number"],
  ["gameshot", "say_leg"],
  ["matchshot", "voice_mic_match"],
  ["gameon", "say_game_on"],
];
// The rate of the files, enough for a voice, and how long somebody may speak, in seconds.
const MIC_RATE = 24000;
const MIC_SECONDS = 10;

const asBase64 = (buffer) => btoa(Array.from(new Uint8Array(buffer), (byte) => String.fromCharCode(byte)).join(""));

// What was said, as a file: one channel of 16 bits.
function waveFile(said, rate) {
  const bytes = said.length * 2;
  const file = new DataView(new ArrayBuffer(44 + bytes));
  const words = (at, text) => [...text].forEach((letter, index) => file.setUint8(at + index, letter.charCodeAt(0)));
  words(0, "RIFF");
  file.setUint32(4, 36 + bytes, true);
  words(8, "WAVEfmt ");
  file.setUint32(16, 16, true);
  file.setUint16(20, 1, true);
  file.setUint16(22, 1, true);
  file.setUint32(24, rate, true);
  file.setUint32(28, rate * 2, true);
  file.setUint16(32, 2, true);
  file.setUint16(34, 16, true);
  words(36, "data");
  file.setUint32(40, bytes, true);
  said.forEach((value, index) => file.setInt16(44 + index * 2, Math.max(-1, Math.min(1, value)) * 32767, true));
  return file.buffer;
}

export class VoiceMic {
  // `host` is the element of the settings, which has the words, Home Assistant and the packs.
  constructor(host) {
    this.host = host;
    this.pack = null;
    this.call = MIC_CALLS[0][0];
    this.listened = 0;
    // The recorder while it runs, what was recorded, and what happened, in the words of the user.
    this.recorder = null;
    this.take = null;
    this.said = null;
    // The recording that somebody still waits for: one that they turned away from ends unheard.
    this.turn = null;
  }

  // What a button does. `context` gives the audio for whoever listens.
  async act(act, pack, context) {
    if (act === "open") this.open(pack);
    if (act === "start") {
      // Else the microphone hears it as well.
      silenceCaller();
      await this.start();
    }
    if (act === "stop") this.stop();
    if (act === "keep") await this.keep(false);
    if (act === "more") await this.keep(true);
    if (act === "drop") await this.drop();
    if (act === "hear") await this.hear(context());
  }

  open(pack) {
    this.leave();
    Object.assign(this, { pack: this.pack === pack ? null : pack, take: null, said: null });
    this.host._draw();
  }

  choose(call) {
    this.leave();
    Object.assign(this, { call, take: null, said: null });
  }

  // One that has ended by itself, as when a call takes the microphone, can't be stopped again.
  stop({ recorder } = this) {
    if (recorder && recorder.state !== "inactive") recorder.stop();
  }

  // For another call, or as the settings close: no microphone stays open, and nobody finds the
  // words of one call under another.
  leave() {
    const { recorder } = this;
    this.turn = this.recorder = null;
    this.stop({ recorder });
  }

  async start() {
    this.take = this.said = null;
    const turn = (this.turn = {});
    if (!window.MediaRecorder) {
      this._say("voice_mic_cannot");
      return;
    }
    let stream;
    try {
      stream = await navigator.mediaDevices.getUserMedia({ audio: { echoCancellation: false, noiseSuppression: true, autoGainControl: true } });
    } catch {
      if (this.turn === turn) this._say("voice_mic_denied");
      return;
    }
    const close = () => stream.getTracks().forEach((track) => track.stop());
    if (this.turn !== turn) {
      close();
      return;
    }
    const parts = [];
    let recorder;
    let ended;
    try {
      recorder = new window.MediaRecorder(stream);
      recorder.ondataavailable = ({ data }) => parts.push(data);
      ended = new Promise((resolve) => (recorder.onstop = resolve));
      recorder.start();
    } catch {
      close();
      this._say("voice_mic_cannot");
      return;
    }
    // Whoever looks at something else has ended it, and what they have said until then stays.
    const hides = () => document.visibilityState === "hidden" && this.stop();
    const limit = setTimeout(() => this.stop(), MIC_SECONDS * 1000);
    document.addEventListener("visibilitychange", hides);
    this.recorder = recorder;
    this.host._draw();
    await ended;
    clearTimeout(limit);
    document.removeEventListener("visibilitychange", hides);
    close();
    const take = this.turn === turn ? await this._cut(parts).catch(() => null) : null;
    if (this.turn !== turn) return;
    this.recorder = null;
    this.take = take?.file ?? null;
    if (!take) this._say("voice_mic_empty");
    else this._say(take.loud ? "voice_mic_loud" : null);
  }

  // The words alone, as a WAV file, and whether the room was `loud`; null where nothing was said.
  async _cut(parts) {
    const context = new window.OfflineAudioContext(1, MIC_RATE, MIC_RATE);
    const heard = await context.decodeAudioData(await new Blob(parts).arrayBuffer());
    const channels = Array.from({ length: heard.numberOfChannels }, (_, index) => heard.getChannelData(index));
    const samples = channels[0].map((_, at) => channels.reduce((sum, one) => sum + one[at], 0) / channels.length);
    const { sampleRate } = heard;
    const words = spokenWords(samples, sampleRate);
    if (!words) return null;
    const { said, loud } = words;
    return { loud, file: waveFile(said, sampleRate) };
  }

  // What somebody has just spoken, before anybody keeps it.
  async hear(context) {
    if (!context) return;
    const { take } = this;
    // Each under an address of its own, as the caller keeps what it has read.
    this.listened += 1;
    const url = `own ${this.listened}`;
    silenceCaller();
    const fetch = async () => ({ ok: true, arrayBuffer: async () => take.slice(0) });
    await playCall([{ url }], "", { round: callerVoice.round, context, fetch, even: true });
  }

  _say(key) {
    this.said = key;
    this.host._draw();
  }

  _what() {
    return this.call.startsWith("name ") ? { name: this.call.slice(5) } : { call: this.call };
  }

  async keep(more) {
    if (await this._send({ audio: asBase64(this.take), more })) {
      this.take = null;
      this._say("voice_mic_kept");
    }
  }

  async drop() {
    if (await this._send({ audio: null })) this._say("voice_mic_removed");
  }

  async _send(what) {
    const message = { type: "homedarts/own_sound", pack: this.pack, ...this._what(), ...what };
    return this.host._keepOwn(message);
  }

  // Whether somebody has spoken this call themselves already.
  _mine(pack) {
    const { name, call } = this._what();
    return pack.mine.includes(name?.trim().toLowerCase() ?? call);
  }

  // The words of a call as the scoreboard has them, or its number.
  _words([call, key]) {
    if (key === "say_leg_number") return this.host._t(key, { number: this.host._t("say_ordinals").split(", ")[0] });
    return key ? this.host._t(key) : call;
  }

  // How many calls and how many names some keys of what somebody has said are.
  count(keys) {
    const calls = keys.filter((key) => MIC_CALLS.some(([call]) => call === key)).length;
    return { calls, names: keys.length - calls };
  }

  // The buttons of a recording and what has come of it, below what there is to `choose` or to read,
  // or why there is no microphone. `mine` is whether somebody has spoken this themselves already.
  controls(choose, start, mine = false) {
    const t = (key) => escapeHtml(this.host._t(key));
    if (!window.isSecureContext || !navigator.mediaDevices?.getUserMedia) return `<div class="box"><p>${t("voice_mic_https")}</p></div>`;
    const button = (act, words, main = false) =>
      `<button type="button" class="${main ? "main" : ""}" data-do="_mic" data-act="${act}" data-focus="mic ${act}">${words}</button>`;
    const taken = this.take
      ? button("hear", `${sign("play")} ${t("voice_listen")}`) + button("keep", t("voice_mic_keep"), true) + (mine ? button("more", t("voice_mic_more")) : "")
      : "";
    const removes = mine && !this.take && !this.recorder ? button("drop", t("voice_mic_remove")) : "";
    return `<div class="box mic">${choose}<p>${t("voice_mic_quiet")}</p>
      ${this.recorder ? `<p role="status">${t("voice_mic_running")}</p>` : ""}
      <div class="chips">${this.recorder ? button("stop", `■ ${t("voice_mic_stop")}`, true) : button("start", `● ${escapeHtml(start)}`, !this.take)}${taken}${removes}</div>
      ${this.said ? `<p role="status">${t(this.said)}</p>` : ""}</div>`;
  }

  html(pack, names) {
    if (this.pack !== pack.pack) return "";
    const { host } = this;
    const t = (key) => escapeHtml(host._t(key));
    const option = (value, text) =>
      `<option value="${escapeHtml(value)}"${value === this.call ? " selected" : ""}>${pack.mine.includes(value.replace(/^name /, "").toLowerCase()) ? "✓ " : ""}${escapeHtml(text)}</option>`;
    const calls = MIC_CALLS.map((one) => option(one[0], this._words(one)));
    const people = names.map((name) => option(`name ${name}`, name));
    const choose = `<p>${t("voice_mic_hint")}</p>
      <label>${t("voice_mic_which")}<select data-mic data-focus="mic call">${calls.join("")}${people.join("")}</select></label>`;
    return this.controls(choose, host._t("voice_mic_start"), this._mine(pack));
  }
}
