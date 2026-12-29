/*
 * The caller of one scoreboard: its button and what it tells about the sound, the voice pack that
 * the settings name, and the calls that the scoreboard brings.
 */

import { BY_NIGHT, onCast } from "./page.js";
import { documentation, escapeHtml, fill, language, voiceLanguage } from "./texts.js";
import {
  asidesOf,
  callNames,
  callerCalls,
  callerSounds,
  callerText,
  dartCalls,
  EXTRA_CALLS,
  inOneVoice,
  isBare,
  isExtra,
  newsOf,
  soundsAhead,
  THE_BOT,
  unsaid,
  voicePack,
  voicePackName,
} from "./caller.js";
import {
  callerAudio,
  callerComes,
  callerLeaves,
  callers,
  callerTurns,
  callerVoice,
  cheer,
  CROWD,
  CROWD_AHEAD,
  desk,
  hushCrowd,
  loadAhead,
  loadReactions,
  loadRoar,
  loadSound,
  nextSound,
  playCall,
  react,
  reactionFile,
  restoreSound,
  robotVoice,
  sayWords,
  showSound,
  SOUND_PATIENCE,
  soundTapped,
  soundUrl,
  switchSound,
  utter,
} from "./caller-voice.js";
import { BirthdayVoice } from "./birthday-voice.js";
import { fills, passes } from "./caller-queue.js";
import { CALLER_TIP_CSS, CallerTip } from "./caller-tip.js";
import { BANDS, BED, bedOf, directed, HEART, HUSH, isModest, isOver, MARCH, RESULTS, soundsOfShow, victorySheet, WALK_ON, walkOnSheet } from "./direction.js";
import { playerName } from "./games.js";
import { HouseRuleVoice } from "./house-rules.js";
import { PartyCalls } from "./party-calls.js";
import { nameSound } from "./joints.js";
import { byTurns, OwnCallers } from "./own-callers.js";
import { ASKING, CROWD_FIRST, followConnection, LISTENS, OPENING, sayingIn, sayingOf, sayingSounds, sayingWords, STAYING, TONES } from "./sayings.js";
import { sign } from "./signs.js";
import { placeCall, SILENT_SPEAKER, speakerOf, USUAL } from "./speaker.js";
import { victoriesOf } from "./victories.js";

// After how many milliseconds the card asks anew for a voice pack that lacked something.
const VOICE_AGAIN = 60_000;
// How long the first call with the name of a new player waits for its sound, in milliseconds:
// Home Assistant records it as the game begins. A dart ends the wait as it ends the call.
const NAME_WAIT = 1500;
// And how long a saying waits for its sentence in one go: nobody throws then.
const TAKE_WAIT = 3000;
// How long the words for a speaker wait for it: the first ones, and those behind others.
const TAKE_AFAR = { first: 2200, behind: 400 };
const ON_ITS_WAY = "on its way";
// So long the march waits for the end of the tune that a skin has for whoever walked on before, in milliseconds. A
// name comes later than that, behind a line and a roll.
const TUNE_ENDS = 1500;
// How long the first walk-on waits for its sounds.
const BAND_WAIT = 2000;
// Of three jokes, one gets a laugh: dry ones die when somebody laughs at each of them.
const LAUGHS = 1 / 3;
// How long the thumb stays that bans what the caller said, in milliseconds.
const THUMB = 10_000;
// How long a call before a saying takes on a speaker, with its pause, in milliseconds, and how many letters he
// says in a second, as LETTERS of host.py has it.
const CALL_TAKES = 1350;
const LETTERS = 14;
// What the caller says besides the numbers.
const ASIDES = ["saying", "opening"];
// The sounds of what the host says, in any language.
const HOSTED = /^say_[a-z]+_host_/;
// And whether he talks to somebody: to a second voice, or to himself.
const ANSWERED = [["voice", /^expert_/], ["host", /^say_[a-z]+_duo_/]];
// How long "Tap for sound" stays large, in milliseconds; the button says it from then on.
const TAP_HINT = 12_000;
const BETTER_VOICE = ["scoreboard.html#a-better-voice", "de/scoreboard.html#eine-bessere-stimme"];

export const CALLER_CSS = `${CALLER_TIP_CSS}
  /* After a reload, the browser wants a tap before it lets the page sound: any one will do. This
     one takes it for itself, as what lies below may enter a dart. It lies below the numbers, which
     nobody has to do without, and beside a keypad over the heading, where no key is. */
  .sound-hint { position: absolute; left: 50%; top: 68%; z-index: 5; transform: translate(-50%, -50%); width: max-content; max-width: 90%; }
  .with-pad > .sound-hint { top: 0; transform: translate(-50%, 0); }
  .sound-hint button {
    padding: .5em 1em; border: 3px solid var(--ad-accent-fill); border-radius: 999px; font: inherit; font-size: clamp(22px, 5cqi, 64px); font-weight: 700;
    cursor: pointer; color: #fff; background: rgba(0, 0, 0, .82);
  }
  .with-pad > .sound-hint button { font-size: 22px; }
  /* Never again, please: beside the button of the caller for a while after he said something.
     Finger-sized, and its row gets no higher when it comes. */
  .saying-ban {
    flex: none; width: 40px; height: 40px; margin-block: -4px; padding: 0; border-radius: 999px; font: inherit; font-size: 1.2em; cursor: pointer; color: inherit;
    border: 1px solid var(--ad-line, rgba(127, 127, 127, .4)); background: var(--ad-own-tile, none);
  }
  .saying-ban[hidden] { display: none; }
  /* What to do about a device without a voice, a row of its own in the header as the hint above. */
  .voice-hint { display: flex; align-items: center; gap: .8em; }
  .voice-hint[hidden] { display: none; }
  .voice-hint > span { flex: 1; }
  .voice-hint button {
    flex: none; width: 40px; height: 40px; padding: 0; border: 0; border-radius: 999px; font: inherit; font-size: 1.4em; cursor: pointer; color: inherit; background: none;
  }
`;

// What comes in time, `nothing` for what doesn't.
function orNothing(coming, wait = TAKE_WAIT, nothing = null) {
  let late;
  const waits = new Promise((done) => (late = setTimeout(done, wait, nothing)));
  return Promise.race([coming, waits]).finally(() => clearTimeout(late));
}

const moment = (time) => new Promise((done) => setTimeout(done, Math.max(0, time)));

export class CardCaller {
  constructor(card) {
    this.card = card;
    // The voice pack, null while the browser's voice calls; its name, undefined until it was
    // asked for; the answer while it is on its way, and whether Home Assistant has no such pack.
    this.voice = null;
    this.gone = false;
    this.pack = undefined;
    this.coming = null;
    this.lacks = false;
    this.asked = 0;
    // The names whose sounds a call has waited for, who waits, and the news of the packs.
    this.missed = new Set();
    this.waiting = null;
    // Whose name nobody could say as they walked on, also not Home Assistant.
    this.unnamed = new Set();
    this.news = null;
    // What the header says of the voice, and whether a tap wants to know.
    this.hint = null;
    this.curious = false;
    this.landed = 0;
    this.parts = null;
    // The saying that the thumb bans, the one that waits to be heard from the speaker, and what
    // shows or hides the thumb.
    this.said = null;
    this.due = null;
    this.thumb = null;
    // When the one for the answer to a saying from the speaker comes, and whether a call has taken its place, see
    // expect().
    this.answer = null;
    this.replaced = false;
    this.tip = new CallerTip(card);
    this.rules = new HouseRuleVoice(this);
    this.birthdays = new BirthdayVoice(this);
    // Whether the pack has the words of the host, and who answers him in it.
    this.hosts = false;
    this.answers = null;
    // The match and the leg whose sounds are on their way, the leg that has had its music, as it comes once in
    // each, whether this card has some playing, and the match that is celebrated.
    this.needs = null;
    this.fetched = null;
    this.had = null;
    this.lies = null;
    this.celebrated = null;
    // The round of the calls in which somebody walks on, see callerVoice.
    this.walking = null;
    // The speakers of the board, see speaker.js, while the card is on the page.
    this.here = false;
    this.speaker = null;
    // Whether this card wants to hear sayings.
    this.says = false;
    this.party = new PartyCalls(this);
    this.owners = new OwnCallers(this);
  }

