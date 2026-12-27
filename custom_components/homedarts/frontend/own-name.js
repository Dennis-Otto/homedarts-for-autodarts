/*
 * The name of a player that somebody has spoken themselves, see voice-mic.js, in the dialogs of
 * the players card. A rename takes it along, so the caller goes on saying the old one, which may
 * be just right: the dialog says so, and whoever wants another one speaks it right there.
 */

import { nameKey } from "./entities.js";
import { withFocus } from "./page.js";
import { escapeHtml, fill, language, translate } from "./texts.js";
import { VoiceMic } from "./voice-mic.js";
import { sampleContext, VOICE_CSS } from "./voice-picker.js";

export const OWN_NAME_ELEMENT = "homedarts-own-name";

// The voices in which somebody has spoken a name themselves. A Home Assistant that has not started
// anew since the update tells of none.
export function voicesWithName(packs, name) {
  return packs.filter(({ people = [] }) => people.map(nameKey).includes(nameKey(name))).map(({ pack }) => pack);
}

export function ownNameElements(Base) {
  class OwnName extends Base {
    constructor() {
      super();
      this.attachShadow({ mode: "open" });
      this._own = new VoiceMic(this);
      this._error = "";
      // Whether the new name is in the voices by now.
      this._kept = false;
      this.shadowRoot.addEventListener("click", ({ target }) => {
        const { act } = target.closest("button")?.dataset ?? {};
        if (act) this._own.act(act, null, sampleContext);
      });
    }

    disconnectedCallback() {
      this._own.leave();
    }

    // The player `old` is called `name` now, and these `voices` say what somebody has spoken.
    tell(hass, renamed) {
      this._hass = hass;
      this._renamed = renamed;
      this._own.choose(`name ${renamed.name}`);
      this._draw();
    }

    _t(key, values = {}) {
      return fill(translate(this._hass, key), values);
    }

    // The new name gets into every voice that has the old one.
    async _keepOwn(message) {
      this._error = "";
      try {
        for (const pack of this._renamed.voices) await this._hass.callWS({ ...message, pack, language: language(this._hass) });
        this._kept = true;
      } catch (error) {
        this._error = error?.message ?? this._t("manage_failed");
      }
      this._draw();
      return !this._error;
    }

    _draw() {
      const { voices, old, name } = this._renamed;
      const root = this.shadowRoot;
      const { focus } = root.activeElement?.dataset ?? {};
      const says = this._kept ? "" : `<p>${escapeHtml(this._t("renamed_own", { old, name, voices: voices.join(", ") }))}</p>`;
      root.innerHTML = `<style>${VOICE_CSS} :host { margin-bottom: 16px; }</style>${says}
        ${this._own.controls("", this._t("renamed_speak", { name }))}
        <p class="error" role="alert">${escapeHtml(this._error)}</p>`;
      // The button that somebody has just tapped may have made room for the next one.
      if (focus) (withFocus(root, focus) ?? root.querySelector("button")).focus();
    }
  }

  return { [OWN_NAME_ELEMENT]: OwnName };
}
