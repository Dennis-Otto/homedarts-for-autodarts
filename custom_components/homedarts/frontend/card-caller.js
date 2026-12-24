/*
 * The caller of one scoreboard: its button and what it tells about the sound, the voice pack that
 * the settings name, and the calls that the scoreboard brings.
 */

import { onCast } from "./page.js";
import { documentation, escapeHtml, voiceLanguage } from "./texts.js";
import {
  callerCalls,
  callerSounds,
  callerText,
  EXTRA_CALLS,
  newsOf,
  soundsAhead,
  unsaid,
  voicePack,
  voicePackName,
} from "./caller.js";
import {
  callerAudio,
  callerComes,
  callerLeaves,
  callerTurns,
  callerVoice,
  cheer,
  loadAhead,
  playCall,
  readyCrowd,
  restoreSound,
  robotVoice,
  sayWords,
  soundUrl,
  switchSound,
  utter,
} from "./caller-voice.js";

// After how many milliseconds the card asks anew for a voice pack that lacked something.
const VOICE_AGAIN = 60_000;
// How long "Tap for sound" stays large, in milliseconds; the button says it from then on.
const TAP_HINT = 12_000;
const BETTER_VOICE = ["scoreboard.html#a-better-voice", "de/scoreboard.html#eine-bessere-stimme"];

export const CALLER_CSS = `
  /* After a reload, the browser wants a tap before it lets the page sound: any one will do. It
     lies below the numbers, which nobody has to do without. */
  .sound-hint {
    position: absolute; left: 50%; top: 68%; z-index: 5; transform: translate(-50%, -50%); box-sizing: border-box; width: max-content; max-width: 90%;
    margin: 0; padding: .5em 1em; border-radius: 999px; pointer-events: none; text-align: center; font-size: clamp(22px, 5cqi, 64px); font-weight: 700;
    color: #fff; background: rgba(0, 0, 0, .82); box-shadow: 0 0 0 3px var(--ad-accent-fill);
  }
  /* What to do about a device without a voice, a row of its own in the header as the hint above. */
  .voice-hint { display: flex; align-items: center; gap: .8em; }
  .voice-hint[hidden] { display: none; }
  .voice-hint > span { flex: 1; }
  .voice-hint button {
    flex: none; width: 40px; height: 40px; padding: 0; border: 0; border-radius: 999px; font: inherit; font-size: 1.4em; cursor: pointer; color: inherit; background: none;
  }
`;

export class CardCaller {
  constructor(card) {
    this.card = card;
    // The voice pack, null while the browser's voice calls; its name, undefined until it was
    // asked for; and the answer while it is on its way.
    this.voice = null;
    this.pack = undefined;
    this.coming = null;
    this.lacks = false;
    this.asked = 0;
    // What the header says of the voice, and whether a tap wants to know.
    this.hint = null;
    this.curious = false;
    this.landed = 0;
    this.parts = null;
  }

  get config() {
    return this.card._config;
  }

  get lang() {
    return voiceLanguage(this.card._hass);
  }

  get volume() {
    const volume = this.config.caller_volume;
    return Number.isFinite(volume) ? Math.min(100, Math.max(0, volume)) / 100 : 1;
  }

  // Whether this card has a switch for the sound at all: that of the caller or that of the show.
  get wants() {
    return !this.card.preview && Boolean(this.config.caller || this.card._showtime.hears);
  }

  // Whether nothing can speak here: neither the browser nor a pack.
  get dumb() {
    return callerAudio.voice === false && !this.voice && !this.coming;
  }

  t = (key) => this.card._t(key);

  // The button and the hints ---------------------------------------------------------------------

  // The label stays; the pressed state and the speaker tell whether the caller is on.
  button() {
    if (!this.config.caller) return "";
    return (
      `<button class="caller-toggle" aria-pressed="false" title="${escapeHtml(this.t("caller_hint"))}">` +
      `<span class="caller-icon" aria-hidden="true">🔇</span><span class="caller-label">${escapeHtml(this.t("caller"))}</span></button>`
    );
  }