  get config() {
    return this.card._config;
  }

  get lang() {
    return voiceLanguage(this.card._hass);
  }

  // The volume that somebody has chosen, and what is left of it now.
  get level() {
    const volume = this.config.caller_volume;
    return Number.isFinite(volume) ? Math.min(100, Math.max(0, volume)) / 100 : 1;
  }

  get volume() {
    return this.level * (this.card._night ? BY_NIGHT : 1);
  }

  // Whether this card has a switch for the sound at all: that of the caller or that of the show.
  get wants() {
    return !this.card.preview && Boolean(this.config.caller || this.card._showtime.hears);
  }

  // Whether the calls have a show around them now: whatever decides that, decides it here. Without the calls of
  // the results, it would build up to nothing.
  get shows() {
    return Boolean(this.config.call_show) && this.config.call_results !== false;
  }

  // Whether somebody at the board goes by the words, as they can't see it: whoever wants to hear each dart, the
  // route or the target. Nothing may make them late, and nothing is left out of them.
  get aids() {
    const { call_route: route, call_target: target } = this.config;
    return Boolean(dartCalls(this.config)) || route === true || target === true;
  }

  // What Home Assistant tells of the speakers.
  get told() {
    return this.speaker?.told ?? SILENT_SPEAKER;
  }

  // The scoreboards of this board on the page whose caller is on. They speak with one voice: what one of them
  // has said, the others don't say again, see unsaid().
  get together() {
    return [...callers].filter(({ card, config }) => card._deviceId === this.card._deviceId && config.caller && !card.preview);
  }

  // What this card says. Whoever comes first says all that one of them wants to hear of whose turn it is.
  get options() {
    const { config, together } = this;
    const call_turn = together.some((one) => one.config.call_turn);
    return call_turn ? { ...config, call_turn, call_checkouts: together.some((one) => one.config.call_checkouts !== false) } : config;
  }

  // Whether somebody hears the caller, here or from a speaker.
  get speaks() {
    return this.told.on || (callerAudio.unlocked && !this.dumb && !this.told.muted);
  }

  // Whether nothing can speak here: neither the browser nor a pack.
  get dumb() {
    return callerAudio.voice === false && !this.voice && !this.coming;
  }

  // Whether the caller of this card has a voice for what the host says, here or from a speaker: not that of a
  // pack that lacks his words. A bot waits for him then, see BoardSpeaker.heard().
  get hosted() {
    const { caller, call_sayings: sayings } = this.config;
    const speaks = !this.dumb || (this.told.on && this.told.words);
    return Boolean(caller && sayings) && speaks && (!this.voice || this.hosts);
  }

  // Whether every sound is as loud as the next one: those of a pack that HomeDarts recorded, and those of all packs once
  // players have voices of their own. Else a pack from elsewhere keeps the loudness that its maker gave it.
  get even() {
    return Boolean(this.voice?.recorded) || this.owners.speak;
  }

  // Who can walk on here before a match, by the seats: nobody without the show, nor whoever has no name in this
  // voice. A pack that records names says each of them, until it couldn't.
  get walkers() {
    const seats = this.shows ? (this.card._callerState?.seats ?? []) : [];
    const records = ({ name }) => this.voice?.names && name && !this.unnamed.has(name);
    return seats.filter((who) => records(who) || this.entrance(who)).map(({ player }) => player);
  }

  t = (key) => this.card._t(key);

  // The button and the hints ---------------------------------------------------------------------

  // The label stays; the pressed state and the speaker tell whether the caller is on. `item` is the
  // class of one behind the button of the menu.
  button(item = "") {
    if (!this.config.caller) return "";
    return (
      `<button class="caller-toggle${item}" aria-pressed="false" title="${escapeHtml(this.t("caller_hint"))}">` +
      `<span class="caller-icon">${sign("muted")}</span><span class="caller-label">${escapeHtml(this.t("caller"))}</span></button>`
    );
  }

  // The thumb down stands at the top as well where the caller waits in the menu: it shows for a few
  // seconds only.
  banButton() {
    return this.config.caller ? `<button type="button" class="saying-ban" hidden></button>` : "";
  }

  voiceHint() {
    return (
      `<p class="voice-hint" role="status" hidden><span><span class="voice-words"></span> ` +
      `<a href="${documentation(BETTER_VOICE)}" target="_blank" rel="noreferrer">${escapeHtml(this.t("voice_better"))}</a></span>` +
      `<button type="button" aria-label="${escapeHtml(this.t("hint_close"))}">×</button></p>`
    );
  }

