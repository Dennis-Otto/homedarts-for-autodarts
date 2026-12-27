/*
 * The part of the voice of the caller for whoever has no better one yet, see voice-picker.js:
 * the ways to a voice that costs nothing, side by side. One is a voice that others share, one
 * is Piper, and the last is one of one's own from a free account of ElevenLabs. That account
 * needs a voice before Home Assistant can connect it, so its first one comes from the website,
 * and the steps to it stand here.
 */

import { KEY_PAGE } from "./new-voice.js";
import { documentation, escapeHtml } from "./texts.js";

const GUIDE = ["free-voice.html", "de/free-voice.html"];
const SIGN_UP = "https://elevenlabs.io/app/sign-up";
const DESIGN = "https://elevenlabs.io/app/voice-lab?create=true&creationType=voiceDesign";

export const freeVoice = (Base) =>
  class extends Base {
    _steps = false;
    _copied = false;

    // Any voice that is there already is better than that of the browser.
    _hasNone() {
      return this._packs?.length === 0;
    }

    _showSteps() {
      this._steps = !this._steps;
      this._copied = false;
      this._draw();
    }

    // Another description isn't the one that somebody has copied. Nothing is drawn here: they are
    // typing.
    _typed(field) {
      super._typed(field);
      if (field !== "words" || !this._copied) return;
      this._copied = false;
      this.shadowRoot.querySelector(".copied")?.remove();
      // Whoever takes back what they have typed and copies again sees it again.
      this._drawn = null;
    }

    // Leads to the voices that are there already.
    _leadTo({ index }) {
      this._goTo(index, `sample ${index}`);
    }

    // One tap opens it, and another one leaves it open.
    async _inventOne({ index }) {
      this._engineInView = this._engines[index].engine;
      if (!this._isAdding(this._engines[index].engine, "make")) await this._add({ index, way: "make" });
      this._focusOn("words");
    }

    // A page of Home Assistant without https has no clipboard, only the older way.
    async _copyWords() {
      const field = this._field("words");
      if (!field.value.trim()) {
        field.focus();
        return;
      }
      try {
        await navigator.clipboard.writeText(field.value);
        this._copied = true;
      } catch {
        field.select();
        this._copied = document.execCommand("copy");
      }
      this._draw();
    }

    // -- the picture -------------------------------------------------------------

    _freePart(titled = true) {
      const code = this._asksFor();
      const ready = this._checked.some(({ language: spoken }) => spoken.startsWith(code));
      const way = (title, words, does, box = "") =>
        `<div class="engine"><div><strong>${escapeHtml(this._t(title))}</strong><p>${escapeHtml(this._t(words))}</p></div>${does}${box}</div>`;
      const ways = [
        ready && way("voice_free_ready", "voice_free_ready_hint", this._button("openOthers", "voice_free_ready_show", "free ready", {})),
        way("voice_free_piper", "voice_free_piper_hint", this._toPiper()),
        way("voice_free_own", "voice_free_own_hint", ...this._toOwn()),
      ];
      return `${titled ? `<h3>${escapeHtml(this._t("voice_free"))}</h3>` : ""}<p>${escapeHtml(this._t("voice_free_hint"))}</p>${ways.filter(Boolean).join("")}`;
    }

    _toPiper() {
      const index = this._engines.findIndex(({ at_home: atHome }) => atHome);
      if (index < 0) return this._link("voice_free_piper_get", this._piper());
      return this._button("_leadTo", "voice_free_piper_pick", "free piper", { index });
    }

    // Whoever has connected ElevenLabs already invents one right here.
    _toOwn() {
      const index = this._engines.findIndex(({ makes }) => makes);
      if (index >= 0) return [this._button("_inventOne", "voice_make", "free own", { index })];
      const button = this._button("_showSteps", "voice_free_own_how", "free own", {}, `aria-expanded="${this._steps}"`);
      return [button, this._steps ? this._stepsBox() : ""];
    }

    _stepsBox() {
      const step = (title, words, does = "") =>
        `<li><strong>${escapeHtml(this._t(title))}</strong> ${escapeHtml(this._t(words))}${does}</li>`;
      const links = (...all) => `<div class="chips">${all.join("")}</div>`;
      const copied = this._copied ? `<span class="copied" role="status">${escapeHtml(this._t("voice_free_copied"))}</span>` : "";
      const copy = links(
        this._button("_copyWords", "voice_free_copy", "copy", {}),
        copied,
        this._link("voice_free_design_open", DESIGN),
      );
      return `<div class="box"><ol class="steps">
        ${step("voice_free_account", "voice_free_account_how", links(this._link("voice_free_account_open", SIGN_UP)))}
        ${step("voice_free_design", "voice_free_design_how", `${this._ideas()}${this._wordsField()}${copy}`)}
        ${step("voice_free_key", "voice_free_key_how", links(this._link("voice_free_key_open", KEY_PAGE)))}
        ${step("voice_free_connect", "voice_free_connect_how", links(this._link("voice_eleven_connect", this._connects())))}
        ${step("voice_free_record", "voice_free_record_how")}</ol>
        <p>${escapeHtml(this._t("voice_free_should"))}</p>${this._guide("voice_free_read")}</div>`;
    }

    _guide(words) {
      return this._link(words, documentation(GUIDE));
    }

    _link(words, href) {
      return `<a href="${escapeHtml(href)}" target="_blank" rel="noreferrer">${escapeHtml(this._t(words))}</a>`;
    }
  };