  voiceHint() {
    return (
      `<p class="awake-hint voice-hint" role="status" hidden><span><span class="voice-words"></span> ` +
      `<a href="${documentation(BETTER_VOICE)}" target="_blank" rel="noreferrer">${escapeHtml(this.t("voice_better"))}</a></span>` +
      `<button type="button" aria-label="${escapeHtml(this.t("hint_close"))}">×</button></p>`
    );
  }

  soundHint() {
    return `<p class="sound-hint" role="status" hidden></p>`;
  }

  // The card is built anew.
  built(root) {
    const part = (name) => root.querySelector(name);
    this.parts = {
      button: part(".caller-toggle"),
      icon: part(".caller-icon"),
      label: part(".caller-label"),
      hint: part(".voice-hint"),
      words: part(".voice-words"),
      tap: part(".sound-hint"),
    };
    this.parts.button?.addEventListener("click", () => this.toggle());
    part(".voice-hint button").addEventListener("click", () => {
      this.hint = null;
      this.show();
    });
  }

  come() {
    callerComes(this);
    window.addEventListener("homedarts-sound", this.changed);
  }

  leave() {
    callerLeaves(this);
    window.removeEventListener("homedarts-sound", this.changed);
    clearTimeout(this.tapping);
    if (this.parts) this.parts.tap.hidden = true;
  }

  // The sound of the page was switched on or off, came back or waits for a tap, or the browser
  // has told whether it has a voice.
  changed = () => {
    if (!this.parts) return;
    if (callerAudio.unlocked && this.wants) {
      if (this.config.caller && this.config.call_sounds) readyCrowd();
      this.follow();
    }
    this.look();
    this.card._showtime.switched();
  };

  // What the header has to say of the voice.
  look() {
    const speaks = this.config.caller && callerAudio.unlocked;
    const taps = !this.card.preview && !this.card._overlay && !onCast();
    if (!speaks || (this.hint === "caller_no_voice_hint" && !this.dumb)) this.hint = null;
    if (speaks && taps && this.dumb && this.curious) {
      this.hint = "caller_no_voice_hint";
      this.curious = false;
    }
    if (speaks && taps && callerAudio.voice && !this.voice && !this.coming && robotVoice(this.lang)) this.hint = "caller_robot_hint";
    this.show();
  }

  show() {
    if (this.wants) restoreSound();
    const { button, icon, label, hint, words, tap } = this.parts;
    const dumb = callerAudio.unlocked && this.dumb;
    if (button) {
      const on = callerAudio.unlocked && !dumb;
      button.setAttribute("aria-pressed", String(on));
      button.title = this.t(dumb ? "caller_no_voice_hint" : "caller_hint");
      icon.textContent = on ? "🔊" : "🔇";
      label.textContent = this.t(dumb ? "caller_no_voice" : "caller");
    }
    hint.hidden = !this.hint;
    if (this.hint) this.card._text(words, this.t(this.hint));
    // Once for a page, and not for ever: a screen without a touch would never get rid of it.
    const waits = callerAudio.waits && this.wants;
    if (waits && !this.tapping) {
      this.card._text(tap, this.t("sound_tap"));
      tap.hidden = false;
      this.tapping = setTimeout(() => (tap.hidden = true), TAP_HINT);
    }
    if (!waits) tap.hidden = true;
  }

  // Taps -----------------------------------------------------------------------------------------

  // The tap that unlocks the sound; a second tap mutes the caller again.
  toggle() {
    if (this.card.preview) return;
    this.curious = true;
    // Each time the caller is switched on, the pack is asked for anew, with the files copied
    // there since.
    this.pack = undefined;
    switchSound(!callerAudio.unlocked);
    if (callerAudio.unlocked) {
      const loading = this.follow();
      if (loading) {
        // Speaking inside the tap keeps browsers from blocking later calls. With a pack, a
        // breath does, and its own voice says the words.
        utter(" ", this.lang);
        // Not after a call that came first, nor once somebody switched the caller off.
        const { round } = callerVoice;
        const greeting = (this.greeting = {});
        loading.then(() => round === callerVoice.round && greeting === this.greeting && this.greet());
      } else this.greet();
    }
    this.look();
  }

