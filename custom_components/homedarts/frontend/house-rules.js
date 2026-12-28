/*
 * The house rules of a board (house_rules.py) on the scoreboard: what a visit has fulfilled shows
 * large for some seconds, also where nothing sounds, and the caller says it. A rule is what people
 * have written themselves, so it is text and nothing else.
 */

import { clearsMoments, newsOf } from "./caller.js";
import { callerAudio, callerTurns, callerVoice, inTime, loadSound, playCall, sayWords, soundUrl, utter } from "./caller-voice.js";
import { GOLD } from "./board.js";
import { playerName } from "./games.js";
import { COMMA, nameSound, pauseOf, SENTENCE } from "./joints.js";
import { containerUnits } from "./older-browsers.js";
import { isStale, sentenceParts, TONES } from "./sayings.js";
import { escapeHtml, language } from "./texts.js";
import { sampleContext } from "./voice-picker.js";

// Where the name of the player goes.
const NAME = "{name}";
// How long a rule shows at least, and how often to look whether somebody still says it, in milliseconds.
const RULE_STAYS = 5000;
const RULE_LOOKS = 500;
// On a scoreboard narrower than this, in pixels, no more than so many show: they would lie over the scores.
const NARROW = { width: 480, most: 2 };
// How long the voice waits for its sounds: here, and on a speaker, where it begins a play or comes behind others.
const RULE_WAITS = { here: 2500, first: 2200, behind: 400 };
// Whoever tries a rule waits longer: a voice may say it for the first time.
const SAMPLE_WAIT = 12_000;
// Up to so many letters the words are this large, in hundredths of the width of the scoreboard.
const RULE_SIZES = [
  [60, 5.4],
  [120, 4.2],
  [240, 3.2],
  [Infinity, 2.4],
];
// What a voice doesn't say: the pictures, some of which it would read out.
const DRAWN = /[\p{So}\p{Sk}<>]|\u200c|\u200d|\ufe0f|\u20e3/gu;
const RULE_LETTER = /[\p{L}\p{N}]/u;
const NOTHING = { sounds: null, words: false };

export const HOUSE_RULE_CSS = `
  /* It lies over the darts that somebody pulls right now, and grows upward. What lies below it can be tapped. */
  .house-rule {
    position: absolute; z-index: 3; left: 50%; box-sizing: border-box; width: max-content; max-width: calc(100% - 16px); max-height: calc(100% - 16px); overflow: hidden;
    transform: translate(-50%, 0); padding: .5em 1em .6em; border: 3px solid ${GOLD}; border-radius: .8em; text-align: center; overflow-wrap: anywhere;
    font-size: clamp(19px, var(--size), 96px); font-weight: 700; line-height: 1.2; color: #fff; background: #14202c; box-shadow: 0 4px 24px rgba(0, 0, 0, .5); pointer-events: none;
    animation: house-rule .35s ease-out;
  }
  .house-rule[hidden] { display: none; }
  .house-rule small { display: block; margin-bottom: .2em; font-size: max(13px, .45em); letter-spacing: .04em; color: ${GOLD}; }
  .house-rule p { margin: 0; }
  .house-rule p + p { margin-top: .4em; padding-top: .4em; border-top: 1px solid rgba(255, 255, 255, .3); }
  .house-rule bdi { color: ${GOLD}; }
  .scoreboard.only .house-rule { top: 50%; bottom: auto !important; transform: translate(-50%, -50%); animation: none; }
  @keyframes house-rule { from { opacity: 0; transform: translate(-50%, 15%) scale(.92); } }
  @media (prefers-reduced-motion: reduce) { .house-rule { animation: none; } }
`;

const isRule = ({ type }) => type === "house_rule";
const withName = (text, name) => text.split(NAME).join(name);

// The rules on the scoreboard.
export class HouseRuleSign {
  constructor(card) {
    this.card = card;
    this.facts = [];
    this.timer = null;
  }

  get element() {
    return this.card._el?.rule;
  }

  // The card is built anew, or leaves the page.
  hide() {
    clearTimeout(this.timer);
    this.facts = [];
    if (!this.element) return;
    this.element.hidden = true;
    this.card._setHtml(this.element, "");
  }

  // What changed on the board. The next dart takes a rule away, and so does whatever takes it back.
  follow(previous, current) {
    if (this.card.preview || this.card._overlay) return;
    const kept = current.told?.facts ?? [];
    const goes = clearsMoments(previous, current);
    // One that somebody only tries is no fact of the game.
    const left = goes ? [] : this.facts.filter(({ id = null }) => id === null || kept.some((fact) => fact.id === id));
    const come = ((previous && newsOf(previous, current)) ?? []).filter((fact) => isRule(fact) && fact.shows && !isStale(fact, this.card._hass.states));
    if (!come.length && left.length === this.facts.length) {
      this.place();
      return;
    }
    this.hide();
    const nameOf = (seat) => playerName({ t: this.card._caller.t }, current.seats.find(({ player }) => player === seat) ?? { player: seat }, true);
    // A new one is above the others, which stay where somebody reads them.
    this.show([...come, ...left].map((fact) => ({ name: nameOf(fact.seat), ...fact })));
  }

