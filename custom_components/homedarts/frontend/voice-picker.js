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
import { freeVoice } from "./free-voice.js";
import { inventVoice } from "./invent-voice.js";
import { libraryVoices } from "./library-voices.js";
import { newVoice } from "./new-voice.js";
import { profileNames } from "./players.js";
import { ELEVENLABS, sharedVoices } from "./shared-voices.js";
import { sign } from "./signs.js";
import { escapeHtml, fill, formatDateTime, formatNumber, formatPercent, formatter, language, TEXT, translate, voiceLanguage, worth } from "./texts.js";
import { VoiceHelper } from "./voice-helper.js";
import { VoiceMic } from "./voice-mic.js";
import { VoiceNames } from "./voice-names.js";
import { VoiceSentences } from "./voice-sentences.js";

export const VOICE_FIELD_TYPE = "homedarts_voice";
export const VOICE_FIELD_ELEMENT = `ha-form-${VOICE_FIELD_TYPE}`;

// Said by an engine in the cloud before anybody chose it: no name of a player.
const NOBODY = "Alex";
// The engine of Home Assistant Cloud, whose voices sound like people.
const NATURAL = "tts.home_assistant_cloud";
// Where Home Assistant sets up its integration for it, which asks for the key.
const CONNECT = `/config/integrations/dashboard/add?domain=${ELEVENLABS}`;
// And where it says what is wrong with one that is there.
export const REPAIR = `/config/integrations/integration/${ELEVENLABS}`;
// What a pack says whose voice its provider refuses, or has switched off, by the reason.
const REFUSALS = { gone: "voice_gone", denied: "voice_denied", over: "voice_over" };
const PIPER_DOCS = "https://www.home-assistant.io/integrations/piper/";

// How many characters whole sentences may use in an evening, where nobody says otherwise, and a
// number as somebody types it: also 7.000, 7,000 or 7 000.
const EVENING = 2000;
const NUMBER = /^\d{1,8}$/;
const plainNumber = (typed) => {
  const text = String(typed).trim();
  return /^\d{1,3}([.,\s]\d{3})+$/.test(text) ? text.replace(/\D/g, "") : text;
};

export const VOICE_CSS = `
  :host { display: block; color: var(--primary-text-color); font-size: 14px; }
  fieldset { border: 0; margin: 0; padding: 0; min-width: 0; }
  legend { padding: 0; font-size: 16px; }
  p { margin: 4px 0; color: var(--secondary-text-color); line-height: 1.4; }
  .voice, .engine, .proposal { display: flex; flex-wrap: wrap; align-items: center; gap: 4px 12px; padding: 6px 0; }
  .does { display: flex; flex-wrap: wrap; justify-content: flex-end; gap: 4px 12px; margin-inline-start: auto; }
  .voice + .voice, .engine + .engine, .proposal + .proposal { border-top: 1px solid var(--divider-color); }
  label { flex: 1 1 180px; display: flex; align-items: center; gap: 10px; min-height: 40px; cursor: pointer; overflow-wrap: anywhere; }
  label small { display: block; color: var(--secondary-text-color); font-size: 12px; }
  input { width: 20px; height: 20px; margin: 0; accent-color: var(--primary-color); flex: none; }
  .engine > div, .voice > p, .inside > div, .inside > p, .inside > .main { flex: 1 1 100%; min-width: 0; }
  [hidden] { display: none !important; }
  .inside { display: flex; flex-wrap: wrap; align-items: center; gap: 4px 12px; }
  .who { color: var(--primary-text-color); }
  .engine > div > small, .which small { display: block; color: var(--secondary-text-color); font-size: 12px; }
  .pick { display: flex; align-items: center; gap: 8px; }
  .pick select { flex: 1 1 0; }
  .which, .fold { display: flex; flex: 1 1 100%; align-items: center; justify-content: space-between; gap: 12px; padding: 4px 6px 4px 0; border: 0;
    border-radius: 8px; text-align: start; overflow-wrap: anywhere; }
  .fold { justify-content: start; }
  .fold + div label { padding: 4px 0; }
  .fold + div .chips label { padding: 8px 16px; }
  .inside > .main { max-width: 420px; }
  .which::after, .fold::after { content: ""; flex: none; width: 7px; height: 7px; margin: 0 4px 4px; border: solid; border-width: 0 2px 2px 0; transform: rotate(45deg); }
  .which[aria-expanded="true"]::after, .fold[aria-expanded="true"]::after { margin: 4px 4px 0; transform: rotate(-135deg); }
  .steps { margin: 0; padding-inline-start: 22px; }
  .steps li { margin: 10px 0; }
  .box h3 { margin: 4px 0; font-size: 1.05em; }
  .proposal > div:first-child { flex: 1 1 200px; min-width: 0; overflow-wrap: anywhere; }
  .chips { display: flex; flex-wrap: wrap; align-items: center; gap: 6px; margin: 6px 0; }
  .feeling { margin: 12px 0; }
  .feeling legend { font-size: 14px; font-weight: 600; }
  .feeling label { flex: 1 1 0; justify-content: center; min-width: 88px; padding: 0 10px; border-radius: 20px; border: 1px solid var(--divider-color); }
  .feeling .answers label { flex-basis: auto; padding: 8px 16px; }
  .three label { flex-basis: auto; gap: 6px; min-width: 0; padding: 0 6px; }
  .three input { width: 16px; height: 16px; }
  .much { margin: 12px 0; }
  .much legend { font-size: 14px; font-weight: 600; }
  .much label { padding: 6px 0; }
  .much b { color: var(--primary-text-color); white-space: nowrap; }
  .feeling label:has(:checked) { border-color: var(--primary-color); }
  select { flex: 1 1 180px; min-width: 0; min-height: 40px; padding: 0 8px; border-radius: 8px; font: inherit;
    color: inherit; background: var(--card-background-color); border: 1px solid var(--divider-color); }
  button, a { box-sizing: border-box; min-height: 40px; padding: 8px 14px; border-radius: 20px; font: inherit; cursor: pointer;
    color: var(--primary-text-color); background: none; border: 1px solid var(--divider-color); text-decoration: none; }
  button.main { background: var(--ad-accent-fill, var(--primary-color)); border-color: var(--ad-accent-fill, var(--primary-color)); color: var(--text-primary-color, #fff); }
  button.danger { background: var(--error-color); border-color: var(--error-color); color: var(--ad-ground, #fff); }
  button:disabled { opacity: 0.5; cursor: default; }
  button:focus-visible, a:focus-visible, select:focus-visible, input:focus-visible, textarea:focus-visible { outline: 2px solid var(--primary-color); outline-offset: 2px; }
  .engine > .wide { flex-basis: 100%; min-width: 0; }
  .limit input { flex: 0 0 110px; width: 110px; height: auto; min-height: 40px; box-sizing: border-box; padding: 0 10px; border-radius: 8px; font: inherit;
    color: inherit; background: var(--card-background-color); border: 1px solid var(--divider-color); }
  .text { flex-wrap: wrap; gap: 2px 10px; margin: 6px 0; }
  .text span { flex: 1 1 100%; }
  .text input { flex: 1 1 180px; min-width: 0; height: auto; min-height: 40px; box-sizing: border-box; padding: 0 10px; border-radius: 8px; font: inherit;
    color: inherit; background: var(--card-background-color); border: 1px solid var(--divider-color); }
  .add { display: flex; flex-wrap: wrap; align-items: end; gap: 8px; }
  .text textarea, .add textarea { flex: 1 1 180px; min-width: 0; box-sizing: border-box; padding: 8px 10px; border-radius: 8px; font: inherit; resize: vertical;
    color: inherit; background: var(--card-background-color); border: 1px solid var(--divider-color); }
  .box h4 { margin: 16px 0 0; font-size: 14px; font-weight: 600; }
  .box h4 + p { margin-top: 4px; }
  .box:has(> .chips > .danger) { border-color: var(--error-color); }
  /* The place of the last button stays free where there is none, so that the fields stand below each other. */
  .name { display: grid; grid-template-columns: minmax(0, 1fr) minmax(0, 1fr) 40px 40px; align-items: center; gap: 6px; padding: 4px 0; }
  .name span { overflow-wrap: anywhere; }
  .name input { width: auto; height: auto; min-height: 40px; box-sizing: border-box; padding: 0 10px; border-radius: 8px; font: inherit;
    color: inherit; background: var(--card-background-color); border: 1px solid var(--divider-color); }
  .name small { display: block; color: var(--secondary-text-color); }
  .name button { padding: 8px 0; }
  .name .last { grid-column: 4; }
  .name .again { grid-column: 2 / -1; justify-self: end; padding: 8px 14px; }
  .names, .better { margin-top: 8px; }
  .names { margin-right: 12px; }
  .box { margin-top: 8px; padding: 10px 14px; border-radius: 12px; border: 1px solid var(--divider-color); }
  .box a { display: inline-flex; align-items: center; margin: 4px 0 8px; }
  .box .chips a { margin: 0; }
  progress { width: 100%; height: 8px; accent-color: var(--primary-color); }
  .error { color: var(--error-color); }
  .error, [data-came], [data-seen] { scroll-margin: 24px; }
`;

