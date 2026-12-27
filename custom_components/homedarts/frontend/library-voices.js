/*
 * The part of the voice of the caller in which somebody chooses a voice of the library of
 * ElevenLabs, see voice-picker.js and elevenlabs_library.py: they hear the sample of each, and
 * the one that they take is in their account and chosen. None of it costs anything. A voice
 * that ElevenLabs switches off shows here which one follows it.
 */

import { escapeHtml, formatter, language } from "./texts.js";

// How many voices the list shows at first, and with each tap.
const FEW = 10;
// The longest time for which somebody promises a voice, in days. One that stays for ever may say
// more, or nothing.
const LONGEST = 730;
const YEAR = 365;

export const libraryVoices = (Base) =>
  class extends Base {
    _filled = { ...this._filled, search: "" };
    // The voices of the list, by the engine and the language for which it was asked, and what of
    // it somebody wants to see.
    _shelf = null;
    _kind = "show";
    _sound = "any";
    _shown = FEW;

    async _openLibrary({ engine }) {
      if (this._shelf?.engine !== engine || this._shelf.spoken !== this._asksFor()) await this._loadShelf();
    }

    async _loadShelf() {
      const { engine } = this._adds;
      const spoken = this._asksFor();
      const search = this._filled.search.trim();
      const turn = (this._loads = {});
      const answer = await this._waits("voice_library_waits", { type: "homedarts/library_voices", engine, spoken, search }, "library");
      // Only the last list counts, such as after another language.
      if (this._loads !== turn) return;
      if (answer) {
        this._shelf = { engine, spoken, ...answer };
        // Whoever looks for something wants to see all that is found.
        this._kind = !search && answer.voices.some(({ show }) => show) ? "show" : "all";
        this._sound = "any";
        this._shown = FEW;
      }
      this._draw();
    }

    // The voices are those of the language that somebody has just chosen.
    _asksAnew() {
      if (this._adds?.way === "library") this._loadShelf();
    }

    _narrow(what, value) {
      this[what === "kind" ? "_kind" : "_sound"] = value;
      this._shown = FEW;
    }

    _showMore() {
      const next = this._matching()[this._shown];
      this._shown += FEW;
      this._draw();
      this._focusOn(`hear library ${next.voice}`);
    }

    _matching() {
      return this._shelf.voices.filter(({ show, gender }) => (this._kind === "all" || show) && (this._sound === "any" || gender === this._sound));
    }

    async _hearShared({ engine, voice, where }) {
      const spoken = this._asksFor();
      const message = { type: "homedarts/library_sample", language: language(this._hass), engine, spoken, voice };
      await this._hears(`library ${voice} ${spoken}`, () => this._hass.callWS(message), where);
    }

    // Also one that the account has already: somebody may have deleted it at ElevenLabs since.
    async _takeShared({ engine, voice, name, where }) {
      const taken = await this._waits("voice_new_keeping", { type: "homedarts/take_voice", engine, voice }, where);
      if (taken) {
        await this._movesIn(engine, taken.voice, name);
        return;
      }
      this._draw();
      this._focusOn(`get ${where}`);
      this._showWrong();
    }

    // -- the picture -------------------------------------------------------------

    _libraryBox({ engine, account }) {
      const plan = `<p>${escapeHtml(this._t(account.paid ? "voice_library_later" : "voice_library_plan"))}</p>`;
      const find = this._button("_loadShelf", "voice_library_find", "find", {});
      const list = this._shelf?.engine === engine && !this._doing.has("library") ? this._list() : "";
      return `<div class="box"><p>${escapeHtml(this._t("voice_library_hint"))}</p>${plan}
        <div class="add">${this._textField("search", "voice_library_search", 'maxlength="100" data-enter="_loadShelf"')}${find}</div>${this._newState("library")}${list}</div>`;
    }

    _list() {
      const { engine, voices, more } = this._shelf;
      const found = this._matching();
      const rows = found.slice(0, this._shown).map((voice) => this._sharedRow(engine, voice));
      const numbers = this._numbers({ shown: rows.length, count: found.length });
      const next = found.length > rows.length ? this._button("_showMore", "voice_library_more", "more voices", {}) : "";
      const sounds = ["male", "female"].filter((one) => voices.some(({ gender }) => gender === one));
      const kinds = voices.some(({ show }) => show) ? this._choices("kind", "voice_library_which", ["show", "all"], this._kind) : "";
      const which = sounds.length ? this._choices("sound", "voice_library_sound", ["any", ...sounds], this._sound) : "";
      const below = rows.length
        ? `<div class="chips"><span>${escapeHtml(this._t("voice_library_count", numbers))}</span>${next}</div>`
        : `<p>${escapeHtml(this._t("voice_library_none"))}</p>`;
      return `${kinds}${which}${rows.join("")}${below}${more ? `<p>${escapeHtml(this._t("voice_library_most"))}</p>` : ""}`;
    }

    _choices(name, legend, values, chosen) {
      const all = values.map(
        (value) => `<label><input type="radio" name="${name}" value="${value}" data-focus="${name} ${value}"${value === chosen ? " checked" : ""}>
          ${escapeHtml(this._t(`voice_library_${value}`))}</label>`,
      );
      return `<fieldset class="feeling"><legend>${escapeHtml(this._t(legend))}</legend><div class="chips">${all.join("")}</div></fieldset>`;
    }

    _sharedRow(engine, voice) {
      return this._sharedVoice({ engine, voice, lines: [voice.about, this._notice(voice.notice)], where: `library ${voice.voice}` });
    }

    // How long a voice stays after somebody has taken it back, as they have promised it.
    _notice(days) {
      if (days === null) return this._t("voice_library_no_notice");
      const years = Math.floor(Math.min(days, LONGEST) / YEAR);
      const how = { style: "unit", unit: years ? "year" : "day", unitDisplay: "long" };
      return this._t("voice_library_notice", { time: formatter("number", language(this._hass), how).format(years || days) });
    }

    _sharedVoice({ engine, voice: { voice, name, own }, lines, where, takes = true }) {
      const [words, label] = own ? ["voice_library_own", "voice_library_choose"] : ["voice_new_keep", "voice_library_take"];
      const more = `${this._isBusy(where) ? "disabled " : ""}aria-label="${escapeHtml(this._t(label, { name }))}"`;
      const take = (own || takes) && this._button("_takeShared", words, `get ${where}`, { engine, voice, name, where }, more);
      const listen = { action: "_hearShared", focus: `hear ${where}`, data: { engine, voice, where } };
      return this._candidate({ name, lines, listen, take: take || "" }) + this._newState(where);
    }

    // The voice that follows one that ElevenLabs switches off, below whatever has that one.
    _follows(successor, engine, where) {
      if (!successor) return "";
      const paid = this._engines?.find((one) => one.engine === engine)?.account.paid;
      const lines = [this._t("voice_successor"), !successor.own && !paid && this._t("voice_library_plan")];
      const voice = this._sharedVoice({ engine, voice: successor, lines, where, takes: paid !== false });
      return `<div class="box">${voice}</div>`;
    }
  };