  // Shows some rules, each with its `text` and the `name` in it.
  show(facts) {
    if (!facts.length) return;
    this.hide();
    this.facts = facts;
    const seen = this.card._el.board.clientWidth < NARROW.width ? facts.slice(0, NARROW.most) : facts;
    const letters = seen.reduce((sum, { text, name }) => sum + [...withName(text, name)].length, 0);
    const line = ({ text, name }) => `<p dir="auto">${text.split(NAME).map(escapeHtml).join(`<bdi>${escapeHtml(name)}</bdi>`)}</p>`;
    this.element.style.setProperty("--size", containerUnits(`${RULE_SIZES.find(([most]) => letters <= most)[1]}cqi`));
    // A screen reader hears what comes into an element that is there.
    this.element.hidden = false;
    this.card._setHtml(this.element, `<small>📜 ${escapeHtml(this.card._t("house_rule"))}</small>${seen.map(line).join("")}`);
    this.place();
    this.rest(RULE_STAYS + (this.card._caller.told.on ? this.card._caller.told.delay : 0));
  }

  // Its lower edge is that of the darts, or of the scores where no darts show. A new best is the label on its upper edge.
  place() {
    if (!this.facts.length) return;
    const { best, board, main, visit } = this.card._el;
    const last = visit?.offsetParent ? visit : main;
    this.element.style.bottom = `${Math.max(8, board.clientHeight - last.offsetTop - last.offsetHeight)}px`;
    if (!best.hidden) best.style.top = `${this.element.offsetTop}px`;
  }

  // Behind what covers the scoreboard nobody sees it, so its time begins once that is over. And whoever hears it wants
  // to read along.
  rest(time) {
    clearTimeout(this.timer);
    const stage = () => this.card._showtime.show?.stage;
    if (stage()?.covers) {
      this.timer = setTimeout(() => this.rest(time), RULE_LOOKS);
      return;
    }
    const busy = () => stage()?.playing || this.card._caller.rules.speaks;
    this.timer = setTimeout(() => (busy() ? this.rest(RULE_LOOKS) : this.hide()), time);
  }
}

// The rules in the voice of the caller, see card-caller.js, which has the queue for them as for every call.
export class HouseRuleVoice {
  constructor(caller) {
    this.caller = caller;
  }

  // The calls for the rules among the news of a game. What belongs to the end of a leg is said in any case.
  calls(news, { seats }) {
    const { card, t } = this.caller;
    const told = (news ?? []).filter((fact) => isRule(fact) && fact.speaks && !isStale(fact, card._hass.states));
    const happened = (...types) => told.length > 0 && news.some(({ type }) => types.includes(type));
    const lasts = happened("leg_won", "leg_tied");
    // At the dart that decides, the board shows the same of a leg and of the match.
    const over = happened("match_won", "match_drawn");
    return told.map(({ id: fact, text, language: lang, seat }) => {
      const who = seats.find(({ player }) => player === seat) ?? { player: seat };
      const own = { fact, text, lang, seat: who.place ?? seat, name: who.name || null, called: playerName({ t }, who, true) };
      return { kind: "rule", ...own, ...(lasts && { lasts }), ...(over && { over }) };
    });
  }

  // Whether this page has one to say, here or on a speaker.
  get speaks() {
    const { card, speaker } = this.caller;
    const here = [callerTurns.speaking, ...callerTurns.waiting].filter((item) => item?.board === card._deviceId);
    const afar = speaker ? [...speaker.turns.waiting, ...(speaker.turns.playing?.items ?? [])] : [];
    return [...here, ...afar].some(({ call }) => call.kind === "rule");
  }

  // The sounds of a rule are on their way while the caller still says what comes before it.
  order(call, place) {
    Object.assign(call, { told: Date.now(), sounds: this.asks({ fact: call.fact }, place === "screen") });
  }

  // What Home Assistant has for a rule in the voice of the caller. A page that says it `here` has its sounds then.
  async asks(which, here) {
    const { caller } = this;
    await caller.coming;
    const { voice, pack, card } = caller;
    const { context } = callerAudio;
    if (here && !(voice && context)) return NOTHING;
    try {
      const message = { type: "homedarts/house_rule_voice", device_id: card._deviceId, ...(voice && { pack }), ...which };
      const told = await card._hass.callWS(message);
      if (here) await Promise.all((told.sounds ?? []).filter(Boolean).map((url) => loadSound(url, caller.fetch, context)));
      return told;
    } catch {
      return NOTHING;
    }
  }

