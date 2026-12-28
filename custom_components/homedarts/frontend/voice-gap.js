/*
 * What the recorded voice of a board still lacks while Ragebait is chosen, as the level of the sayings or as the
 * mood of the evening: how many calls that are, and one tap that records them, with the number of
 * characters on its button. The page "Sound & show" and the sayings in the settings both say it, each in its own
 * look. Nothing is recorded, and nobody pays, before that tap.
 */

import { fill, formatNumber, language, translate } from "./texts.js";

export const RAGEBAIT = "ragebait";
// Why nobody can choose it right now, by what the board tells of it.
export const WHY_CLOSED = { children: "sayings_closed_children", spared: "sayings_closed_spared" };

export class VoiceGap {
  // `drawn` shows what is new.
  constructor(drawn) {
    Object.assign(this, { drawn, line: null, wanted: null });
    this.leave();
  }

  // The pack that speaks, and what the board tells of the evening. Home Assistant hears a question only while
  // Ragebait is chosen, and another one with each change: what a voice lacks goes by how far the caller may go.
  follow(hass, name, { mood, sayings } = {}) {
    this.hass = hass;
    const chosen = name && sayings?.closed !== undefined && [mood, sayings.cheek].includes(RAGEBAIT);
    const wanted = chosen ? JSON.stringify([name, mood, sayings]) : null;
    if (wanted === this.wanted) return;
    const said = !chosen && this.says();
    if (!chosen || name !== this.name) this.leave();
    if (said) this.drawn();
    if (!chosen) return;
    Object.assign(this, { name, wanted, error: "" });
    this.line ??= hass.connection.subscribeMessage(({ recording }) => this.hears(recording), { type: "homedarts/voice_recording" }).catch(() => () => {});
    this.ask();
  }

  leave() {
    this.line?.then((stop) => stop());
    // `starts` is true from the tap until Home Assistant tells of the recording.
    Object.assign(this, { line: null, name: null, wanted: null, pack: null, recording: null, starts: false, error: "" });
  }

  hears(recording) {
    if (!this.wanted) return;
    const recorded = this.recording?.state === "recording";
    Object.assign(this, { recording, starts: false });
    if (recorded && recording?.state !== "recording") {
      if (["failed", "paused"].includes(recording?.state)) this.error = recording.error ?? translate(this.hass, "voice_failed");
      this.ask();
    }
    this.drawn();
  }

  async ask() {
    const { hass, wanted } = this;
    const { packs } = await hass.callWS({ type: "homedarts/voice_packs" }).catch(() => ({ packs: [] }));
    // Somebody has chosen something else meanwhile.
    if (wanted !== this.wanted) return;
    this.pack = packs.find(({ pack }) => pack === this.name) ?? null;
    this.drawn();
  }

  // Nobody pays more than what the button has said.
  async record() {
    const { hass, name: pack, pack: { budget } } = this;
    Object.assign(this, { starts: true, error: "" });
    this.drawn();
    try {
      await hass.callWS({ type: "homedarts/record_voice", language: language(hass), pack, ...(budget && { characters: budget.missing }) });
    } catch (error) {
      Object.assign(this, { starts: false, error: error?.message ?? translate(hass, "voice_failed") });
      // It may cost more by now, and the button says so then.
      this.ask();
    }
  }

  // What there is to say of it, what a button for the tap says, and what went wrong; null for nothing.
  says() {
    const { hass, name, pack, recording, starts, error } = this;
    const t = (key, values = {}) => fill(translate(hass, key), values);
    if (!pack?.missing) return error ? { words: "", tap: "", error } : null;
    const now = recording?.state === "recording" ? recording : starts && { pack: name };
    if (now) return { words: t(now.done ? "voice_recording" : "voice_recording_soon", now), tap: "", error };
    const count = (value) => formatNumber(hass, value);
    const { missing, budget, voice_refused: refused } = pack;
    const words = [t("sayings_gap", { name, count: count(missing) })];
    const without = !hass.user?.is_admin ? "sayings_gap_admin" : refused ? "sayings_gap_refused" : budget?.limit === null && "sayings_gap_limit";
    if (without) return { words: [...words, t(without, { voice: t("caller_voice") })].join(" "), tap: "", error };
    if (!budget) return { words: words[0], tap: t("second_record_free"), error };
    const room = Math.max(0, budget.limit - budget.spent);
    if (budget.missing > room) words.push(`${t("voice_lacks_later", { count: count(room) })}.`);
    if (budget.sure === false) words.push(`${t("voice_lacks_unsure")}.`);
    return { words: words.join(" "), tap: t("sayings_gap_record", { characters: count(budget.missing) }), error };
  }
}
