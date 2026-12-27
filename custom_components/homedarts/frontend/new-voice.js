/*
 * The part of the voice of the caller in which somebody gets a new voice at ElevenLabs, see
 * voice-picker.js: one from its library, see library-voices.js, or one of their own, see
 * invent-voice.js. Both stand below the voices of the account, one at a time, and what comes
 * of either is chosen at once.
 */

import { sign } from "./signs.js";
import { escapeHtml, language } from "./texts.js";

// Where somebody gives their key one more permission.
export const KEY_PAGE = "https://elevenlabs.io/app/developers/api-keys";
// What the ways to a new voice are called.
const WAYS = { library: "voice_library", make: "voice_make" };
// The box in which a place of the page is, such as "make" for its second proposal, "make 1".
const boxOf = (place) => place.split(" ")[0];

export const newVoice = (Base) =>
  class extends Base {
    // The engine and the way in which somebody gets a voice right now, and the voice that has just
    // moved in.
    _adds = null;
    _movedIn = null;
    // What is on its way and what went wrong, by its place on the page: "make" or "library", with
    // the row behind it where it is about one. Whoever opens the other way meanwhile still finds
    // what an answer has said, such as that it may have cost something.
    _doing = new Map();
    _failed = new Map();

    // Opens one of the two ways, or closes it again.
    async _add({ index, way }) {
      const { engine } = this._engines[index];
      const closes = this._isAdding(engine, way);
      this._adds = closes ? null : { engine, way };
      // Whoever closes a box has read what stands in it.
      if (closes) this._forget(way);
      this._movedIn = null;
      this._draw();
      if (this._adds) await this[way === "make" ? "_openMake" : "_openLibrary"](this._engines[index]);
    }

    _isAdding(engine, way = this._adds?.way) {
      return this._adds?.engine === engine && this._adds.way === way;
    }

    // Forgets what went wrong in a box, as the next tap there asks for something else.
    _forget(place) {
      for (const where of [...this._failed.keys()]) if (boxOf(where) === boxOf(place)) this._failed.delete(where);
    }

    _isBusy(place) {
      return [...this._doing.keys()].some((where) => boxOf(where) === boxOf(place));
    }

    // Whatever goes wrong is said here, next to the button: the settings are long on a phone. A
    // question for which nobody has tapped leaves there what somebody still has to read.
    async _waits(words, message, where, tapped = true) {
      const doing = { words };
      this._doing.set(where, doing);
      if (tapped) this._forget(where);
      this._error = "";
      this._draw();
      let answer = null;
      let failed = null;
      try {
        answer = await this._hass.callWS({ language: language(this._hass), ...message });
      } catch (error) {
        failed = { words: error?.message ?? "", right: error?.translation_key?.endsWith("_right") === true };
      }
      // Only the last question of a place counts.
      if (this._doing.get(where) !== doing) return answer;
      this._doing.delete(where);
      if (failed && (tapped || !this._failed.has(where))) this._failed.set(where, failed);
      return answer;
    }

    // The new voice is chosen at once: what comes next is its recording.
    async _movesIn(engine, voice, name) {
      this._adds = null;
      this._movedIn = { engine, name };
      this._opened = true;
      await Promise.all([this._loadEngines(), this._loadPacks()]);
      const index = this._engines.findIndex((one) => one.engine === engine);
      const { voices } = this._engines[index] ?? { voices: [] };
      this._pick(
        "index",
        index,
        voices.findIndex((one) => one.voice === voice),
      );
      this._draw();
      this._focusOn(`record ${index}`);
    }

    // -- the picture -------------------------------------------------------------

    // Stands below the voices of an engine that can get new ones. An account that costs nothing
    // can't use the library, so its own voices come first there, and a word says why.
    _newPart(engine, index) {
      const { account, library, makes, voices } = engine;
      if (!library && !makes) return "";
      const free = account.paid === false;
      const main = !voices.length && !this._isAdding(engine.engine);
      const way = (key, open) =>
        this._button("_add", WAYS[key], `${key} ${index}`, { index, way: key }, `${main ? 'class="main"' : ""} aria-expanded="${open}"`);
      const ways = [library && !free && "library", makes && "make"].filter(Boolean);
      const open = ways.find((one) => this._isAdding(engine.engine, one));
      const words = [
        this._movedIn?.engine === engine.engine && `<p role="status">${escapeHtml(this._t("voice_new_there", this._movedIn))}</p>`,
        `<p><strong>${escapeHtml(this._t("voice_new"))}</strong></p>`,
        !voices.length && `<p>${escapeHtml(this._t("voice_new_first"))}</p>`,
      ];
      const box = open ? this[open === "make" ? "_makeBox" : "_libraryBox"](engine, index) : "";
      // Whoever has chosen one that waits for another plan reads it above.
      const said = this._voiceOf(index)?.needs_plan;
      const paid = library && free && !said ? `<p>${escapeHtml(this._t("voice_library_plan"))}</p>` : "";
      return `<div>${words.filter(Boolean).join("")}<div class="chips">${ways.map((one) => way(one, one === open)).join("")}</div>${box}${paid}</div>`;
    }

    // The same for a sample of a voice that is none of the account yet.
    async _hears(key, ask, where) {
      this._forget(where);
      let failed = null;
      const asks = async () => {
        try {
          return await ask();
        } catch (error) {
          failed = error.message;
          throw error;
        }
      };
      await this._playSounds(key, asks, where);
      if (!this._error) return;
      this._failed.set(where, { words: failed ?? this._error });
      this._error = "";
      this._draw();
    }

    // What went wrong stands below the button, which may be the last thing on a phone.
    _showWrong() {
      this.shadowRoot.activeElement?.closest(".proposal")?.nextElementSibling?.scrollIntoView({ block: "nearest" });
    }

    // What is on its way in a place, or what is wrong, with the page on which one mends a key.
    _newState(where) {
      if (this._speaking === where) return `<p role="status">${escapeHtml(this._t("voice_speaking"))}</p>`;
      const { words, right } = this._failed.get(where) ?? {};
      const link = right ? `<a href="${KEY_PAGE}" target="_blank" rel="noreferrer">${escapeHtml(this._t("voice_new_key"))}</a>` : "";
      const wrong = words ? `<p class="error" role="alert">${escapeHtml(words)}</p>${link}` : "";
      const doing = this._doing.get(where);
      return `${wrong}${doing ? `<p role="status">${escapeHtml(this._t(doing.words))}</p>` : ""}`;
    }

    // A voice that somebody can hear and take.
    _candidate({ name, lines, listen, take }) {
      const words = lines.filter(Boolean).map((line) => `<p>${escapeHtml(line)}</p>`);
      const { action, focus, data } = listen;
      const hear = this._button(action, "voice_listen", focus, data, `aria-label="${escapeHtml(this._t("voice_listen_to", { name }))}"`, {}, `${sign("play")} `);
      return `<div class="proposal"><div><strong>${escapeHtml(name)}</strong>${words.join("")}</div><div class="does">${hear}${take}</div></div>`;
    }
  };