  langOf({ lang }) {
    return lang === language(this.caller.card._hass) ? this.caller.lang : lang;
  }

  wordsOf({ text, called }) {
    return withName(text, called).replace(DRAWN, " ").replace(/\s+/g, " ").trim();
  }

  // The parts of a rule with the pauses between them, null where one is missing. The name has a sound of its own, in
  // the tone of the rest.
  plan({ text, name, seat }, sounds) {
    if (!sounds) return null;
    const { voice } = this.caller;
    const has = (key) => voice.sounds.has(key);
    const parts = sentenceParts(text.replace(DRAWN, " "), RULE_LETTER);
    // What somebody has said themselves is one sound, after that of the name.
    const pause = (index) => (parts.length === sounds.length ? pauseOf(parts[index].marks) : COMMA);
    const last = sounds.length - 1;
    const nameAt = (index) => (name ? nameSound(name, "happy", index < last && pause(index) !== SENTENCE, has) : `player_${seat}`);
    const urls = sounds.map((url, index) => {
      const key = url ? null : nameAt(index);
      return has(key) ? soundUrl(voice.sounds.get(key)) : url;
    });
    return urls.every(Boolean) ? urls.map((url, index) => (index < last ? { url, pause: pause(index) } : { url })) : null;
  }

  // Says a rule on this page.
  async say(call) {
    const { round } = callerVoice;
    const { sounds } = await inTime(call.sounds, call.told + RULE_WAITS.here - Date.now()).catch(() => NOTHING);
    if (round === callerVoice.round) await this.caller.aloud(() => this.speak(call, sounds));
  }

  // In the sounds of the pack, or in the voice of the browser where there are none.
  speak(call, sounds) {
    const { even, fetch, volume } = this.caller;
    const { context } = callerAudio;
    const [lang, words] = [this.langOf(call), this.wordsOf(call)];
    const plan = context && this.plan(call, sounds);
    if (!plan) return sayWords(words, lang, volume, TONES.happy);
    return playCall(plan, words, { round: callerVoice.round, lang, fetch, context, even, volume });
  }

  // The same as the speaker gets it, see card-caller.js. What nobody says there for nothing comes by itself, and finds
  // no speaker: then a screen says it, see SpeakerTurns.failed.
  async cue(call, before) {
    const { even, lang, pack, voice } = this.caller;
    const behind = before.length > 0;
    const wait = behind ? RULE_WAITS.behind : RULE_WAITS.first;
    const { sounds, words } = await inTime(call.sounds, call.told + wait - Date.now()).catch(() => NOTHING);
    const plan = this.plan(call, sounds);
    if (plan) return { language: lang, pack, even, voice: plan.map(({ url, ...rest }) => ({ file: url, ...rest })) };
    // One play has one language for all of its words.
    const fits = !behind || this.langOf(call) === lang;
    if (words && fits) return { language: this.langOf(call), ...(voice && { pack }), voice: [{ text: this.wordsOf(call) }] };
    return behind ? { later: true } : {};
  }

  // Whose name stands in a rule that somebody tries: that of a player whom the voice can say, or of the first one.
  get example() {
    const { card, t, voice } = this.caller;
    const names = (card._callerState?.seats ?? []).filter(({ bot, name }) => name && !bot).map(({ name }) => name);
    const said = names.find((name) => voice && nameSound(name, "happy", false, (key) => voice.sounds.has(key)));
    const name = said ?? names[0] ?? null;
    return { name, seat: 1, called: name ?? playerName({ t }, { player: 1 }, true) };
  }

  // A rule for somebody who writes it: in the voice of the caller once it is kept, by its `number`, and until then in
  // the voice of the browser, as nobody pays for words that nobody keeps. The tap lets the page sound.
  sample({ number = null, text, language: lang }) {
    const context = sampleContext();
    const call = { kind: "sample", text, lang, ...this.example };
    if (number !== null && context) {
      // A page whose caller is off hasn't asked for its voice yet.
      this.caller.follow();
      // Some browsers speak only once they did within a tap.
      utter(" ", this.langOf(call));
      call.sounds = this.asks({ number }, true);
      call.told = Date.now() + SAMPLE_WAIT;
    }
    const isSample = (item) => item?.call.kind === "sample";
    callerTurns.waiting = callerTurns.waiting.filter((item) => !isSample(item));
    if (isSample(callerTurns.speaking)) callerTurns.cut();
    callerTurns.add(call, (one) => (one.sounds ? this.say(one) : this.speak(one, null)));
  }
}
