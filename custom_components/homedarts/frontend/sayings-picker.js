/*
 * What the caller has to say besides the numbers, in the settings of the scoreboard card and of
 * the automatic dashboard: how often, how cheeky, who is left out of it, what he remembers of earlier
 * evenings, and every saying with a switch and a sample. The board keeps all of it, for each of its screens, so no value of the form
 * changes with it. See voice-picker.js for how such an element gets into a form.
 */

import { callerAudio, callerVoice, playCall, silenceCaller, soundUrl, utter } from "./caller-voice.js";
import { voicePack, voicePackName } from "./caller.js";
import { entityIndex } from "./entities.js";
import { Hand } from "./hand.js";
import { profileNames } from "./players.js";
import { asSaying, sayingSounds, sayingWords, TONES } from "./sayings.js";
import { sign } from "./signs.js";
import { escapeHtml, fill, language, translate, voiceLanguage } from "./texts.js";
import { RAGEBAIT, VoiceGap, WHY_CLOSED } from "./voice-gap.js";
import { sampleContext, VOICE_CSS } from "./voice-picker.js";

export const SAYINGS_FIELD_TYPE = "homedarts_sayings";
export const SAYINGS_FIELD_ELEMENT = `ha-form-${SAYINGS_FIELD_TYPE}`;

export const SAYINGS_OFTEN = ["off", "sometimes", "often", "always"];
export const SAYINGS_CHEEK = ["nice", "cheeky", "unfiltered", RAGEBAIT];
// What each level asks everybody in the room before it holds: its question, and the yes to it.
const ASKS_FIRST = { unfiltered: ["sayings_sure", "sayings_sure_yes"], [RAGEBAIT]: ["sayings_ragebait_sure", "sayings_ragebait_yes"] };
// Said in a sample where nobody has a profile, or only one.
const [SOMEBODY, SOMEBODY_ELSE] = ["Alex", "Sam"];
// And what stands in the other places.
const IN_A_SAMPLE = { legs: "12", when: "friday", row: "4", wins: "12", losses: "9", best: "140", nights: "3", weeks: "5" };

// How high the voice of the browser speaks as the expert.
const LOW = 0.6;

const SAYINGS_CSS = `
  .part { padding: 8px 0; }
  .part + .part { border-top: 1px solid var(--divider-color); }
  h4 { margin: 0 0 4px; font-size: 14px; font-weight: 500; }
  .row { display: flex; flex-wrap: wrap; gap: 4px 12px; align-items: center; }
  .row label { flex: 0 1 auto; }
  summary { min-height: 40px; line-height: 40px; cursor: pointer; }
  ul { list-style: none; margin: 0; padding: 0; }
  li { display: flex; align-items: center; gap: 12px; border-top: 1px solid var(--divider-color); }
  li label, .level label { flex: 1; }
  .level { display: flex; align-items: center; gap: 12px; }
  li .turn { display: block; }
  li .off { text-decoration: line-through; opacity: 0.7; }
  h5 { margin: 14px 0 4px; font-size: 13px; font-weight: 500; }
`;

// The boards of the home, each with its name.
function boardsOf(hass) {
  const games = Object.values(hass.entities).filter(
    ({ platform, translation_key: key }) => platform === "homedarts" && key === "practice_game"
  );
  return games.map(({ device_id: id }) => ({ id, name: hass.devices?.[id]?.name_by_user || hass.devices?.[id]?.name || id }));
}

