/*
 * The voice of the caller in the settings of the scoreboard card and of the automatic
 * dashboard: the browser's voice, the packs in the media folder, and a better one, which an
 * engine of Home Assistant records with a tap.
 *
 * Home Assistant builds the forms of the cards. A field without a selector is an element
 * called ha-form- and the type of the field, so this one takes its place in the form like
 * every other field: it gets hass, the value as `data`, `label` and `helper`, and tells a new
 * value with the event value-changed.
 */

import { callerSounds, voicePack, voicePackName } from "./caller.js";
import { callerAudio, callerVoice, loadSound, playCall, resumeCaller, silenceCaller, soundUrl, utter } from "./caller-voice.js";
import { profileNames } from "./players.js";
import { escapeHtml, fill, language, translate, voiceLanguage } from "./texts.js";

export const VOICE_FIELD_TYPE = "homedarts_voice";
export const VOICE_FIELD_ELEMENT = `ha-form-${VOICE_FIELD_TYPE}`;

// Said by an engine in the cloud before anybody chose it: no name of a player.
const NOBODY = "Alex";
// The engine of Home Assistant Cloud, whose voices sound like people.
const NATURAL = "tts.home_assistant_cloud";
const PIPER_DOCS = "https://www.home-assistant.io/integrations/piper/";

const VOICE_CSS = `
  :host { display: block; color: var(--primary-text-color); font-size: 14px; }
  fieldset { border: 0; margin: 0; padding: 0; min-width: 0; }
  legend { padding: 0; font-size: 16px; }
  p { margin: 4px 0; color: var(--secondary-text-color); line-height: 1.4; }
  .voice, .engine { display: flex; flex-wrap: wrap; align-items: center; gap: 4px 12px; padding: 6px 0; }
  .voice + .voice, .engine + .engine { border-top: 1px solid var(--divider-color); }
  label { flex: 1 1 180px; display: flex; align-items: center; gap: 10px; min-height: 40px; cursor: pointer; overflow-wrap: anywhere; }
  label small { display: block; color: var(--secondary-text-color); font-size: 12px; }
  input { width: 20px; height: 20px; margin: 0; accent-color: var(--primary-color); flex: none; }
  .engine > div { flex: 1 1 100%; }
  select { flex: 1 1 180px; min-width: 0; min-height: 40px; padding: 0 8px; border-radius: 8px; font: inherit;
    color: inherit; background: var(--card-background-color); border: 1px solid var(--divider-color); }
  button, a { box-sizing: border-box; min-height: 40px; padding: 8px 14px; border-radius: 20px; font: inherit; cursor: pointer;
    color: var(--primary-text-color); background: none; border: 1px solid var(--divider-color); text-decoration: none; }
  button.main { background: var(--primary-color); border-color: var(--primary-color); color: var(--text-primary-color, #fff); }
  button:disabled { opacity: 0.5; cursor: default; }
  button:focus-visible, a:focus-visible, select:focus-visible, input:focus-visible { outline: 2px solid var(--primary-color); outline-offset: 2px; }
  .better { margin-top: 8px; }
  .box { margin-top: 8px; padding: 10px 14px; border-radius: 12px; border: 1px solid var(--divider-color); }
  .box a { display: inline-block; margin: 4px 0 8px; }
  progress { width: 100%; height: 8px; accent-color: var(--primary-color); }
  .error { color: var(--error-color); }
`;

// An audio context for a sample, unlocked by the tap on it; the caller itself stays as it is.
function sampleContext() {
  const Context = window.AudioContext || window.webkitAudioContext;
  callerAudio.context ??= Context ? new Context() : null;
  resumeCaller();
  return callerAudio.context;
}

