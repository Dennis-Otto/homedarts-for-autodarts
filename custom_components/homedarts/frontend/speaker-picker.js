/*
 * The speakers of Home Assistant that the caller speaks from, in the settings of the scoreboard
 * card and of the automatic dashboard: which of them, what comes from there, how loud and when not,
 * and a test that measures how late a speaker is. The board keeps all of it, for each of its
 * screens, so no value of the form changes with it. See voice-picker.js for how such an element
 * gets into a form.
 */

import { voicePackName } from "./caller.js";
import { Hand } from "./hand.js";
import { FAST, USUAL } from "./speaker.js";
import { escapeHtml, fill, formatter, language, translate, voiceLanguage } from "./texts.js";
import { REPAIR, VOICE_CSS } from "./voice-picker.js";

export const SPEAKER_FIELD_TYPE = "homedarts_speaker";
export const SPEAKER_FIELD_ELEMENT = `ha-form-${SPEAKER_FIELD_TYPE}`;

// What is said of the voice of ElevenLabs that ends, see async_ending() in engines.py.
const ENDINGS = { leaving: "speaker_voice_leaving", over: "speaker_voice_over", refused: "speaker_voice_refused" };
const NIGHT = ["22:00", "08:00"];
const VOLUMES = [10, 20, 30, 40, 50, 60, 70, 80, 90, 100];
// How far apart two taps may be from the beeps, and how long nobody has to tap at all, in
// milliseconds: the slowest speaker is heard after ten seconds.
const OFF_BEAT = 350;
const NO_TAP = 16_000;
const SLOWEST = 10_000;
// A tap isn't more exact than that.
const STEP = 50;

const SPEAKER_CSS = `
  fieldset:disabled { opacity: 0.6; }
  .part { padding: 10px 0; border-top: 1px solid var(--divider-color); }
  h4 { margin: 0 0 4px; font-size: 14px; font-weight: 500; }
  .row { display: flex; flex-wrap: wrap; gap: 4px 12px; align-items: center; }
  .row label { flex: 0 1 auto; }
  input[type="time"] { width: auto; height: 40px; box-sizing: border-box; padding: 0 8px; border-radius: 8px; font: inherit;
    color: inherit; background: var(--card-background-color); border: 1px solid var(--divider-color); }
  .box .beat { width: 100%; min-height: 96px; border-radius: 16px; font-size: 24px; touch-action: manipulation; }
`;

// The boards of the home, each with its name.
function boardsAtHome(hass) {
  const games = Object.values(hass.entities).filter(
    ({ platform, translation_key: key }) => platform === "homedarts" && key === "practice_game"
  );
  return games.map(({ device_id: id }) => ({ id, name: hass.devices?.[id]?.name_by_user || hass.devices?.[id]?.name || id }));
}

// How late a speaker is by the taps along with its beeps, null where they don't fit. The first
// tap comes as a surprise, so it only counts for the beat.
export function delayOf(taps, beeps) {
  const late = taps.map((tap, index) => tap - beeps[index]);
  const [least, median, most] = late.slice(1).sort((one, other) => one - other);
  if (most - least > OFF_BEAT || Math.abs(late[0] - median) > OFF_BEAT * 2) return null;
  return Math.min(SLOWEST, Math.max(0, Math.round(median / STEP) * STEP));
}