  greet() {
    callerTurns.add({ kind: "on" }, (call) => this.say(call));
  }

  // Any tap or key on the card gives back the sound that somebody wanted here, without a word:
  // it was meant for something else.
  touch() {
    if (!callerAudio.wanted || !this.wants) return;
    switchSound(true);
    if (this.config.caller) utter(" ", this.lang);
  }

  // The voice pack -------------------------------------------------------------------------------

  // The voice pack the card's settings name, asked for once; until Home Assistant answers,
  // and for a pack it does not know, the browser's voice calls. One that is still being
  // recorded, or that lacked a call, is asked for again after a while: the sounds of new
  // players come by themselves. Returns the promise of the answer that is on its way.
  follow() {
    const pack = this.config.caller ? voicePackName(this.config.caller_voice) : null;
    const again = this.lacks && Date.now() - this.asked >= VOICE_AGAIN;
    if (this.pack === pack && !again) return this.coming;
    if (this.pack !== pack) this.voice = null;
    this.pack = pack;
    this.lacks = false;
    this.asked = Date.now();
    const hass = this.card._hass;
    const asks = pack && typeof hass.callWS === "function" && typeof hass.fetchWithAuth === "function";
    this.coming = asks ? this.load(pack) : null;
    return this.coming;
  }

  async load(pack) {
    let voice = null;
    try {
      voice = voicePack(await this.card._hass.callWS({ type: "homedarts/voice_pack", pack }));
    } catch (error) {
      // An unknown pack leaves the calls to the browser's voice. Without an answer, as
      // while the Wi-Fi is away, the sounds from before stay.
      if (error?.code !== "not_found") voice = this.voice;
    }
    if (this.pack !== pack) return;
    this.voice = voice;
    this.lacks = !voice;
    this.coming = null;
    this.ahead();
    this.look();
  }

  // Brings the sounds that this game may need before their calls do.
  ahead() {
    if (!this.voice || !callerAudio.context) return;
    const names = Object.values(this.card._callerState?.names ?? {}).filter(Boolean);
    loadAhead(soundsAhead(this.voice, names, this.config), this.fetch);
  }

  fetch = (url) => this.card._hass.fetchWithAuth(url);

  // Calls ----------------------------------------------------------------------------------------

  // What a new state of the game means for the calls; `more` are those of the tournament, which
  // tell of the next match before it begins.
  announce(previous, current, more) {
    if (!this.config.caller || !callerAudio.unlocked || this.card.preview) return;
    this.follow();
    const board = this.card._deviceId;
    const news = previous && newsOf(previous, current);
    const calls = callerCalls(previous, current, this.config, news);
    const begins = calls.findIndex(({ kind }) => EXTRA_CALLS.includes(kind));
    calls.splice(begins < 0 ? calls.length : begins, 0, ...more);
    if (calls.some(({ kind }) => kind === "fanfare")) this.landed = Date.now();
    if (previous && previous.begun !== current.begun) this.ahead();
    callerTurns.follow(board, current, {
      news,
      calls: unsaid(board, this.card._hass.states, calls),
      say: (call) => this.say(call),
    });
  }

  // Begins to say a call: in the pack's sounds where it has them, in the browser's voice where
  // not. The crowd leaves its place to the sound of a film or of a skin.
  say(call) {
    this.greeting = null;
    const { lang, voice, volume } = this;
    if (call.kind === "fanfare") return callerVoice.sounded < this.landed ? cheer(volume) : null;
    const words = callerText(call, this.t);
    const { context } = callerAudio;
    if (!voice || !context) return sayWords(words, lang, volume);
    const sounds = callerSounds(call, (key) => voice.sounds.has(key), this.t);
    if (!sounds && EXTRA_CALLS.includes(call.kind)) return null;
    const parts = sounds ?? [{ text: words }];
    if (voice.recorded && parts.some((part) => part.text)) this.lacks = true;
    const plan = parts.map((part) => (part.sound ? { url: soundUrl(voice.sounds.get(part.sound)) } : part));
    return playCall(plan, words, { round: callerVoice.round, lang, fetch: this.fetch, context, even: voice.recorded, volume });
  }
}