export function voiceElements(Base) {
  class VoicePicker extends Base {
    constructor() {
      super();
      this.attachShadow({ mode: "open" });
      // The packs once Home Assistant told them, the engines once somebody asked for them.
      this._packs = null;
      this._engines = null;
      this._recording = null;
      this._error = "";
      this.shadowRoot.addEventListener("click", (event) => {
        const button = event.target.closest("button");
        if (button) this[button.dataset.do](button.dataset);
      });
      this.shadowRoot.addEventListener("change", (event) => {
        if (event.target.name === "voice") this._choose(event.target.value);
      });
    }

    set hass(hass) {
      this._hass = hass;
      this._follow();
    }

    get data() {
      return this._data;
    }

    set data(value) {
      this._data = value;
      this._draw();
    }

    connectedCallback() {
      this._follow();
    }

    disconnectedCallback() {
      this._following?.then((stop) => stop());
      this._following = null;
    }

    _t(key, values = {}) {
      return fill(translate(this._hass, key), values);
    }

    get _admin() {
      return this._hass.user?.is_admin === true;
    }

    // The packs, and how far a recording is, also one that somebody started before.
    _follow() {
      if (this._following || !this._hass || !this.isConnected) return;
      const told = ({ recording }) => this._heard(recording);
      this._following = this._hass.connection.subscribeMessage(told, { type: "homedarts/voice_recording" }).catch(() => () => {});
      this._loadPacks();
    }

    async _loadPacks() {
      const { packs } = await this._ask({ type: "homedarts/voice_packs" }, { packs: [] });
      this._packs = packs;
      this._draw();
    }

    // What Home Assistant answers, or with an error in its words the other answer.
    async _ask(message, otherwise) {
      try {
        return await this._hass.callWS(message);
      } catch (error) {
        this._error = error?.message ?? "";
        return otherwise;
      }
    }

    _heard(recording) {
      const before = this._recording;
      this._recording = recording;
      const bar = this.shadowRoot.querySelector("progress");
      if (recording?.state === "recording" && bar) {
        bar.max = recording.total || 1;
        bar.value = recording.done;
        this.shadowRoot.querySelector(".state").textContent = this._t("voice_recording", recording);
        return;
      }
      if (recording?.state === "failed") {
        this._error = recording.error ?? this._t("voice_failed");
        // The voice from before comes back.
        if (this._former && this._data === recording.pack) this._chooseSoon(this._former.voice);
      }
      if (before?.state === "recording") {
        this._former = null;
        this._loadPacks();
      }
      this._draw();
    }

    // What Home Assistant answered chooses a voice in a task of its own. The settings of an
    // automatic dashboard forget a value for good that comes while they are drawn anew (#1064):
    // the states that arrive together with the answer do just that.
    _chooseSoon(voice) {
      setTimeout(() => {
        // One whose recording has failed already is none to choose.
        const { state, pack } = this._recording ?? {};
        if (state !== "failed" || pack !== voice) this._choose(voice);
      });
    }

    _choose(voice) {
      const value = voicePackName(voice) ?? undefined;
      this.data = value;
      this.dispatchEvent(new CustomEvent("value-changed", { bubbles: true, detail: { value } }));
    }

    // -- samples -----------------------------------------------------------------

    _browser() {
      silenceCaller();
      utter(this._sentence(true), voiceLanguage(this._hass));
    }

    // Two calls of a pack: a 180, and what a player of the pack requires.
    async _pack({ pack }) {
      const context = sampleContext();
      this._error = "";
      const voice = voicePack(await this._ask({ type: "homedarts/voice_pack", pack }, null));
      this._draw();
      if (!voice || !context) return;
      const has = (key) => voice.sounds.has(key);
      const name = profileNames(this._hass).find((player) => has(player.toLowerCase()));
      const calls = [
        { kind: "score", score: 180 },
        { kind: "require", name, remaining: 40, players: name ? 2 : 1 },
      ];
      const sounds = calls.map((call) => callerSounds(call, has, String)).filter(Boolean);
      silenceCaller();
      const options = { round: callerVoice.round, context, fetch: (url) => this._hass.fetchWithAuth(url), even: voice.recorded };
      for (const parts of sounds) {
        await playCall(parts.map(({ sound }) => ({ url: soundUrl(voice.sounds.get(sound)) })), "", options);
      }
    }

    // What an engine makes of the sentence. A real name goes only to one that speaks at home.
    async _engine({ index }) {
      const context = sampleContext();
      const { engine, at_home: atHome } = this._engines[index];
      const { language: spoken, voice } = this._voiceOf(index);
      this._error = "";
      try {
        const { path } = await this._hass.callApi("POST", "tts_get_url", {
          engine_id: engine,
          language: spoken,
          message: this._sentence(atHome),
          ...(voice ? { options: { voice } } : {}),
        });
        const options = { context, fetch: (url) => window.fetch(url), even: true };
        await loadSound(path, options.fetch, context);
        silenceCaller();
        await playCall([{ url: path }], "", { ...options, round: callerVoice.round });
      } catch {
        this._error = this._t("voice_sample_failed");
      }
      this._draw();
    }

    _sentence(atHome) {
      return this._t("voice_sample", { name: (atHome && profileNames(this._hass)[0]) || NOBODY });
    }

    // -- recording ---------------------------------------------------------------

    async _open() {
      this._opened = !this._opened;
      this._draw();
      if (!this._opened) return;
      const { engines } = await this._ask({ type: "homedarts/voice_engines", language: voiceLanguage(this._hass) }, { engines: [] });
      this._engines = engines;
      this._draw();
    }

    _voiceOf(index) {
      const select = this.shadowRoot.querySelector(`select[data-index="${index}"]`);
      return this._engines[index].voices[select ? select.value : 0];
    }

    // The new pack is chosen as soon as its recording starts: whoever saves the settings and
    // closes the page has it on the scoreboard once it is there.
    async _record({ index }) {
      const { engine, name } = this._engines[index];
      const { language: spoken, voice, name: own } = this._voiceOf(index);
      await this._start({ voice: { engine, language: spoken, name: own ?? name, ...(voice ? { voice } : {}) } });
    }

    async _complete({ pack }) {
      await this._start({ pack });
    }

    async _start(what) {
      this._error = "";
      const former = { voice: this._data };
      const answer = await this._ask({ type: "homedarts/record_voice", language: language(this._hass), ...what }, null);
      if (answer) {
        this._opened = false;
        if (answer.pack !== this._data) {
          this._former = former;
          this._chooseSoon(answer.pack);
        }
      }
      this._draw();
    }

    // -- the picture -------------------------------------------------------------

    _draw() {
      if (!this._hass || !this.isConnected) return;
      const root = this.shadowRoot;
      const focus = root.activeElement?.dataset.focus;
      const chosen = [...root.querySelectorAll("select")].map((select) => select.value);
      const html = this._html();
      if (html === this._drawn) return;
      this._drawn = html;
      root.innerHTML = `<style>${VOICE_CSS}</style>${html}`;
      chosen.forEach((value, index) => {
        const select = root.querySelectorAll("select")[index];
        if (select) select.value = value;
      });
      root.querySelector(`[data-focus="${focus}"]`)?.focus();
    }

    _html() {
      const recording = this._recording?.state === "recording" ? this._recording : null;
      const error = this._error ? `<p class="error" role="alert">${escapeHtml(this._error)}</p>` : "";
      return `<fieldset><legend>${escapeHtml(this.label ?? "")}</legend>
        <p>${escapeHtml(this.helper ?? "")}</p>
        ${this._voices(recording)}</fieldset>
        ${error}${recording ? this._progress(recording) : this._better()}`;
    }

    _voices(recording) {
      const own = voicePackName(this._data);
      const packs = this._packs ?? [];
      const rows = [
        this._row("", this._t("voice_browser"), this._t("voice_browser_hint"), !own, "_browser"),
        ...packs.map((pack) => this._packRow(pack, own, recording)),
      ];
      // One that is not there yet, or no longer.
      if (own && this._packs && !packs.some(({ pack }) => pack === own)) {
        const hint = this._t(recording?.pack === own ? "voice_soon" : "voice_missing");
        rows.push(this._row(own, own, hint, true));
      }
      return rows.join("");
    }

    _packRow({ pack, sounds, recorded, missing }, own, recording) {
      const hint = this._t(recorded ? "voice_recorded" : "voice_copied", { count: sounds });
      const complete =
        this._admin && missing && !recording
          ? `<button type="button" data-do="_complete" data-pack="${escapeHtml(pack)}" data-focus="complete ${escapeHtml(pack)}">` +
            `${escapeHtml(this._t("voice_complete", { count: missing }))}</button>`
          : "";
      return this._row(pack, pack, hint, pack === own, "_pack", complete);
    }

    _row(value, name, hint, checked, sample = "", more = "") {
      const focus = escapeHtml(value);
      const listen = sample
        ? `<button type="button" data-do="${sample}" data-pack="${focus}" data-focus="listen ${focus}" ` +
          `aria-label="${escapeHtml(this._t("voice_listen_to", { name }))}">▶ ${escapeHtml(this._t("voice_listen"))}</button>`
        : "";
      return `<div class="voice"><label><input type="radio" name="voice" value="${focus}" data-focus="voice ${focus}"${checked ? " checked" : ""}>
        <span>${escapeHtml(name)}<small>${escapeHtml(hint)}</small></span></label>${more}${listen}</div>`;
    }

    _progress(recording) {
      return `<div class="box"><p class="state" id="state">${escapeHtml(this._t("voice_recording", recording))}</p>
        <progress max="${recording.total || 1}" value="${recording.done}" aria-labelledby="state"></progress>
        <p role="status">${escapeHtml(this._t("voice_recording_hint"))}</p></div>`;
    }

    _better() {
      if (!this._admin) return `<p>${escapeHtml(this._t("voice_admin"))}</p>`;
      const button =
        `<button type="button" class="better${this._opened ? "" : " main"}" data-do="_open" data-focus="open" ` +
        `aria-expanded="${this._opened === true}">${escapeHtml(this._t("voice_better"))}</button>`;
      if (!this._opened || !this._engines) return button;
      const rows = this._engines.map((engine, index) => this._engineRow(engine, index)).join("");
      const hint = rows ? `<p>${escapeHtml(this._t("voice_better_hint"))}</p>${rows}` : "";
      // Home Assistant starts with an engine that sounds like a robot, too.
      const natural = this._engines.some(({ engine, at_home: atHome }) => atHome || engine === NATURAL);
      return `${button}<div class="box">${hint}${natural ? "" : this._ways(this._t(rows ? "voice_more" : "voice_none"))}</div>`;
    }

    _engineRow({ name, at_home: atHome, voices }, index) {
      const called = (voice) => (voice.name ? `${voice.name} (${voice.language})` : voice.language);
      const options = voices.map((voice, number) => `<option value="${number}">${escapeHtml(called(voice))}</option>`).join("");
      // A single voice needs no list to choose from.
      const several = voices.length > 1;
      const title = several ? name : `${name}, ${called(voices[0])}`;
      const label = escapeHtml(this._t("voice_of", { name }));
      const list = `<select data-index="${index}" data-focus="select ${index}" aria-label="${label}">${options}</select>`;
      return `<div class="engine"><div><strong>${escapeHtml(title)}</strong><p>${escapeHtml(this._t(atHome ? "voice_at_home" : "voice_in_cloud"))}</p></div>
        ${several ? list : ""}
        <button type="button" data-do="_engine" data-index="${index}" data-focus="sample ${index}"
          aria-label="${escapeHtml(this._t("voice_listen_to", { name }))}">▶ ${escapeHtml(this._t("voice_listen"))}</button>
        <button type="button" class="main" data-do="_record" data-index="${index}" data-focus="record ${index}">${escapeHtml(this._t("voice_record"))}</button></div>`;
    }

    // The two ways to a voice that sounds like a person, each with the page that begins it.
    _ways(hint) {
      const { components } = this._hass.config;
      const apps = components.includes("hassio") && components.includes("my");
      const piper = apps ? "/_my_redirect/supervisor_addon?addon=core_piper" : PIPER_DOCS;
      const cloud = components.includes("cloud") ? "/config/cloud" : "https://www.nabucasa.com/";
      const way = (words, open, href) =>
        `<p>${escapeHtml(words)}</p><a href="${href}" target="_blank" rel="noreferrer">${escapeHtml(open)}</a>`;
      return `<p>${escapeHtml(hint)}</p>
        ${way(this._t("voice_way_piper"), this._t("voice_open_piper"), piper)}
        ${way(this._t("voice_way_cloud"), this._t("voice_open_cloud"), cloud)}`;
    }
  }

  return { [VOICE_FIELD_ELEMENT]: VoicePicker };
}