// How much feeling a pack has, see moods.py, and what a new one has.
const FEELINGS = ["sober", "lively", "party"];
const LIVELY = "lively";
// The limit to begin with for a pack that has none, in characters a month.
const SOME = 5000;
// How many characters a sample has, and at the most a name in all its tones, as voice_recorder.py
// leaves room for one.
const SAMPLE = { least: 20, most: 70 };
const A_NAME = 120;
// How long a press, or a list that is open, holds the page as it is, in milliseconds.
const HELD = 20_000;

// What the engines have said on this page: nobody waits, or pays, twice for the same sample,
// however often or impatiently they tap.
const samples = new Map();

// An audio context for a sample, unlocked by the tap on it; the caller itself stays as it is.
export function sampleContext() {
  const Context = window.AudioContext || window.webkitAudioContext;
  callerAudio.context ??= Context ? new Context() : null;
  resumeCaller();
  return callerAudio.context;
}

export function voiceElements(Base) {
  class VoicePicker extends freeVoice(libraryVoices(inventVoice(newVoice(sharedVoices(Base))))) {
    constructor() {
      super();
      this.attachShadow({ mode: "open" });
      // The packs once Home Assistant told them, the engines once somebody asked for them.
      this._packs = null;
      this._engines = null;
      // The packs that somebody has deleted, which can still come back, and the pack or the
      // folder of a deleted one that a question is about, with whatever uses it.
      this._deleted = [];
      this._checked = [];
      this._asks = null;
      this._used = null;
      // Undefined until Home Assistant has told of it, null without one.
      this._recording = undefined;
      this._error = "";
      this._feeling = LIVELY;
      // The language of the caller, null for that of the page.
      this._language = null;
      this._people = new VoiceNames(this);
      this._helper = new VoiceHelper(this);
      this._whole = new VoiceSentences(this);
      this._own = new VoiceMic(this);
      // The voice chosen before in which somebody has spoken themselves, and whether that comes
      // along into a new one.
      this._spokenIn = null;
      this._along = true;
      // What somebody has filled in here for an engine that costs, by its engine: one limit holds
      // for all its voices. Then the engine whose questions are still open, the pack that shows its
      // limit, and what is recorded once that is kept.
      this._allowed = new Map();
      this._question = null;
      // The engines whose new voice is to say every name of the bot as well.
      this._withBots = new Set();
      // The engine whose voices are in view, see _inView, and what somebody has unfolded.
      this._engineInView = undefined;
      this._unfolded = new Set();
      this._limitOf = null;
      this._recordsThen = null;
      // The engine whose sample is on its way, and whether ElevenLabs is there without an answer or
      // without a voice.
      this._speaking = null;
      this._elevenOff = false;
      this._elevenEmpty = false;
      // A tap that leaves a field changes the page between its press and its release, and what is
      // drawn anew by then never hears of the tap, or closes the list that it has just opened. So
      // nothing is drawn until it is over: until the release, or until something in the list is
      // chosen or it loses the focus. Nobody hears of every end, so it holds for a while only.
      this._pressed = null;
      this._late = false;
      this.shadowRoot.addEventListener("mousedown", ({ target }) => {
        this._press(HELD);
        if (!target.matches("select")) window.addEventListener("mouseup", () => this._press(0), { once: true });
      });
      this.shadowRoot.addEventListener("focusout", ({ target }) => {
        if (target.matches("select")) this._press(0);
      });
      this.shadowRoot.addEventListener("click", (event) => {
        const button = event.target.closest("button");
        if (!button) return;
        this._release();
        this[button.dataset.do](button.dataset);
      });
      this.shadowRoot.addEventListener("change", (event) => {
        const { name, value, checked, type, dataset } = event.target;
        if (event.target.matches("select")) this._release();
        // Nothing else depends on such a field, and whoever leaves it is on the way to the next.
        if (dataset.fills) return;
        if (dataset.allow) {
          const given = type === "checkbox" ? checked : type === "radio" ? value === "yes" : value;
          this._allow(dataset.of, { [dataset.allow]: given });
        }
        if (dataset.much || dataset.player) this._whole.choose(dataset, checked);
        if (dataset.picks) this[dataset.picks](value);
        if (name === "voice") this._turnTo(value);
        if (name === "feeling") this._feeling = value;
        if (name === "bots") this._withBots[checked ? "add" : "delete"](value);
        if (["kind", "sound"].includes(name)) this._narrow(name, value);
        if (name === "language") {
          this._speakIn(value);
          this._loadEngines();
          this._asksAnew();
        }
        if (dataset.mic !== undefined) this._own.choose(value);
        if (dataset.along !== undefined) this._along = checked;
        if (name === "spoken") this._people.spell(event.target.dataset.name, value);
        // The moods are those of the voice in the list, and the price that of the model. Whoever
        // leaves a field with the Tab key finds the next one in place, and gets there first.
        if (type === "text") setTimeout(() => this._draw());
        else this._draw();
      });
      // A number that somebody is still typing stays, whatever else comes meanwhile.
      this.shadowRoot.addEventListener("input", ({ target }) => {
        const { value, checked, type, dataset } = target;
        if (["limit", "show"].includes(dataset.allow)) this._allow(dataset.of, { [dataset.allow]: value });
        if (!dataset.fills) return;
        this._filled[dataset.fills] = type === "checkbox" ? checked : value;
        this._typed(dataset.fills);
        if (dataset.fills === "words") this._showWhole(target);
      });
      this.shadowRoot.addEventListener("keydown", (event) => {
        const { key, target: { dataset } } = event;
        if (key === "Enter" && dataset.enter) this[dataset.enter]();
        const no = key === "Escape" && this._asks !== null && this._field("no");
        if (!no) return;
        // The question closes, and the dialog of the settings around it stays.
        event.preventDefault();
        event.stopPropagation();
        this._keep(no.dataset);
      });
    }

    set hass(hass) {
      const engines = this._engineIds(hass);
      const changed = this._opened && engines !== this._engineIds(this._hass);
      const bolder = this._packs && this._levels(hass) !== this._levels(this._hass);
      this._hass = hass;
      this._follow();
      // An engine that somebody has just set up in another tab.
      if (changed) this._loadEngines();
      // What a voice lacks, and what that costs, goes by how far the caller may go.
      if (bolder) this._loadPacks();
    }

    // How cheeky the caller may be on each board of the home, whichever screen says so.
    _levels(hass) {
      const boards = Object.values(hass.entities).filter(({ platform, translation_key: key }) => platform === "homedarts" && key === "practice_remaining");
      return JSON.stringify(boards.map(({ entity_id: id }) => hass.states[id]?.attributes.household?.sayings));
    }

    _press(time) {
      clearTimeout(this._pressed);
      this._pressed = setTimeout(() => this._release(), time);
    }

    _release() {
      clearTimeout(this._pressed);
      this._pressed = null;
      if (this._late) this._draw();
    }

    _engineIds(hass) {
      return Object.keys(hass.states)
        .filter((id) => id.startsWith("tts."))
        .join();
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
      this._own.leave();
      clearTimeout(this._pressed);
      this._pressed = null;
      // Settings that are gone choose nothing any more.
      clearTimeout(this._soon);
    }

    _t(key, values = {}) {
      return fill(translate(this._hass, key), values);
    }

    get _admin() {
      return this._hass.user?.is_admin === true;
    }

    // Whether somebody has deleted a pack, and none has taken its place.
    deleted(pack) {
      return this._deleted.some((one) => one.pack === pack) && !this._packs.some((one) => one.pack === pack);
    }

    // The packs, and how far a recording is, also one that somebody started before.
    _follow() {
      if (this._following || !this._hass || !this.isConnected) return;
      const told = ({ recording, ahead }) => {
        // What a recording has said once isn't said again because of the sentences.
        if (JSON.stringify(recording) !== JSON.stringify(this._recording)) this._heard(recording);
        this._whole.heard(ahead ?? null);
      };
      this._following = this._hass.connection.subscribeMessage(told, { type: "homedarts/voice_recording" }).catch(() => () => {});
      this._loadPacks();
    }

    async _loadPacks() {
      const { packs, deleted = [], checked = [] } = await this._ask({ type: "homedarts/voice_packs" }, { packs: [] });
      // After an update, the page may be newer than Home Assistant until that has started anew.
      this._packs = packs.map((one) => ({ origin: {}, mine: [], ...one }));
      this._deleted = deleted;
      this._checked = checked;
      this._draw();
    }

    // What Home Assistant answers, or with an error in its words the other answer.
    async _ask(message, otherwise, where = "_error") {
      try {
        return await this._hass.callWS(message);
      } catch (error) {
        this[where] = error?.message ?? "";
        return otherwise;
      }
    }

    _heard(recording) {
      const before = this._recording;
      this._recording = recording;
      const bar = this.shadowRoot.querySelector("progress");
      if (recording?.state === "recording" && bar && recording.stopped === before?.stopped) {
        bar.max = recording.total || 1;
        bar.value = recording.done;
        this.shadowRoot.querySelector(".state").textContent = this._howFar(recording);
        return;
      }
      if (["failed", "paused"].includes(recording?.state)) {
        this._error = recording.error ?? this._t("voice_failed");
        // Without a single sound, the voice from before comes back.
        if (!recording.done && this._former && this._data === recording.pack) this._chooseSoon(this._former.voice);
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
      clearTimeout(this._soon);
      this._soon = setTimeout(() => {
        // One whose recording has failed already is none to choose.
        const { state, pack, done } = this._recording ?? {};
        if (!["failed", "paused"].includes(state) || pack !== voice || done) this._choose(voice);
      });
    }

    _choose(voice) {
      const value = voicePackName(voice) ?? undefined;
      this.data = value;
      this.dispatchEvent(new CustomEvent("value-changed", { bubbles: true, detail: { value } }));
    }

    // -- what somebody has spoken themselves ---------------------------------------

    // The voices in which somebody has spoken, once Home Assistant has told of any.
    _ownPacks() {
      return (this._packs ?? []).filter(({ mine }) => mine.length);
    }

    // What would come along from one voice into another one, which may have some of it already.
    _ownOf(source, voice) {
      const mine = (name) => this._ownPacks().find(({ pack }) => pack === name)?.mine ?? [];
      const there = mine(voice);
      const keys = mine(source).filter((key) => !there.includes(key));
      return this._admin && keys.length ? { source, ...this._own.count(keys) } : null;
    }

    // The voice in which somebody has spoken themselves: the chosen one, or the one before it.
    _spoken() {
      const chosen = voicePackName(this._data);
      return this._ownPacks().some(({ pack }) => pack === chosen) ? chosen : this._spokenIn;
    }

    // Nobody loses their own calls without a word when they choose another voice.
    _turnTo(voice) {
      this._spokenIn = this._spoken();
      this._asks = `own/${voice}`;
      this._choose(voice);
    }

    async _bringAlong({ source, pack }) {
      this._error = "";
      this._askAbout(null);
      await this._ask({ type: "homedarts/bring_own_sounds", language: language(this._hass), source, pack }, null);
      await this._loadPacks();
      this._focusOn(`voice ${pack}`);
    }

    _alongBox({ pack, recorded }) {
      const own = recorded && this._ownOf(this._spokenIn, pack);
      if (!own) return "";
      const yes = this._button("_bringAlong", "voice_along_yes", "bring", { source: own.source, pack }, 'class="main"');
      return this._sure(this._t("voice_along"), [this._t("voice_along_what", own)], yes, `voice ${pack}`, "voice_along_no");
    }

    // Into a new voice, also from another one than the chosen one: whoever has forgotten in which
    // they have spoken finds it here.
    _ownForNew() {
      const [most] = this._ownPacks().sort((one, other) => other.mine.length - one.mine.length);
      return this._ownOf(this._spoken() ?? most?.pack, null);
    }

    // The same question before a new voice is recorded, for which the engine then says none of it.
    _alongChoice() {
      const own = this._ownForNew();
      return own
        ? `<label><input type="checkbox" data-along data-focus="along"${this._along ? " checked" : ""}>
          <span>${escapeHtml(this._t("voice_along"))}<small>${escapeHtml(this._t("voice_along_what", own))}</small></span></label>`
        : "";
    }

    // -- samples -----------------------------------------------------------------

    _browser() {
      silenceCaller();
      utter(this._t("voice_sample", { name: this._someone(true) }), voiceLanguage(this._hass));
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
        await playCall(parts.map(({ sound, pause }) => ({ url: soundUrl(voice.sounds.get(sound)), pause })), "", options);
      }
    }

    // A name as the chosen voice says it, before and after somebody spells it for the voices.
    async _hear(name, spoken) {
      const text = spoken || name;
      const own = this._packs?.find(({ pack }) => pack === this._data);
      if (own?.recorded) {
        await this._speak({ pack: own.pack, say: [{ text, mood: "happy" }] }, "names");
        return;
      }
      silenceCaller();
      utter(text, voiceLanguage(this._hass));
    }

    // The words of a sample are in the language of the caller, whatever the page speaks.
    _said(key, values = {}) {
      return fill(TEXT[this._language ?? language(this._hass)][key], values);
    }

    // The caller speaks another language, and so does an idea for a voice that nobody has changed.
    _speakIn(spoken) {
      const idea = this._untouched();
      this._language = spoken;
      if (idea) this._describe(this._said(`voice_make_words_${idea}`));
    }

    // What an engine makes of a 180 and of what a player requires, with the feeling of the pack.
    // A real name goes only to one that speaks at home.
    async _engine({ index }) {
      const { at_home: atHome } = this._engines[index];
      const require = this._said("say_require", { name: this._someone(atHome), remaining: 40 });
      const say = [
        { text: this._said("voice_try_shout"), mood: "shout" },
        { text: require, mood: "calm" },
      ];
      await this._sample(index, { say, feeling: this._feeling });
    }

    // One mood of a voice, as it is.
    async _mood({ index, mood }) {
      await this._sample(index, { say: [{ text: this._said(`voice_try_${mood}`), mood }] });
    }

    async _sample(index, asked) {
      await this._speak({ voice: this._voiceAsked(index), ...asked }, Number(index));
      // It may cost more by now, and the page says so then.
      if (this._error && this._engines[index].budget) await this._loadEngines();
    }

    // Plays what an engine makes of some words.
    async _speak(asked, where) {
      await this._play({ type: "homedarts/voice_sample", language: language(this._hass), ...asked }, where);
    }

    // Plays the sounds that Home Assistant answers with, and says `where` that they are on their way.
    async _play(message, where) {
      await this._playSounds(JSON.stringify(message), () => this._hass.callWS(message), where);
    }

    // The same for whatever gives the sounds: it is asked once for each key.
    async _playSounds(key, ask, where) {
      const context = sampleContext();
      this._error = "";
      const turn = (this._turn = {});
      this._speaking = where;
      this._draw();
      try {
        if (!samples.has(key)) samples.set(key, ask());
        const { sounds, changed } = await samples.get(key);
        // A voice of somebody else that isn't the one any more that they have seen.
        if (changed) {
          samples.delete(key);
          if (this._turn !== turn) return;
          this._speaking = null;
          this._showAgain(changed);
          return;
        }
        const bytes = sounds.map(({ audio }) => Uint8Array.from(atob(audio), (char) => char.charCodeAt(0)).buffer);
        const options = { context, even: true };
        const parts = sounds.map((_, number) => ({ url: `${key} ${number}` }));
        options.fetch = async (url) => ({ ok: true, arrayBuffer: async () => bytes[url.slice(key.length + 1)].slice(0) });
        await Promise.all(parts.map(({ url }) => loadSound(url, options.fetch, context)));
        // Only the last tap is heard.
        if (this._turn !== turn) return;
        silenceCaller();
        playCall(parts, "", { ...options, round: callerVoice.round });
      } catch (error) {
        samples.delete(key);
        if (this._turn !== turn) return;
        // A voice from others has no engine to look after, and says so where somebody has asked for it.
        if (where === "other") {
          this._refused = error.message;
          this._othersOpen = true;
        } else this._error = [this._t("voice_sample_failed"), error.message].filter(Boolean).join(" ");
      }
      this._speaking = null;
      this._draw();
    }

    _someone(atHome) {
      return (atHome && profileNames(this._hass)[0]) || NOBODY;
    }

    // The part of the settings with a name, which may hold whatever a player or a folder is called.
    _field(name) {
      return [...this.shadowRoot.querySelectorAll("[data-focus]")].find((one) => one.dataset.focus === name);
    }

    // -- names -------------------------------------------------------------------

    async _names({ act, name }) {
      if (act === "toggle") await this._people.toggle();
      if (act === "add") await this._people.add(name);
      if (act === "drop") await this._people.drop(name);
      if (act === "ask") this._people.ask(name);
      if (act === "delete") await this._people.remove(name);
      if (act === "leave") await this._people.greet(name, false);
      if (act === "greet") await this._people.greet(name, true);
      if (act === "listen") await this._hear(name, this._field(`spoken ${name}`).value.trim());
      if (act === "typed") {
        const field = this._field("typed");
        const text = field.value;
        field.value = "";
        await this._people.add(text);
      }
    }

    _sayNames({ engine }) {
      return this._helper.choose(engine);
    }

    async _sentences({ act, pack }) {
      if (act === "toggle") await this._whole.toggle(pack);
      else await this._whole.keep();
    }

    // -- a voice of one's own ----------------------------------------------------

    _mic({ act, pack }) {
      this._own.act(act, pack, sampleContext);
    }

    // Whether Home Assistant kept, or removed, a call that somebody has spoken themselves.
    async _keepOwn(message) {
      this._error = "";
      const answer = await this._ask({ ...message, language: language(this._hass) }, "refused");
      await this._loadPacks();
      return answer !== "refused";
    }

    // -- recording ---------------------------------------------------------------

    async _open() {
      this._movedIn = null;
      this._opened = !this._opened;
      this._engineInView = undefined;
      this._draw();
      if (!this._opened) return;
      await this._loadEngines();
      this._toEngine();
    }

    async _loadEngines(spoken = this._asksFor()) {
      const answer = await this._ask({ type: "homedarts/voice_engines", language: spoken }, { engines: [] });
      const chosen = new Map((this._engines ?? []).map(({ engine }, index) => [engine, this._voiceOf(index)?.voice]));
      this._engines = answer.engines;
      this._elevenOff = answer.elevenlabs_off === true;
      this._elevenEmpty = answer.elevenlabs_empty === true;
      this._draw();
      // A voice that was chosen stays so where the new list has it, wherever it stands there: a tap
      // pays for the one that somebody has listened to. Else the best one is chosen, the first.
      this._engines.forEach(({ engine, voices }, index) => {
        const number = voices.findIndex(({ voice }) => voice === chosen.get(engine));
        this._pick("index", index, Math.max(0, number));
      });
      this._draw();
    }

    // The language of the voices to choose from; the calls of darts come from England.
    _asksFor() {
      if (!this._language || this._language === language(this._hass)) return voiceLanguage(this._hass);
      return this._language === "en" ? "en-GB" : this._language;
    }

    // The voice of a row, none where the account has none. A list that is shorter than the one on
    // the page, such as that of another language, begins anew.
    _voiceOf(index) {
      const select = this.shadowRoot.querySelector(`select[data-index="${index}"]`);
      const { voices } = this._engines[index];
      return voices[select?.value] ?? voices[0];
    }

    // Chooses in a list of a row, of the voices or of the models.
    _pick(list, index, number) {
      const select = this.shadowRoot.querySelector(`select[data-${list}="${index}"]`);
      if (select && number >= 0) select.value = String(number);
    }

    // The voice of a row as Home Assistant is asked for it.
    _voiceAsked(index) {
      const { language: spoken, voice } = this._voiceOf(index);
      const model = this._modelOf(index);
      return { engine: this._engines[index].engine, language: spoken, ...(voice ? { voice } : {}), ...(model ? { model: model.id } : {}) };
    }

    // The model of ElevenLabs that speaks, the best one until somebody chooses another.
    _modelOf(index) {
      const models = this._engines[index].account?.models ?? [];
      const select = this.shadowRoot.querySelector(`select[data-model="${index}"]`);
      return models[select?.value] ?? models[0];
    }

    // The recording of a voice that is there already, with the model that is chosen: another one
    // says everything anew.
    _recordedOf(index) {
      const { recorded } = this._voiceOf(index) ?? {};
      return recorded?.model === (this._modelOf(index)?.id ?? null) ? recorded : null;
    }

    // What is still to be recorded with a voice counts, by what the account says that a character
    // costs with the model and the voice: all of it, or what its pack lacks.
    _count(index) {
      const { characters, bots } = this._recordedOf(index) ?? this._engines[index];
      const more = this._withBots.has(this._engines[index].engine) ? this._paid(bots[this._feeling], index) : 0;
      return this._paid(characters[this._feeling], index) + more;
    }

    // What some sentences cost: one of so many characters, or how many there are of each length.
    _paid(sentences, index) {
      const each = (this._modelOf(index)?.price ?? 1) * (this._voiceOf(index)?.rate ?? 1);
      const lengths = Object.entries(typeof sentences === "number" ? { [sentences]: 1 } : sentences);
      return lengths.reduce((sum, [characters, many]) => sum + worth(Number(characters), each) * many, 0);
    }

    // The same for a sample of it.
    _paidSample(index) {
      return { least: this._paid(SAMPLE.least, index), most: this._paid(SAMPLE.most, index) };
    }

    // A model or a voice, with its price where that is another than usual.
    _priced(name, price = 1) {
      return price === 1 ? name : this._t("voice_model_price", { model: name, percent: formatPercent(this._hass, 100 * price) });
    }

    // The account of the engine of a pack, once somebody has looked at the engines.
    _accountOf(budget) {
      return this._engines?.find(({ engine }) => engine === budget.engine)?.account;
    }

    // What of it still fits into the month, by the limit and by what the account has, null for all.
    // So much of both `keeps` its room for something else.
    _fits(count, { limit, spent }, account, keeps = 0) {
      const room = Math.max(0, Math.min(limit - spent, account?.left ?? Infinity) - keeps);
      return count > room ? room : null;
    }

    // What an engine may say: what somebody has filled in here, else what holds already, else what
    // a whole voice needs. Nothing answers for them whether it goes on by itself, until they have.
    _allows({ engine, limit, grows, names, show }, enough) {
      const said = this._allowed.get(engine) ?? {};
      const asked = plainNumber(said.limit ?? limit ?? enough);
      const valid = NUMBER.test(asked);
      // Whoever has a pack of it without new names doesn't get them without a word. A limit alone,
      // which came with a voice of one's own, answers nothing of this.
      const known = (limit !== null && grows !== null) || names || this._packs?.some(({ budget }) => budget?.engine === engine);
      return {
        limit: asked,
        valid,
        grows: said.grows ?? (limit === null ? null : grows),
        names: said.names ?? (known ? names : true),
        // Whole sentences, and how much of the limit they may use in one evening.
        shows: said.shows ?? show > 0,
        show: plainNumber(said.show ?? (show || Math.min(EVENING, valid ? Number(asked) : EVENING))),
      };
    }

    _allow(engine, said) {
      this._allowed.set(engine, { ...this._allowed.get(engine), ...said });
    }

    // What to send of it, or null while a question is open, which then says so.
    _allowance({ engine }, { limit, valid, grows, names, shows, show }) {
      this._error = "";
      if (valid && grows !== null && (!shows || NUMBER.test(show))) {
        this._question = null;
        return { limit: Number(limit), grows, names, show: shows ? Number(show) : 0 };
      }
      // Nobody spends anything month after month without a word: the questions want an answer.
      this._question = engine;
      if (shows && !NUMBER.test(show)) this._unfolded.add(`more ${engine}`);
      this._draw();
      this.shadowRoot.querySelector(".open input").focus();
      return null;
    }

    // The new pack is chosen as soon as its recording starts: whoever saves the settings and
    // closes the page has it on the scoreboard once it is there.
    async _record({ index }) {
      const { budget, engine: id, name: engine } = this._engines[index];
      const name = this._voiceOf(index).name ?? engine;
      const own = this._along && this._ownForNew();
      const asked = { voice: { ...this._voiceAsked(index), name }, feeling: this._feeling, ...(own ? { along: own.source } : {}) };
      if (this._withBots.has(id)) asked.bots = true;
      if (budget) {
        // Nobody pays more for it than what the page says. A Home Assistant that has yet to start anew after an
        // update takes no number, and tells none of the lengths.
        if (typeof this._engines[index].characters[this._feeling] !== "number") asked.characters = this._count(index);
        asked.budget = this._allowance(budget, this._planOf(index));
        if (!asked.budget) return;
      }
      await this._start(asked);
    }

    // The limit to begin with: a whole voice, rounded up, and no more than the account has in a month.
    _enough(index) {
      const enough = Math.max(1, Math.ceil(this._count(index) / 1000)) * 1000;
      return Math.min(enough, this._engines[index].account?.limit ?? enough);
    }

    // A pack of an engine that may cost needs a limit first, also one of an automation.
    async _complete({ pack, bots }) {
      const { budget, bots: theirs } = this._packs.find((one) => one.pack === pack);
      // Nobody pays more than what the button has said, once Home Assistant has started anew after an update.
      const characters = bots ? theirs.characters : budget?.missing;
      const holds = budget && budget.dearer !== undefined;
      const what = { pack, ...(bots && { bots: true }), ...(holds && { characters }) };
      if (budget && budget.limit === null) {
        this._limitOf = pack;
        this._recordsThen = what;
        this._draw();
        this.shadowRoot.querySelector(".limit input").focus();
        return;
      }
      await this._start(what);
    }

    async _stop() {
      await this._ask({ type: "homedarts/stop_recording" }, null);
      this._draw();
    }

    async _start(what) {
      this._error = "";
      const former = { voice: this._data };
      const answer = await this._ask({ type: "homedarts/record_voice", language: language(this._hass), ...what }, null);
      if (answer) {
        this._opened = false;
        this._allowed.clear();
        this._withBots.clear();
        if (answer.pack !== this._data) {
          this._former = former;
          this._chooseSoon(answer.pack);
        }
      } else {
        // It may cost more by now, and the button says so then.
        await (what.pack ? this._loadPacks() : this._loadEngines());
      }
      this._draw();
    }

    // -- deleting ----------------------------------------------------------------

    // Whoever deletes a pack hears first what goes with it, and who is left without it.
    async _askDelete({ pack }) {
      if (this._asks === pack) {
        this._keep({ back: `delete ${pack}` });
        return;
      }
      this._error = "";
      this._used = await this._ask({ type: "homedarts/voice_pack_use", pack }, { dashboards: [], boards: [], players: [], automations: [], records: [] });
      this._shares = null;
      this._askAbout(pack);
    }

    _askRemove({ folder }) {
      this._error = "";
      this._askAbout(this._asks === folder ? null : folder);
    }

    _askAbout(what) {
      this._asks = what;
      this._limitOf = null;
      this._draw();
    }

    _keep({ back }) {
      this._askAbout(null);
      this._focusOn(back);
    }

    async _delete({ pack }) {
      await this._change({ pack });
      const gone = this._deleted.find((one) => one.pack === pack);
      this._focusOn(gone ? `restore ${gone.folder}` : `delete ${pack}`);
    }

    async _restore({ folder, pack }) {
      await this._change({ deleted: folder, back: true });
      this._focusOn(`voice ${pack}`);
    }

    async _remove({ folder }) {
      await this._change({ deleted: folder });
      this._focusOn("voice ");
    }

    async _change(what) {
      this._error = "";
      this._askAbout(null);
      await this._ask({ type: "homedarts/delete_voice_pack", language: language(this._hass), ...what }, null);
      await this._loadPacks();
    }

    // What somebody has just tapped is gone: they go on where it went.
    _focusOn(name) {
      [...this.shadowRoot.querySelectorAll("[data-focus]")].find(({ dataset }) => dataset.focus === name)?.focus();
    }

    // -- the picture -------------------------------------------------------------

    _draw() {
      if (!this._hass || !this.isConnected) return;
      this._late = this._pressed !== null;
      if (this._late) return;
      this._helper.follow(voicePackName(this._data));
      const root = this.shadowRoot;
      const { dataset: { focus } = {}, selectionStart: from, selectionEnd: to } = root.activeElement ?? {};
      const kept = [...root.querySelectorAll("select, textarea"), ...[root.activeElement].filter((one) => one?.matches("[name=spoken]"))];
      const chosen = kept.map((field) => [field.dataset.focus, field.value]);
      const html = this._html();
      if (html === this._drawn) return;
      this._drawn = html;
      root.innerHTML = `<style>${VOICE_CSS}</style>${html}`;
      for (const [name, value] of chosen) {
        const field = this._field(name);
        if (field) field.value = value;
        // What a new list no longer has can't stay chosen.
        if (field?.selectedIndex === -1) field.selectedIndex = 0;
      }
      this._showWhole(this._field("words"));
      const active = this._field(focus);
      active?.focus();
      // Whoever is typing goes on where they were.
      if (typeof from === "number") active?.setSelectionRange(from, to);
    }

    // What is being recorded right now, or null.
    _records() {
      return this._recording?.state === "recording" ? this._recording : null;
    }

    // What went wrong, and what is there all the same.
    _wentWrong() {
      const { state, done: count } = this._recording ?? {};
      const kept = state === "failed" && count ? `<p>${escapeHtml(this._t("voice_kept", { count }))}</p>` : "";
      // Whatever is only over for this month is no error.
      const paused = state === "paused" && this._error === this._recording.error;
      const said = `<p ${paused ? 'role="status"' : 'class="error" role="alert"'}>${escapeHtml(this._error)}</p>${kept}`;
      return this._error ? said : "";
    }

    _html() {
      const recording = this._records();
      return `<fieldset><legend>${escapeHtml(this.label ?? "")}</legend>
        <p>${escapeHtml(this.helper ?? "")}</p>
        ${this._voices(recording)}${this._packs?.length ? `<p>${escapeHtml(this._t("own_caller_where"))}</p>` : ""}</fieldset>
        ${this._gone()}${this._wentWrong()}${this._admin ? this._people.html() : ""} ${recording ? this._progress(recording) : this._better()} ${this._othersPart()}`;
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
        const gone = this._deleted.some(({ pack }) => pack === own) ? "voice_missing_deleted" : "voice_missing";
        rows.push(this._row(own, own, this._t(recording?.pack === own ? "voice_soon" : gone), true));
      }
      return rows.join("");
    }

    _packRow(one, own, recording) {
      const { pack, size, sounds, recorded, missing, budget, bots, refused, voice_refused: silent, until, mine, own: files, origin } = one;
      const words = [this._t(recorded ? "voice_recorded" : "voice_copied", { count: sounds })];
      const from = this._from(origin);
      if (from) words.push(from);
      // Of a voice that its provider refuses, nothing more comes, whatever is missing. One whose
      // last day is over may still say it, with a tap.
      const gone = silent && silent !== "over";
      if (budget && missing && !gone) {
        words.push(this._t("voice_lacks", this._numbers({ count: missing, characters: budget.missing })));
        const fits = budget.limit === null ? null : this._fits(budget.missing, budget, this._accountOf(budget));
        if (fits !== null) words.push(this._t("voice_lacks_later", this._numbers({ count: fits })));
      }
      // The numbers are then what it counts at the least, also those of the names of the bot.
      if (budget?.sure === false && (missing || bots?.names) && !gone) words.push(this._t("voice_lacks_unsure"));
      if (budget?.grows && missing && !silent && !budget.dearer) words.push(this._t("voice_grows", this._numbers({ spent: budget.spent, limit: budget.limit })));
      if (this._waitsForTalks(one)) words.push(this._t("second_where"));
      if (files) words.push(this._t("voice_own", { count: files }));
      words.push(...this._whole.words(one));
      if (refused) words.push(this._t("voice_takes_refused"));
      // A link has no size: its pack is elsewhere, and nobody deletes it from here.
      if (size) words.push(this._t("voice_size", this._size(size)));
      const hint = words.join(". ");
      const note = silent ? this._t(REFUSALS[silent], { date: until && this._day(until) }) : this._untilHint(until) || this._before(one);
      const complete =
        this._admin && (missing || gone) && !recording
          ? `<button type="button" data-do="_complete" data-pack="${escapeHtml(pack)}" data-focus="complete ${escapeHtml(pack)}">` +
            `${escapeHtml(this._t(gone ? "voice_again" : "voice_complete", { count: missing }))}</button>`
          : "";
      // Nobody pays for forty names without a word. The one that plays comes by itself, like a new player.
      const named =
        this._admin && bots?.names && !recording
          ? `<button type="button" data-do="_complete" data-bots="yes" data-pack="${escapeHtml(pack)}" data-focus="bots of ${escapeHtml(pack)}">` +
            `${escapeHtml(this._t("voice_bots", this._numbers({ count: bots.names, characters: bots.characters })))}</button>`
          : "";
      const limit =
        this._admin && budget
          ? `<button type="button" data-do="_limit" data-pack="${escapeHtml(pack)}" data-focus="limit of ${escapeHtml(pack)}" aria-expanded="${this._limitOf === pack}"
              aria-label="${escapeHtml(this._t("voice_budget_of", { name: pack }))}">${escapeHtml(this._t("voice_budget"))}</button>`
          : "";
      const speak =
        this._admin && recorded
          ? `<button type="button" data-do="_mic" data-act="open" data-pack="${escapeHtml(pack)}" data-focus="mic of ${escapeHtml(pack)}" aria-expanded="${this._own.pack === pack}"
              aria-label="${escapeHtml(this._t("voice_mic_of", { name: pack }))}">${escapeHtml(this._t("voice_mic"))}</button>`
          : "";
      const shown = limit && this._limitOf === pack ? this._limitBox(pack, budget) : "";
      const spoken = speak ? this._own.html({ pack, mine }, this._people.everybody()) : "";
      const speaks = this._admin && one.sentences;
      const sentences = speaks ? this._whole.button(one) : "";
      const goesOn = this._admin && origin.goes_on && !recording ? this._namesButton(one) : "";
      const goes = this._admin && size && recording?.pack !== pack;
      const offers = this._admin && (goes || this._offers(origin));
      const open = offers && this._more === pack;
      const more = offers
        ? this._button("_toggleMore", "voice_row_more", `more ${pack}`, { pack }, `aria-expanded="${open}" aria-label="${escapeHtml(this._t("voice_row_more_of", { name: pack }))}"`)
        : "";
      const names = goesOn && this._asks === `names/${pack}` ? this._namesBox(one) : "";
      const follows = this._admin && budget ? this._follows(one.successor, budget.engine, `follows ${pack}`) : "";
      const box = open ? this._moreBox(one, goes) + (goes && this._asks === pack ? this._deleteBox(one) : "") : "";
      const along = this._asks === `own/${pack}` ? this._alongBox(one) : "";
      return this._row(pack, pack, hint, pack === own, "_pack", speak + sentences + limit + complete + named + goesOn + more, note) + (pack === own ? this._helper.html(one) : "") + along + follows + shown + (speaks ? this._whole.html(one) : "") + names + box + spoken;
    }

    // The last day of a voice that its provider switches off, the same day in every time zone.
    _day(until, month = "long") {
      const how = { day: "numeric", month, year: "numeric", timeZone: "UTC" };
      return formatter("date", language(this._hass), how).format(new Date(until));
    }

    _untilHint(until) {
      return until ? this._t("voice_until_hint", { date: this._day(until) }) : "";
    }

    // Whether somebody still has to pay for a dialogue of two commentators, on a page of its own: see second-voice.js.
    _waitsForTalks({ second, expert }) {
      return [second, expert?.missing].some((half) => half?.characters);
    }

    // Whoever pays for a month alone hears in time what their voice doesn't learn any more later.
    _before(one) {
      const waits = one.missing || this._waitsForTalks(one);
      return one.borrowed ? this._t(waits ? "voice_before_missing" : "voice_before_full") : "";
    }

    _button(action, words, focus, data, more = "", values = {}, mark = "") {
      const kept = Object.entries(data).map(([key, value]) => `data-${key}="${escapeHtml(value)}"`);
      return `<button type="button" data-do="${action}" ${kept.join(" ")} data-focus="${escapeHtml(focus)}" ${more}>${mark}${escapeHtml(this._t(words, values))}</button>`;
    }

    _size(bytes) {
      const megabytes = bytes / 1e6;
      return { size: formatNumber(this._hass, Math.max(megabytes, 0.1), megabytes < 10 ? 1 : 0) };
    }

    _deleteBox({ pack, size, recorded, own, aside, origin, voice_refused: gone, until }) {
      const { dashboards, boards, players = [], again } = this._used;
      // Nothing records a voice again that its provider refuses.
      const records = gone ? [] : this._used.records;
      const automations = gone ? [...this._used.automations, ...this._used.records].sort() : this._used.automations;
      // What a voice costs is said in any case, as an automation may pay for it once more.
      const cost = again && !gone ? this._numbers({ characters: again }) : null;
      const anew = cost && !records.length ? this._t("voice_delete_again", cost) : "";
      const words = [
        // What somebody shares can be loaded once more.
        !recorded && origin.kind !== "shared" && this._t("voice_delete_copied"),
        own && this._t("voice_delete_own", { count: own }),
        aside && this._t("voice_delete_aside", { count: aside }),
        dashboards.length && this._t("voice_delete_dashboards", { names: dashboards.join(", ") }),
        boards.length && this._t("voice_delete_boards", { names: boards.join(", ") }),
        players.length && this._t("voice_delete_players", { names: players.join(", ") }),
        automations.length && this._t("voice_delete_automations", { names: automations.join(", ") }),
        records.length && this._t(cost ? "voice_delete_records_cost" : "voice_delete_records", { ...cost, names: records.join(", ") }),
        anew,
        gone && this._t("voice_delete_gone"),
        !gone && until && this._t("voice_delete_until", { date: this._day(until) }),
        this._t("voice_delete_back"),
      ];
      const ask = this._t("voice_delete_ask", { name: pack, ...this._size(size) });
      return this._sure(ask, words.filter(Boolean), this._button("_delete", "voice_delete", "delete now", { pack }, 'class="main"'), `delete ${pack}`);
    }

    // The packs that can still come back, for a month each.
    _gone() {
      if (!this._deleted.length) return "";
      const rows = this._deleted.map(({ pack, folder, size, until }) => {
        const asks = this._asks === folder;
        const hint = this._t("voice_deleted_until", { ...this._size(size), date: formatDateTime(this._hass, until) });
        const named = (key, more = "") => `aria-label="${escapeHtml(this._t(key, { name: pack }))}" ${more}`;
        const back = this._button("_restore", "voice_restore", `restore ${folder}`, { folder, pack }, named("voice_restore_of"));
        const away = this._button("_askRemove", "voice_remove", `remove ${folder}`, { folder }, named("voice_remove_of", `aria-expanded="${asks}"`));
        const now = this._button("_remove", "voice_remove", "remove now", { folder }, 'class="main"');
        const box = asks ? this._sure(this._t("voice_remove_ask", { name: pack }), [], now, `remove ${folder}`) : "";
        return `<div class="engine"><div><strong>${escapeHtml(pack)}</strong><p>${escapeHtml(hint)}</p></div>${back}${away}</div>${box}`;
      });
      return `<fieldset class="feeling"><legend>${escapeHtml(this._t("voice_deleted"))}</legend>${rows.join("")}</fieldset>`;
    }

    // A question in place: what goes along, `back` is the button that asked, and `wrong` why it
    // didn't work out.
    _sure(ask, words, yes, back, no = "voice_delete_no", wrong = "") {
      const lines = words.map((line) => `<p>${escapeHtml(line)}</p>`).join("");
      return `<div class="box" role="group" aria-label="${escapeHtml(ask)}"><strong>${escapeHtml(ask)}</strong>${lines}${wrong && `<p class="error" role="alert">${escapeHtml(wrong)}</p>`}
        <div class="chips">${yes}${this._button("_keep", no, "no", { back })}</div></div>`;
    }

    // What a pack may cost, for whoever changes their mind or has never been asked.
    _limitBox(pack, budget, enough = SOME) {
      const first = this._recordsThen ? `<p role="status">${escapeHtml(this._t("voice_limit_first"))}</p>` : "";
      const keep = this._t(this._recordsThen ? "voice_budget_record" : "voice_budget_keep");
      const allows = this._allows(budget, enough);
      const asks = this._question === budget.engine;
      return `<div class="box">${first}${this._limitField(budget, allows, "voice_limit", asks && !allows.valid)}<p>${escapeHtml(this._limitHint(budget).join(" "))}</p>
        ${this._growsField(budget, allows, asks && allows.valid && allows.grows === null)}${this._othersField(budget, allows, Math.ceil(A_NAME * (budget.each ?? 1)))}
        <button type="button" class="main" data-do="_keepLimit" data-pack="${escapeHtml(pack)}" data-focus="keep limit">${escapeHtml(keep)}</button></div>`;
    }

    _limit({ pack }) {
      this._limitOf = this._limitOf === pack ? null : pack;
      this._recordsThen = null;
      this._question = null;
      this._allowed.clear();
      this._draw();
    }

    async _keepLimit({ pack }) {
      const { budget: asked } = this._packs.find((one) => one.pack === pack);
      const budget = this._allowance(asked, this._allows(asked, SOME));
      if (!budget) return;
      const message = { type: "homedarts/voice_budget", language: language(this._hass), pack, budget };
      const kept = (await this._ask(message, "refused")) !== "refused";
      const records = kept && this._recordsThen;
      if (kept) {
        this._limitOf = null;
        this._recordsThen = null;
        this._allowed.clear();
      }
      // The list of the engines has the limit as well.
      if (this._opened) this._loadEngines();
      await this._loadPacks();
      if (records) await this._start(records);
    }

    _row(value, name, hint, checked, sample = "", more = "", note = "") {
      const focus = escapeHtml(value);
      const listen = sample
        ? `<button type="button" data-do="${sample}" data-pack="${focus}" data-focus="listen ${focus}" ` +
          `aria-label="${escapeHtml(this._t("voice_listen_to", { name }))}">${sign("play")} ${escapeHtml(this._t("voice_listen"))}</button>`
        : "";
      return `<div class="voice"><label><input type="radio" name="voice" value="${focus}" data-focus="voice ${focus}"${checked ? " checked" : ""}>
        <span>${escapeHtml(name)}<small>${escapeHtml(hint)}</small></span></label><div class="does">${more}${listen}</div>${note ? `<p>${escapeHtml(note)}</p>` : ""}</div>`;
    }

    // Nothing is counted before the engine has said its first words.
    _howFar(recording) {
      return this._t(recording.done ? "voice_recording" : "voice_recording_soon", recording);
    }

    // What somebody may do meanwhile.
    _meanwhile = "voice_recording_hint";

    _progress(recording) {
      const { stopped } = recording;
      const stop = this._admin
        ? `<button type="button" data-do="_stop" data-focus="stop"${stopped ? " disabled" : ""}>${escapeHtml(this._t(stopped ? "voice_stopping" : "voice_stop"))}</button>`
        : "";
      return `<div class="box"><p class="state" id="state">${escapeHtml(this._howFar(recording))}</p>
        <progress max="${recording.total || 1}" value="${recording.done}" aria-labelledby="state"></progress>
        <p role="status">${escapeHtml(this._t(this._meanwhile))}</p>${stop}</div>`;
    }

    _better() {
      if (!this._admin) return `<p>${escapeHtml(this._t("voice_admin"))}</p>`;
      const button =
        `<button type="button" class="better${this._opened ? "" : " main"}" data-do="_open" data-focus="open" ` +
        `aria-expanded="${this._opened === true}">${escapeHtml(this._t("voice_better"))}</button>`;
      if (!this._opened || !this._engines) return button;
      const rows = this._engines.map((engine, index) => this._engineRow(engine, index)).join("");
      const hint = rows ? `<p>${escapeHtml(this._t("voice_better_hint"))}</p>${this._languages()}${this._feelings()}${this._alongChoice()}${rows}` : "";
      // Home Assistant starts with an engine that sounds like a robot, too.
      const connected = this._engines.some(({ platform }) => platform === ELEVENLABS);
      const natural = connected || this._engines.some(({ engine, at_home: atHome }) => atHome || engine === NATURAL);
      const free = this._hasNone();
      const ways = natural ? "" : this._ways(rows ? "voice_more" : "voice_none", free);
      // Whoever can record a good voice already reads later how to get one for nothing.
      const first = free && !natural ? this._freePart() : "";
      const later = free && natural ? `<div class="inside">${this._fold("free", this._t("voice_free"), this._freePart(false))}</div>` : "";
      return `${button}<div class="box">${first}${hint}${ways}${connected ? "" : this._connect(free)}${free ? later : this._guide("voice_free_page")}</div>`;
    }

    // ElevenLabs stands here also before somebody has connected it, and while it doesn't answer,
    // as with a key that is no longer valid, or has no voice: connecting it once more would only
    // make a second one.
    _connect(free) {
      const wrong = (this._elevenOff && "voice_eleven_off") || (this._elevenEmpty && "voice_eleven_empty");
      const words = wrong ? [wrong] : [free ? "voice_eleven_has" : "voice_eleven", "voice_eleven_key"];
      return `<div class="engine"><div><strong>ElevenLabs</strong>${words.map((key) => `<p>${escapeHtml(this._t(key))}</p>`).join("")}</div>
        <a href="${wrong ? REPAIR : CONNECT}" target="_blank" rel="noreferrer">${escapeHtml(this._t(wrong ? "voice_eleven_look" : "voice_eleven_connect"))}</a></div>`;
    }

    _numbers(values) {
      return Object.fromEntries(Object.entries(values).map(([key, value]) => [key, formatNumber(this._hass, value)]));
    }

    // Many a caller speaks English in every country.
    _languages() {
      const own = language(this._hass);
      const names = new Intl.DisplayNames([own], { type: "language" });
      const options = Object.keys(TEXT).map(
        (code) => `<option value="${code}"${code === (this._language ?? own) ? " selected" : ""}>${escapeHtml(names.of(code))}</option>`,
      );
      return `<label>${escapeHtml(this._t("voice_language"))}<select name="language" data-focus="language">${options.join("")}</select></label>`;
    }

    // How much feeling the pack gets.
    _feelings() {
      const choices = FEELINGS.map(
        (feeling) => `<label><input type="radio" name="feeling" value="${feeling}" data-focus="feeling ${feeling}"${feeling === this._feeling ? " checked" : ""}>
          ${escapeHtml(this._t(`voice_feeling_${feeling}`))}</label>`,
      );
      return `<fieldset class="feeling three"><legend>${escapeHtml(this._t("voice_feeling"))}</legend>
        <div class="chips">${choices.join("")}</div><p>${escapeHtml(this._t(`voice_feeling_${this._feeling}_hint`))}</p></fieldset>`;
    }

    // What an account has left, and when it is filled up again.
    _leftIn({ left, limit, resets, extends: more }) {
      if (left === null) return [this._t("voice_left_unknown")];
      const words = [this._t("voice_left", this._numbers({ left, limit })), this._turns(resets), more && this._t("voice_extends")];
      return words.filter(Boolean);
    }

    _turns(resets) {
      return resets ? this._t("voice_left_until", { date: formatDateTime(this._hass, resets * 1000) }) : "";
    }

    // What an engine that may cost is allowed for the voice of its row, and how much of that voice
    // still fits into the month, null for all of it. Whether the rest comes by itself is a question
    // only where a month follows in which the voice still speaks: else, nothing comes without a tap.
    _planOf(index) {
      const { budget, account } = this._engines[index];
      const allows = this._allows(budget, this._enough(index));
      const fits = allows.valid ? this._fits(this._count(index), { ...budget, limit: Number(allows.limit) }, account) : null;
      const goesOn = this._speaksNext(index);
      const asks = fits !== null && goesOn;
      return { ...allows, fits, goesOn, asks, grows: allows.grows ?? (asks ? null : false) };
    }

    // Whether the voice of a row is still there once its account or the month begins anew.
    _speaksNext(index) {
      const { until } = this._voiceOf(index);
      const { resets } = this._engines[index].account ?? {};
      const now = new Date();
      const next = resets ? new Date(resets * 1000) : new Date(now.getFullYear(), now.getMonth() + 1);
      return !until || next <= new Date(until);
    }

    // In sight before anything is spent, on a phone as well: what the voice counts and that it may
    // cost money, the limit with what is left of it and of the account, and what counts later.
    _costs(engine, index) {
      const { budget, account } = engine;
      if (!budget) return "";
      const plan = this._planOf(index);
      const count = this._count(index);
      const whole = this._recordedOf(index) ? "voice_costs_rest" : "voice_costs";
      const words = [this._t(count ? whole : "voice_costs_nothing", this._numbers({ count, ...this._paidSample(index) })), this._t("voice_may_cost")];
      // The numbers are then what it counts at the least.
      if (this._voiceOf(index).sure === false) words.push(`${this._t("voice_lacks_unsure")}.`);
      if (plan.fits !== null) words.push(this._t(plan.goesOn ? "voice_costs_later" : "voice_costs_end", this._numbers({ count: plan.fits })));
      const asks = this._question === budget.engine;
      const later = this._laterOf(plan, this._paid(A_NAME, index));
      return `<div><p>${escapeHtml(words.join(" "))}</p>
        ${this._limitField(budget, plan, "voice_limit_month", asks && !plan.valid)}
        ${plan.valid ? `<p>${escapeHtml(this._roomOf(budget, plan, account))}</p>` : ""}
        ${plan.asks ? this._growsField(budget, plan, asks && plan.grows === null) : ""}
        ${later && `<p>${escapeHtml(later)}</p>`}</div>`;
    }

    // What the month and the account still have.
    _roomOf({ spent }, { limit }, account) {
      const room = Math.max(0, Number(limit) - spent);
      if (!account) return this._t("voice_room", this._numbers({ room }));
      const { left } = account;
      return left === null ? this._t("voice_room_unknown", this._numbers({ room })) : this._t("voice_room_account", this._numbers({ room, left }));
    }

    // What counts once the voice is there, with what a name costs at the most. Nothing comes each
    // month in a voice that is gone by the next one.
    _laterOf({ names, shows, show, grows, goesOn }, name) {
      const words = [names && this._t("voice_later_names", this._numbers({ name })), shows && this._t("voice_later_show", { show: NUMBER.test(show) ? formatNumber(this._hass, Number(show)) : show })];
      const others = names || shows ? "voice_later_tap" : "voice_later_none";
      return [...words, grows ? goesOn && this._t("voice_later_grows") : this._t(others)].filter(Boolean).join(" ");
    }

    // All names that the bot can have, with what they count: nobody pays for them without a tap.
    _botsToo(index) {
      const { engine } = this._engines[index];
      const { bots } = this._recordedOf(index) ?? this._engines[index];
      const characters = this._paid(bots[this._feeling], index);
      if (!characters) return "";
      const checked = this._withBots.has(engine) ? " checked" : "";
      return `<label><input type="checkbox" name="bots" value="${escapeHtml(engine)}" data-focus="bots ${escapeHtml(engine)}"${checked}>
        ${escapeHtml(this._t("voice_bots_too", this._numbers({ characters })))}</label>`;
    }

    // Something that somebody allows an engine, which this._allowed remembers by its name.
    _allowField(allow, engine, type, html, more = "") {
      return `<input type="${type}" data-of="${escapeHtml(engine)}" data-allow="${allow}" data-focus="${escapeHtml(this._fieldOf(allow, engine, more))}" ${html}>`;
    }

    _fieldOf(allow, engine, more = "") {
      return `${allow} ${more} ${engine}`;
    }

    _numberField(allow, engine, label, value, open = false) {
      const html = `inputmode="numeric" autocomplete="off" value="${escapeHtml(value)}"${open ? ' aria-invalid="true"' : ""}`;
      return `<label class="limit${open ? " open" : ""}"><span>${escapeHtml(this._t(label))}</span>${this._allowField(allow, engine, "text", html)}</label>`;
    }

    _wrong(key) {
      return `<p class="error" role="alert">${escapeHtml(this._t(key))}</p>`;
    }

    // A number of characters, with what is wrong with it.
    _charactersField(allow, { engine }, label, value, wrong) {
      return `${this._numberField(allow, engine, label, value, wrong)}${wrong ? this._wrong("voice_limit_number") : ""}`;
    }

    _limitField(budget, { limit }, label, wrong) {
      return this._charactersField("limit", budget, label, limit, wrong);
    }

    // The limit of a month holds for a whole engine.
    _limitHint({ spent }) {
      return [this._t("voice_limit_hint"), spent && this._t("voice_counted", this._numbers({ spent }))].filter(Boolean);
    }

    // Whether missing calls come by themselves, which nothing here answers for anybody.
    _growsField({ engine }, { limit, valid, grows }, open) {
      const answer = (yes) => {
        const html = `name="grows ${escapeHtml(engine)}" value="${yes ? "yes" : "no"}"${grows === yes ? " checked" : ""}`;
        return `<label>${this._allowField("grows", engine, "radio", html, yes)}${escapeHtml(this._t(yes ? "voice_grow_yes" : "voice_grow_no"))}</label>`;
      };
      return `<fieldset class="feeling${open ? " open" : ""}"><legend>${escapeHtml(this._t("voice_grow_ask", this._numbers({ limit: valid ? Number(limit) : 0 })))}</legend>
        <div class="chips answers">${answer(true)}${answer(false)}</div>${open ? this._wrong("voice_grow_first") : ""}</fieldset>`;
    }

    // New names, each with what it costs at the most, and whole sentences with what they may use of
    // the limit in an evening.
    _othersField(budget, { names, shows, show }, name) {
      const { engine } = budget;
      const wrong = this._question === engine && !NUMBER.test(show);
      const tick = (allow, words, on) => `<label>${this._allowField(allow, engine, "checkbox", on ? "checked" : "")}${escapeHtml(this._t(words, this._numbers({ name })))}</label>`;
      return `${tick("names", "voice_new_names", names)}${tick("shows", "voice_show", shows)}
        ${shows ? this._charactersField("show", budget, "voice_show_limit", show, wrong) : ""}`;
    }

    // The models of ElevenLabs, where the account has several.
    _models({ account }, index) {
      const models = account?.models ?? [];
      if (models.length < 2 || !this._engines[index].voices.length) return "";
      const options = models.map(({ name, price }, number) => `<option value="${number}">${escapeHtml(this._priced(name, price))}</option>`).join("");
      return `<label class="wide">${escapeHtml(this._t("voice_model"))}<select data-model="${index}" data-focus="model ${index}">${options}</select></label>`;
    }

    // The engine whose voices are in view, one at a time: the one that somebody has opened, null
    // once they have closed it, and before that the one of the chosen voice, or else the first.
    _inView() {
      const there = (id) => this._engines.some(({ engine }) => engine === id);
      if (this._engines.length < 2) return this._engines[0]?.engine;
      if (this._engineInView === null || there(this._engineInView)) return this._engineInView;
      const own = this._packs?.find(({ pack }) => pack === voicePackName(this._data))?.budget?.engine;
      return there(own) ? own : this._engines[0].engine;
    }

    _show({ index }) {
      const { engine } = this._engines[index];
      this._engineInView = this._inView() === engine ? null : engine;
      this._draw();
      this._toEngine();
    }

    // The settings are long on a phone: an engine that somebody opens is in sight whole, or from
    // its name on.
    _toEngine() {
      this.shadowRoot.querySelector(".inside:not([hidden])")?.parentNode.scrollIntoView({ block: "nearest" });
    }

    // Leads to something of an engine, whose voices then are in view.
    _goTo(index, name) {
      this._engineInView = this._engines[index]?.engine;
      this._draw();
      this._focusOn(name);
    }

    // What few people need waits behind a word that says what it is. It stays on the page, as a
    // model that somebody has chosen there counts also while nobody sees it.
    _fold(what, words, html) {
      const open = this._unfolded.has(what);
      return `<button type="button" class="fold" data-do="_unfold" data-what="${escapeHtml(what)}" data-focus="fold ${escapeHtml(what)}" aria-expanded="${open}">${escapeHtml(words)}</button>
        <div${open ? "" : " hidden"}>${html}</div>`;
    }

    _unfold({ what }) {
      this._unfolded[this._unfolded.has(what) ? "delete" : "add"](what);
      this._draw();
    }

    // How a voice stands in the list: its name first, as that is what people look for, and a
    // phone shows no more of it.
    _listed(voices) {
      // Whatever every voice has is worth no word beside each.
      const some = voices.some(({ moods }) => !moods.length);
      const kind = ({ announcer, moods }) => (announcer ? "voice_announcer" : some && moods.length ? "voice_with_moods" : null);
      return voices.map((one) => {
        const voice = this._called(one);
        // One that goes is no longer praised for anything.
        if (one.needs_plan) return this._t("voice_plan_only", { voice });
        if (one.until) return this._t("voice_until", { voice, date: this._day(one.until, "numeric") });
        return kind(one) ? this._t(kind(one), { voice }) : voice;
      });
    }

    _called({ name, language: spoken, rate }) {
      return this._priced(name ? `${name} (${spoken})` : spoken, rate);
    }

    _engineRow(engine, index) {
      const { engine: id, name, at_home: atHome, voices } = engine;
      const shown = this._inView() === id;
      const title = voices.length === 1 ? `${name}, ${this._called(voices[0])}` : name;
      const words = `<strong>${escapeHtml(title)}</strong><small>${escapeHtml(this._t(atHome ? "voice_home" : "voice_cloud"))}</small>`;
      const head =
        this._engines.length > 1
          ? `<button type="button" class="which" data-do="_show" data-index="${index}" data-focus="engine ${index}" aria-expanded="${shown}"><span>${words}</span></button>`
          : `<div>${words}</div>`;
      // One thing at a time: whoever gets a new voice records none yet.
      const records = voices.length > 0 && !this._isAdding(id);
      const inside = [
        this._movedIn?.engine === id && `<p role="status">${escapeHtml(this._t("voice_new_there", this._movedIn))}</p>`,
        this._voicePart(engine, index),
        records ? this._recordPart(engine, index) : this._newPart(engine, index),
        this._follows(this._voiceOf(index)?.successor, id, `follows ${index}`),
        records && this._newPart(engine, index),
      ];
      return `<div class="engine">${head}<div class="inside"${shown ? "" : " hidden"}>${inside.filter(Boolean).join("")}</div></div>`;
    }

    // Which voice, with a sample of it, and until when it is there.
    _voicePart(engine, index) {
      const { name, voices } = engine;
      if (!voices.length) return "";
      const options = this._listed(voices).map((words, number) => `<option value="${number}">${escapeHtml(words)}</option>`);
      const label = escapeHtml(this._t("voice_of", { name }));
      // A single voice needs no list to choose from.
      const list = voices.length > 1 ? `<select data-index="${index}" data-focus="select ${index}" aria-label="${label}">${options.join("")}</select>` : "";
      const { until, needs_plan: waits } = this._voiceOf(index);
      const leaves = waits ? this._t("voice_plan_free") : this._untilHint(until);
      const listen = `<button type="button" data-do="_engine" data-index="${index}" data-focus="sample ${index}"
        aria-label="${escapeHtml(this._t("voice_listen_to", engine))}">${sign("play")} ${escapeHtml(this._t("voice_listen"))}</button>`;
      return `<div class="pick">${list}${this._isAdding(engine.engine) ? "" : listen}</div>
        ${this._speaking === index ? `<p role="status">${escapeHtml(this._t("voice_speaking"))}</p>` : ""}
        ${leaves ? `<p>${escapeHtml(leaves)}</p>` : ""}`;
    }

    // What the chosen voice counts, the button that records it, and what few people need.
    _recordPart(engine, index) {
      const { engine: id, at_home: atHome, more, budget } = engine;
      const { moods } = this._voiceOf(index);
      const models = this._models(engine, index);
      const what = [moods.length && "voice_fold_moods", models && "voice_fold_model", budget && "voice_fold_names"].filter(Boolean);
      const holds = (what.length ? what : ["voice_fold_about"]).map((key) => this._t(key)).join(", ");
      const about = [atHome ? "voice_at_home" : "voice_in_cloud"].map((key) => this._t(key));
      if (more) about.push(this._t("voice_more_moods", { voice: more }));
      const rest = `${about.map((line) => `<p>${escapeHtml(line)}</p>`).join("")}${this._moods(moods, index)}${models}${this._moreCosts(engine, index)}`;
      // Whose names go elsewhere is for whoever taps to decide, so it stands right above the button.
      const names = atHome ? "" : `<p class="who">${escapeHtml(this._t("voice_names_go"))}</p>`;
      return `${this._costs(engine, index)}${names}
        <button type="button" class="main" data-do="_record" data-index="${index}" data-focus="record ${index}">${escapeHtml(this._t("voice_record"))}</button>
        ${this._fold(`more ${id}`, this._t("voice_fold", { what: holds }), rest)}`;
    }

    // How it is counted, and what somebody may allow or want besides.
    _moreCosts({ budget, account }, index) {
      if (!budget) return "";
      const plan = this._planOf(index);
      const words = [...(account ? this._leftIn(account) : []), ...this._limitHint(budget), this._t("voice_sample_costs")];
      return `<p>${escapeHtml(words.join(" "))}</p>${this._botsToo(index)}${this._othersField(budget, plan, this._paid(A_NAME, index))}
        ${plan.asks ? "" : this._growsField(budget, plan, false)}`;
    }

    // The moods of a voice, each to hear with a tap.
    _moods(moods, index) {
      if (!moods.length) return `<div><p>${escapeHtml(this._t("voice_no_moods"))}</p></div>`;
      const chips = moods.map(
        (mood) =>
          `<button type="button" data-do="_mood" data-index="${index}" data-mood="${mood}" data-focus="mood ${index} ${mood}">` +
          `${sign("play")} ${escapeHtml(this._t(`voice_mood_${mood}`))}</button>`,
      );
      return `<div><p>${escapeHtml(this._t("voice_moods"))}</p><div class="chips">${chips.join("")}</div></div>`;
    }

    // The two ways to a voice that sounds like a person, each with the page that begins it.
    // Whoever sees the ways that cost nothing has read about Piper there.
    _ways(hint, free) {
      const { components } = this._hass.config;
      const cloud = components.includes("cloud") ? "/config/cloud" : "https://www.nabucasa.com/";
      const way = (words, open, href) => `<p>${escapeHtml(this._t(words))}</p>${this._link(open, href)}`;
      const other = free ? "" : `<p>${escapeHtml(this._t(hint))}</p>${way("voice_way_piper", "voice_open_piper", this._piper())}`;
      return `${other}${way("voice_way_cloud", "voice_open_cloud", cloud)}`;
    }

    _piper() {
      const { components } = this._hass.config;
      const apps = components.includes("hassio") && components.includes("my");
      return apps ? "/_my_redirect/supervisor_addon?addon=core_piper" : PIPER_DOCS;
    }

    _connects() {
      return CONNECT;
    }
  }

  return { [VOICE_FIELD_ELEMENT]: VoicePicker };
}