export function speakerElements(Base) {
  class SpeakerPicker extends Base {
    constructor() {
      super();
      this.attachShadow({ mode: "open" });
      // The board that somebody chose here, what Home Assistant told of it, and what it was asked.
      this._board = null;
      this._told = null;
      this._asked = null;
      this._error = "";
      // The speaker that beeps now, with the taps so far, and what the last test told.
      this._beat = null;
      this._result = "";
      // An answer that comes during the next tap waits for it.
      this._hand = new Hand();
      this._hand.watch(this.shadowRoot);
      this.shadowRoot.addEventListener("click", ({ target }) => {
        const { test, forget } = target.closest("button")?.dataset ?? {};
        if (test) this._test(test);
        if (forget) this._keep({ delays: { [forget]: null } });
      });
      // A tap counts as it comes down.
      this.shadowRoot.addEventListener("pointerdown", (event) => event.target.closest(".beat") && this._tap());
      this.shadowRoot.addEventListener("keydown", (event) => {
        if (!event.target.closest(".beat") || event.repeat || ![" ", "Enter"].includes(event.key)) return;
        event.preventDefault();
        this._tap();
      });
      this.shadowRoot.addEventListener("change", ({ target }) => this._changed(target));
      // Whoever comes back from the options of ElevenLabs has chosen another voice there.
      this._back = () => !document.hidden && this._told && this._ending() && this._ask({ type: "homedarts/speaker_settings", ...this._spoken });
    }

    set hass(hass) {
      const first = !this._hass;
      this._hass = hass;
      if (first) this._load();
    }

    // What else the form knows: the board and the voice of the card, where it has them.
    set context(context) {
      this._context = context;
      this._load();
    }

    connectedCallback() {
      document.addEventListener("visibilitychange", this._back);
      this._load();
    }

    disconnectedCallback() {
      document.removeEventListener("visibilitychange", this._back);
      this._ends();
    }

    _t(key, values = {}) {
      return fill(translate(this._hass, key), values);
    }

    get _device() {
      return this._board ?? this._context?.device ?? boardsAtHome(this._hass)[0]?.id ?? null;
    }

    // The voice pack that somebody chose for the caller, null for the browser's voice.
    get _pack() {
      return voicePackName(this._context?.pack);
    }

    get _spoken() {
      const pack = this._pack;
      return { language: voiceLanguage(this._hass), ...(pack && { pack }) };
    }

    _load() {
      if (!this._hass || !this.isConnected) return;
      const device = this._device;
      const asked = [device, this._pack];
      if (!device || asked.every((one, index) => one === this._asked?.[index])) {
        this._draw();
        return;
      }
      if (this._asked?.[0] !== device) this._told = null;
      this._asked = asked;
      this._ask({ type: "homedarts/speaker_settings", ...this._spoken });
    }

    // Asks Home Assistant, and shows its answer, or its error in its own words.
    async _ask(message) {
      try {
        const told = await this._hass.callWS({ ...message, device_id: this._device });
        // Another voice was chosen meanwhile, and its answer is on its way.
        if ((message.pack ?? null) !== this._pack) return;
        this._told = told;
        this._error = "";
      } catch (error) {
        this._error = error?.message ?? "";
      }
      this._draw();
    }

    _keep(change) {
      return this._ask({ type: "homedarts/set_speaker", ...this._spoken, ...change });
    }

    _changed({ name, value, checked }) {
      if (name === "board") {
        this._board = value;
        this._load();
      }
      const { speakers, quiet } = this._told?.settings ?? {};
      if (name === "speaker") this._keep({ speakers: checked ? [...speakers, value] : speakers.filter((one) => one !== value) });
      if (name === "everything") this._keep({ everything: value === "yes" });
      if (name === "volume") this._keep({ volume: value ? Number(value) : null });
      if (name === "engine") this._keep({ engine: value || null });
      // The screens keep them as well, until somebody says that they don't.
      if (name === "quiet") this._keep({ quiet: checked ? NIGHT : null, ...(checked && { screens: true }) });
      if (name === "screens") this._keep({ screens: checked, ...(checked && !quiet && { quiet: NIGHT }) });
      // A field that somebody has just emptied is none yet.
      if (name === "from" && value) this._keep({ quiet: [value, quiet[1]] });
      if (name === "to" && value) this._keep({ quiet: [quiet[0], value] });
    }

    // -- the test ----------------------------------------------------------------

    async _test(entity) {
      this._ends();
      const beat = { entity, began: null, beeps: [], taps: [] };
      this._beat = beat;
      this._result = "";
      this._draw();
      const answer = await this._hass
        .callWS({ type: "homedarts/speaker_test", device_id: this._device, entity_id: entity })
        .catch(() => null);
      if (this._beat !== beat) return;
      if (!answer?.played) {
        this._over("speaker_silent");
        return;
      }
      Object.assign(beat, { began: Date.now(), beeps: answer.beeps });
      beat.timer = setTimeout(() => this._over("speaker_tap_again"), NO_TAP);
    }

    _tap() {
      const { began, beeps, taps, entity } = this._beat;
      if (began === null) return;
      taps.push(Date.now() - began);
      this.shadowRoot.querySelector(".taps").textContent = "●".repeat(taps.length) + "○".repeat(beeps.length - taps.length);
      if (taps.length < beeps.length) return;
      const delay = delayOf(taps, beeps);
      if (delay === null) {
        this._over("speaker_tap_again");
        return;
      }
      this._over("speaker_tapped", { seconds: this._seconds(delay) });
      this._keep({ delays: { [entity]: delay } });
    }

    _over(key, values = {}) {
      const { name } = this._told.players.find((one) => one.entity_id === this._beat.entity);
      this._result = this._t(key, { name, ...values });
      this._ends();
      this._draw();
    }

    _ends() {
      clearTimeout(this._beat?.timer);
      this._beat = null;
    }

    _seconds(milliseconds) {
      return new Intl.NumberFormat(language(this._hass), { maximumFractionDigits: 1 }).format(milliseconds / 1000);
    }

    // -- what it looks like ------------------------------------------------------

    _draw = () => {
      if (this._hand.waits(this._draw)) return;
      const root = this.shadowRoot;
      const boards = boardsAtHome(this._hass);
      const chosen = this._device;
      const t = (key, values) => escapeHtml(this._t(key, values));
      const choice =
        boards.length > 1 && !this._context?.device
          ? `<select name="board" data-key="board" aria-label="${t("speaker_board")}">${boards.map(({ id, name }) => this._item(id, name, id === chosen)).join("")}</select>`
          : "";
      const error = this._error ? `<p class="error" role="alert">${escapeHtml(this._error)}</p>` : "";
      const focused = root.activeElement?.dataset.key;
      const admin = this._hass.user?.is_admin === true;
      root.innerHTML =
        `<style>${VOICE_CSS}${SPEAKER_CSS}</style><fieldset${admin ? "" : " disabled"}><legend>${t("caller_speaker")}</legend>` +
        `<p>${t(chosen ? "caller_speaker_helper" : "speaker_no_board")}</p>${admin ? "" : `<p>${t("speaker_admin")}</p>`}` +
        `${choice}${this._told ? this._settingsHtml(this._told, t) : ""}${error}</fieldset>`;
      [...root.querySelectorAll("[data-key]")].find(({ dataset }) => dataset.key === focused)?.focus();
      if (this._beat) root.querySelector(".beat").focus();
    };

    _item(value, name, chosen) {
      return `<option value="${escapeHtml(value)}"${chosen ? " selected" : ""}>${escapeHtml(name)}</option>`;
    }

    _option(type, name, value, checked, label, hint = "") {
      return (
        `<label><input type="${type}" name="${name}" value="${escapeHtml(value)}" data-key="${escapeHtml(`${name} ${value}`)}"${checked ? " checked" : ""}>` +
        `<span>${escapeHtml(label)}${hint ? `<small>${escapeHtml(hint)}</small>` : ""}</span></label>`
      );
    }

    _delay({ entity_id: id, expected }) {
      return this._told.settings.delays[id] ?? expected;
    }

    // What becomes of the voice of the chosen engine, where that ends.
    _ending() {
      const { settings, engines } = this._told;
      return engines.find(({ engine }) => settings.speakers.length && engine === settings.engine)?.ends;
    }

    // Before the last day of that voice, after it, and once its provider refuses it. HomeDarts
    // chooses none in its place: the voice stands in the options of the integration.
    _endingHtml(t) {
      const ends = this._ending();
      if (!ends) return "";
      const { state, voice, successor, until } = ends;
      const date = until && formatter("date", language(this._hass), { dateStyle: "long", timeZone: "UTC" }).format(new Date(until));
      const says = [t(ENDINGS[state], { voice, date }), successor && t("speaker_voice_successor", { successor }), t("speaker_voice_where")];
      const words = says.filter(Boolean).map((one) => `<p>${one}</p>`).join("");
      return `<div class="box" role="note">${words}<a href="${REPAIR}" target="_blank" rel="noreferrer">${t("speaker_voice_options")}</a></div>`;
    }

    _settingsHtml({ settings, players, engines, twice, names }, t) {
      const { speakers } = settings;
      const rows = players.map((player) => this._row(player, settings)).join("");
      const list = rows || `<p>${t("speaker_none")}</p>`;
      const result = this._result ? `<p role="status">${escapeHtml(this._result)}</p>` : "";
      const part = (title, inside) => `<div class="part" role="group" aria-label="${title}"><h4>${title}</h4>${inside}</div>`;
      if (!speakers.length) return list + result + this._night(settings, t, part);
      // What is heard together goes by the slowest of them.
      const delay = Math.max(...players.filter((player) => speakers.includes(player.entity_id)).map((player) => this._delay(player)));
      const speed = ["speaker_fast", "speaker_usual", "speaker_slow"][[FAST, USUAL, Infinity].findIndex((most) => delay <= most)];
      const what =
        this._option("radio", "everything", "yes", settings.everything, this._t("speaker_everything"), this._t("speaker_everything_hint")) +
        this._option("radio", "everything", "no", !settings.everything, this._t("speaker_calls"));
      const { volume, engine } = settings;
      const louds = [...new Set([...VOLUMES, volume ?? 100])].sort((one, other) => one - other);
      const volumes = this._item("", this._t("speaker_volume_same"), volume === null) + louds.map((one) => this._item(one, `${one} %`, one === volume)).join("");
      // Some take no volume for a call, and what is chosen for the others would do nothing there.
      const [loud, own] = [true, false].map((can) => players.filter((one) => speakers.includes(one.entity_id) && one.here && one.louder === can).map(({ name }) => name));
      const alone = own.length ? `<p>${t("speaker_volume_own", { names: own.join(", ") })}</p>` : "";
      const louder = loud.length || !own.length ? `<select name="volume" data-key="volume" aria-label="${t("speaker_volume")}">${volumes}</select>` : "";
      // One that is chosen and gone stays, so that somebody sees why it says nothing.
      const known = engine && !engines.some((one) => one.engine === engine) ? [...engines, { engine, name: engine }] : engines;
      const named = ({ name, costs }) => (costs ? this._t("speaker_engine_costs", { name }) : name);
      const voices = this._item("", this._t("speaker_engine_none"), !engine) + known.map((one) => this._item(one.engine, named(one), one.engine === engine)).join("");
      const limit = known.find((one) => one.engine === engine)?.limit;
      const costs = Number.isInteger(limit) ? `<p>${t("speaker_engine_limit", { limit: new Intl.NumberFormat(language(this._hass)).format(limit) })}</p>` : "";
      const mute = !engine && !this._pack ? `<p class="error">${t("speaker_no_voice")}</p>` : "";
      const nameless = names === false ? `<p class="box">${t("speaker_no_names")}</p>` : "";
      return (
        (twice.length ? `<p class="box error">${t("speaker_twice", { names: twice.join(", ") })}</p>` : "") +
        `${list}${result}<p>${t(speed)}</p>` +
        part(t("speaker_what"), what) +
        part(t("speaker_volume"), louder + alone) +
        part(t("speaker_engine"), `<select name="engine" data-key="engine" aria-label="${t("speaker_engine")}">${voices}</select>${costs}${mute}${nameless}${this._endingHtml(t)}`) +
        this._night(settings, t, part)
      );
    }

    // The quiet hours of the board: of its speakers, where it has some, and of its screens.
    _night({ speakers, quiet, screens }, t, part) {
      const clock = (name, value, label) => `<input type="time" name="${name}" data-key="${name}" value="${value}" aria-label="${label}">`;
      const silent = speakers.length ? this._option("checkbox", "quiet", "on", quiet !== null, this._t("speaker_quiet_on")) : "";
      const soft = quiet || !silent ? this._option("checkbox", "screens", "on", quiet !== null && screens, this._t("speaker_quiet_screens")) : "";
      const [from, to] = quiet ?? [];
      const hours =
        quiet && (silent || screens)
          ? `<div class="row">${clock("from", from, t("speaker_from"))}<span aria-hidden="true">–</span>${clock("to", to, t("speaker_to"))}</div>`
          : "";
      return part(t("speaker_quiet"), silent + soft + hours);
    }

    _row(player, { speakers, delays }) {
      const { entity_id: id, name, here } = player;
      const t = (key, values) => escapeHtml(this._t(key, values));
      const measured = id in delays;
      const seconds = this._seconds(this._delay(player));
      const hint = here ? this._t(measured ? "speaker_measured" : "speaker_expected", { seconds }) : this._t("speaker_away");
      const forget = measured ? `<button type="button" data-forget="${escapeHtml(id)}" data-key="${escapeHtml(`forget ${id}`)}" aria-label="${t("speaker_forget", { name })}">↺</button>` : "";
      const test = here ? `<button type="button" data-test="${escapeHtml(id)}" data-key="${escapeHtml(`test ${id}`)}" aria-label="${t("speaker_test_of", { name })}">${t("speaker_test")}</button>` : "";
      const beat =
        this._beat?.entity === id
          ? `<div class="box"><p>${t("speaker_tap_hint", { name })}</p><button type="button" class="beat main">${t("speaker_tap")}<br><span class="taps" aria-hidden="true">○○○○</span></button></div>`
          : "";
      return `<div class="voice">${this._option("checkbox", "speaker", id, speakers.includes(id), name, hint)}${forget}${test}</div>${beat}`;
    }
  }

  return { [SPEAKER_FIELD_ELEMENT]: SpeakerPicker };
}