  soundHint() {
    return `<div class="sound-hint" role="status" hidden><button type="button"></button></div>`;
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
      ban: part(".saying-ban"),
    };
    this.tip.built(root);
    this.parts.ban?.addEventListener("click", () => this.ban());
    this.parts.button?.addEventListener("click", () => this.toggle());
    this.parts.tap.addEventListener("click", () => this.touch());
    part(".voice-hint button").addEventListener("click", () => {
      this.hint = null;
      this.show();
    });
  }

  // Somebody has switched the sayings off, or wants a calm evening: it ends with the one that is being said.
  hush() {
    callerTurns.make();
    hushCrowd();
    this.speaker?.turns.quit();
    this.offer(null);
  }

  come() {
    this.here = true;
    callerComes(this);
    window.addEventListener("homedarts-sound", this.changed);
    document.addEventListener("visibilitychange", this.seen);
  }

  leave() {
    this.here = false;
    this.party.stop();
    this.link();
    callerLeaves(this);
    window.removeEventListener("homedarts-sound", this.changed);
    document.removeEventListener("visibilitychange", this.seen);
    clearTimeout(this.tapping);
    if (this.parts) this.parts.tap.hidden = true;
    this.tip.leave();
    this.offer(null);
    this.quiet();
    this.listen(false);
  }

  // Somebody looks at the page again, or for the first time, or nobody any more.
  seen = () => {
    desk.seen();
    if (this.parts) this.show();
  };

  // The speakers of the board know each card that has something to hear, and what it can.
  link() {
    const { _deviceId: board, _hass: hass } = this.card;
    const { here } = this;
    const says = here && Boolean(this.config.caller && this.config.call_sayings);
    if (here && this.says && !says) this.hush();
    this.says = says;
    const speaker = here && board && this.wants ? speakerOf(board) : null;
    if (speaker !== this.speaker) this.speaker?.leave(this);
    this.speaker = speaker;
    if (!speaker) return;
    const words = Boolean(this.voice || this.coming);
    const { caller, caller_voice: voice } = this.config;
    // The board chooses among what this voice has to say, "" for a browser, which says everything.
    const packs = says ? [(words && voicePackName(voice)) || ""] : [];
    speaker.come(this, hass, { caller: Boolean(caller), words, sayings: this.hosted, show: this.walkers, packs });
  }

  // They were switched on or off, or this page leads now. It only does with a voice, where another
  // one has one, so each asks for its own. Where somebody `muted` the caller, the show ends with him.
  heard(muted = false) {
    if (!this.parts) return;
    if (muted) {
      this.quiet();
      hushCrowd();
    }
    if (this.told.on) {
      this.follow();
      this.followOwners();
    }
    this.look();
    this.card._showtime.switched();
    this.card._sheet?.follow();
  }

  // The sound of the page was switched on or off, came back or waits for a tap, or the browser
  // has told whether it has a voice.
  changed = () => {
    if (!this.parts) return;
    if (callerAudio.unlocked && this.wants) {
      if (this.config.caller && this.config.call_sounds) {
        loadRoar().catch(() => {});
        if (this.config.call_sayings || this.config.call_show) loadReactions();
      }
      this.follow();
      this.followOwners();
    }
    this.look();
    this.card._showtime.switched();
  };

  // What the header has to say of the voice.
  look() {
    const speaks = this.config.caller && callerAudio.unlocked && !this.told.on;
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
    this.link();
    const { button, icon, label, hint, words, tap } = this.parts;
    const { told, speaks: on } = this;
    const dumb = callerAudio.unlocked && this.dumb && !told.on;
    if (button) {
      button.setAttribute("aria-pressed", String(on));
      button.title = this.t(dumb ? "caller_no_voice_hint" : told.on ? "caller_speaker_hint" : "caller_hint");
      button.classList.toggle("wrong", dumb);
      this.card._setHtml(icon, sign(on ? "speaker" : "muted"));
      label.textContent = this.t(dumb ? "caller_no_voice" : "caller");
      this.card._menuTells();
    }
    this.tip.show();
    hint.hidden = !this.hint;
    if (this.hint) this.card._text(words, this.t(this.hint));
    // Once for a page, and not for ever: a screen without a touch would never get rid of it.
    const waits = callerAudio.waits && this.wants && !told.on;
    if (waits && !this.tapping) {
      this.card._text(tap.firstElementChild, this.t("sound_tap"));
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
    // With a speaker, the button is that of everybody who hears it.
    const shared = this.told.chosen && this.told.controls;
    const on = shared ? !this.speaks : !callerAudio.unlocked;
    const asked = shared && this.speaker.ask({ type: "homedarts/speaker_mute", muted: !on }).catch(() => {});
    if (callerAudio.unlocked !== on) switchSound(on);
    if (callerAudio.unlocked) {
      const loading = shared ? Promise.all([asked, this.follow()]) : this.follow();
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
    const { leads, on } = this.told;
    if (leads && on) this.speaker.turns.add({ kind: "on" }, this.cue);
    else callerTurns.add({ kind: "on" }, (call) => this.say(call));
  }

  // Any tap or key on the card gives back the sound that somebody wanted here, without a word:
  // it was meant for something else.
  touch() {
    this.tip.touch();
    if (this.wants && soundTapped() && this.config.caller) utter(" ", this.lang);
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
    if (this.pack !== pack) {
      Object.assign(this, { voice: null, gone: false });
      this.missed.clear();
      this.unnamed.clear();
    }
    this.pack = pack;
    this.lacks = false;
    this.asked = Date.now();
    this.coming = pack && this.loads ? this.load(pack) : null;
    this.listen(this.coming || this.owners.packs.size);
    return this.coming;
  }

  // The voices that the players of this game have chosen for what they throw, see own-callers.js.
  followOwners(state = this.card._callerState) {
    if (state && this.config.caller && this.loads) this.owners.follow(state.seats);
    if (this.owners.packs.size) this.listen(true);
  }

  // Whether Home Assistant can send sounds to this page.
  get loads() {
    const { callWS, fetchWithAuth } = this.card._hass;
    return typeof callWS === "function" && typeof fetchWithAuth === "function";
  }

  // Home Assistant tells of new sounds, such as the name of somebody who has just joined.
  listen(on) {
    if (Boolean(this.news) === Boolean(on)) return;
    if (on) {
      const told = ({ pack }) => (pack === this.pack ? this.load(pack) : this.owners.changed(pack));
      const { connection } = this.card._hass;
      this.news = connection?.subscribeMessage(told, { type: "homedarts/voice_pack_changes" }).catch(() => () => {});
    } else {
      this.news.then((stop) => stop());
      this.news = null;
      // Whatever changes until somebody listens again.
      this.lacks = true;
      this.asked = 0;
      this.owners.packs.clear();
    }
  }

  async load(pack) {
    let voice = null;
    let gone = false;
    try {
      voice = voicePack(await this.card._hass.callWS({ type: "homedarts/voice_pack", pack }));
    } catch (error) {
      // An unknown pack leaves the calls to the browser's voice. Without an answer, as
      // while the Wi-Fi is away, the sounds from before stay.
      gone = error?.code === "not_found";
      if (!gone) voice = this.voice;
    }
    if (this.pack !== pack) return;
    Object.assign(this, { voice, gone });
    const sounds = [...(voice?.sounds.keys() ?? [])];
    this.hosts = sounds.some((key) => HOSTED.test(key));
    this.answers = ANSWERED.find(([, kind]) => sounds.some((key) => kind.test(key)))?.[0] ?? null;
    this.lacks = !voice;
    this.coming = null;
    this.ahead();
    this.look();
    this.card._sheet?.follow();
    this.waiting?.();
  }

  // Brings the sounds that this game may need before their calls do. Where nobody plays, a page
  // that is only looked at loads none.
  ahead() {
    const state = this.card._callerState;
    if (!callerAudio.context || !state || (state.mode === "idle" && !state.darts)) return;
    const lists = [...(this.voice ? [soundsAhead(this.voice, state, this.config)] : []), ...this.owners.ahead(state)];
    // Another board of the page may have the same host, and other players.
    if (lists.length) loadAhead(`${this.card._deviceId} ${this.pack}`, byTurns(lists).map(soundUrl), this.fetch);
  }

  fetch = (url) => this.card._hass.fetchWithAuth(url);

  // Calls ----------------------------------------------------------------------------------------

  // What a new state of the game means for the calls; `more` are those of the tournament, which
  // tell of the next match before it begins.
  announce(previous, current, more) {
    const { told } = this;
    const here = callerAudio.unlocked;
    if (!this.config.caller || this.card.preview || told.muted || !(here || told.on)) {
      if (!this.together.length) this.speaker?.beat(false);
      this.quiet();
      return;
    }
    this.follow();
    this.followOwners(current);
    this.link();
    const board = this.card._deviceId;
    const news = previous && newsOf(previous, current);
    const calls = callerCalls(previous, current, this.options, news);
    const begins = calls.findIndex(({ kind }) => EXTRA_CALLS.includes(kind));
    calls.splice(begins < 0 ? calls.length : begins, 0, ...more);
    const saying = this.saying(news ?? (previous && asidesOf(previous, current)), current);
    // The host speaks before the game begins, all others once everything is said.
    const starts = saying?.kind === "opening" ? calls.findIndex(({ kind }) => kind === "game_on") : -1;
    if (saying) calls.splice(starts < 0 ? calls.length : starts, 0, saying);
    const rules = this.rules.calls(news, current);
    calls.push(...rules);
    calls.push(...this.party.calls(current, calls, saying ?? rules[0]));
    this.direct(current);
    if (saying || calls.some(({ kind }) => kind === "fanfare" || RESULTS.includes(kind))) this.landed = Date.now();
    if (news?.some(({ type }) => type === "dart")) {
      hushCrowd();
      this.offer(null);
    }
    const plays = ({ begun, mode, darts }) => [begun, mode, mode === "idle" && darts > 0].join();
    if (previous && plays(previous) !== plays(current)) this.ahead();
    const staged = this.staged(unsaid(board, this.card._hass.states, calls), current);
    const placed = staged.map((call) => placeCall(call, current, told, here));
    const [aloud, afar] = ["screen", "speaker"].map((where) => placed.filter(({ place }) => place === where).map(({ call }) => call));
    this.speaker?.beat(this.beatsBehind(afar, current));
    // The sentence in one go is on its way while he still says what comes before it.
    const place = aloud.includes(saying) ? "screen" : afar.includes(saying) && told.leads ? "speaker" : null;
    if (place) this.order(saying, place);
    for (const { call, place: where } of placed) if (call?.kind === "rule" && where && (where === "screen" || told.leads)) this.rules.order(call, where);
    if (here) callerTurns.follow(board, current, { news, calls: aloud, say: (call) => this.say(call) });
    // Whoever throws while somebody walks on sends the band home.
    if (this.walking !== null && this.walking !== callerVoice.round) this.breakWalkOn();
    if (told.leads) this.speaker.turns.follow(current, { news, calls: afar.flatMap((call) => this.shared(call)), cue: this.cue });
    // Whoever is up hears a number in place of the answer, also where the saying itself is still on its way.
    if (afar.some((call) => call !== saying && !fills({ call }))) {
      this.replaced = true;
      clearTimeout(this.answer);
    }
    if (afar.includes(saying)) this.expect(saying, afar.indexOf(saying));
  }

  // Whether the heart before a dart that can win comes from the speaker now, behind what somebody requires and the
  // route. This screen has it from the first dart on, or at once where the speaker calls alone, has the crowd, or
  // would beat on after the dart, and where the music of a skin plays here, which has a heart of its own.
  beatsBehind(afar, { darts, stakes }) {
    const { everything, on, stops } = this.told;
    const time = this.card._showtime;
    if (!on || !stakes || darts > 0) return false;
    if (!afar.some(({ kind }) => kind === "require")) return this.beats;
    if (!everything || !stops || !time.tense || !time.sounds || time.pulses || afar.some(({ kind }) => kind === "fanfare")) return false;
    afar.filter(({ kind }) => ["require", "route"].includes(kind)).pop().heart = stakes;
    return true;
  }

  // Whether a speaker has the heart now, for every scoreboard of the page.
  get beats() {
    return this.speaker?.beats === true;
  }

  // Whether the speaker is too slow for whoever throws next, so that only a screen says it.
  get slow() {
    return this.told.on && this.told.delay > USUAL;
  }

  breakWalkOn() {
    this.walked();
    desk.clear();
  }

  // Nobody walks on any more, and the sounds for it go, as those of the end do, see forget().
  walked() {
    this.walking = null;
    callerVoice.show.clear();
  }

  // A call as the speaker gets it: whom he congratulates after it, and whoever walks on, are calls of their own there,
  // see speaker.js.
  shared(call) {
    const { walks = [], wishes = [] } = call;
    const congratulates = wishes.map((wish) => ({ kind: "wish", wish, song: wish.song }));
    const enter = walks.filter(({ here }) => !here);
    const crowd = this.crowdsFor(enter);
    return [call, ...congratulates, ...walks.map((walk) => ({ kind: "walk", walk, walks, crowd, last: walk === enter[enter.length - 1] }))];
  }

  // Whether the crowd is there for those who walk on: not at the boards of a tournament that have no march.
  crowdsFor(enter) {
    return this.config.call_sounds && enter.some(({ brief }) => !brief);
  }

  // The speaker didn't say these, and this page can. A saying is no loss, nor is a birthday or a walk-on.
  alone(items) {
    if (!callerAudio.unlocked || this.told.muted) return;
    const board = this.card._deviceId;
    for (const { call, state, facts } of items) if (![...ASIDES, "wish", "walk"].includes(call.kind)) callerTurns.add(call, (one) => this.say(one), { board, state, facts });
  }

  // A call as the speaker gets it, a cue sheet of its own, see sheetOf() in speaker.js: the files of the pack,
  // and words for what it lacks. `before` are the calls that it comes behind, in the same sound, and `shows` says that
  // the picture of a moment waits for that.
  cue = async (call, before, shows) => {
    await this.coming;
    if (ASIDES.includes(call.kind)) return this.asideCue(call, before, shows);
    if (call.kind === "wish") return this.birthdays.cue(call);
    if (call.kind === "walk") return this.walkCue(call);
    if (call.kind === "rule") return this.rules.cue(call, before);
    const own = this.owners.says(call);
    if (this.voice && !own) {
      const missing = this.namesMissing(call);
      if (this.awaits(missing)) await this.namesCome(missing);
    }
    const { voice, pack, even } = this;
    if (voice && !own && this.namesMissing(call).length) this.lacks = true;
    const how = { language: this.lang, ...(voice && { pack }), ...((voice || own) && { even }) };
    const { volume } = call.whisper ? TONES.whisper : {};
    const file = ({ sound, text, url, ...rest }) => ({ ...(sound ? { file: url ?? soundUrl(voice.sounds.get(sound)) } : { text }), ...(volume && { volume }), ...rest });
    // Whatever the pack lacks is said by its own engine at home, or by the one that somebody chose for it.
    const helps = this.told.engine || Boolean(voice?.helps);
    const parts = own?.parts ?? (this.partsOf(call, true, helps) ?? []).filter(({ sound, text }) => sound || text);
    if (this.celebrates(call)) {
      // A speaker gets all of it at once. The desk of this screen sees for itself whether a skin still has music when it
      // is the turn of the band, as many a skin ends its own with the picture of the winner, which comes after the call.
      const sheet = this.victory(call, parts, this.told.everything && desk.taken);
      const words = { ...how, voice: sheet.voice.map(file), voice_at: sheet.voice_at, victory: true };
      return this.withSounds(words, sheet.sounds, (...when) => this.winBeside(call, sheet, ...when));
    }
    // The silence before a call is there already until the speaker is heard.
    const waits = before.length ? call.pause : call.pause - this.told.delay;
    const crowd = this.crowds ? call.crowd : null;
    const sheet = { ...how, voice: parts.map(file), voice_at: Math.max(0, waits || 0) };
    if (call.heart) return { ...sheet, sounds: [{ file: HEART.file, volume: HEART.volume[call.heart], after: parts.length, at: HEART.waits }] };
    return this.withCrowd(sheet, crowd);
  };

  // What sounds behind the words of a speaker comes from there as well. One that only calls leaves it to this
  // screen, in time with the words: `beside` hears how late the speaker is, when they begin in what it plays,
  // when each part of them is over there, and by `counts()`, in every moment of it, whether the call still does.
  withSounds(sheet, sounds, beside) {
    return this.told.everything ? { ...sheet, sounds } : { ...sheet, beside: callerAudio.unlocked ? beside : undefined };
  }

  withCrowd(sheet, crowd, first = false) {
    if (!crowd) return sheet;
    const sounds = [{ file: reactionFile(crowd), volume: CROWD, ...(first ? {} : { after: sheet.voice.length }) }];
    const { hushed } = callerVoice;
    return this.withSounds(first ? { ...sheet, ahead: CROWD_AHEAD } : sheet, sounds, async (delay, begins, said, counts) => {
      await moment(delay + (first ? begins : Math.max(begins, ...said)));
      // Nobody claps for a throw once the next one has landed, nor over a film or the sound of a skin.
      if (counts() && hushed === callerVoice.hushed && this.crowds) react(crowd, this.volume);
    });
  }

  // Whether the crowd may be heard: it leaves its place to a film and to a skin with a sound of its own for the moment.
  get crowds() {
    return this.config.call_sounds && callerVoice.crowded < this.landed;
  }

  // The names in a call that the pack has no sound for, though it records them.
  namesMissing(call) {
    const { voice } = this;
    return voice.names && !isBare(call) ? callNames(call).filter((name) => !voice.sounds.has(name)) : [];
  }

  // The parts of a call in the sounds of the pack where that `plays`, with words for what it lacks, also for a name
  // and for the start of a match where another voice `helps` out; null for a call that is left out without one.
  // Without a pack, it is said in words.
  partsOf(call, plays, helps = false) {
    const { voice } = this;
    const words = [{ text: callerText(call, this.t) }];
    if (!voice || !plays) return words;
    const said = callerSounds(call, (key) => voice.sounds.has(key), this.t, helps);
    const sounds = voice.names ? inOneVoice(call, said, helps) : said;
    if (!sounds && isExtra(call) && !helps) return null;
    const parts = sounds ?? words;
    if (voice.recorded && parts.some((part) => part.text)) this.lacks = true;
    return parts;
  }

  // The calls as the show has them.
  staged(calls, current) {
    if (!this.shows) return calls;
    return calls.map((call) => directed(call, current, this.aids, this.config.call_sentences === true)).filter(Boolean);
  }

  // What a new state of the game means for what sounds behind the calls: the music under the end of a match,
  // and that of its winner, which ends as soon as another match begins or the last dart was none after all.
  direct(current) {
    const { shows, volume, story } = this;
    const leg = `${current.match} ${current.leg}`;
    story.follow(this.card._state("practice")?.attributes ?? {}, this.card._state("tournament"));
    if (this.celebrated !== null && (!shows || this.celebrated !== current.match || !isOver(current))) this.quiet(1);
    if (this.lies || this.celebrated !== null || this.walking !== null) desk.loud(volume);
    // The music never comes from a speaker, see speaker.js.
    const music = callerAudio.unlocked && this.music;
    if (this.needs !== current.match) this.forget();
    const files = shows && callerAudio.unlocked && !isOver(current) ? soundsOfShow(current, story.piece) : [];
    // Another scoreboard of the page may have let them go meanwhile.
    if (files.length && (this.fetched !== leg || !callerVoice.show.size)) {
      Object.assign(this, { needs: current.match, fetched: leg });
      // One piece of the band at a time: each of them takes five megabytes once it is decoded.
      for (const { file } of BANDS) if (!files.includes(file)) callerVoice.show.delete(file);
      const wanted = (file) => file !== BED.file || (music && this.had !== leg);
      for (const file of files.filter(wanted)) showSound(file).catch(() => {});
    }
    const bed = shows && music ? bedOf(current) : "goes";
    const marches = shows && music && bed !== "breaks" && this.party.marches(current);
    // The march under the fever goes as soon as somebody throws for the leg, and leaves its place to the ticking.
    if (this.lies?.file === MARCH.file && !marches && bed !== "breaks") this.lift(isOver(current) ? undefined : 1);
    if (marches && bed) this.march(volume);
    else if (bed === "lies" && this.had !== leg) {
      // Once in a leg. Where it came too late to be heard, as over a slow network, the next visit has it.
      const asked = (this.lies = { file: BED.file });
      desk.bed(BED, volume).then((sounds) => {
        if (this.lies !== asked) return;
        if (!sounds) this.lies = null;
        if (!sounds && !desk.taken) return;
        this.had = leg;
        // What plays is there until it ends, and this leg has no other.
        callerVoice.show.delete(BED.file);
      });
    }
    // Over the music of a skin it has no place in the rest of the leg either: once that ends, nothing begins in the
    // middle of the tension.
    if (bed === "breaks" || (desk.taken && bedOf(current) !== "goes")) this.had = leg;
    if (bed === "breaks") this.lift();
    else if (bed === "goes" && !marches) this.lift(isOver(current) ? undefined : 1);
  }

  // The march of HomeDarts under the fever of a party, for as long as it lasts. Where it came too late to be heard,
  // the next visit has it.
  march(volume) {
    if (this.lies) return;
    const asked = (this.lies = { file: MARCH.file });
    desk.bed({ ...MARCH, lasts: this.card._showtime.party.left }, volume).then((sounds) => {
      if (!sounds && this.lies === asked) this.lies = null;
    });
  }

  // The sounds of the show go once their match is over, as they take more of an old tablet than all the calls of an
  // evening. They come again with the end of the next one, and what still plays, plays on.
  forget() {
    if (this.needs !== null) callerVoice.show.clear();
    this.needs = this.fetched = null;
  }

  // Whether HomeDarts may have music under what the caller says: not on an old tablet, nor for somebody who goes by
  // his words. And whether it has some now, as a skin with its own has the room to itself.
  get bands() {
    return !isModest(navigator) && !onCast() && !this.aids;
  }

  get music() {
    return this.bands && !desk.taken;
  }

  // What the match has been so far, which every card of the board shares.
  get story() {
    return victoriesOf(this.card._deviceId);
  }

  // The music under the game goes, where it is that of this card: another board may have its own, and another card of
  // this one may have laid the next piece already.
  lift(seconds) {
    if (this.lies?.file === desk.file) desk.lift(seconds);
    this.lies = null;
  }

  // Somebody at a board of the page throws for the match: no march plays under that.
  halt() {
    if (this.lies?.file === MARCH.file) this.lift();
  }

  // And all of it goes, also that of a winner and of whoever walks on. Whatever ends the caller ends it with
  // him: somebody edits the dashboard or switches him off, the connection is lost, or the card leaves the page.
  quiet(seconds) {
    this.lift(seconds);
    if (this.celebrated !== null || this.walking !== null) desk.clear(seconds);
    if (this.walking !== null) this.walked();
    this.celebrated = null;
    this.forget();
  }

  // What the integration lets the caller say besides, for a card that wants to hear it.
  saying(news, { seats }) {
    const { call_sayings: wanted, teasing } = this.config;
    followConnection(this.card._hass.connection);
    const told = wanted && typeof this.card._hass.callWS === "function" && sayingOf(news, this.card._hass.states);
    // What he remembers of an earlier evening comes with what he would have said without it: for whoever wants
    // no teasing, and for a voice from before he remembered anything, see wordsOf().
    const suits = (one) => one && !(one.teases && teasing === false);
    const [first, instead] = [told, told?.instead].filter(suits);
    if (!first) return null;
    // Whoever corrects a dart or sets up a game is there.
    if (ASKING.includes(told.moment) && (this.card._pick || this.card._lobby)) return null;
    const kind = OPENING.includes(told.moment) ? "opening" : "saying";
    const nameOf = (seat) => seats.find(({ player }) => player === seat)?.name ?? "";
    const stays = STAYING.includes(told.moment);
    const line = ({ say, seat, other, places }) => ({ say, who: { name: nameOf(seat), other: nameOf(other), ...places } });
    // Whoever wants no teasing walks on with the name alone, and whoever has gone home since doesn't.
    const walks = (this.shows ? (told.walks ?? []) : [])
      .map(({ seat, say, teases, here, nick, brief }, index) => ({
        ...seats.find(({ player }) => player === seat),
        index,
        here,
        nick,
        brief,
        say: teases && teasing === false ? {} : say,
      }))
      .filter(({ player }) => player);
    const wishes = this.birthdays.of(told, seats);
    const answer = suits(told.answer) ? told.answer.say : null;
    return { kind, stays, ...line(first), answer, instead: instead && line(instead), whole: first === told, fact: told.id, wishes, walks };
  }

  // A saying in the language that the pack speaks, or the browser's voice, and its sounds where the
  // pack `plays`; null where nobody knows it, or a film has a sound of its own for the moment. A
  // pack says it in its own voice or not at all, see `spoken`: as one sentence, where
  // that is there by now, or else in its parts.
  async wordsOf({ say, who, answer, instead, take: coming, told }, plays) {
    const saying = await this.sentence(say);
    if (callerVoice.sounded >= this.landed) return null;
    // Nobody waits longer than that since it was told.
    const take = saying && (await orNothing(coming, Math.max(0, told + TAKE_WAIT - Date.now())));
    if (callerVoice.sounded >= this.landed) return null;
    const words = saying && this.partsIn(saying, who, take, plays);
    // A voice that lacks one of these sounds says what it has always had.
    if (!words?.spoken && instead) return (await this.wordsOf({ ...instead, told }, plays)) ?? words;
    return words && { ...words, reply: answer && words.plan.length ? await this.replyOf(answer) : null };
  }

  // What the expert answers to it, see answers.py: null where this voice has no sound for that, as then nobody
  // but the host has ever said anything here.
  async replyOf(answer) {
    const saying = await this.sentence(answer);
    const reply = saying && this.partsIn(saying, {}, null, true);
    return reply?.spoken ? reply : null;
  }

  // The words of a saying and their sounds, whether the voice has them all.
  partsIn(saying, who, take, plays) {
    const { voice } = this;
    const has = (key) => voice.sounds.has(key);
    const sounds = voice && plays ? sayingSounds(saying, who, has) : [];
    // The browser has one voice, and two talk here: it says what the host says without the expert.
    const whole = sounds.every(({ sound }) => has(sound)) && !(saying.turns && !sounds.length);
    // A sentence in one go needs none of the sounds, also where the voice lacks one of them.
    const parts = whole && !take ? sounds.map(({ sound, ...rest }) => ({ url: soundUrl(voice.sounds.get(sound)), ...rest })) : [];
    return { saying, spoken: Boolean(take) || whole, plan: take ? [{ url: take }] : parts, words: sayingWords(saying, who), even: this.even };
  }

  // What the crowd does: it may clap for a throw of which the pack says nothing, but it never laughs or groans
  // at a player without a joke, and nothing that the host says is anything without his words.
  crowdFor({ saying: { crowd, moment }, spoken }) {
    const reacts = this.crowds && (crowd !== "laugh" || Math.random() < LAUGHS);
    const claps = crowd === "applause" && !moment.startsWith("host_");
    return reacts && (spoken || claps) ? crowd : null;
  }

  // Says something besides the numbers. Before a match, somebody may have their birthday, and everybody may walk on after
  // it.
  async aside(call) {
    const { round } = callerVoice;
    // A film may begin while he waits, also for the crowd: he doesn't talk into it.
    const over = () => round !== callerVoice.round || callerVoice.sounded >= this.landed;
    call.coming = true;
    const told = await this.wordsOf(call, Boolean(callerAudio.context));
    call.coming = false;
    if (told && !over()) await this.remark(told, over);
    if (call.wishes.length && !over()) await this.birthdays.say(call.wishes, over);
    const walks = [];
    for (const walk of over() ? [] : call.walks) walks.push({ ...walk, saying: await this.sentence(walk.say) });
    if (walks.length && !over()) await this.walkOn(walks, over);
  }

  // Says a saying, with the crowd, unless it is `over` by then.
  async remark(told, over) {
    const { volume } = this;
    const { context } = callerAudio;
    const { round } = callerVoice;
    const { saying, spoken, plan, words, even, reply } = told;
    const crowd = this.crowdFor(told);
    const first = CROWD_FIRST.includes(crowd);
    if (first) {
      react(crowd, volume);
      await new Promise((done) => setTimeout(done, CROWD_AHEAD));
      if (over()) return;
    }
    if (spoken) {
      this.offer(saying);
      const { volume: level = 1, ...tone } = TONES[saying.mood];
      const how = { round, lang: this.lang, fetch: this.fetch, context, even, volume };
      // The answer is here by the time it is due.
      for (const { url } of reply?.plan ?? []) loadSound(url, this.fetch, context);
      await (plan.length ? playCall(plan, "", how) : sayWords(words, this.lang, volume * level, tone));
      // Whoever is up hears their number, and no answer before it.
      const due = () => reply && !over() && !callerTurns.awaited;
      if (due()) await new Promise((done) => setTimeout(done, LISTENS * 1000));
      if (due()) {
        this.offer(reply.saying);
        await playCall(reply.plan, "", how);
      }
    }
    if (crowd && !first && round === callerVoice.round && this.crowds) react(crowd, volume);
  }

  // A saying in the language that the pack speaks, or the browser's voice, by what the board has chosen in
  // each language.
  async sentence(say) {
    const { _hass: hass, _deviceId: device } = this.card;
    const speaks = this.voice?.language ?? language(hass);
    return sayingIn(hass, device, speaks, say[speaks]);
  }

  // What a saying needs is on its way while he still says what comes before it: the sentence in one go
  // first, then those for a birthday, and the names of those who walk on.
  order(saying, place) {
    const { fact } = saying;
    const take = this.take(saying, place);
    const wishes = this.birthdays.order(saying.wishes, { fact, place, before: orNothing(take) });
    const first = orNothing(wishes.length ? wishes[wishes.length - 1].take : take);
    // Whoever is there already is called as always.
    const comes = ({ here, index }) => (here ? null : first.then(() => this.asks(fact, place, { walk: index })));
    Object.assign(saying, { take, told: Date.now(), wishes, walks: saying.walks.map((walk) => ({ ...walk, take: comes(walk) })) });
  }

  // A saying as one sentence, where a name would stand between its parts; null where there is none, and then
  // the parts speak. `which` says that it is one for a birthday.
  async take({ say, who, fact, whole }, place, which = {}) {
    if (!this.voice?.names || !whole) return null;
    const saying = await this.sentence(say).catch(() => null);
    return saying && !saying.turns && sayingSounds(saying, who, () => false).length > 1 ? this.asks(fact, place, which) : null;
  }

  // The address of a saying in one go in the voice of the pack, or of `which` part of it: the congratulation for a `wish`,
  // or the name of whoever walks on with it, for a `walk`, each by its place in what the board has told.
  // Home Assistant has said it now or keeps it from another evening, and for this screen its sound is here
  // already; null where it has none.
  async asks(fact, place, which) {
    const { voice, pack } = this;
    const { context } = callerAudio;
    const here = place === "screen";
    if (!voice?.names || (here && !context) || callerVoice.sounded >= this.landed) return null;
    const { _hass: hass, _deviceId: device_id } = this.card;
    try {
      const { url } = await hass.callWS({ type: "homedarts/voice_take", device_id, pack, fact, ...which });
      if (url && here) await loadSound(url, this.fetch, context);
      return url;
    } catch {
      return null;
    }
  }

  // The same as the speaker gets it. Without a saying, it still says the rest. A sentence that Home Assistant is
  // still saying never holds up what comes before it, nor a picture: it comes `later`, by itself. Only behind a victory it
  // doesn't, as the band plays on, nor where somebody has a birthday or walks on after it.
  async asideCue(call, before, shows) {
    const patience = before.length || shows ? TAKE_AFAR.behind : TAKE_AFAR.first;
    const take = await orNothing(call.take, Math.max(0, call.told + patience - Date.now()), ON_ITS_WAY);
    const comes = take === ON_ITS_WAY;
    const alone = () => ![...call.wishes, ...call.walks].length && !before.some(({ victory }) => victory !== undefined);
    if (comes && (before.length || shows) && alone()) return { later: true };
    const told = await this.wordsOf({ ...call, take: comes ? null : take }, true).catch(() => null);
    if (!told) return {};
    // Nobody knows how long an engine takes for words, and the picture of a skin would wait for them.
    if (shows && alone() && !told.plan.length) return { later: true };
    const crowd = this.crowdFor(told);
    return this.withCrowd(this.voiced(told), crowd, CROWD_FIRST.includes(crowd));
  }

  // The words of a saying as a speaker gets them: the sounds of the pack, or words for an engine. The answer to it,
  // from the part `answers` on, is only for one that the next call can interrupt.
  voiced({ saying, spoken, plan, words, even, reply }) {
    const { lang, pack } = this;
    const last = plan.length - 1;
    const answers = reply && this.told.yields ? plan.length : 0;
    const all = answers ? [...plan.slice(0, last), { ...plan[last], pause: LISTENS }, ...reply.plan] : plan;
    if (plan.length) return { language: lang, pack, even, answers, voice: all.map(({ url, ...rest }) => ({ file: url, ...rest })) };
    const { volume } = TONES[saying.mood];
    return { language: lang, voice: spoken ? [{ text: words, ...(volume && { volume }) }] : [] };
  }

  // The thumb for a saying from the speaker, on every screen of the board, once it is heard, and then for the answer
  // to it. Only the page that leads knows when that begins, so all of them reckon, with the calls `before` it.
  async expect(call, before) {
    this.due = call;
    this.replaced = false;
    const told = await this.wordsOf(call, true).catch(() => null);
    if (!told?.spoken || this.due !== call) return;
    const { saying, reply } = told;
    const offers = (one) => callerVoice.sounded < this.landed && this.offer({ ...one, afar: true });
    this.thumb = setTimeout(() => {
      offers(saying);
      const takes = before * CALL_TAKES + (sayingWords(saying, {}).length / LETTERS + LISTENS) * 1000;
      if (reply && this.told.yields && !this.replaced) this.answer = setTimeout(() => offers(reply.saying), takes);
    }, this.told.delay);
  }

  // Everybody walks on, one after the other, and whoever is there already is named after them. Whoever has no
  // name in this voice doesn't, as the band would play for nobody.
  async walkOn(walks, over) {
    const { volume } = this;
    const { context } = callerAudio;
    const { round } = callerVoice;
    const here = () => !over() && this.walking === round;
    const { bands } = this;
    const files = WALK_ON.filter((file) => bands || file !== MARCH.file);
    const how = { round, lang: this.lang, fetch: this.fetch, context, even: this.even, volume };
    // What is said of somebody, and the name: sounds of the pack, or words in the browser's voice.
    const speaks = ({ url, text, tone: { volume: level = 1, ...tone } = {} }) =>
      url ? playCall([{ url }], "", how) : sayWords(text, this.lang, volume * level, tone);
    const say = async (part) => {
      if (!here()) return false;
      if (part.saying) this.offer(part.saying);
      await this.aloud(() => speaks(part));
      if (!here()) return false;
      if (!part.saying) desk.hit();
      return true;
    };
    this.walking = round;
    await orNothing(Promise.allSettled(files.map(showSound)), BAND_WAIT);
    // He has said who plays, and now it is the band's turn.
    desk.back(0);
    const enter = walks.filter((walk) => !walk.here);
    const crowd = this.crowdsFor(enter);
    let anybody = false;
    for (const walk of walks) {
      // Without them, nobody has to hear who is there.
      if (walk.here && !anybody) break;
      const parts = this.entrance(walk, await orNothing(walk.take), Boolean(context));
      if (!here()) break;
      this.knows(walk, parts);
      if (!parts) continue;
      if (walk.here) {
        await say(parts[0]);
        continue;
      }
      const { brief } = walk;
      // Without a line about them, it would hardly be there before the name.
      if (bands && !brief) this.marchIn(here, parts.length > 1 ? TUNE_ENDS : 0);
      await desk.play(walkOnSheet(parts, { last: walk === enter[enter.length - 1], crowd, brief }), say, volume);
      anybody = true;
    }
    if (!here()) {
      // A film came in between, or somebody switched the caller off.
      if (this.walking === round) this.breakWalkOn();
      return;
    }
    this.walked();
    if (!anybody) return;
    if (crowd) react("hush", volume);
    await new Promise((done) => setTimeout(done, HUSH));
  }

  // The march for somebody, while it is `here()`. Where a skin has a tune for whoever came before, it waits so many
  // milliseconds for the end of that.
  async marchIn(here, patience) {
    const since = Date.now();
    while (desk.busy(desk.conductor) && Date.now() - since < patience) await moment(100);
    if (here()) desk.bed(MARCH, this.volume);
  }

  // The same from the speaker: the roll, the name, the hit and the crowd in one sound, without the march. Whoever
  // is there already is only named, where anybody has walked on before.
  async walkCue({ walk, walks, crowd, last }) {
    const { pack, lang, voice } = this;
    const { everything } = this.told;
    const over = () => callerVoice.sounded >= this.landed;
    if (over() || (walk.here && !walks.some(({ here, player }) => !here && this.walkers.includes(player)))) return {};
    const take = await orNothing(walk.take, TAKE_AFAR.first);
    const parts = this.entrance({ ...walk, saying: await this.sentence(walk.say).catch(() => null) }, take, true);
    this.knows(walk, parts);
    if (!parts || over()) return {};
    const how = voice ? { language: lang, pack, even: this.even } : { language: lang };
    const said = parts.map(({ url, text, tone }) => (url ? { file: url } : { text, ...(tone.volume && { volume: tone.volume }) }));
    if (walk.here) return { ...how, voice: said };
    const sheet = walkOnSheet(said, { last, crowd, brief: walk.brief, afar: true });
    const line = parts.find(({ saying }) => saying)?.saying;
    const beside = (...when) => this.walkBeside({ line, sheet, last }, ...when);
    return { ...how, voice: sheet.voice, voice_at: sheet.voice_at, sounds: everything ? sheet.sounds : [], beside };
  }

  // The thumb for the line comes here, and the band and the crowd as well where the speaker only calls. Their
  // sounds go behind the last one, and with the next state of the game where somebody has thrown before that.
  async walkBeside({ line, sheet, last }, delay, begins, said, counts) {
    const since = Date.now() + delay;
    await moment(delay + begins);
    if (!counts()) return;
    if (line) this.offer({ ...line, afar: true });
    if (this.told.everything || !this.plays) return;
    const say = async (part, index) => {
      await this.aloud(() => moment(since + said[index] - Date.now()));
      if (counts() && index === said.length - 1) desk.hit();
      return counts();
    };
    this.needs ??= "walk";
    await desk.play(sheet, say, this.volume);
    if (last && this.needs === "walk") this.forget();
  }

  // Whether this voice has said the name of whoever walked on, which a bot goes by as well.
  knows({ name }, parts) {
    this.unnamed[parts ? "delete" : "add"](name);
    this.link();
  }

  // What is said as somebody walks on: the line, where the voice has one, and the name, with the nickname where
  // somebody can say it: the browser, an engine, or the whole take of a voice. Null without a name. A speaker
  // `plays` the sounds of a pack, and so does a browser that can.
  entrance({ saying, ...who }, take = null, plays = this.told.on || Boolean(callerAudio.context)) {
    const { voice } = this;
    // A bot walks on with its first name, or as the bot where the voice can't say that, and a guest without a
    // name as on the scoreboard.
    const name = who.name || playerName({ t: this.t }, who, true);
    if (!voice || !plays) {
      const line = saying && { text: saying.say, tone: TONES[saying.mood], saying };
      const called = who.nick && who.nickname ? `${name}! ${who.nickname}!` : `${name}!`;
      return [line, { text: called, tone: TONES.shout }].filter(Boolean);
    }
    const has = (key) => voice.sounds.has(key);
    const sound = (key) => (has(key) ? soundUrl(voice.sounds.get(key)) : null);
    const nameless = who.bot ? THE_BOT : !who.name && `player_${who.player}`;
    const [line, called] = [saying && sound(`say_${saying.id}`), take ?? sound(nameSound(name, "shout", false, has)) ?? sound(nameless)];
    return called && [...(line ? [{ url: line, saying }] : []), { url: called }];
  }

  // The thumb that bans a saying shows for a while, or no longer.
  offer(saying) {
    clearTimeout(this.thumb);
    clearTimeout(this.answer);
    this.due = null;
    const ban = this.parts?.ban;
    if (!ban) return;
    const shows = saying !== null && !this.card._overlay && !onCast();
    this.said = shows ? saying : null;
    ban.hidden = !shows;
    if (!shows) return;
    this.card._setHtml(ban, sign("dislike"));
    ban.title = fill(this.t("saying_ban"), { words: sayingWords(saying, {}) });
    ban.setAttribute("aria-label", ban.title);
    this.thumb = setTimeout(() => this.offer(null), THUMB);
  }

  // Nobody hears it any more, on no screen, and here not even its end.
  async ban() {
    const { said, parts, card } = this;
    if (!said) return;
    this.said = null;
    callerTurns.make();
    hushCrowd();
    if (said.afar) this.speaker?.silence();
    const message = { type: "homedarts/set_sayings", device_id: card._deviceId, banned: { [said.id]: true } };
    const done = await card._hass.callWS(message).then(
      () => true,
      () => false
    );
    card._setHtml(parts.ban, done ? "✓" : "✗");
    card._text(card._el.said, this.t(done ? "saying_banned" : "saying_failed"));
  }

  // Begins to say a call: in the pack's sounds where it has them, in the browser's voice where
  // not. The crowd leaves its place to the sound of a film or of a skin.
  say(call) {
    this.greeting = null;
    const { volume } = this;
    if (call.kind === "fanfare") return callerVoice.crowded < this.landed ? cheer(volume) : null;
    if (ASIDES.includes(call.kind)) return this.aloud(() => this.aside(call));
    if (call.kind === "rule") return this.rules.say(call);
    const { round } = callerVoice;
    if (call.pause) return this.later(call.pause, { ...call, pause: 0 });
    const plays = Boolean(callerAudio.context);
    const own = plays && !call.voice ? this.owners.says(call) : null;
    if (own) return this.owners.comes(own).then((here) => (round === callerVoice.round ? this.say(here ? own : { ...call, own: null }) : null));
    if (this.voice && plays && !call.voice) {
      const missing = this.namesMissing(call);
      if (this.awaits(missing)) return this.waitFor(missing, call);
      if (missing.length) this.lacks = true;
    }
    const parts = call.parts ?? this.partsOf(call, plays);
    if (!parts) return null;
    if (this.plays && this.celebrates(call)) return this.win(call, parts);
    const said = this.aloud(() => this.speak(parts, callerText(call, this.t), call));
    if (!said || !call.crowd || !this.config.call_sounds) return said;
    // The sound of a film or of a skin for the leg comes instead of the crowd.
    return said.then(() => (round === callerVoice.round && this.crowds ? react(call.crowd, volume) : null));
  }

  // Says the parts of a call in the `voice` that it has or in that of the board, or `words` where a sound doesn't come.
  speak(parts, words, { kind, whisper, voice = this.voice }) {
    const { even, fetch, lang } = this;
    const { context } = callerAudio;
    const { volume: soft, ...tone } = whisper ? TONES.whisper : { volume: 1 };
    const volume = this.volume * soft;
    if (!voice || !context) return sayWords(words, lang, volume, tone);
    const plan = parts.map(({ sound, ...part }) => (sound ? { url: soundUrl(voice.sounds.get(sound)), ...part } : part));
    const wait = callerAudio.voice === false && !passes(kind) ? { wait: SOUND_PATIENCE } : {};
    const playing = playCall(plan, words, { round: callerVoice.round, lang, fetch, context, even, volume, ...wait });
    playing.then(() => parts.forEach(({ sound }, index) => sound && nextSound(voice.sounds.get(sound), plan[index].url, fetch)));
    return playing;
  }

  // Says something while everything behind it is quiet: at once where nothing sounds, as a browser wants the
  // first words within the tap that switched the sound on.
  aloud(speak) {
    const { round } = callerVoice;
    const room = desk.room();
    const said = room ? room.then(() => (round === callerVoice.round ? speak() : null)) : speak();
    // A call that was cut off leaves it quiet for the one that has begun since.
    const back = () => (round === callerVoice.round || !callerTurns.speaking) && desk.back();
    Promise.resolve(said).then(back, back);
    return said;
  }

  // The same call after a silence, unless the game went on.
  async later(pause, call) {
    const { round } = callerVoice;
    await new Promise((done) => setTimeout(done, pause));
    return round === callerVoice.round ? this.say(call) : null;
  }

  // Whether a call is the victory in a match with its music. A film or a skin with sounds of its own for it
  // takes the place of that, and so does the next match, or an undo.
  celebrates({ victory }) {
    if (victory === undefined) return false;
    const now = this.card._callerState;
    return callerVoice.crowded < this.landed && victory === now.match && isOver(now);
  }

  // Whether the browser lets the band play.
  get plays() {
    return desk.audible();
  }

  // The words around the name of a winner, and the name.
  wordsOfVictory(call) {
    return [callerText({ ...call, name: null }, this.t), `${call.name}!`];
  }

  // Somebody has won the match: the cue sheet of it, for the parts of the call, without the band where they are
  // `alone`. The name is a part of its own, after a breath.
  victory(call, [first, second], alone = false) {
    const words = this.wordsOfVictory(call);
    const name = second?.sound ? second : { text: words[1] };
    const parts = [first.text ? { text: words[0] } : first, ...(call.name && (first.text || second) ? [name] : [])];
    return victorySheet(parts, this.config.call_sounds, { ...this.story.won(), alone });
  }

  // The speaker says who has won, and the rest of it is heard here, in time with that.
  async winBeside(call, sheet, delay, begins, said, counts) {
    const { round } = callerVoice;
    const since = Date.now() + delay;
    await moment(delay + begins);
    if (!this.plays || !counts() || !this.celebrates(call)) return;
    const say = async (part, index) => {
      await this.aloud(() => moment(since + said[index] - Date.now()));
      return round === callerVoice.round && this.celebrated === call.victory && counts();
    };
    this.celebrate(call, sheet, say);
  }

  // Plays the sheet of a victory. Once its voice is through, all of its sounds have begun, and none is needed again.
  celebrate({ victory }, sheet, say) {
    this.celebrated = this.needs = victory;
    return desk.play(sheet, say, this.volume).then(() => this.celebrated === victory && this.forget());
  }

  // Somebody has won the match, and this screen says so.
  win(call, sounds) {
    const { round } = callerVoice;
    const words = this.wordsOfVictory(call);
    const say = async (part, index) => {
      if (round !== callerVoice.round) return false;
      await this.aloud(() => this.speak([part], words[index], call));
      return round === callerVoice.round;
    };
    return this.celebrate(call, this.victory(call, sounds), say);
  }

  // Whether a sound of these names may come in a moment, which nobody has waited for before.
  awaits(names) {
    return this.voice.learns && names.some((name) => !this.missed.has(name));
  }

  // The first call with the name of a new player waits a moment for its sound, once.
  async waitFor(names, call) {
    const { round } = callerVoice;
    await this.namesCome(names);
    // The game went on meanwhile, or somebody switched the caller off.
    return round === callerVoice.round ? this.say(call) : null;
  }

  async namesCome(names) {
    const here = () => names.every((name) => this.voice?.sounds.has(name));
    await new Promise((done) => {
      const timer = setTimeout(done, NAME_WAIT);
      this.waiting = () => {
        if (!here()) return;
        clearTimeout(timer);
        done();
      };
    });
    for (const name of names) this.missed.add(name);
  }
}