export function sayingsElements(Base) {
  class SayingsPicker extends Base {
    constructor() {
      super();
      this.attachShadow({ mode: "open" });
      // The board that somebody chose here, what Home Assistant told of it, and the question before
      // the caller swears, or puts everybody down: the level that it is about.
      this._board = null;
      this._told = null;
      this._asked = null;
      // Whether children played along when it told that.
      this._under = false;
      this._sure = null;
      // The question before he forgets the evenings.
      this._forgets = false;
      this._error = "";
      // Whether the voice of the card has no sayings.
      this._mute = false;
      // An answer that comes during the next tap waits for it.
      this._hand = new Hand();
      this._hand.watch(this.shadowRoot);
      // What the voice of the card lacks for Ragebait.
      this._gap = new VoiceGap(this._draw);
      this.shadowRoot.addEventListener("click", (event) => {
        const { sample, level, sure, forget, gap } = event.target.closest("button")?.dataset ?? {};
        if (sample) this._sample(sample);
        if (level) this._sample(this._oneOf(level));
        if (gap) this._gap.record();
        if (sure === "yes") this._keep({ cheek: this._sure });
        if (sure) this._sure = null;
        if (forget === "yes") this._forget();
        if (forget) this._forgets = forget === "ask";
        if (sure || forget) this._draw();
      });
      this.shadowRoot.addEventListener("change", ({ target }) => this._changed(target));
    }

    set hass(hass) {
      const first = !this._hass;
      this._hass = hass;
      if (first || this._nice !== this._under) this._load();
      else if (this._closed !== this._shut) this._draw();
      this._follow();
    }

    // What else the form knows: the board and the voice of the card, where it has them.
    set context(context) {
      this._context = context;
      this._load();
    }

    connectedCallback() {
      this._load();
    }

    disconnectedCallback() {
      this._gap.leave();
    }

    _follow() {
      if (this._hass && this.isConnected) this._gap.follow(this._hass, voicePackName(this._context?.pack), this._household);
    }

    _t(key, values = {}) {
      return fill(translate(this._hass, key), values);
    }

    get _device() {
      return this._board ?? this._context?.device ?? boardsOf(this._hass)[0]?.id ?? null;
    }

    get _household() {
      const [practice] = entityIndex(this._hass, this._device)["sensor.practice_remaining"] ?? [];
      return this._hass.states[practice]?.attributes.household ?? {};
    }

    // Whether children play along: by the lock below, or by the mood of the evening.
    get _nice() {
      const { mood, sayings } = this._household;
      return mood === "children" || sayings?.children === true;
    }

    // Why nobody can choose Ragebait right now, "" while everybody can. An integration of before it says nothing.
    get _closed() {
      return this._household.sayings?.closed;
    }

    async _load() {
      this._follow();
      if (!this._hass || !this.isConnected) return;
      const [device, lang] = [this._device, language(this._hass)];
      const asked = [device, voicePackName(this._context?.pack)].join();
      const nice = this._nice;
      const same = this._asked === asked;
      // What nobody may hear any more goes at once, before the board has told the others.
      if (!device || same) this._draw();
      if (!device || (same && nice === this._under)) return;
      this._asked = asked;
      this._under = nice;
      if (!same) this._told = null;
      if (!same) this._mute = await this._lacks();
      await this._ask({ type: "homedarts/sayings", device_id: device, language: lang }, (told) => (this._told = told));
    }

    async _pack() {
      const pack = voicePackName(this._context?.pack);
      return pack ? voicePack(await this._hass.callWS({ type: "homedarts/voice_pack", pack }).catch(() => null)) : null;
    }

    // Whether the card speaks with a pack that has recorded none of them: nobody hears them then.
    async _lacks() {
      const voice = await this._pack();
      // The dialogues of two commentators are none of them: somebody chooses for them alone who answers.
      return voice !== null && ![...voice.sounds.keys()].some((sound) => /^say_(?!\w+_duo_)/.test(sound));
    }

    // Asks Home Assistant, and shows its answer, or its error in its own words.
    async _ask(message, take) {
      try {
        take(await this._hass.callWS(message));
        this._error = "";
      } catch (error) {
        this._error = error?.message ?? "";
      }
      this._draw();
    }

    // With another lock, the board tells others: it says so in its states, see `hass` above.
    _keep(change) {
      return this._ask({ type: "homedarts/set_sayings", device_id: this._device, ...change }, (settings) => (this._told.settings = settings));
    }

    // He forgets the evenings, but not the calendar and not the statistics.
    _forget() {
      const forget = { type: "homedarts/set_sayings", device_id: this._device, forget: true };
      return this._ask(forget, (settings) => Object.assign(this._told, { settings, evenings: 0 }));
    }

    _changed({ name, value, checked }) {
      if (name === "board") {
        this._board = value;
        this._load();
      }
      if (name === "often") this._keep({ often: value });
      if (name === "children") this._keep({ children: checked });
      if (name === "spared") this._keep({ spared: { [value]: checked } });
      if (name === "tells") this._keep({ tells: checked });
      if (name === "silent") this._keep({ silent: { [value]: checked } });
      if (name === "unreported") this._keep({ unreported: { [value]: checked } });
      if (name === "saying") this._keep({ banned: { [value]: !checked } });
      if (name !== "cheek") return;
      // Nobody hears swearing by a slip of the finger. The way down asks nothing.
      const [wanted, now] = [value, this._told.settings.cheek].map((level) => SAYINGS_CHEEK.indexOf(level));
      this._sure = wanted > now && value in ASKS_FIRST ? value : null;
      if (this._sure) this._draw();
      else this._keep({ cheek: value });
    }

    // Another one with each tap, of those that somebody may hear.
    _oneOf(level) {
      const { settings, sayings } = this._told;
      const some = sayings.filter(({ id, cheek }) => cheek === level && !settings.banned.includes(id));
      return some[Math.floor(Math.random() * some.length)].id;
    }

    // The area of the board, whose name is recorded as well, or one that is made up.
    _room() {
      const { areas, devices } = this._hass;
      return areas?.[devices?.[this._device]?.area_id]?.name ?? this._t("sayings_room");
    }

    // What stands in the places of an example.
    _who(name = SOMEBODY, other = SOMEBODY_ELSE) {
      return { ...IN_A_SAMPLE, name, other, room: this._room() };
    }

    // One of them in the voice of the card, or in that of the browser.
    async _sample(id) {
      const hass = this._hass;
      const { sayings, dialogues, when } = this._told;
      const saying = { ...(sayings.find((one) => one.id === id) ?? asSaying(dialogues.find((one) => one.id === id))), when };
      // Two who play here, or two who are made up.
      const who = this._who(...profileNames(hass));
      const context = voicePackName(this._context?.pack) && sampleContext();
      silenceCaller();
      const round = callerVoice.round;
      const voice = context && (await this._pack());
      if (round !== callerVoice.round) return;
      const sounds = voice ? sayingSounds(saying, who, (key) => voice.sounds.has(key)) : [];
      if (sounds.length && sounds.every(({ sound }) => voice.sounds.has(sound))) {
        const plan = sounds.map(({ sound, ...rest }) => ({ url: soundUrl(voice.sounds.get(sound)), ...rest }));
        await playCall(plan, "", { round, context: callerAudio.context, fetch: (url) => hass.fetchWithAuth(url), even: voice.recorded });
        return;
      }
      // The browser says the turns of a dialogue one after the other, those of the expert in a deeper voice.
      for (const { who: speaks, say, mood } of saying.turns ?? [{ say: sayingWords(saying, who), mood: saying.mood }]) {
        const { volume, ...tone } = TONES[mood];
        utter(say, voiceLanguage(hass), volume, speaks === "expert" ? { ...tone, pitch: LOW } : tone);
      }
    }

    // -- what it looks like ------------------------------------------------------

    _draw = () => {
      if (this._hand.waits(this._draw)) return;
      const boards = boardsOf(this._hass);
      const chosen = this._device;
      this._shut = this._closed;
      const choice =
        boards.length > 1 && !this._context?.device
          ? `<div class="part"><h4>${escapeHtml(this._t("sayings_board"))}</h4><select name="board" aria-label="${escapeHtml(this._t("sayings_board"))}">${boards
              .map(({ id, name }) => `<option value="${escapeHtml(id)}"${id === chosen ? " selected" : ""}>${escapeHtml(name)}</option>`)
              .join("")}</select></div>`
          : "";
      const error = this._error ? `<p class="error" role="alert">${escapeHtml(this._error)}</p>` : "";
      const open = [...this.shadowRoot.querySelectorAll("details")].filter((one) => one.open).map(({ id }) => id);
      const focused = this.shadowRoot.activeElement?.dataset?.key;
      this.shadowRoot.innerHTML =
        `<style>${VOICE_CSS}${SAYINGS_CSS}</style><fieldset><legend>${escapeHtml(this._t("caller_sayings"))}</legend>` +
        `<p>${escapeHtml(this._t(chosen ? "caller_sayings_helper" : "sayings_no_board"))}</p>${choice}${this._told ? this._settingsHtml(this._told) : ""}${error}</fieldset>`;
      for (const details of this.shadowRoot.querySelectorAll("details")) details.open = open.includes(details.id);
      const again = [...this.shadowRoot.querySelectorAll("[data-key]")].find(({ dataset }) => dataset.key === focused);
      again?.focus();
    };

    _option(type, name, value, checked, label, { hint = "", disabled = false } = {}) {
      return (
        `<label><input type="${type}" name="${name}" value="${escapeHtml(value)}" data-key="${escapeHtml(`${name} ${value}`)}"${checked ? " checked" : ""}${disabled ? " disabled" : ""}>` +
        `<span>${label}${hint ? `<small>${escapeHtml(hint)}</small>` : ""}</span></label>`
      );
    }

    // Swearing is neither written nor played where nobody may hear it.
    _levels(cheek, nice) {
      return SAYINGS_CHEEK.slice(0, nice ? 1 : SAYINGS_CHEEK.indexOf(cheek) + 1);
    }

    // What he remembers: who doesn't want to hear of it, and an administrator can have him forget it.
    // And who isn't to be found in the report of an evening, see broadcast-button.js.
    _memoryHtml({ settings: { memory, unreported = [] }, evenings }, known, t) {
      const tells = this._option("checkbox", "tells", "on", memory.tells, t("sayings_tells"), { hint: this._t("sayings_tells_hint") });
      const without = (kind, spared) => {
        const options = [...new Set([...known, ...spared])].map((name) => this._option("checkbox", kind, name, spared.includes(name), escapeHtml(name))).join("");
        return options && `<div role="group" aria-label="${t(`sayings_${kind}`)}"><h5>${t(`sayings_${kind}`)}</h5><div class="row">${options}</div></div>`;
      };
      const silent = memory.tells ? without("silent", memory.spared) : "";
      const button = (value, words, more = "") => `<button type="button" data-forget="${value}" data-key="forget ${value}"${more}>${t(words)}</button>`;
      const sure =
        `<div class="box" role="alert"><p>${t("sayings_forget_sure")}</p><div class="row">` +
        `${button("yes", "sayings_forget_yes", ' class="main"')}${button("no", "sayings_sure_no")}</div></div>`;
      const forget = this._forgets ? sure : `<div class="row">${button("ask", "sayings_forget")}</div>`;
      return `<p>${t("sayings_evenings", { count: evenings })}</p>${tells}${silent}${without("unreported", unreported)}${this._hass.user?.is_admin && evenings ? forget : ""}`;
    }

    // The question of a level, while it can still be chosen.
    _sureHtml(asks, t) {
      if (!asks) return "";
      const [question, yes] = ASKS_FIRST[asks];
      return (
        `<div class="box" role="alert"><p>${t(question)}</p><div class="row"><button type="button" data-sure="yes" data-key="yes" class="main">${t(yes)}</button>` +
        `<button type="button" data-sure="no" data-key="no">${t("sayings_sure_no")}</button></div></div>`
      );
    }

    // What the voice still has to record, with one tap for it.
    _gapHtml() {
      const { words, tap, error } = this._gap.says() ?? {};
      if (!words && !error) return "";
      const button = tap && `<div class="row"><button type="button" class="main" data-gap="record" data-key="gap">${escapeHtml(tap)}</button></div>`;
      return `<div class="box">${words && `<p>${escapeHtml(words)}</p>`}${button}${error && `<p class="error" role="alert">${escapeHtml(error)}</p>`}</div>`;
    }

    _settingsHtml({ settings, sayings, nice: told, more: left = 0 }) {
      const { often, cheek, children, spared } = settings;
      const nice = children || told || this._nice;
      const closed = this._closed;
      const offered = SAYINGS_CHEEK.filter((level) => level !== RAGEBAIT || closed !== undefined);
      const asks = nice || (closed && this._sure === RAGEBAIT) ? null : this._sure;
      const t = (key, values) => escapeHtml(this._t(key, values));
      const part = (title, inside) => `<div class="part" role="group" aria-label="${title}"><h4>${title}</h4>${inside}</div>`;
      const oftenHtml = SAYINGS_OFTEN.map((value) => this._option("radio", "often", value, value === often, t(`sayings_${value}`))).join("");
      const level = nice ? "nice" : (asks ?? cheek);
      const cheekHtml = offered.map((value) => {
        const shut = value === RAGEBAIT && closed;
        const [hint, words] = [this._t(shut ? WHY_CLOSED[closed] : `sayings_${value}_hint`), t(`sayings_${value}`)];
        const option = this._option("radio", "cheek", value, value === level, words, { hint, disabled: Boolean(shut) || (nice && value !== "nice") });
        // Nobody hears swearing before the question about it was answered, and no Ragebait while it is closed.
        const heard = nice ? value === "nice" : !shut && (!(value in ASKS_FIRST) || this._levels(cheek, nice).includes(value));
        const some = heard && sayings.some((saying) => saying.cheek === value && !settings.banned.includes(saying.id));
        const sample = some
          ? `<button type="button" data-level="${value}" data-key="level ${value}" aria-label="${t("sayings_listen", { words: this._t(`sayings_${value}`) })}">${sign("play")}</button>`
          : "";
        return `<div class="level">${option}${sample}</div>`;
      }).join("");
      const childrenHtml = this._option("checkbox", "children", "on", children, t("sayings_children"), { hint: this._t("sayings_children_hint") });
      const tonight = nice && !children ? `<p>${t("sayings_tonight")}</p>` : "";
      const known = profileNames(this._hass);
      const players = [...new Set([...known, ...spared])];
      const sparedHtml = players.map((name) => this._option("checkbox", "spared", name, spared.includes(name), escapeHtml(name))).join("");
      const levels = this._levels(cheek, nice);
      const listed = sayings.filter((saying) => levels.includes(saying.cheek));
      const names = offered.slice(levels.length).map((value) => this._t(`sayings_${value}`));
      const more = names.length ? `<p>${t("sayings_more", { count: left + sayings.length - listed.length, levels: names.join(", ") })}</p>` : "";
      return (
        (this._mute ? `<p class="box">${t("sayings_mute")}</p>` : "") +
        part(t("sayings_often_title"), `<div class="row">${oftenHtml}</div>`) +
        part(t("sayings_cheek_title"), cheekHtml + tonight + this._sureHtml(asks, t) + this._gapHtml() + childrenHtml) +
        (players.length ? part(t("sayings_spared"), `<div class="row">${sparedHtml}</div>`) : "") +
        // Until Home Assistant restarts after an update, the integration is the one before.
        (settings.memory ? part(t("sayings_memory"), this._memoryHtml(this._told, known, t)) : "") +
        `<details class="part" id="sayings"><summary>${t("sayings_all", { count: listed.length })}</summary>${this._listHtml(settings, listed)}${more}</details>` +
        this._talksHtml(this._told, levels, t)
      );
    }

    // What he talks about with a second commentator, and what that one answers. Until Home Assistant restarts after an update, nobody knows of it.
    _talksHtml({ settings, dialogues = [], talks }, levels, t) {
      const listed = dialogues.filter(({ cheek }) => levels.includes(cheek));
      if (!listed.length) return "";
      const none = talks ? "" : `<p>${t("sayings_talks_none")}</p>`;
      return `<details class="part" id="talks"><summary>${t("sayings_talks", { count: listed.length })}</summary>${none}${this._listHtml(settings, listed.map(asSaying))}</details>`;
    }

    // Those that somebody may hear, by their moments.
    _listHtml({ banned }, sayings) {
      const moments = [...new Set(sayings.map(({ moment }) => moment))];
      const row = ({ id, say, cheek, turns }) => {
        const [off, spoken] = [banned.includes(id), sayingWords({ say, when: this._told.when }, this._who())];
        const words = turns ? turns.map((turn) => `<span class="turn">– ${escapeHtml(turn.say)}</span>`).join("") : escapeHtml(spoken);
        const hint = cheek === "nice" ? "" : this._t(`sayings_${cheek}`);
        return (
          `<li>${this._option("checkbox", "saying", id, !off, off ? `<span class="off">${words}</span>` : words, { hint })}` +
          `<button type="button" data-sample="${escapeHtml(id)}" data-key="${escapeHtml(`sample ${id}`)}" aria-label="${escapeHtml(this._t("sayings_listen", { words: spoken }))}">${sign("play")}</button></li>`
        );
      };
      return moments
        .map((moment) => `<h5>${escapeHtml(this._t(`saying_${moment}`))}</h5><ul>${sayings.filter((one) => one.moment === moment).map(row).join("")}</ul>`)
        .join("");
    }
  }

  return { [SAYINGS_FIELD_ELEMENT]: SayingsPicker };
}
